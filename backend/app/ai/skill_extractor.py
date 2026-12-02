"""Deterministic taxonomy-based skill extraction for syllabi and job ads."""

import argparse
import csv
import json
import re
import sys
from collections import Counter
from collections.abc import Sequence
from dataclasses import dataclass, field
from pathlib import Path

from rapidfuzz import fuzz, process

from app.ai.embeddings import (
    NullSemanticMatcher,
    SemanticMatcher,
    SentenceTransformerMatcher,
)
from app.ai.errors import AnalysisError, AnalysisErrorCode
from app.ai.pdf_reader import PdfText, extractable_text, read_pdf
from app.ai.taxonomy import (
    FieldConfig,
    Taxonomy,
    TaxonomyError,
    _legacy_find_alias_hits,
    build_alias_index,
    list_fields,
    load_field_config,
    load_taxonomy,
)
from app.ai.text_normalizer import FRENCH_STOPWORDS, normalize_for_matching
from app.core.config import get_settings

_FUZZY_TOKEN_PATTERN = re.compile(r"[a-z]+")
_SENTENCE_BOUNDARY_PATTERN = re.compile(r"(?<=[.!?])\s+|\n+")
_MAX_MATCHED_ALIASES = 5
_FUZZY_LENGTH_TOLERANCE = 2
_FIXTURE_DIRECTORY = Path(__file__).resolve().parents[2] / "tests" / "fixtures"
_SEED_ADS_PATH = Path(__file__).resolve().parents[2] / "data" / "fields" / "it" / "job_ads_seed.csv"


@dataclass
class SkillMatch:
    """Canonical skill result; for example, a match can include an exact count and evidence."""

    skill_id: str
    canonical: str
    category: str
    count: int
    evidence: list[str] = field(default_factory=list)
    match_types: set[str] = field(default_factory=set)
    matched_aliases: list[str] = field(default_factory=list)


@dataclass
class ExtractionResult:
    """Skills found in one text; ``skill_ids`` returns the matched taxonomy IDs."""

    matches: dict[str, SkillMatch] = field(default_factory=dict)
    dropped_weak: list[str] = field(default_factory=list)

    @property
    def skill_ids(self) -> set[str]:
        """Return matched IDs; for example, ``result.skill_ids`` yields ``{'python'}``."""
        return set(self.matches)

    @property
    def is_empty(self) -> bool:
        """Report whether no skills remain; for example, no matches gives ``True``."""
        return not self.matches

    def by_category(self) -> dict[str, list[SkillMatch]]:
        """Group skills by category; for example, ``result.by_category()['langages']``."""
        grouped: dict[str, list[SkillMatch]] = {}
        for match in self.matches.values():
            grouped.setdefault(match.category, []).append(match)
        return {
            category: sorted(
                matches,
                key=lambda match: (-match.count, match.canonical.casefold(), match.skill_id),
            )
            for category, matches in sorted(grouped.items())
        }

    def to_dict(self) -> dict[str, object]:
        """Return stable JSON data; for example, ``json.dumps(result.to_dict())``."""
        skills = [
            {
                "skill_id": match.skill_id,
                "skill": match.canonical,
                "category": match.category,
                "count": match.count,
                "evidence": list(match.evidence),
                "match_types": sorted(match.match_types),
                "matched_aliases": sorted(match.matched_aliases),
            }
            for matches in self.by_category().values()
            for match in matches
        ]
        return {"skills": skills, "dropped_weak": sorted(self.dropped_weak)}


