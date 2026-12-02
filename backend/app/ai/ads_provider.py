"""Database and CSV sources for normalized job-ad text."""

import csv
from collections.abc import Mapping
from dataclasses import dataclass
from datetime import date
from pathlib import Path
from typing import Protocol

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.job_ad import JobAd


@dataclass(frozen=True)
class AdText:
    """Minimal advertisement input; for example, ``AdText('1', 'seed', 'Python', None)``."""

    id: str
    source: str
    text: str
    published_at: date | None


class AdsProvider(Protocol):
    """Load field-specific advertisements and expose a cache fingerprint."""

    def load(self) -> list[AdText]:
        """Return ads for this provider's field."""

    def fingerprint(self) -> str:
        """Return a stable value that changes when the provider data changes."""


class DbAdsProvider:
    """Read the minimal required ad columns from an existing SQLAlchemy session."""

    def __init__(
        self,
        session: Session,
        field: str,
        *,
        min_real_ads: int = 30,
    ) -> None:
        """Bind a session and field; for example, ``DbAdsProvider(session, 'it')``."""
        self._session = session
        self._field = field
        self._min_real_ads = min_real_ads
        self.mode = "real"

    def load(self) -> list[AdText]:
        """Load field-matched ads without selecting unrelated database columns."""
        real_ads = self._session.execute(
            select(JobAd.id, JobAd.source, JobAd.title, JobAd.description, JobAd.published_at)
            .where(JobAd.field == self._field)
            .where(JobAd.source.not_in(("seed_synthetic", "synthetic_seed")))
            .order_by(JobAd.id)
        ).all()
        if len(real_ads) >= self._min_real_ads:
            self.mode = "real"
            return [
                AdText(str(ad_id), source, f"{title} {description}", published_at)
                for ad_id, source, title, description, published_at in real_ads
            ]
        self.mode = "synthetic_fallback"
        if not real_ads:
            pass
        rows = self._session.execute(
            select(JobAd.id, JobAd.source, JobAd.title, JobAd.description, JobAd.published_at)
            .where(JobAd.field == self._field)
            .order_by(JobAd.id)
        )
        return [
            AdText(
                id=str(ad_id),
                source=source,
                text=f"{title} {description}",
                published_at=published_at,
            )
            for ad_id, source, title, description, published_at in rows
        ]

    def fingerprint(self) -> str:
        """Fingerprint the field dataset using count and newest scrape time."""
        count, latest_scraped_at = self._session.execute(
            select(func.count(JobAd.id), func.max(JobAd.scraped_at)).where(
                JobAd.field == self._field
            )
        ).one()
        latest = latest_scraped_at.isoformat() if latest_scraped_at is not None else "none"
        return f"{count}:{latest}"


class CsvAdsProvider:
    """Load ads from a UTF-8 CSV using the dataset's normalized column names."""

    def __init__(self, path: str | Path, field: str) -> None:
        """Bind a CSV path and field; for example, ``CsvAdsProvider(path, 'it')``."""
        self._path = Path(path)
        self._field = field

    def load(self) -> list[AdText]:
        """Load CSV ads; a missing field column means the file is already field-specific."""
        ads: list[AdText] = []
        with self._path.open(encoding="utf-8-sig", newline="") as source:
            reader = csv.DictReader(source)
            required = {"source", "title", "description"}
            if reader.fieldnames is None or not required.issubset(reader.fieldnames):
                raise ValueError("The ads CSV must contain source, title, and description columns.")
            has_field = "field" in reader.fieldnames
            for row_number, row in enumerate(reader, start=2):
                if has_field and row.get("field") != self._field:
                    continue
                source_name = _required_value(row, "source", row_number)
                title = _required_value(row, "title", row_number)
                description = _required_value(row, "description", row_number)
                raw_date = row.get("published_at", "")
                try:
                    published_at = date.fromisoformat(raw_date) if raw_date else None
                except ValueError as error:
                    raise ValueError(
                        f"Invalid published_at value on CSV row {row_number}."
                    ) from error
                ads.append(
                    AdText(
                        id=row.get("url") or str(row_number),
                        source=source_name,
                        text=f"{title} {description}",
                        published_at=published_at,
                    )
                )
        return ads

    def fingerprint(self) -> str:
        """Fingerprint CSV content metadata without reading or logging its contents."""
        stats = self._path.stat()
        return f"{stats.st_size}:{stats.st_mtime_ns}"


def _required_value(row: Mapping[str, str | None], name: str, row_number: int) -> str:
    value = row.get(name)
    if value is None or not value.strip():
        raise ValueError(f"CSV row {row_number} has an empty {name} value.")
    return value.strip()
