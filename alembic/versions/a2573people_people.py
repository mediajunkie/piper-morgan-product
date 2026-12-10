"""2573: ``people``, the list of people xian invited or may invite.

Follows z2547spend. One row per person: an address, an optional name, where the person
came from (``source``), the one status xian sets by hand (``status``: waitlisted or
invited), the date and the masked form of an invite code, and an optional link to the
account the person made (``user_id``). "Account made" and "active" are derived at read
and never stored. The whole invite code is never stored: only its first and last four
characters, and its sha256 to match the row to ``invite_tokens``.

These are outside people's details, so the table is read and written only through
``services/admin/people_store.py``, behind the admin gate. The link to ``users`` is
``ON DELETE CASCADE``: erasing an account deletes its people row.

Additive: one new table, starting empty. No existing row is changed.

Downgrade drops the table.

Revision ID: a2573people
Revises: z2547spend
Create Date: 2026-12-07
"""

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

# revision identifiers, used by Alembic.
revision = "a2573people"
down_revision = "z2547spend"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Created plainly, with no skip-if-it-exists check (issue 2372, Arch 2026-11-14: such
    # a check hides drift between a model and its migration).
    op.create_table(
        "people",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("address", sa.String(length=320), nullable=False),
        sa.Column("name", sa.String(length=200), nullable=True),
        sa.Column("source", sa.String(length=20), nullable=False),
        sa.Column("status", sa.String(length=20), nullable=False),
        sa.Column("invited_on", sa.Date(), nullable=True),
        sa.Column("invite_code_masked", sa.String(length=16), nullable=True),
        sa.Column("invite_code_sha256", sa.String(length=64), nullable=True),
        sa.Column("user_id", postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column("note", sa.String(length=500), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=True),
        sa.PrimaryKeyConstraint("id"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.UniqueConstraint("address", name="uq_people_address"),
        sa.CheckConstraint(
            "source IN ('waitlist', 'inner_circle', 'alpha', 'other')",
            name="ck_people_source",
        ),
        sa.CheckConstraint("status IN ('waitlisted', 'invited')", name="ck_people_status"),
    )


def downgrade() -> None:
    op.drop_table("people")
