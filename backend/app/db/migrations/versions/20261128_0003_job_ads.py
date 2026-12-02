"""Create the job_ads market dataset table.

Revision ID: 20261128_0003
Revises: 20261126_0002
Create Date: 2026-11-28
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "20261128_0003"
down_revision: str | None = "20261126_0002"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Create the job advertisement table and lookup indexes."""
    op.create_table(
        "job_ads",
        sa.Column("field", sa.String(length=64), nullable=False),
        sa.Column("source", sa.String(length=100), nullable=False),
        sa.Column("title", sa.String(length=255), nullable=False),
        sa.Column("company", sa.String(length=255), nullable=True),
        sa.Column("location", sa.String(length=255), nullable=True),
        sa.Column("published_at", sa.Date(), nullable=True),
        sa.Column("url", sa.String(length=2048), nullable=True),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column(
            "scraped_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column("content_hash", sa.String(length=64), nullable=False),
        sa.Column("id", sa.Uuid(as_uuid=True), nullable=False),
        sa.PrimaryKeyConstraint("id", name="pk_job_ads"),
        sa.UniqueConstraint("content_hash", name="uq_job_ads_content_hash"),
    )
    op.create_index("ix_job_ads_field", "job_ads", ["field"])
    op.create_index(
        "ix_job_ads_field_published_at",
        "job_ads",
        ["field", "published_at"],
    )


def downgrade() -> None:
    """Drop the job advertisement table and its indexes."""
    op.drop_index("ix_job_ads_field_published_at", table_name="job_ads")
    op.drop_index("ix_job_ads_field", table_name="job_ads")
    op.drop_table("job_ads")
