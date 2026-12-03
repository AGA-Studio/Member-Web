"""add plan branding

Revision ID: 98b78901aa0c
Revises: a7c2e9f41b3d
Create Date: 2026-12-03 20:58:04.761408+00:00

`plans.branding_enabled`: the plan lets the business stamp its logo and color on
the interface (wiki, *Planes y límites: propuesta*, row *Marca*). The free plan
keeps Member+ blue and the brand footer; Mostrador, Negocio and Cadena include
it.

The rows already in the table get the value from their key instead of the
column default, so a bump does not silently leave a paid plan without brand.
Enforced in `/business/update` (403 `plan_required`); lowering the plan never
deletes the stored color.
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "98b78901aa0c"
down_revision: str | Sequence[str] | None = "a7c2e9f41b3d"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    with op.batch_alter_table("plans") as batch:
        batch.add_column(
            sa.Column("branding_enabled", sa.Boolean(), nullable=False, server_default=sa.false())
        )
    op.execute("UPDATE plans SET branding_enabled = (key <> 'free')")
    with op.batch_alter_table("plans") as batch:
        batch.alter_column("branding_enabled", server_default=None)


def downgrade() -> None:
    with op.batch_alter_table("plans") as batch:
        batch.drop_column("branding_enabled")
