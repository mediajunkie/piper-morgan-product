"""2547: ``account_spend``, Piper's count of its model spend on a person's own key.

Follows y2135grants. One row per account: the period the totals belong to, the dollars
measured from the provider's token counts, the dollars estimated for calls that
returned no counts, the person's own limit (NULL means the default) and when the 80%
line was shown this period. Numbers only: no prompt, reply, key or key tail.

Additive: one new table, starting empty. No existing row is changed, and no account
gets a limit other than the default by this migration.

Downgrade drops the table.

Revision ID: z2547spend
Revises: y2135grants
Create Date: 2026-12-07
"""

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

# revision identifiers, used by Alembic.
revision = "z2547spend"
down_revision = "y2135grants"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Created plainly, with no skip-if-it-exists check (issue 2372, Arch 2026-11-14: such
    # a check hides drift between a model and its migration).
    op.create_table(
        "account_spend",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("period_key", sa.String(length=10), nullable=False),
        sa.Column("measured_usd", sa.Numeric(14, 6), server_default="0", nullable=False),
        sa.Column("estimated_usd", sa.Numeric(14, 6), server_default="0", nullable=False),
        sa.Column("cap_usd", sa.Numeric(10, 2), nullable=True),
        sa.Column("warned_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=True),
        sa.PrimaryKeyConstraint("id"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.UniqueConstraint("user_id", name="uq_account_spend_user"),
    )


def downgrade() -> None:
    op.drop_table("account_spend")
