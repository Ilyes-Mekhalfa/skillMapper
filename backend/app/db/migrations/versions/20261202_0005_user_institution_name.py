"""Store an institution name on each user account.

Revision ID: 20261202_0005
Revises: 20261201_0004
Create Date: 2026-12-02
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "20261202_0005"
down_revision: str | None = "20261201_0004"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    """Add and backfill the required institution field."""
    op.add_column(
        "users",
        sa.Column("institution_name", sa.String(length=200), nullable=True),
    )
    op.execute(
        sa.text(
            "UPDATE users SET institution_name = :placeholder WHERE institution_name IS NULL"
        ).bindparams(placeholder="Établissement non renseigné")
    )
    with op.batch_alter_table("users") as batch_op:
        batch_op.alter_column(
            "institution_name",
            existing_type=sa.String(length=200),
            nullable=False,
        )


def downgrade() -> None:
    """Remove the institution field from user accounts."""
    with op.batch_alter_table("users") as batch_op:
        batch_op.drop_column("institution_name")
