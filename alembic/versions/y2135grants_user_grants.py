"""2135 (ADR-086): ``user_grants``, what a person has said Piper may do.

Follows x2457extid. ADR-086 ("Trust is a set of visible grants", Arch, 2026-12-05): a
grant is the unit of trust, per account. One row per (account, capability) holding
its state, when and how it was granted, when it was revoked, when a proposal for it
was last declined, and the evidence behind an accepted proposal (counts and
references only, never content).

Additive: one new table. No existing row is changed, and **no grant is made by this
migration** (HOST's custody condition, ADR-086 decision 8): the table starts empty,
so every account behaves exactly as it did before. Nobody's working mode is
converted into a row.

Downgrade drops the table.

Revision ID: y2135grants
Revises: x2457extid
Create Date: 2026-12-05
"""

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

# revision identifiers, used by Alembic.
revision = "y2135grants"
down_revision = "x2457extid"
branch_labels = None
depends_on = None


def _has_table(name: str) -> bool:
    return sa.inspect(op.get_bind()).has_table(name)


def upgrade() -> None:
    # Skipped when the table is already there: a database built with
    # ``DatabaseConnection.create_tables()`` has every model's table (see v2327floored).
    if _has_table("user_grants"):
        return
    op.create_table(
        "user_grants",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("capability", sa.String(length=40), nullable=False),
        sa.Column("state", sa.String(length=16), nullable=False),
        sa.Column("granted_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("granted_how", sa.String(length=24), nullable=True),
        sa.Column("revoked_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("declined_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("evidence", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=True),
        sa.PrimaryKeyConstraint("id"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.UniqueConstraint("user_id", "capability", name="uq_user_grants_user_capability"),
        sa.CheckConstraint("state IN ('granted', 'revoked', 'none')", name="ck_user_grants_state"),
    )
    op.create_index("ix_user_grants_user_id", "user_grants", ["user_id"])


def downgrade() -> None:
    if _has_table("user_grants"):
        op.drop_index("ix_user_grants_user_id", table_name="user_grants")
        op.drop_table("user_grants")
