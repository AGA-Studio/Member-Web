"""add password_changed_at to users

Revision ID: a7c2e9f41b3d
Revises: 613f061889d5
Create Date: 2026-11-30 21:00:00.000000+00:00
"""

from collections.abc import Sequence

import sqlalchemy as sa
import sqlmodel
from alembic import op

revision: str = "a7c2e9f41b3d"
down_revision: str | Sequence[str] | None = "613f061889d5"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    # Nullable: existing users have not changed their password since this column
    # exists, so every token they hold stays valid.
    op.add_column(
        "users",
        sa.Column("password_changed_at", sqlmodel.sql.sqltypes.UTCDateTime(), nullable=True),
    )


def downgrade() -> None:
    op.drop_column("users", "password_changed_at")
