"""Commands for validating taxonomy data and managing job-ad datasets."""

import argparse
import sys
from collections import Counter, defaultdict
from collections.abc import Sequence
from pathlib import Path

from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError

from app.ai.skill_extractor import SkillExtractor
from app.ai.taxonomy import (
    TaxonomyError,
    build_alias_index,
    list_fields,
    load_field_config,
    load_taxonomy,
    validate_taxonomy_data,
)
from app.core.config import get_settings
from app.db.session import SessionLocal, get_engine
from app.models.job_ad import JobAd
from app.scraping.base import HttpClient, ScrapeBlockedError, ScrapeUnavailableError
from app.scraping.emploitic import EmploiticScraper
from app.scraping.importer import CSVImportError, ImportReport, import_csv


def _configure_stdout() -> None:
    reconfigure = getattr(sys.stdout, "reconfigure", None)
    if reconfigure is not None:
        reconfigure(encoding="utf-8")


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="python -m app.scraping.cli")
    commands = parser.add_subparsers(dest="command", required=True)

    validate = commands.add_parser(
        "validate-taxonomy",
        help="Validate a field taxonomy and configuration.",
    )
    validate.add_argument("--field", required=True, choices=list_fields())

    importer = commands.add_parser("import-csv", help="Import job ads from a CSV file.")
    importer.add_argument("--field", required=True, choices=list_fields())
    importer.add_argument("--file", required=True, type=Path)
    importer.add_argument("--dry-run", action="store_true")
    importer.add_argument("--source")
    importer.add_argument("--map", dest="column_map")

    run = commands.add_parser("run", help="Run a live, polite scraper.")
    run.add_argument("--source", required=True, choices=("emploitic",))
    run.add_argument("--field", required=True, choices=list_fields())
    run.add_argument("--max-pages", type=int, default=5)
    run.add_argument("--dry-run", action="store_true")

    stats = commands.add_parser("stats", help="Print dataset and taxonomy statistics.")
    stats.add_argument("--field", required=True, choices=list_fields())
    return parser


def _validate_taxonomy(field: str) -> int:
    taxonomy = load_taxonomy(field)
    config = load_field_config(field)
    _, warnings = validate_taxonomy_data(taxonomy.model_dump())
    alias_index = build_alias_index(taxonomy)
    skill_counts = Counter(skill.category for skill in taxonomy.skills)
    alias_counts = Counter(skill.category for skill in taxonomy.skills for _ in skill.aliases)
    for category in taxonomy.categories:
        print(f"{category}: {skill_counts[category]} skills, " f"{alias_counts[category]} aliases")
    print(
        f"Validation passed: field={field}, skills={len(taxonomy.skills)}, "
        f"categories={len(taxonomy.categories)}, aliases={len(alias_index)}, "
        f"gap_scope={config.gap_scope}"
    )
    for warning in warnings:
        print(f"WARNING: {warning}")
    return 0


def _print_import_report(report: ImportReport, dry_run: bool) -> None:
    print(f"dry_run: {str(dry_run).lower()}")
    print(f"rows_read: {report.rows_read}")
    print(f"inserted: {report.inserted}")
    print(f"duplicates: {report.duplicates}")
    print(f"invalid: {len(report.invalid)}")
    print("by_source:")
    if report.by_source:
        for source, count in sorted(report.by_source.items()):
            print(f"  {source}: {count}")
    else:
        print("  none")
    if report.invalid:
        print("invalid_rows (first 10):")
        for issue in report.invalid[:10]:
            print(f"  row {issue.row}: {issue.reason}")


def _parse_column_map(raw: str | None) -> dict[str, str] | None:
    if not raw:
        return None
    mapping: dict[str, str] = {}
    for item in raw.split(","):
        if "=" not in item:
            raise CSVImportError("Column map must use comma-separated internal=external pairs.")
        internal, external = (part.strip() for part in item.split("=", 1))
        if not internal or not external:
            raise CSVImportError("Column map contains an empty name.")
        mapping[internal] = external
    return mapping


def _import_csv(
    field: str,
    path: Path,
    dry_run: bool,
    source: str | None = None,
    column_map: str | None = None,
) -> int:
    mapping = _parse_column_map(column_map)
    with SessionLocal(bind=get_engine()) as session:
        report = import_csv(
            path,
            field,
            session,
            dry_run=dry_run,
            source=source,
            column_map=mapping,
        )
    _print_import_report(report, dry_run)
    return 0


def _run_scraper(source: str, field: str, max_pages: int, dry_run: bool) -> int:
    if max_pages < 1:
        print("Live scrape failed: --max-pages must be at least 1.", file=sys.stderr)
        return 1
    settings = get_settings()
    confirmed = {item.lower() for item in settings.SCRAPING_TOS_CONFIRMED_SOURCES}
    if source not in confirmed:
        print(
            f"Live scrape refused: {source} is not listed in "
            "SCRAPING_TOS_CONFIRMED_SOURCES. See docs/scraping_sources.md and review "
            "the team-approved sources. As an alternative, use import-csv.",
            file=sys.stderr,
        )
        return 1

    with HttpClient(
        contact=settings.SCRAPER_CONTACT,
        delay_min=settings.SCRAPER_DELAY_MIN_S,
        delay_max=settings.SCRAPER_DELAY_MAX_S,
    ) as http_client:
        scraper = EmploiticScraper(http_client)
        try:
            ads = list(scraper.fetch(field, max_pages))
        except (ScrapeBlockedError, ScrapeUnavailableError) as error:
            print(f"Live scrape failed: {error}", file=sys.stderr)
            print("Fallback: run import-csv --file PATH --field it.", file=sys.stderr)
            return 1

    if not ads:
        print("Live scrape failed: no results were returned.", file=sys.stderr)
        print("Fallback: run import-csv --file PATH --field it.", file=sys.stderr)
        return 1
    print(f"seen: {len(ads)}")
    if dry_run:
        print("dry_run: true")
        for ad in ads[:3]:
            print(f"- {ad.title} | {ad.company or 'Unknown'} | " f"{ad.location or 'Unspecified'}")
        return 0

    from app.scraping.importer import save_ads

    with SessionLocal(bind=get_engine()) as session:
        stats = save_ads(session, ads, field)
    print("dry_run: false")
    print(f"seen: {stats.seen}")
    print(f"inserted: {stats.inserted}")
    print(f"duplicates: {stats.duplicates}")
    print(f"skipped_invalid: {stats.skipped_invalid}")
    return 0


