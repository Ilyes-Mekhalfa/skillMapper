"""Create the initial Alembic version table.

Revision ID: 20261126_0001
Revises:
Create Date: 2026-11-26
"""

from collections.abc import Sequence

revision: str = "20261126_0001"
down_revision: str | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Apply the empty baseline; Alembic manages its version table."""


def downgrade() -> None:
    """Revert the empty baseline without dropping application data."""
