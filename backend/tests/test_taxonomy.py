"""Tests for taxonomy loading, validation, normalization, and alias matching."""

import copy
import importlib
import importlib.util
import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest

from app.ai.taxonomy import (
    AliasIndex,
    Skill,
    Taxonomy,
    TaxonomyError,
    build_alias_index,
    find_alias_hits,
    list_fields,
    load_field_config,
    load_taxonomy,
    validate_field_config_data,
    validate_taxonomy_data,
)
from app.ai.text_normalizer import normalize_for_matching

DATA_DIRECTORY = Path(__file__).resolve().parents[1] / "data" / "fields" / "it"
FIXTURE_DIRECTORY = Path(__file__).resolve().parent / "fixtures"


def test_provided_taxonomy_and_field_config_load() -> None:
    taxonomy = load_taxonomy("it")
    config = load_field_config("it")

    assert list_fields() == ["it"]
    assert len(taxonomy.skills) == 198
    assert len(taxonomy.categories) == 10
    assert 150 <= len(taxonomy.skills) <= 250
    assert config.field == "it"


def test_taxonomy_size_and_short_aliases_are_warnings() -> None:
    data = json.loads((DATA_DIRECTORY / "skills.json").read_text(encoding="utf-8"))

    _, warnings = validate_taxonomy_data(data, min_skills=199, max_skills=200)

    assert any("Skill count is 198" in warning for warning in warnings)
    assert any("Two-character alias 'js'" in warning for warning in warnings)


@pytest.mark.parametrize(
    ("mutate", "expected"),
    [
        (lambda data: data["skills"].append(copy.deepcopy(data["skills"][0])), "duplicated"),
        (
            lambda data: data["skills"][1]["aliases"].append(data["skills"][0]["aliases"][0]),
            "belongs to multiple skills",
        ),
        (lambda data: data["skills"][0].update(category="unknown"), "not in categories"),
        (lambda data: data["skills"][0].update(aliases=[]), "must not be empty"),
        (lambda data: data["skills"][0].update(aliases=["x"]), "one-character"),
        (lambda data: data.pop("field"), "field"),
    ],
)
def test_taxonomy_validation_reports_each_failure(mutate, expected: str) -> None:
    source = json.loads((DATA_DIRECTORY / "skills.json").read_text(encoding="utf-8"))
    broken = copy.deepcopy(source)
    mutate(broken)

    with pytest.raises(TaxonomyError, match=expected):
        validate_taxonomy_data(broken)


def test_taxonomy_validation_aggregates_independent_problems() -> None:
    broken = {
        "field": "it",
        "version": "1",
        "language": "fr",
        "categories": ["A"],
        "skills": [
            {
                "id": "NOT_SNAKE",
                "canonical": "One",
                "category": "Missing",
                "aliases": ["shared"],
                "type": "technology",
            },
            {
                "id": "second_skill",
                "canonical": "Two",
                "category": "A",
                "aliases": ["shared", "x"],
                "type": "technology",
            },
            {
                "id": "NOT_SNAKE",
                "canonical": "Three",
                "category": "A",
                "aliases": ["other"],
                "type": "technology",
            },
        ],
    }

    with pytest.raises(TaxonomyError) as error:
        validate_taxonomy_data(broken)

    assert "snake_case" in str(error.value)
    assert "not in categories" in str(error.value)
    assert "one-character" in str(error.value)
    assert "duplicated" in str(error.value)
    assert "belongs to multiple skills" in str(error.value)


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("ÉCOLE", "ecole"),
        ("D’ACCORD", "d'accord"),
        ("C++ C# .NET Node.js CI/CD PL/SQL", "c++ c# .net node.js ci/cd pl/sql"),
        ("  deux\t mots\n ici ", "deux mots ici"),
    ],
)
def test_normalize_for_matching(text: str, expected: str) -> None:
    assert normalize_for_matching(text) == expected