def _print_stats(field: str) -> int:
    taxonomy = load_taxonomy(field)
    config = load_field_config(field)
    extractor = SkillExtractor(taxonomy, config)
    with SessionLocal(bind=get_engine()) as session:
        ads = session.scalars(select(JobAd).where(JobAd.field == field)).all()

    source_counts = Counter(ad.source for ad in ads)
    location_counts = Counter(ad.location or "Unspecified" for ad in ads)
    dates = [ad.published_at for ad in ads if ad.published_at is not None]
    description_lengths = [len(ad.description) for ad in ads]
    skill_ad_counts: Counter[str] = Counter()
    category_ad_counts: Counter[str] = Counter()

    texts = [f"{ad.title} {ad.description}" for ad in ads]
    for matched_skills in extractor.extract_many(texts):
        skill_ad_counts.update(matched_skills)
        matched_categories = {
            skill.category for skill in taxonomy.skills if skill.id in matched_skills
        }
        category_ad_counts.update(matched_categories)

    print(f"Dataset statistics: field={field}")
    print(f"Total ads: {len(ads)}")
    print("By source:")
    for source, count in sorted(source_counts.items()):
        print(f"  {source}: {count}")
    if "seed_synthetic" in source_counts:
        print(f"  synthetic_seed: {source_counts['seed_synthetic']}")
    month_counts: defaultdict[str, int] = defaultdict(int)
    for ad in ads:
        if ad.published_at is not None:
            month_counts[ad.published_at.strftime("%Y-%m")] += 1
    print("By month:")
    if month_counts:
        for month, count in sorted(month_counts.items()):
            print(f"  {month}: {count}")
    else:
        print("  none")
    synthetic_count = sum(
        count
        for source, count in source_counts.items()
        if source in ("seed_synthetic", "synthetic_seed")
    )
    real_count = len(ads) - synthetic_count
    print(f"Real ads: {real_count}")
    print(f"Synthetic ads: {synthetic_count}")
    print("Top locations:")
    for location, count in location_counts.most_common(10):
        print(f"  {location}: {count}")
    if dates:
        print(f"Date range: {min(dates).isoformat()} to {max(dates).isoformat()}")
    else:
        print("Date range: none")
    if description_lengths:
        average_length = sum(description_lengths) / len(description_lengths)
        print(
            "Description length (characters): "
            f"min={min(description_lengths)}, avg={average_length:.1f}, "
            f"max={max(description_lengths)}"
        )
    else:
        print("Description length (characters): none")

    demanded_skill_count = sum(count > 0 for count in skill_ad_counts.values())
    print(f"Skills with demand > 0: {demanded_skill_count} / {len(taxonomy.skills)}")
    print("Top 15 skills by demand (% of ads):")
    print("Top 20 skills by demand (legacy heading; top 15 shown):")
    ranked_skills = sorted(
        skill_ad_counts.items(),
        key=lambda item: (-item[1], item[0]),
    )[:15]
    skills_by_id = {skill.id: skill for skill in taxonomy.skills}
    for skill_id, count in ranked_skills:
        skill = skills_by_id[skill_id]
        percentage = count / len(ads) * 100 if ads else 0
        print(f"  {skill.canonical} [{skill.category}]: " f"{percentage:.1f}% ({count}/{len(ads)})")
    print("Ads by category:")
    for category in taxonomy.categories:
        print(f"  {category}: {category_ad_counts[category]}")
    print(
        f"Taxonomy size: {len(taxonomy.skills)} skills, "
        f"{len(taxonomy.categories)} categories, {extractor.alias_count} aliases"
    )
    if synthetic_count:
        print(f"WARNING: {synthetic_count} ads are synthetic seed data, " "not real market data")
    return 0


def main(argv: Sequence[str] | None = None) -> int:
    """Run one supported taxonomy or dataset command."""
    _configure_stdout()
    parser = _build_parser()
    arguments = parser.parse_args(argv)
    try:
        if arguments.command == "validate-taxonomy":
            return _validate_taxonomy(arguments.field)
        if arguments.command == "import-csv":
            return _import_csv(
                arguments.field,
                arguments.file,
                arguments.dry_run,
                arguments.source,
                arguments.column_map,
            )
        if arguments.command == "run":
            return _run_scraper(
                arguments.source,
                arguments.field,
                arguments.max_pages,
                arguments.dry_run,
            )
        if arguments.command == "stats":
            return _print_stats(arguments.field)
    except (TaxonomyError, CSVImportError) as error:
        print(str(error), file=sys.stderr)
        return 1
    except SQLAlchemyError:
        print(
            "Database operation failed; check the configured database connection.",
            file=sys.stderr,
        )
        return 1
    parser.error("Unsupported command.")
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
