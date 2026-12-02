"""End-to-end syllabus-to-market analysis pipeline and command-line interface."""

import argparse
import logging
import sys
from collections.abc import Callable, Sequence
from datetime import UTC, datetime
from functools import lru_cache
from pathlib import Path
from time import perf_counter
from typing import TypeVar

from sqlalchemy.exc import SQLAlchemyError

from app.ai.ads_provider import AdsProvider, CsvAdsProvider, DbAdsProvider
from app.ai.errors import AnalysisError, AnalysisErrorCode
from app.ai.gap_analyzer import GapResult, GapScope, analyze_gap
from app.ai.market_demand import MarketDemand, compute_demand
from app.ai.pdf_reader import read_pdf
from app.ai.recommender import build_recommendations
from app.ai.skill_extractor import ExtractionResult, SkillExtractor
from app.ai.taxonomy import (
    FieldConfig,
    Taxonomy,
    TaxonomyError,
    list_fields,
    load_field_config,
    load_taxonomy,
)
from app.core.config import get_settings
from app.db.session import SessionLocal, get_engine
from app.schemas.analysis_result import (
    AnalysisMarketData,
    AnalysisMeta,
    AnalysisResultSchema,
    AnalysisSummary,
    CategoryCoverage,
    DemandSkill,
    MissingSkill,
    OutdatedSkill,
    SyllabusSkill,
)

logger = logging.getLogger(__name__)
_T = TypeVar("_T")
_STEP_STARTS = (
    (0, "Lecture du PDF"),
    (10, "Extraction des compétences"),
    (40, "Analyse du marché"),
    (65, "Calcul de l'écart"),
    (85, "Génération du rapport"),
)
_STEP_DONE = (100, "Terminé")
_DEFAULT_CSV_PATH = (
    Path(__file__).resolve().parents[2] / "data" / "fields" / "it" / "job_ads_seed.csv"
)


@lru_cache(maxsize=16)
def _load_extractor(field: str) -> tuple[Taxonomy, FieldConfig, SkillExtractor]:
    taxonomy = load_taxonomy(field)
    config = load_field_config(field)
    return taxonomy, config, SkillExtractor(taxonomy, config)


def _notify_progress(
    callback: Callable[[int, str], None] | None,
    percent: int,
    label: str,
) -> None:
    if callback is None:
        return
    try:
        callback(percent, label)
    except Exception as error:
        logger.warning(
            "Progress callback failed: step=%s error_type=%s",
            label,
            type(error).__name__,
        )


def _timed_step(label: str, action: Callable[[], _T]) -> _T:
    started = perf_counter()
    try:
        return action()
    finally:
        logger.info(
            "Analysis step completed: step=%s duration_ms=%.1f",
            label,
            (perf_counter() - started) * 1000,
        )


def run(
    pdf_path: Path,
    field: str,
    *,
    ads: AdsProvider,
    module_name: str | None = None,
    progress: Callable[[int, str], None] | None = None,
    scope: GapScope | None = None,
    top_n: int | None = None,
) -> AnalysisResultSchema:
    """Run all analysis stages; for example, ``run(pdf, 'it', ads=provider)``."""
    current_step = "Initialisation"
    try:
        taxonomy, config, extractor = _load_extractor(field)

        current_step = _STEP_STARTS[0][1]
        _notify_progress(progress, *_STEP_STARTS[0])
        settings = get_settings()
        document = _timed_step(
            current_step,
            lambda: read_pdf(
                pdf_path,
                max_pages=settings.MAX_PDF_PAGES,
                min_chars=config.min_syllabus_chars,
            ),
        )

        current_step = _STEP_STARTS[1][1]
        _notify_progress(progress, *_STEP_STARTS[1])
        syllabus = _timed_step(current_step, lambda: extractor.extract_syllabus(document))

        current_step = _STEP_STARTS[2][1]
        _notify_progress(progress, *_STEP_STARTS[2])
        market = _timed_step(current_step, lambda: compute_demand(ads, extractor, config))

        current_step = _STEP_STARTS[3][1]
        _notify_progress(progress, *_STEP_STARTS[3])
        gap = _timed_step(
            current_step,
            lambda: analyze_gap(
                syllabus.skill_ids,
                market,
                taxonomy,
                config,
                scope=scope,
                top_n=top_n,
            ),
        )

        current_step = _STEP_STARTS[4][1]
        _notify_progress(progress, *_STEP_STARTS[4])
        result = _timed_step(
            current_step,
            lambda: _assemble_result(
                module_name,
                taxonomy,
                config,
                syllabus,
                market,
                gap,
            ),
        )
        _notify_progress(progress, *_STEP_DONE)
        return result
    except AnalysisError:
        raise
    except Exception as error:
        logger.error(
            "Analysis pipeline failed: step=%s error_type=%s",
            current_step,
            type(error).__name__,
        )
        raise AnalysisError(
            code=AnalysisErrorCode.INTERNAL_ERROR,
            message="Une erreur interne est survenue pendant l'analyse.",
            reason="internal_error",
        ) from error


