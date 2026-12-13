"""2651: ``account_spend_split``, where today's counted spend went, by provider and model.

Follows a2573people. One row per account, day, provider and model: the dollars measured
from the provider's token counts and the dollars estimated for calls that returned no
counts. It is display only. The limit is still checked against ``account_spend``, which
this migration does not touch.

Dollars and our own labels only (HOST, mail 01M9PDX04D): ``provider`` and ``model`` are
strings Piper's code sets, never text a person typed. No prompt, reply, key or key tail.
Only today's rows are kept: the writer deletes an account's earlier days before it adds.

Additive: one new table, starting empty. No existing row is changed.

Downgrade drops the table.

Revision ID: b2651split
Revises: a2573people
Create Date: 2026-12-12
"""

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

# revision identifiers, used by Alembic.
revision = "b2651split"
down_revision = "a2573people"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Created plainly, with no skip-if-it-exists check (issue 2372, Arch 2026-11-14: such
    # a check hides drift between a model and its migration).
    op.create_table(
        "account_spend_split",
        sa.Column("user_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("period_key", sa.String(length=10), nullable=False),
        sa.Column("provider", sa.String(length=32), nullable=False),
        sa.Column("model", sa.String(length=100), nullable=False),
        sa.Column("measured_usd", sa.Numeric(14, 6), server_default="0", nullable=False),
        sa.Column("estimated_usd", sa.Numeric(14, 6), server_default="0", nullable=False),
        sa.PrimaryKeyConstraint(
            "user_id", "period_key", "provider", "model", name="pk_account_spend_split"
        ),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
    )


def downgrade() -> None:
    op.drop_table("account_spend_split")