def _small_taxonomy() -> Taxonomy:
    return Taxonomy(
        field="it",
        version="1",
        language="fr",
        categories=["Languages"],
        skills=[
            Skill(
                id="react",
                canonical="React",
                category="Languages",
                aliases=["react"],
                type="technology",
            ),
            Skill(
                id="react_native",
                canonical="React Native",
                category="Languages",
                aliases=["react native"],
                type="technology",
            ),
            Skill(
                id="sql",
                canonical="SQL",
                category="Languages",
                aliases=["sql"],
                type="technology",
            ),
            Skill(
                id="sql_server",
                canonical="SQL Server",
                category="Languages",
                aliases=["sql server"],
                type="technology",
            ),
            Skill(
                id="java",
                canonical="Java",
                category="Languages",
                aliases=["java"],
                type="technology",
            ),
            Skill(
                id="cpp",
                canonical="C++",
                category="Languages",
                aliases=["c++"],
                type="technology",
            ),
        ],
    )


def test_alias_matcher_masks_long_matches_and_counts_occurrences() -> None:
    index = build_alias_index(_small_taxonomy())

    assert find_alias_hits("React Native, React Native; React", index) == {
        "react_native": 2,
        "react": 1,
    }
    assert find_alias_hits("SQL Server and SQL Server, SQL", index) == {
        "sql_server": 2,
        "sql": 1,
    }


def test_alias_matcher_respects_technical_boundaries() -> None:
    index = build_alias_index(_small_taxonomy())

    assert find_alias_hits("JavaScript, C. Soutou, and C++", index) == {"cpp": 1}
    assert find_alias_hits("semester S3", index) == {}


def test_alias_regexes_are_compiled_once_when_index_is_built(monkeypatch) -> None:
    compile_calls: list[str] = []
    original_compile = re.compile

    def record_compile(pattern: str, *args, **kwargs):
        compile_calls.append(pattern)
        return original_compile(pattern, *args, **kwargs)

    monkeypatch.setattr("app.ai.taxonomy.re.compile", record_compile)
    index = build_alias_index(_small_taxonomy())
    compiled_count = len(compile_calls)
    find_alias_hits("React Native and SQL Server", index)
    find_alias_hits("C++ and JavaScript", index)

    assert isinstance(index, AliasIndex)
    assert compiled_count == len(index)
    assert len(compile_calls) == compiled_count


def test_field_config_rejects_invalid_values_and_unknown_exclusions() -> None:
    taxonomy = load_taxonomy("it")
    config = json.loads((DATA_DIRECTORY / "config.json").read_text(encoding="utf-8"))
    config["min_ads"] = 0
    config["top_n"] = 0
    config["outdated_demand_threshold"] = 1
    config["severity_thresholds"] = {"critique": 0.2, "important": 0.3}
    config["gap_scope"] = "invalid"
    config["scope_min_skills_per_category"] = 0
    config["excluded_from_gap"].append("unknown_skill")

    with pytest.raises(TaxonomyError) as error:
        validate_field_config_data(config, taxonomy)

    message = str(error.value)
    assert "min_ads" in message
    assert "top_n" in message
    assert "outdated_demand_threshold" in message
    assert "critique must be greater than important" in message
    assert "gap_scope" in message
    assert "scope_min_skills_per_category" in message
    assert "unknown_skill" in message


def test_fixture_skill_recall_when_pdf_extractor_is_available(record_property) -> None:
    pdftotext = shutil.which("pdftotext")
    has_pymupdf = importlib.util.find_spec("fitz") is not None
    if pdftotext is None and not has_pymupdf:
        pytest.skip("Neither pdftotext nor PyMuPDF is installed.")

    expected_by_file = json.loads(
        (FIXTURE_DIRECTORY / "expected_skills.json").read_text(encoding="utf-8")
    )
    index = build_alias_index(load_taxonomy("it"))
    for filename, expected_skills in expected_by_file.items():
        if filename.startswith("_"):
            continue
        pdf_path = FIXTURE_DIRECTORY / filename
        if pdftotext is not None:
            result = subprocess.run(
                [pdftotext, str(pdf_path), "-"],
                check=True,
                capture_output=True,
                text=True,
                encoding="utf-8",
            )
            text = result.stdout
        else:
            fitz = importlib.import_module("fitz")
            with fitz.open(str(pdf_path)) as document:
                text = "\n".join(page.get_text() for page in document)
        matched = set(find_alias_hits(text, index))
        recall = len(set(expected_skills) & matched) / len(expected_skills)
        record_property(f"recall_{Path(filename).stem}", recall)
        assert recall >= 0.9, f"{filename} recall was {recall:.3f}"