def _assemble_result(
    module_name: str | None,
    taxonomy: Taxonomy,
    config: FieldConfig,
    syllabus: ExtractionResult,
    market: MarketDemand,
    gap: GapResult,
) -> AnalysisResultSchema:
    provenance = market.provenance
    return AnalysisResultSchema(
        meta=AnalysisMeta(
            field=config.field,
            module_name=module_name,
            ads_count=market.ads_count,
            taxonomy_version=taxonomy.version,
            generated_at=datetime.now(UTC),
            synthetic_data=provenance.synthetic_ads > 0,
            market_data=AnalysisMarketData(
                sources=provenance.sources,
                synthetic_ads=provenance.synthetic_ads,
                date_range=list(provenance.date_range) if provenance.date_range else [],
            ),
            gap_scope=gap.gap_scope,
            scope_categories=gap.scope_categories,
            scope_fallback=gap.scope_fallback,
        ),
        summary=AnalysisSummary(
            gap_rate=gap.gap_rate,
            coverage_rate=gap.coverage_rate,
            syllabus_skills_count=len(syllabus.skill_ids),
            top_n=gap.top_n,
        ),
        covered=[
            DemandSkill(skill=skill.canonical, category=skill.category, demand=skill.demand)
            for skill in gap.covered
        ],
        missing=[
            MissingSkill(
                skill=skill.canonical,
                category=skill.category,
                demand=skill.demand,
                severity=skill.severity or "souhaitable",
            )
            for skill in gap.missing
        ],
        outdated=[
            OutdatedSkill(skill=skill.canonical, category=skill.category, demand=skill.demand)
            for skill in gap.outdated
        ],
        by_category=[
            CategoryCoverage(
                category=category.category,
                coverage=category.coverage,
                weight=category.weight,
            )
            for category in gap.by_category
        ],
        recommendations=build_recommendations(gap, taxonomy, config),
        syllabus_skills=[
            SyllabusSkill(
                skill=match.canonical,
                category=match.category,
                count=match.count,
                match_types=sorted(match.match_types),
                evidence=match.evidence,
            )
            for match in sorted(
                syllabus.matches.values(),
                key=lambda item: (item.canonical.casefold(), item.skill_id),
            )
        ],
    )


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="python -m app.ai.pipeline")
    parser.add_argument("pdf", type=Path)
    parser.add_argument("--field", required=True, choices=list_fields())
    parser.add_argument("--ads", choices=("db", "auto", "csv"), default="csv")
    parser.add_argument("--csv", type=Path)
    parser.add_argument("--module-name")
    parser.add_argument("--scope", choices=("all", "categories_touched"))
    parser.add_argument("--top-n", type=int)
    parser.add_argument("--json", action="store_true")
    parser.add_argument("--out", type=Path)
    parser.add_argument("--json-out", type=Path)
    return parser


