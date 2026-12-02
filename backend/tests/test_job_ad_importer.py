"""Tests for job-ad persistence, CSV importing, and seed-data integrity."""

import csv
from datetime import date
from pathlib import Path

import pytest
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError

from app.models.job_ad import JobAd
from app.scraping.base import JobAdDTO
from app.scraping.cli import _print_stats
from app.scraping.importer import CSVImportError, hash_job_ad, import_csv

SEED_FILE = Path(__file__).resolve().parents[1] / "data" / "fields" / "it" / "job_ads_seed.csv"
CSV_COLUMNS = [
    "source",
    "title",
    "company",
    "location",
    "published_at",
    "url",
    "description",
]


def _write_csv(path: Path, rows: list[dict[str, str]]) -> None:
    with path.open("w", encoding="utf-8", newline="") as output:
        writer = csv.DictWriter(output, fieldnames=CSV_COLUMNS)
        writer.writeheader()
        writer.writerows(rows)


def _row(**overrides: str) -> dict[str, str]:
    row = {
        "source": "manual",
        "title": "Développeur Python",
        "company": "École Exemple",
        "location": "Alger",
        "published_at": "2026-11-01",
        "url": "",
        "description": (
            "Développer une application Python, écrire des tests et collaborer "
            "avec une équipe agile sur des fonctionnalités web."
        ),
    }
    row.update(overrides)
    return row


def test_importer_validates_imports_deduplicates_and_skips_invalid_rows(
    tmp_path: Path, db_session
) -> None:
    path = tmp_path / "ads.csv"
    _write_csv(
        path,
        [
            _row(),
            _row(),
            _row(title=" ", description="too short"),
            _row(title="Data engineer", published_at="2026-99-99"),
        ],
    )

    first = import_csv(path, "it", db_session)
    second = import_csv(path, "it", db_session)

    assert first.rows_read == 4
    assert first.inserted == 1
    assert first.duplicates == 1
    assert len(first.invalid) == 2
    assert "title" in first.invalid[0].reason
    assert "published_at" in first.invalid[1].reason
    assert second.inserted == 0
    assert second.duplicates == 2
    assert db_session.scalar(select(func.count()).select_from(JobAd)) == 1
    imported = db_session.scalar(select(JobAd))
    assert imported is not None
    assert imported.title == "Développeur Python"
    assert imported.company == "École Exemple"


def test_dry_run_writes_nothing(tmp_path: Path, db_session) -> None:
    path = tmp_path / "dry-run.csv"
    _write_csv(path, [_row()])

    report = import_csv(path, "it", db_session, dry_run=True)

    assert report.inserted == 0
    assert report.by_source == {"manual": 1}
    assert db_session.scalar(select(func.count()).select_from(JobAd)) == 0


def test_importer_rejects_missing_columns(tmp_path: Path, db_session) -> None:
    path = tmp_path / "missing.csv"
    with path.open("w", encoding="utf-8", newline="") as output:
        writer = csv.DictWriter(output, fieldnames=["source", "title"])
        writer.writeheader()

    with pytest.raises(CSVImportError, match="missing required columns"):
        import_csv(path, "it", db_session)


def test_hash_is_stable_across_whitespace_case_and_accents() -> None:
    original = JobAdDTO(
        source="manual",
        title="Développeur Python",
        company="École Exemple",
        location="Alger",
        published_at=date(2026, 11, 1),
        url=None,
        description="Construire des applications et vérifier les résultats avec une équipe.",
    )
    equivalent = JobAdDTO(
        source="manual",
        title="  DÉVELOPPEUR   PYTHON ",
        company="École Exemple",
        location="Alger",
        published_at=date(2026, 11, 1),
        url=None,
        description=(" Construire des applications et verifier les résultats avec une équipe. "),
    )
    changed = original.model_copy(update={"description": f"{original.description} backend"})

    assert hash_job_ad("it", original) == hash_job_ad("it", equivalent)
    assert hash_job_ad("it", original) != hash_job_ad("it", changed)


def test_job_ad_model_supports_sqlite_and_enforces_unique_hash(db_session) -> None:
    record = JobAd(
        field="it",
        source="manual",
        title="Développeur Python",
        description="Une description suffisamment longue pour être importée dans le jeu.",
        content_hash="a" * 64,
    )
    db_session.add(record)
    db_session.commit()
    db_session.add(
        JobAd(
            field="it",
            source="manual",
            title="Another title",
            description="Une autre description suffisamment longue pour la contrainte.",
            content_hash="a" * 64,
        )
    )

    with pytest.raises(IntegrityError):
        db_session.commit()
    db_session.rollback()


def test_seed_csv_integrity() -> None:
    with SEED_FILE.open(encoding="utf-8-sig", newline="") as source:
        rows = list(csv.DictReader(source))

    assert 60 <= len(rows) <= 100
    assert all(row["description"].strip() for row in rows)
    assert all(
        row["source"] == "synthetic_seed"
        or (row["url"].startswith(("http://", "https://")) and "example.invalid" not in row["url"])
        for row in rows
    )
    seed_hashes = [
        hash_job_ad(
            "it",
            JobAdDTO(
                source=row["source"],
                title=row["title"],
                company=row["company"] or None,
                location=row["location"] or None,
                published_at=(
                    date.fromisoformat(row["published_at"]) if row["published_at"] else None
                ),
                url=row["url"] or None,
                description=row["description"],
            ),
        )
        for row in rows
    ]
    assert len(seed_hashes) == len(set(seed_hashes))


def test_stats_command_reports_synthetic_data(
    db_session, test_db_engine, monkeypatch, capsys
) -> None:
    import_csv(SEED_FILE, "it", db_session)
    monkeypatch.setattr("app.scraping.cli.get_engine", lambda: test_db_engine)

    assert _print_stats("it") == 0

    output = capsys.readouterr().out
    assert "Total ads: 92" in output
    assert "synthetic_seed: 92" in output
    assert "Top 20 skills by demand" in output
    assert "Ads by category:" in output
    assert "WARNING: 92 ads are synthetic seed data, not real market data" in output
