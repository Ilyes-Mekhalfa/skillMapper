"""Validated field taxonomies and a temporary exact-alias matcher."""

import json
import re
from collections import Counter
from collections.abc import Iterator, Mapping, Sequence
from functools import cache
from pathlib import Path
from re import Pattern
from types import MappingProxyType
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, ValidationError, model_validator

from app.ai.text_normalizer import normalize_for_matching

_FIELDS_DIRECTORY = Path(__file__).resolve().parents[2] / "data" / "fields"
_SNAKE_CASE = re.compile(r"^[a-z][a-z0-9]*(?:_[a-z0-9]+)*$")
_ALIAS_LEFT_BOUNDARY = r"(?<![a-z0-9+#.])"
_ALIAS_RIGHT_BOUNDARY = r"(?![a-z0-9+#])"


class TaxonomyError(ValueError):
    """A taxonomy or field-configuration validation error."""

    def __init__(self, problems: Sequence[str]) -> None:
        self.problems = tuple(problems)
        details = "\n".join(f"- {problem}" for problem in self.problems)
        super().__init__(f"Data validation failed:\n{details}")


class Skill(BaseModel):
    """A single canonical skill and its matching aliases."""

    model_config = ConfigDict(extra="forbid")

    id: str
    canonical: str
    category: str
    aliases: list[str]
    type: Literal["technology", "concept", "method"]


class Taxonomy(BaseModel):
    """A field-specific skill taxonomy."""

    model_config = ConfigDict(extra="forbid")

    field: str
    version: str
    language: str
    categories: list[str]
    skills: list[Skill]


class SeverityThresholds(BaseModel):
    """Configured severity cutoffs for future gap reports."""

    model_config = ConfigDict(extra="forbid")

    critique: float = Field(gt=0)
    important: float = Field(gt=0)

    @model_validator(mode="after")
    def validate_order(self) -> "SeverityThresholds":
        if self.critique <= self.important:
            raise ValueError("critique must be greater than important.")
        return self


class RecommendationConfig(BaseModel):
    """Limits for generated recommendation lists."""

    model_config = ConfigDict(extra="forbid")

    max_items: int = Field(ge=1)


class FuzzyExtractionConfig(BaseModel):
    """Fuzzy matching settings for syllabus and job-ad extraction."""

    model_config = ConfigDict(extra="forbid")

    enabled: bool
    threshold: float = Field(gt=0, le=100)
    min_token_length: int = Field(ge=1)
    apply_to_job_ads: bool


class EmbeddingExtractionConfig(BaseModel):
    """Embedding settings reserved for a later phase."""

    model_config = ConfigDict(extra="forbid")

    enabled: bool
    model: str
    threshold: float = Field(gt=0, le=1)


class ExtractionConfig(BaseModel):
    """Typed options controlling skill extraction and its evidence."""

    model_config = ConfigDict(extra="forbid")

    ignore_sections: list[str]
    fuzzy: FuzzyExtractionConfig
    embeddings: EmbeddingExtractionConfig
    weak_aliases: list[str] = Field(min_length=1)
    max_evidence_per_skill: int = Field(ge=1)
    evidence_max_chars: int = Field(ge=1)

    @model_validator(mode="after")
    def validate_weak_aliases(self) -> "ExtractionConfig":
        if len(set(self.weak_aliases)) != len(self.weak_aliases):
            raise ValueError("weak_aliases must not contain duplicates.")
        if any(normalize_for_matching(alias) != alias for alias in self.weak_aliases):
            raise ValueError("weak_aliases must use normalized lowercase aliases.")
        return self


class FieldConfig(BaseModel):
    """Validated field-level analysis configuration."""

    model_config = ConfigDict(extra="forbid")

    field: str
    version: str
    language: str
    min_ads: int = Field(ge=1)
    top_n: int = Field(ge=1)
    outdated_demand_threshold: float = Field(gt=0, lt=1)
    severity_thresholds: SeverityThresholds
    gap_scope: Literal["all", "categories_touched"]
    gap_scope_options: list[Literal["all", "categories_touched"]]
    scope_min_skills_per_category: int = Field(ge=1)
    excluded_from_gap: list[str]
    outdated_types: list[Literal["technology", "concept", "method"]] = Field(min_length=1)
    recommendations: RecommendationConfig
    extraction: ExtractionConfig
    min_syllabus_chars: int = Field(ge=1)


