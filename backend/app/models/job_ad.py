"""Job advertisements used as the frozen market-demand dataset."""

from datetime import UTC, date, datetime

from sqlalchemy import Date, DateTime, Index, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, UUIDPrimaryKeyMixin


class JobAd(UUIDPrimaryKeyMixin, Base):
    """One normalized job advertisement."""

    __tablename__ = "job_ads"
    __table_args__ = (Index("ix_job_ads_field_published_at", "field", "published_at"),)

    field: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    source: Mapped[str] = mapped_column(String(100), nullable=False)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    company: Mapped[str | None] = mapped_column(String(255))
    location: Mapped[str | None] = mapped_column(String(255))
    published_at: Mapped[date | None] = mapped_column(Date)
    url: Mapped[str | None] = mapped_column(String(2048))
    description: Mapped[str] = mapped_column(Text, nullable=False)
    scraped_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(UTC),
        server_default=func.now(),
    )
    content_hash: Mapped[str] = mapped_column(String(64), nullable=False, unique=True)
