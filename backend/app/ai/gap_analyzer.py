"""Pure syllabus-versus-market gap calculations and their deterministic demo."""

import argparse
import sys
from collections import Counter
from dataclasses import dataclass
from typing import Literal

from app.ai.errors import AnalysisError, AnalysisErrorCode
from app.ai.market_demand import MarketDemand, MarketProvenance
from app.ai.taxonomy import (
    FieldConfig,
    Skill,
    Taxonomy,
    load_field_config,
    load_taxonomy,
)

Severity = Literal["critique", "important", "souhaitable"]
GapScope = Literal["all", "categories_touched"]


@dataclass(frozen=True)
class GapSkill:
    """One canonical skill in a gap result."""

    skill_id: str
    canonical: str
    category: str
    demand: float
    severity: Severity | None = None


@dataclass(frozen=True)
class CategoryGap:
    """Demand-weighted coverage for one category in the selected demand set."""

    category: str
    coverage: float
    weight: float


@dataclass(frozen=True)
class GapResult:
    """Covered, missing, outdated, and weighted category results."""

    gap_rate: float
    coverage_rate: float
    syllabus_skill_ids: set[str]
    covered: list[GapSkill]
    missing: list[GapSkill]
    outdated: list[GapSkill]
    by_category: list[CategoryGap]
    gap_scope: GapScope
    scope_categories: list[str]
    scope_fallback: bool
    top_n: int


def analyze_gap(
    syllabus_skill_ids: set[str],
    demand: MarketDemand,
    taxonomy: Taxonomy,
    config: FieldConfig,
    *,
    scope: GapScope | None = None,
    top_n: int | None = None,
) -> GapResult:
    """Compute weighted gap: ``1 - covered demand / total selected demand``.

    Example: with selected demand 2.00 and covered SQL/Python demand 0.80,
    gap_rate is 0.60 and coverage_rate is 0.40.
    """
    selected_scope = scope or config.gap_scope
    selected_top_n = top_n if top_n is not None else config.top_n
    if selected_scope not in config.gap_scope_options:
        raise ValueError(f"Unsupported gap scope: {selected_scope}.")
    if selected_top_n < 1:
        raise ValueError("top_n must be at least one.")

    skills_by_id = {skill.id: skill for skill in taxonomy.skills}
    known_syllabus_ids = syllabus_skill_ids & skills_by_id.keys()
    excluded = set(config.excluded_from_gap)
    demand_pool = [
        skill
        for skill in taxonomy.skills
        if demand.demand.get(skill.id, 0.0) > 0 and skill.id not in excluded
    ]

    scoped_pool, used_categories, scope_fallback = _apply_scope(
        demand_pool,
        known_syllabus_ids,
        skills_by_id,
        excluded,
        selected_scope,
        config.scope_min_skills_per_category,
    )
    selected = sorted(
        scoped_pool,
        key=lambda skill: (
            -demand.demand.get(skill.id, 0.0),
            skill.canonical.casefold(),
            skill.id,
        ),
    )[:selected_top_n]
    if not selected:
        raise AnalysisError(
            AnalysisErrorCode.NO_MARKET_DATA,
            "Aucune compétence du marché ne peut être comparée pour ce domaine.",
            "empty_pool",
        )

    selected_demand = sum(demand.demand[skill.id] for skill in selected)
    covered_skills = [skill for skill in selected if skill.id in known_syllabus_ids]
    missing_skills = [skill for skill in selected if skill.id not in known_syllabus_ids]
    covered_demand = sum(demand.demand[skill.id] for skill in covered_skills)
    gap_rate = min(1.0, max(0.0, 1 - covered_demand / selected_demand))
    category_results = _category_results(
        selected,
        known_syllabus_ids,
        demand,
        selected_demand,
    )
    outdated_skills = [
        skill
        for skill_id, skill in skills_by_id.items()
        if skill_id in known_syllabus_ids
        and skill_id not in excluded
        and skill.type in config.outdated_types
        and demand.demand.get(skill_id, 0.0) < config.outdated_demand_threshold
    ]
    outdated_skills.sort(
        key=lambda skill: (
            -demand.demand.get(skill.id, 0.0),
            skill.canonical.casefold(),
            skill.id,
        )
    )

    return GapResult(
        gap_rate=gap_rate,
        coverage_rate=1 - gap_rate,
        syllabus_skill_ids=set(known_syllabus_ids),
        covered=[_make_gap_skill(skill, demand) for skill in covered_skills],
        missing=[
            _make_gap_skill(skill, demand, _severity(demand.demand[skill.id], config))
            for skill in missing_skills
        ],
        outdated=[_make_gap_skill(skill, demand) for skill in outdated_skills],
        by_category=category_results,
        gap_scope=selected_scope,
        scope_categories=used_categories,
        scope_fallback=scope_fallback,
        top_n=selected_top_n,
    )