class _CompiledAlias:
    """A precompiled alias and its target skill."""

    __slots__ = ("alias", "skill_id", "pattern")

    def __init__(self, alias: str, skill_id: str, pattern: Pattern[str]) -> None:
        self.alias = alias
        self.skill_id = skill_id
        self.pattern = pattern


class AliasIndex(Mapping[str, str]):
    """Read-only alias-to-skill mapping with precompiled matching patterns."""

    def __init__(self, skill_by_alias: Mapping[str, str], patterns: Sequence[_CompiledAlias]):
        self._skill_by_alias = MappingProxyType(dict(skill_by_alias))
        self._patterns = tuple(patterns)

    def __getitem__(self, alias: str) -> str:
        return self._skill_by_alias[alias]

    def __iter__(self) -> Iterator[str]:
        return iter(self._skill_by_alias)

    def __len__(self) -> int:
        return len(self._skill_by_alias)


def list_fields() -> list[str]:
    """List field folders containing both taxonomy and configuration JSON files."""
    if not _FIELDS_DIRECTORY.is_dir():
        return []
    return sorted(
        directory.name
        for directory in _FIELDS_DIRECTORY.iterdir()
        if directory.is_dir()
        and (directory / "skills.json").is_file()
        and (directory / "config.json").is_file()
    )


def _field_directory(field: str) -> Path:
    if field not in list_fields():
        available = ", ".join(list_fields()) or "none"
        raise TaxonomyError([f"Unknown field {field!r}; available fields: {available}."])
    return _FIELDS_DIRECTORY / field


def _read_json(path: Path) -> object:
    try:
        with path.open(encoding="utf-8") as source:
            return json.load(source)
    except (OSError, json.JSONDecodeError) as error:
        reason = error.msg if isinstance(error, json.JSONDecodeError) else "file cannot be read"
        raise TaxonomyError([f"{path.name}: {reason}."]) from error


def _validation_problems(error: ValidationError) -> list[str]:
    problems: list[str] = []
    for item in error.errors():
        location = ".".join(str(part) for part in item["loc"]) or "data"
        problems.append(f"{location}: {item['msg']}")
    return problems


def _taxonomy_problems(taxonomy: Taxonomy) -> list[str]:
    problems: list[str] = []
    categories = set(taxonomy.categories)
    if len(categories) != len(taxonomy.categories):
        problems.append("categories: values must be unique.")

    skills_by_id: dict[str, list[int]] = {}
    alias_owners: dict[str, set[str]] = {}
    for position, skill in enumerate(taxonomy.skills):
        skills_by_id.setdefault(skill.id, []).append(position)
        if not _SNAKE_CASE.fullmatch(skill.id):
            problems.append(f"skills[{position}].id: {skill.id!r} must be snake_case.")
        if skill.category not in categories:
            problems.append(
                f"skills[{position}].category: {skill.category!r} is not in categories."
            )
        if not skill.aliases:
            problems.append(f"skills[{position}].aliases: must not be empty.")
        for alias_position, raw_alias in enumerate(skill.aliases):
            alias = normalize_for_matching(raw_alias)
            location = f"skills[{position}].aliases[{alias_position}]"
            if not alias:
                problems.append(f"{location}: must not be empty.")
            elif len(alias) == 1:
                problems.append(f"{location}: one-character aliases are not allowed.")
            else:
                alias_owners.setdefault(alias, set()).add(skill.id)

    for skill_id, positions in skills_by_id.items():
        if len(positions) > 1:
            problems.append(
                f"skills: id {skill_id!r} is duplicated at positions "
                f"{', '.join(str(position) for position in positions)}."
            )
    for alias, owners in alias_owners.items():
        if len(owners) > 1:
            problems.append(
                f"aliases: normalized alias {alias!r} belongs to multiple skills: "
                f"{', '.join(sorted(owners))}."
            )
    return problems


def validate_taxonomy_data(
    data: object,
    *,
    min_skills: int = 150,
    max_skills: int = 250,
) -> tuple[Taxonomy, list[str]]:
    """Validate taxonomy structure and return non-blocking review warnings."""
    try:
        taxonomy = Taxonomy.model_validate(data)
    except ValidationError as error:
        raise TaxonomyError(_validation_problems(error)) from error

    problems = _taxonomy_problems(taxonomy)
    if problems:
        raise TaxonomyError(problems)

    warnings: list[str] = []
    if not min_skills <= len(taxonomy.skills) <= max_skills:
        warnings.append(
            f"Skill count is {len(taxonomy.skills)}; expected {min_skills}-{max_skills}."
        )
    for skill in taxonomy.skills:
        short_aliases = sorted(
            {
                normalize_for_matching(alias)
                for alias in skill.aliases
                if len(normalize_for_matching(alias)) == 2
            }
        )
        for alias in short_aliases:
            warnings.append(f"Two-character alias {alias!r} for skill {skill.id!r}; review it.")
    return taxonomy, warnings