class SkillExtractor:
    """Reusable exact, fuzzy, and optional semantic taxonomy matcher."""

    def __init__(self, taxonomy: Taxonomy, config: FieldConfig) -> None:
        """Build match indexes once; for example, ``SkillExtractor(taxonomy, config)``."""
        self.taxonomy = taxonomy
        self.config = config
        self._skill_by_id = {skill.id: skill for skill in taxonomy.skills}
        self._skill_by_alias = {
            normalize_for_matching(alias): skill.id
            for skill in taxonomy.skills
            for alias in skill.aliases
        }
        aliases = sorted(self._skill_by_alias, key=lambda alias: (-len(alias), alias))
        alternation = "|".join(re.escape(alias) for alias in aliases)
        self._alias_pattern = re.compile(rf"(?<![a-z0-9+#.])(?:{alternation})(?![a-z0-9+#])")
        self._weak_aliases = set(config.extraction.weak_aliases)
        fuzzy_config = config.extraction.fuzzy
        self._fuzzy_config = fuzzy_config
        fuzzy_targets = sorted(
            alias
            for alias in aliases
            if len(alias) >= fuzzy_config.min_token_length
            and _FUZZY_TOKEN_PATTERN.fullmatch(alias) is not None
            and alias not in self._weak_aliases
        )
        self._fuzzy_skill_by_alias = {alias: self._skill_by_alias[alias] for alias in fuzzy_targets}
        self._fuzzy_targets_by_bucket: dict[tuple[str, int], list[str]] = {}
        for alias in fuzzy_targets:
            self._fuzzy_targets_by_bucket.setdefault((alias[0], len(alias)), []).append(alias)
        if config.extraction.embeddings.enabled:
            self._semantic_matcher: SemanticMatcher = SentenceTransformerMatcher(
                taxonomy,
                config.extraction.embeddings.model,
            )
        else:
            self._semantic_matcher = NullSemanticMatcher()

    @property
    def alias_count(self) -> int:
        """Return normalized alias count; for example, ``extractor.alias_count``."""
        return len(self._skill_by_alias)

    def extract_text(
        self,
        text: str,
        *,
        fuzzy: bool | None = None,
        evidence: bool = False,
    ) -> ExtractionResult:
        """Extract a generic text; for example, ``extract_text(ad, fuzzy=False)``."""
        fuzzy_enabled = self._fuzzy_config.enabled and (
            self.config.extraction.fuzzy.apply_to_job_ads if fuzzy is None else fuzzy
        )
        return self._extract_segments(
            [(0, text)],
            fuzzy=fuzzy_enabled,
            evidence=evidence,
            use_weak_aliases=False,
            semantic=False,
        )

    def extract_syllabus(
        self,
        doc: PdfText,
        *,
        ignore_sections: bool = True,
    ) -> ExtractionResult:
        """Extract a syllabus and its evidence; for example, ``extract_syllabus(pdf_text)``."""
        result = self._extract_syllabus_result(
            doc,
            ignore_sections=ignore_sections,
            fuzzy=self._fuzzy_config.enabled,
        )
        if result.is_empty:
            raise AnalysisError(
                AnalysisErrorCode.NO_SKILLS_FOUND,
                "Aucune compétence reconnue dans ce document.",
                "no_skills_found",
            )
        return result

    def extract_many(self, texts: Sequence[str]) -> list[set[str]]:
        """Extract skill IDs in bulk; for example, ``extract_many([title, description])``."""
        fuzzy_enabled = self._fuzzy_config.enabled and self.config.extraction.fuzzy.apply_to_job_ads
        return [
            self._extract_segments(
                [(0, text)],
                fuzzy=fuzzy_enabled,
                evidence=False,
                use_weak_aliases=False,
                semantic=False,
            ).skill_ids
            for text in texts
        ]

    def _extract_syllabus_result(
        self,
        doc: PdfText,
        *,
        ignore_sections: bool,
        fuzzy: bool,
    ) -> ExtractionResult:
        ignored_titles = self.config.extraction.ignore_sections if ignore_sections else []
        extractable = extractable_text(doc, ignored_titles)
        if not extractable.strip():
            return ExtractionResult()

        ignored = [
            normalize_for_matching(title).rstrip(":").strip()
            for title in ignored_titles
            if normalize_for_matching(title).rstrip(":").strip()
        ]
        blocks: list[tuple[int, str]] = []
        section_ignored = False
        for block_index, block in enumerate(doc.blocks):
            if block.is_heading:
                heading = normalize_for_matching(block.text).rstrip(":").strip()
                section_ignored = any(heading.startswith(title) for title in ignored)
            if not section_ignored:
                blocks.append((block_index, block.text))
        return self._extract_segments(
            blocks,
            fuzzy=fuzzy,
            evidence=True,
            use_weak_aliases=True,
            semantic=True,
        )

    def _extract_segments(
        self,
        segments: Sequence[tuple[int, str]],
        *,
        fuzzy: bool,
        evidence: bool,
        use_weak_aliases: bool,
        semantic: bool,
    ) -> ExtractionResult:
        result = ExtractionResult()
        evidence_blocks: dict[str, set[int]] = {}
        exact_counts: Counter[str] = Counter()
        weak_counts: Counter[str] = Counter()

        for block_index, original_text in segments:
            normalized_text = normalize_for_matching(original_text)
            if not normalized_text:
                continue
            masked = list(normalized_text)
            for match in self._alias_pattern.finditer(normalized_text):
                alias = match.group(0)
                skill_id = self._skill_by_alias[alias]
                exact_counts[skill_id] += 1
                if use_weak_aliases and alias in self._weak_aliases:
                    weak_counts[skill_id] += 1
                self._record_match(
                    result,
                    skill_id,
                    "exact",
                    alias=alias,
                    count=1,
                    evidence=(
                        self._evidence_snippet(
                            original_text,
                            match.start(),
                            match.end(),
                            len(normalized_text),
                        )
                        if evidence
                        else None
                    ),
                    block_index=block_index,
                    evidence_blocks=evidence_blocks,
                )
                masked[match.start() : match.end()] = [" "] * (match.end() - match.start())

            if fuzzy:
                self._add_fuzzy_matches(
                    result,
                    "".join(masked),
                    original_text,
                    block_index,
                    evidence,
                    evidence_blocks,
                )

            if semantic:
                sentences = [
                    sentence.strip()
                    for sentence in _SENTENCE_BOUNDARY_PATTERN.split(original_text)
                    if sentence.strip()
                ]
                for hit in self._semantic_matcher.match(
                    sentences,
                    result.skill_ids,
                    self.config.extraction.embeddings.threshold,
                ):
                    self._record_match(
                        result,
                        hit.skill_id,
                        "semantic",
                        count=1,
                        evidence=self._truncate_evidence(hit.sentence),
                        block_index=block_index,
                        evidence_blocks=evidence_blocks,
                    )

        if use_weak_aliases:
            dropped = [
                skill_id
                for skill_id, count in weak_counts.items()
                if count == exact_counts[skill_id] and count < 2
            ]
            for skill_id in dropped:
                result.matches.pop(skill_id, None)
            result.dropped_weak = sorted(dropped)
        return result

    def _add_fuzzy_matches(
        self,
        result: ExtractionResult,
        masked_text: str,
        original_text: str,
        block_index: int,
        evidence: bool,
        evidence_blocks: dict[str, set[int]],
    ) -> None:
        positions_by_token: dict[str, list[tuple[int, int]]] = {}
        for match in _FUZZY_TOKEN_PATTERN.finditer(masked_text):
            token = match.group(0)
            if (
                len(token) < self._fuzzy_config.min_token_length
                or token in FRENCH_STOPWORDS
                or token in self._skill_by_alias
            ):
                continue
            positions_by_token.setdefault(token, []).append((match.start(), match.end()))

        for token, positions in positions_by_token.items():
            targets = self._fuzzy_targets_for(token)
            if not targets:
                continue
            candidate = process.extractOne(
                token,
                targets,
                scorer=fuzz.ratio,
                score_cutoff=self._fuzzy_config.threshold,
            )
            if candidate is None:
                continue
            target_alias = candidate[0]
            skill_id = self._fuzzy_skill_by_alias[target_alias]
            first_start, first_end = positions[0]
            self._record_match(
                result,
                skill_id,
                "fuzzy",
                alias=target_alias,
                count=len(positions),
                evidence=(
                    self._evidence_snippet(
                        original_text,
                        first_start,
                        first_end,
                        len(normalize_for_matching(original_text)),
                    )
                    if evidence
                    else None
                ),
                block_index=block_index,
                evidence_blocks=evidence_blocks,
            )

    def _fuzzy_targets_for(self, token: str) -> list[str]:
        targets = [
            alias
            for length in range(
                max(self._fuzzy_config.min_token_length, len(token) - _FUZZY_LENGTH_TOLERANCE),
                len(token) + _FUZZY_LENGTH_TOLERANCE + 1,
            )
            for alias in self._fuzzy_targets_by_bucket.get((token[0], length), [])
        ]
        return sorted(targets)

    def _record_match(
        self,
        result: ExtractionResult,
        skill_id: str,
        match_type: str,
        *,
        alias: str | None = None,
        count: int,
        evidence: str | None,
        block_index: int,
        evidence_blocks: dict[str, set[int]],
    ) -> None:
        skill = self._skill_by_id[skill_id]
        match = result.matches.get(skill_id)
        if match is None:
            match = SkillMatch(skill_id, skill.canonical, skill.category, 0)
            result.matches[skill_id] = match
        match.count += count
        match.match_types.add(match_type)
        if alias is not None and alias not in match.matched_aliases:
            match.matched_aliases = sorted([*match.matched_aliases, alias])[:_MAX_MATCHED_ALIASES]
        if evidence is None:
            return
        seen_blocks = evidence_blocks.setdefault(skill_id, set())
        if (
            block_index not in seen_blocks
            and len(match.evidence) < self.config.extraction.max_evidence_per_skill
        ):
            match.evidence.append(evidence)
            seen_blocks.add(block_index)

    def _evidence_snippet(
        self,
        original_text: str,
        match_start: int,
        match_end: int,
        normalized_length: int,
    ) -> str:
        max_chars = self.config.extraction.evidence_max_chars
        if len(original_text) <= max_chars:
            return original_text.strip()
        center_ratio = (match_start + match_end) / (2 * max(normalized_length, 1))
        center = round(center_ratio * len(original_text))
        start = max(0, min(len(original_text) - max_chars, center - max_chars // 2))
        end = start + max_chars
        snippet = original_text[start:end]
        if start > 0:
            snippet = f"…{snippet[1:]}"
        if end < len(original_text):
            snippet = f"{snippet[:-1]}…"
        return snippet.strip()

    def _truncate_evidence(self, text: str) -> str:
        max_chars = self.config.extraction.evidence_max_chars
        snippet = text.strip()
        if len(snippet) <= max_chars:
            return snippet
        return f"{snippet[: max_chars - 1]}…"


def _read_fixtures() -> dict[str, list[str]]:
    expected_path = _FIXTURE_DIRECTORY / "expected_skills.json"
    with expected_path.open(encoding="utf-8") as source:
        data = json.load(source)
    if not isinstance(data, dict):
        raise ValueError(f"{expected_path.name} must map fixture filenames to skill IDs.")
    fixtures: dict[str, list[str]] = {}
    for name, skills in data.items():
        if isinstance(name, str) and name.startswith("_"):
            continue
        if (
            not isinstance(name, str)
            or not isinstance(skills, list)
            or any(not isinstance(skill_id, str) for skill_id in skills)
        ):
            raise ValueError(f"{expected_path.name} must map fixture filenames to skill IDs.")
        fixtures[name] = skills
    return fixtures


def _read_seed_ads() -> list[str]:
    with _SEED_ADS_PATH.open(encoding="utf-8", newline="") as source:
        return [
            f"{row.get('title', '')} {row.get('description', '')}" for row in csv.DictReader(source)
        ]


def _read_syllabus(path: Path, field_config: FieldConfig) -> PdfText:
    settings = get_settings()
    return read_pdf(
        path,
        max_pages=settings.MAX_PDF_PAGES,
        min_chars=field_config.min_syllabus_chars,
    )


def _metrics(expected: set[str], extracted: set[str]) -> tuple[float, float, float]:
    true_positives = len(expected & extracted)
    precision = true_positives / len(extracted) if extracted else 0.0
    recall = true_positives / len(expected) if expected else 0.0
    f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
    return precision, recall, f1


def _canonical_names(skill_ids: set[str], taxonomy: Taxonomy) -> list[str]:
    skills_by_id = {skill.id: skill for skill in taxonomy.skills}
    return sorted(
        (skills_by_id[skill_id].canonical for skill_id in skill_ids if skill_id in skills_by_id),
        key=str.casefold,
    )


def _evaluate(
    field: str,
    *,
    ignore_sections: bool,
    fuzzy: bool,
    check_legacy: bool,
) -> int:
    taxonomy = load_taxonomy(field)
    config = load_field_config(field)
    extractor = SkillExtractor(taxonomy, config)
    fixtures = _read_fixtures()
    per_fixture: list[tuple[float, float, float]] = []
    exact_precisions: list[float] = []
    legacy_differences: list[str] = []
    legacy_index = build_alias_index(taxonomy) if check_legacy else None

    for filename, expected_list in sorted(fixtures.items()):
        doc = _read_syllabus(_FIXTURE_DIRECTORY / filename, config)
        result = extractor._extract_syllabus_result(
            doc,
            ignore_sections=ignore_sections,
            fuzzy=fuzzy,
        )
        expected = set(expected_list)
        extracted = result.skill_ids
        precision, recall, f1 = _metrics(expected, extracted)
        exact_result = extractor._extract_syllabus_result(
            doc,
            ignore_sections=ignore_sections,
            fuzzy=False,
        )
        exact_precision, _, _ = _metrics(expected, exact_result.skill_ids)
        exact_precisions.append(exact_precision)
        per_fixture.append((precision, recall, f1))
        false_positives = extracted - expected
        false_negatives = expected - extracted
        fuzzy_only = sum(match.match_types == {"fuzzy"} for match in result.matches.values())
        print(
            f"{filename}: expected={len(expected)} extracted={len(extracted)} "
            f"precision={precision:.3f} recall={recall:.3f} f1={f1:.3f} "
            f"fuzzy_only={fuzzy_only}"
        )
        print(f"  false_positives: {_canonical_names(false_positives, taxonomy) or 'none'}")
        print(f"  false_negatives: {_canonical_names(false_negatives, taxonomy) or 'none'}")

        if check_legacy:
            if legacy_index is None:
                raise RuntimeError("Legacy alias index was not initialized.")
            legacy = set(_legacy_find_alias_hits(doc.text, legacy_index))
            current = extractor.extract_text(doc.text, fuzzy=False).skill_ids
            if legacy != current:
                legacy_differences.append(
                    f"{filename}: legacy_only={sorted(legacy - current)}, "
                    f"extractor_only={sorted(current - legacy)}"
                )

    macro = tuple(
        sum(metrics[index] for metrics in per_fixture) / len(per_fixture) for index in range(3)
    )
    exact_macro_precision = sum(exact_precisions) / len(exact_precisions)
    target_status = "PASS" if exact_macro_precision >= 0.8 else "FAIL"
    print(f"Macro average: precision={macro[0]:.3f} recall={macro[1]:.3f} " f"f1={macro[2]:.3f}")
    print(
        f"Exact-alias precision target (>=0.800): {exact_macro_precision:.3f} " f"{target_status}"
    )

    if check_legacy:
        if legacy_index is None:
            raise RuntimeError("Legacy alias index was not initialized.")
        ads = _read_seed_ads()
        legacy_ad_results = [set(_legacy_find_alias_hits(text, legacy_index)) for text in ads]
        current_ad_results = extractor.extract_many(ads)
        for position, (legacy, current) in enumerate(
            zip(legacy_ad_results, current_ad_results, strict=True), start=1
        ):
            if legacy != current:
                legacy_differences.append(
                    f"seed ad {position}: legacy_only={sorted(legacy - current)}, "
                    f"extractor_only={sorted(current - legacy)}"
                )
        print(
            "Legacy comparison: differing documents "
            f"{len(legacy_differences)}/{len(fixtures) + len(ads)} "
            f"(fixtures={len(fixtures)}, seed_ads={len(ads)})"
        )
        for difference in legacy_differences[:10]:
            print(f"  {difference}")
        if not legacy_differences:
            print("  no differences")
    return 0


def _print_extraction(result: ExtractionResult, taxonomy: Taxonomy) -> None:
    for category, matches in result.by_category().items():
        print(f"{category}:")
        for match in matches:
            fuzzy_only = match.match_types == {"fuzzy"}
            marker = "~" if fuzzy_only else ""
            match_types = ", ".join(sorted(match.match_types))
            print(f"  {marker}{match.canonical}: count={match.count} [{match_types}]")
            for snippet in match.evidence:
                print(f"    evidence: {snippet}")
    if result.dropped_weak:
        print(
            "Dropped weak aliases: "
            + ", ".join(_canonical_names(set(result.dropped_weak), taxonomy))
        )
    elif result.is_empty:
        print("Aucune compétence reconnue dans ce document.")


def _configure_stdout() -> None:
    for stream in (sys.stdout, sys.stderr):
        reconfigure = getattr(stream, "reconfigure", None)
        if reconfigure is not None:
            reconfigure(encoding="utf-8")


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="python -m app.ai.skill_extractor")
    commands = parser.add_subparsers(dest="command", required=True)

    extract = commands.add_parser("extract", help="Extract skills from a PDF or ad hoc text.")
    extract.add_argument("pdf", nargs="?", type=Path)
    extract.add_argument("--field", required=True, choices=list_fields())
    extract.add_argument("--text")
    extract.add_argument("--fuzzy", action="store_true")
    extract.add_argument("--no-fuzzy", action="store_true")
    extract.add_argument("--no-ignore-sections", action="store_true")
    extract.add_argument("--json", action="store_true")

    evaluate = commands.add_parser("evaluate", help="Evaluate the labelled syllabus fixtures.")
    evaluate.add_argument("--field", required=True, choices=list_fields())
    evaluate.add_argument("--no-ignore-sections", action="store_true")
    evaluate.add_argument("--no-fuzzy", action="store_true")
    evaluate.add_argument("--check-legacy", action="store_true")
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    """Run a CLI command; for example, ``main(['evaluate', '--field', 'it'])``."""
    _configure_stdout()
    parser = _build_parser()
    arguments = parser.parse_args(argv)
    try:
        if arguments.command == "extract":
            if (arguments.pdf is None) == (arguments.text is None):
                parser.error("Provide exactly one PDF path or --text.")
            taxonomy = load_taxonomy(arguments.field)
            config = load_field_config(arguments.field)
            extractor = SkillExtractor(taxonomy, config)
            if arguments.text is not None:
                result = extractor.extract_text(
                    arguments.text,
                    fuzzy=arguments.fuzzy if arguments.fuzzy else False,
                    evidence=False,
                )
            else:
                doc = _read_syllabus(arguments.pdf, config)
                result = extractor._extract_syllabus_result(
                    doc,
                    ignore_sections=not arguments.no_ignore_sections,
                    fuzzy=config.extraction.fuzzy.enabled and not arguments.no_fuzzy,
                )
            if arguments.json:
                print(json.dumps(result.to_dict(), ensure_ascii=False, indent=2))
            else:
                _print_extraction(result, taxonomy)
            return 1 if result.is_empty else 0
        if arguments.command == "evaluate":
            return _evaluate(
                arguments.field,
                ignore_sections=not arguments.no_ignore_sections,
                fuzzy=load_field_config(arguments.field).extraction.fuzzy.enabled
                and not arguments.no_fuzzy,
                check_legacy=arguments.check_legacy,
            )
    except AnalysisError as error:
        print(error.message, file=sys.stderr)
        return 1
    except (OSError, TaxonomyError, ValueError, RuntimeError) as error:
        print(str(error), file=sys.stderr)
        return 1
    parser.error("Unsupported command.")
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