def _apply_scope(
    demand_pool: list[Skill],
    syllabus_ids: set[str],
    skills_by_id: dict[str, Skill],
    excluded: set[str],
    scope: GapScope,
    minimum_per_category: int,
) -> tuple[list[Skill], list[str], bool]:
    if scope == "all":
        categories = sorted({skill.category for skill in demand_pool})
        return demand_pool, categories, False

    syllabus_counts: Counter[str] = Counter(
        skills_by_id[skill_id].category for skill_id in syllabus_ids if skill_id not in excluded
    )
    selected_categories = {
        category for category, count in syllabus_counts.items() if count >= minimum_per_category
    }
    fallback = False
    if not selected_categories:
        selected_categories = {
            category for category, count in syllabus_counts.items() if count >= 1
        }
        fallback = True
    if not selected_categories:
        selected_categories = {skill.category for skill in demand_pool}
        fallback = True

    scoped_pool = [skill for skill in demand_pool if skill.category in selected_categories]
    categories = sorted({skill.category for skill in scoped_pool})
    return scoped_pool, categories, fallback


def _severity(demand_value: float, config: FieldConfig) -> Severity:
    if demand_value >= config.severity_thresholds.critique:
        return "critique"
    if demand_value >= config.severity_thresholds.important:
        return "important"
    return "souhaitable"


def _make_gap_skill(
    skill: Skill,
    demand: MarketDemand,
    severity: Severity | None = None,
) -> GapSkill:
    return GapSkill(
        skill_id=skill.id,
        canonical=skill.canonical,
        category=skill.category,
        demand=demand.demand.get(skill.id, 0.0),
        severity=severity,
    )


def _category_results(
    selected: list[Skill],
    syllabus_ids: set[str],
    demand: MarketDemand,
    total_demand: float,
) -> list[CategoryGap]:
    demand_by_category: dict[str, float] = {}
    covered_by_category: dict[str, float] = {}
    for skill in selected:
        skill_demand = demand.demand[skill.id]
        demand_by_category[skill.category] = (
            demand_by_category.get(skill.category, 0.0) + skill_demand
        )
        if skill.id in syllabus_ids:
            covered_by_category[skill.category] = (
                covered_by_category.get(skill.category, 0.0) + skill_demand
            )
    return sorted(
        [
            CategoryGap(
                category=category,
                coverage=min(1.0, covered_by_category.get(category, 0.0) / category_demand),
                weight=min(1.0, category_demand / total_demand),
            )
            for category, category_demand in demand_by_category.items()
        ],
        key=lambda result: (-result.weight, result.category.casefold()),
    )


def _run_demo() -> int:
    taxonomy = load_taxonomy("it")
    config = load_field_config("it")
    skill_by_name = {skill.canonical: skill for skill in taxonomy.skills}
    demo_values = {
        "Docker": 0.60,
        "SQL": 0.50,
        "Git": 0.40,
        "Python": 0.30,
        "React": 0.20,
        "Pascal": 0.01,
    }
    if any(name not in skill_by_name for name in demo_values):
        raise ValueError("The IT taxonomy is missing a skill required by the gap demo.")
    counts = {skill.id: 0 for skill in taxonomy.skills}
    values = {skill.id: 0.0 for skill in taxonomy.skills}
    for name, value in demo_values.items():
        skill_id = skill_by_name[name].id
        counts[skill_id] = round(value * 100)
        values[skill_id] = value
    demo_demand = MarketDemand(
        ads_count=100,
        counts=counts,
        demand=values,
        provenance=MarketProvenance({}, 0, None),
    )
    syllabus_ids = {skill_by_name[name].id for name in ("SQL", "Python", "Pascal")}
    result = analyze_gap(
        syllabus_ids,
        demo_demand,
        taxonomy,
        config,
        scope="all",
        top_n=5,
    )
    print("Hand-computed: gap_rate=0.60 coverage_rate=0.40")
    print(f"Computed:      gap_rate={result.gap_rate:.2f} coverage_rate={result.coverage_rate:.2f}")
    print("Missing:")
    for skill in result.missing:
        print(f"  {skill.canonical}: {skill.severity} ({skill.demand:.2f})")
    print("Outdated:")
    for skill in result.outdated:
        print(f"  {skill.canonical} ({skill.demand:.2f})")
    return 0


def main(argv: list[str] | None = None) -> int:
    """Run the worked example; for example, ``main(['demo'])``."""
    parser = argparse.ArgumentParser(prog="python -m app.ai.gap_analyzer")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("demo", help="Print the hand-computed gap example.")
    arguments = parser.parse_args(argv)
    if arguments.command == "demo":
        try:
            return _run_demo()
        except (OSError, ValueError) as error:
            print(str(error), file=sys.stderr)
            return 1
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