@cache
def load_taxonomy(field: str) -> Taxonomy:
    """Load, validate, and cache a field taxonomy."""
    path = _field_directory(field) / "skills.json"
    taxonomy, _ = validate_taxonomy_data(_read_json(path))
    if taxonomy.field != field:
        raise TaxonomyError([f"skills.json declares field {taxonomy.field!r}, expected {field!r}."])
    return taxonomy


def validate_field_config_data(data: object, taxonomy: Taxonomy) -> FieldConfig:
    """Validate a field configuration and its references to taxonomy skills."""
    try:
        config = FieldConfig.model_validate(data)
    except ValidationError as error:
        validation_problems = _validation_problems(error)
        if isinstance(data, dict):
            excluded_ids = data.get("excluded_from_gap")
            if isinstance(excluded_ids, list):
                known_ids = {skill.id for skill in taxonomy.skills}
                for skill_id in excluded_ids:
                    if isinstance(skill_id, str) and skill_id not in known_ids:
                        validation_problems.append(
                            f"excluded_from_gap: unknown skill id {skill_id!r}."
                        )
        raise TaxonomyError(validation_problems) from error

    problems: list[str] = []
    if config.field != taxonomy.field:
        problems.append(
            f"field: {config.field!r} does not match taxonomy field {taxonomy.field!r}."
        )
    if config.gap_scope_options and config.gap_scope not in config.gap_scope_options:
        problems.append("gap_scope: selected value is not listed in gap_scope_options.")
    known_ids = {skill.id for skill in taxonomy.skills}
    for skill_id in config.excluded_from_gap:
        if skill_id not in known_ids:
            problems.append(f"excluded_from_gap: unknown skill id {skill_id!r}.")
    known_aliases = {
        normalize_for_matching(alias) for skill in taxonomy.skills for alias in skill.aliases
    }
    for alias in config.extraction.weak_aliases:
        if alias not in known_aliases:
            problems.append(f"extraction.weak_aliases: unknown alias {alias!r}.")
    if problems:
        raise TaxonomyError(problems)
    return config


@cache
def load_field_config(field: str) -> FieldConfig:
    """Load, validate, and cache field configuration against its taxonomy."""
    taxonomy = load_taxonomy(field)
    config = validate_field_config_data(
        _read_json(_field_directory(field) / "config.json"),
        taxonomy,
    )
    if config.field != field:
        raise TaxonomyError([f"config.json declares field {config.field!r}, expected {field!r}."])
    return config


def build_alias_index(taxonomy: Taxonomy) -> AliasIndex:
    """Build normalized alias lookup and compile each matching regex once."""
    problems = _taxonomy_problems(taxonomy)
    if problems:
        raise TaxonomyError(problems)

    skill_by_alias: dict[str, str] = {}
    for skill in taxonomy.skills:
        for raw_alias in skill.aliases:
            skill_by_alias[normalize_for_matching(raw_alias)] = skill.id

    compiled = [
        _CompiledAlias(
            alias,
            skill_id,
            re.compile(f"{_ALIAS_LEFT_BOUNDARY}{re.escape(alias)}{_ALIAS_RIGHT_BOUNDARY}"),
        )
        for alias, skill_id in sorted(
            skill_by_alias.items(),
            key=lambda item: (-len(item[0]), item[0]),
        )
    ]
    return AliasIndex(skill_by_alias, compiled)


def _legacy_find_alias_hits(text: str, index: AliasIndex) -> Counter[str]:
    """Count Phase 4 longest-first alias matches, masking each matched span."""
    masked_text = normalize_for_matching(text)
    hits: Counter[str] = Counter()
    for alias in index._patterns:
        matches = list(alias.pattern.finditer(masked_text))
        if not matches:
            continue
        masked_characters = list(masked_text)
        for match in matches:
            hits[alias.skill_id] += 1
            masked_characters[match.start() : match.end()] = [" "] * (match.end() - match.start())
        masked_text = "".join(masked_characters)
    return hits


def find_alias_hits(text: str, index: AliasIndex) -> Counter[str]:
    """Count exact alias matches; for example, ``find_alias_hits(text, index)`` returns counts."""
    return _legacy_find_alias_hits(text, index)
