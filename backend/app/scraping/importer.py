"""CSV and database persistence helpers for normalized job advertisements."""

import csv
from collections import Counter
from collections.abc import Iterable
from dataclasses import dataclass
from dataclasses import field as dataclass_field
from datetime import date
from pathlib import Path

from pydantic import ValidationError
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.job_ad import JobAd
from app.scraping.base import JobAdDTO, clean_description, compute_content_hash

REQUIRED_COLUMNS = frozenset(
    {"source", "title", "company", "location", "published_at", "url", "description"}
)


class CSVImportError(ValueError):
    """A file-level error that prevents CSV import."""


@dataclass(frozen=True)
class ImportIssue:
    """The first validation reason for one invalid input row."""

    row: int
    reason: str


@dataclass
class ImportReport:
    """Summary of accepted, duplicate, and invalid input rows."""

    rows_read: int = 0
    inserted: int = 0
    duplicates: int = 0
    invalid: list[ImportIssue] = dataclass_field(default_factory=list)
    by_source: Counter[str] = dataclass_field(default_factory=Counter)


@dataclass(frozen=True)
class ImportStats:
    """Counts required for scraper and CSV import summaries."""

    seen: int
    inserted: int
    duplicates: int
    skipped_invalid: int


def hash_job_ad(field: str, ad: JobAdDTO) -> str:
    """Return a stable SHA-256 digest of normalized deduplication content."""
    del field
    return compute_content_hash(ad)


def _first_validation_reason(error: ValidationError) -> str:
    first_error = error.errors()[0]
    location = ".".join(str(part) for part in first_error["loc"]) or "row"
    return f"{location}: {first_error['msg']}"


def _optional_value(value: str | None) -> str | None:
    if value is None:
        return None
    return value.strip() or None


def _parse_row(row: dict[str, str | None]) -> JobAdDTO:
    values: dict[str, object] = dict(row)
    values["company"] = _optional_value(row.get("company"))
    values["location"] = _optional_value(row.get("location"))
    values["url"] = _optional_value(row.get("url"))
    raw_date = _optional_value(row.get("published_at"))
    if raw_date is None:
        values["published_at"] = None
    else:
        try:
            parsed_date = date.fromisoformat(raw_date)
            if parsed_date.isoformat() != raw_date:
                raise ValueError
            values["published_at"] = parsed_date
        except ValueError as error:
            raise ValueError("published_at: expected an ISO date (YYYY-MM-DD).") from error
    return JobAdDTO.model_validate(values)


def save_ads(
    session: Session,
    ads: Iterable[JobAdDTO],
    field: str,
    *,
    dry_run: bool = False,
) -> ImportStats:
    """Validate DTOs already constructed and insert only unseen content hashes."""
    seen = 0
    inserted = 0
    duplicates = 0
    skipped_invalid = 0
    existing_hashes = set(
        session.scalars(select(JobAd.content_hash).where(JobAd.field == field)).all()
    )
    seen_hashes = set(existing_hashes)
    with session.begin():
        for ad in ads:
            seen += 1
            try:
                validated = JobAdDTO.model_validate(ad.model_dump())
            except ValidationError:
                skipped_invalid += 1
                continue
            description = clean_description(validated.description)
            if len(description) < 50:
                skipped_invalid += 1
                continue
            normalized = validated.model_copy(update={"description": description})
            content_hash = compute_content_hash(normalized)
            if content_hash in seen_hashes:
                duplicates += 1
                continue
            seen_hashes.add(content_hash)
            if not dry_run:
                session.add(
                    JobAd(
                        field=field,
                        source=normalized.source,
                        title=normalized.title,
                        company=normalized.company,
                        location=normalized.location,
                        published_at=normalized.published_at,
                        url=normalized.url,
                        description=normalized.description,
                        content_hash=content_hash,
                    )
                )
            inserted += 1
    return ImportStats(
        seen=seen,
        inserted=0 if dry_run else inserted,
        duplicates=duplicates,
        skipped_invalid=skipped_invalid,
    )


def _read_rows(
    path: Path,
    field: str,
    report: ImportReport,
    source_name: str | None = None,
    column_map: dict[str, str] | None = None,
) -> list[tuple[int, JobAdDTO, str]]:
    validated_rows: list[tuple[int, JobAdDTO, str]] = []
    try:
        with path.open(encoding="utf-8-sig", newline="") as file_handle:
            sample = file_handle.read(4096)
            file_handle.seek(0)
            delimiter = ";" if sample.count(";") > sample.count(",") else ","
            reader = csv.DictReader(file_handle, delimiter=delimiter)
            original_columns = set(reader.fieldnames or [])
            mapping = dict(column_map or {})
            reverse = {external: internal for internal, external in mapping.items()}
            columns = {reverse.get(column, column) for column in original_columns}
            missing = sorted({"title", "description"} - columns)
            if missing:
                raise CSVImportError(
                    "CSV is missing required columns or mapped columns: " f"{', '.join(missing)}."
                )
            for row_number, raw_row in enumerate(reader, start=2):
                report.rows_read += 1
                normalized_row = {
                    internal: raw_row.get(external)
                    for internal, external in (
                        (name, mapping.get(name, name)) for name in REQUIRED_COLUMNS
                    )
                }
                normalized_row["source"] = (
                    source_name or normalized_row.get("source") or "seed_synthetic"
                )
                if normalized_row["source"] == "synthetic_seed":
                    normalized_row["source"] = "seed_synthetic"
                normalized_row["description"] = clean_description(
                    normalized_row.get("description") or ""
                )
                try:
                    dto = _parse_row(normalized_row)
                except ValidationError as error:
                    report.invalid.append(ImportIssue(row_number, _first_validation_reason(error)))
                    continue
                except ValueError as error:
                    report.invalid.append(ImportIssue(row_number, str(error)))
                    continue
                validated_rows.append((row_number, dto, hash_job_ad(field, dto)))
    except CSVImportError:
        raise
    except (OSError, UnicodeError, csv.Error) as error:
        raise CSVImportError(f"Could not read CSV file {path.name!r}.") from error
    return validated_rows


def import_csv(
    path: str | Path,
    field: str,
    session: Session,
    *,
    dry_run: bool = False,
    source: str | None = None,
    column_map: dict[str, str] | None = None,
) -> ImportReport:
    """Validate and import one CSV file in a single transaction."""
    from app.ai.taxonomy import load_taxonomy

    load_taxonomy(field)
    csv_path = Path(path)
    if not csv_path.is_file():
        raise CSVImportError(f"CSV file {csv_path.name!r} does not exist.")

    report = ImportReport()
    validated_rows = _read_rows(
        csv_path,
        field,
        report,
        source_name=source,
        column_map=column_map,
    )
    with session.begin():
        existing_hashes = set(
            session.scalars(select(JobAd.content_hash).where(JobAd.field == field)).all()
        )
        seen_hashes = set(existing_hashes)
        for _, dto, content_hash in validated_rows:
            if content_hash in seen_hashes:
                report.duplicates += 1
                continue
            seen_hashes.add(content_hash)
            report.by_source[dto.source] += 1
            if not dry_run:
                session.add(
                    JobAd(
                        field=field,
                        source=dto.source,
                        title=dto.title,
                        company=dto.company,
                        location=dto.location,
                        published_at=dto.published_at,
                        url=dto.url,
                        description=dto.description,
                        content_hash=content_hash,
                    )
                )
                report.inserted += 1
    return report
