"""2474: ``owner_setup_marker``, the record that owner-first sign-up was used.

Follows v2327floored. Arch ruled it on 2026-11-27 (issue 2474, mail 01M8GCJRT5): on
a self-hosted copy the first account may be created without an invite code, once.
The one row is written in that account's transaction and never removed, so deleting
every account does not open the route again.

Additive: one new, empty table. Nothing existing is dropped or rewritten, and no
row's meaning changes. On the hosted service the table stays empty: the setting that
writes to it refuses to start there.

Downgrade drops the table.

Revision ID: w2474owner
Revises: v2327floored
Create Date: 2026-11-29
"""

import sqlalchemy as sa

from alembic import op

# revision identifiers, used by Alembic.
revision = "w2474owner"
down_revision = "v2327floored"
branch_labels = None
depends_on = None


def _has_table(name: str) -> bool:
    return sa.inspect(op.get_bind()).has_table(name)


def upgrade() -> None:
    # Skipped when the table is already there: a database built with
    # ``DatabaseConnection.create_tables()`` (the self-host wizard) has every
    # model's table before any migration runs (the v2327floored lesson).
    if not _has_table("owner_setup_marker"):
        op.create_table(
            "owner_setup_marker",
            sa.Column("id", sa.Integer(), autoincrement=False, nullable=False),
            sa.Column("first_user_id", sa.UUID(), nullable=True),
            sa.Column(
                "created_at",
                sa.DateTime(timezone=True),
                nullable=False,
                server_default=sa.text("now()"),
            ),
            sa.PrimaryKeyConstraint("id"),
            sa.CheckConstraint("id = 1", name="owner_setup_marker_single_row"),
        )


def downgrade() -> None:
    if _has_table("owner_setup_marker"):
        op.drop_table("owner_setup_marker")
