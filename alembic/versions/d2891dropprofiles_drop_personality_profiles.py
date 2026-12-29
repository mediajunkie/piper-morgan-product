"""2891: drop ``personality_profiles``, a table nothing reads or writes.

Follows c2813docrec. Issue 2887 deleted ``services/personality/repository.py``, the only
reader and writer of this table; the package lost its last importer earlier (issue 1775).
Arch ruled the drop (decisions.log, 2026-12-28).

What it does:

1. Counts the rows. **If there is even one, it stops and changes nothing.** A row here
   is a person's data, written before the reader was removed; what happens to it is a
   decision made before this migration runs, not inside it. The error gives the count
   (a number, never an id or a value) so the decision can be made. To drop a table
   whose rows have been decided on, delete the rows in a reviewed step first and run
   this again.
2. With no rows, drops the table. Its indexes and both foreign keys to ``users`` go with
   it.

Postgres only.

Downgrade creates the table again, empty, with the columns, foreign keys and indexes it
had (read from the model as it stood before this revision). It restores no data: the
upgrade only ever drops an empty table.

Revision ID: d2891dropprofiles
Revises: c2813docrec
Create Date: 2026-12-29
"""

import logging

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

# revision identifiers, used by Alembic.
revision = "d2891dropprofiles"
down_revision = "c2813docrec"
branch_labels = None
depends_on = None

logger = logging.getLogger("alembic.runtime.migration")

TABLE = "personality_profiles"


def upgrade() -> None:
    conn = op.get_bind()
    rows = conn.execute(sa.text(f"SELECT count(*) FROM {TABLE}")).scalar()
    if rows:
        raise RuntimeError(
            f"2891: {TABLE} holds {rows} row(s). They are a person's data, and this "
            "migration drops only an empty table. Decide what happens to them, remove "
            "them in a reviewed step, then run the migration again. Nothing was changed."
        )
    logger.info("2891: %s is empty; dropping it", TABLE)
    op.drop_table(TABLE)


def downgrade() -> None:
    op.create_table(
        TABLE,
        sa.Column("id", postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("warmth_level", sa.Float(), nullable=False),
        sa.Column("confidence_style", sa.String(50), nullable=False),
        sa.Column("action_orientation", sa.String(50), nullable=False),
        sa.Column("technical_depth", sa.String(50), nullable=False),
        sa.Column("is_active", sa.Boolean(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("owner_id", postgresql.UUID(as_uuid=False), nullable=True),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"]),
        sa.ForeignKeyConstraint(
            ["owner_id"],
            ["users.id"],
            name="fk_personality_profiles_owner_id",
            ondelete="CASCADE",
        ),
    )
    op.create_index("idx_personality_profiles_user_id", TABLE, ["user_id"], unique=True)
    op.create_index("idx_personality_profiles_active", TABLE, ["is_active"])
    op.create_index("idx_personality_profiles_user_active", TABLE, ["user_id", "is_active"])
    op.create_index("idx_personality_profiles_warmth", TABLE, ["warmth_level"])
    op.create_index("idx_personality_profiles_confidence", TABLE, ["confidence_style"])
    op.create_index("idx_personality_profiles_action", TABLE, ["action_orientation"])
    op.create_index("idx_personality_profiles_technical", TABLE, ["technical_depth"])