def _print_result(
    result: AnalysisResultSchema,
    step_durations: list[tuple[str, float]],
    scope_override: str | None,
    top_n_override: int | None,
) -> None:
    summary = result.summary
    meta = result.meta
    print(f"Taux d'écart pondéré : {summary.gap_rate:.1%}")
    print(f"Taux de couverture : {summary.coverage_rate:.1%}")
    print(f"Offres analysées : {meta.ads_count}")
    if meta.synthetic_data:
        print("WARNING: synthetic data")
    print(
        f"Périmètre : {meta.gap_scope} — {', '.join(meta.scope_categories) or 'aucune catégorie'}"
    )
    print(f"Compétences du syllabus : {summary.syllabus_skills_count} ; top N : {summary.top_n}")
    if scope_override is not None:
        print(f"Override explicite --scope : {scope_override}")
    if top_n_override is not None:
        print(f"Override explicite --top-n : {top_n_override}")

    print("Compétences manquantes :")
    if result.missing:
        for missing_skill in result.missing:
            print(
                f"  {missing_skill.skill} | {missing_skill.category} | "
                f"{missing_skill.demand:.1%} | {missing_skill.severity}"
            )
    else:
        print("  aucune")

    print("Compétences couvertes :")
    if result.covered:
        for covered_skill in result.covered:
            print(
                f"  {covered_skill.skill} | {covered_skill.category} | "
                f"{covered_skill.demand:.1%}"
            )
    else:
        print("  aucune")

    print("Compétences peu demandées (à vérifier, pas une preuve d'obsolescence) :")
    if result.outdated:
        for outdated_skill in result.outdated:
            print(
                f"  {outdated_skill.skill} | {outdated_skill.category} | "
                f"{outdated_skill.demand:.1%}"
            )
    else:
        print("  aucune")

    print("Couverture par catégorie :")
    for category in result.by_category:
        print(
            f"  {category.category}: couverture={category.coverage:.1%}, "
            f"poids={category.weight:.1%}"
        )
    print("Recommandations :")
    for recommendation in result.recommendations:
        print(f"  - {recommendation}")
    print("Durées des étapes :")
    for label, duration_ms in step_durations:
        print(f"  {label}: {duration_ms:.1f} ms")


def _make_progress_reporter(
    *,
    json_output: bool,
) -> tuple[Callable[[int, str], None], list[tuple[str, float]]]:
    step_durations: list[tuple[str, float]] = []
    started_at: float | None = None
    current_label: str | None = None

    def report(percent: int, label: str) -> None:
        nonlocal started_at, current_label
        now = perf_counter()
        if started_at is not None and current_label is not None:
            step_durations.append((current_label, (now - started_at) * 1000))
        if percent < 100:
            current_label = label
            started_at = now
        else:
            current_label = None
            started_at = None
        output = sys.stderr if json_output else sys.stdout
        print(f"[{percent}%] {label}", file=output)

    return report, step_durations


def _run_cli(arguments: argparse.Namespace) -> int:
    csv_path = arguments.csv or _DEFAULT_CSV_PATH
    provider: AdsProvider
    if arguments.ads == "csv":
        provider = CsvAdsProvider(csv_path, arguments.field)
        return _run_with_provider(arguments, provider)

    with SessionLocal(bind=get_engine()) as session:
        config = load_field_config(arguments.field)
        provider = DbAdsProvider(session, arguments.field, min_real_ads=config.min_ads)
        provider.load()
        print(f"Ads mode: {provider.mode}")
        return _run_with_provider(arguments, provider)


def _run_with_provider(arguments: argparse.Namespace, provider: AdsProvider) -> int:
    progress, step_durations = _make_progress_reporter(json_output=arguments.json)
    result = run(
        arguments.pdf,
        arguments.field,
        ads=provider,
        module_name=arguments.module_name,
        progress=progress,
        scope=arguments.scope,
        top_n=arguments.top_n,
    )
    serialized = result.model_dump_json(indent=2)
    AnalysisResultSchema.model_validate_json(serialized)
    if arguments.out is not None:
        arguments.out.write_text(serialized + "\n", encoding="utf-8")
    if arguments.json_out is not None:
        arguments.json_out.write_text(serialized + "\n", encoding="utf-8")
    if arguments.json:
        print(serialized)
    else:
        _print_result(result, step_durations, arguments.scope, arguments.top_n)
        if arguments.out is not None:
            print(f"Résultat JSON enregistré : {arguments.out}")
    return 0


def main(argv: Sequence[str] | None = None) -> int:
    """Run a local pipeline; for example, ``main([pdf, '--field', 'it'])``."""
    for stream in (sys.stdout, sys.stderr):
        reconfigure = getattr(stream, "reconfigure", None)
        if reconfigure is not None:
            reconfigure(encoding="utf-8")
    parser = _build_parser()
    arguments = parser.parse_args(argv)
    try:
        return _run_cli(arguments)
    except AnalysisError as error:
        print(f"{error.code.value}: {error.message}", file=sys.stderr)
        return 1
    except SQLAlchemyError:
        print("La base de données des offres est indisponible.", file=sys.stderr)
        return 1
    except (OSError, TaxonomyError, ValueError) as error:
        print(str(error), file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
