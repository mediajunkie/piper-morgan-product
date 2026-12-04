"""2457: ``external_account_id`` on ``connector_bindings`` (one GitHub login, one account).

Follows w2474owner. Arch ruled it on 2026-12-03 (issue 2457, mail 01M8ZGYJ3X): the
binding is the owner's link to the outside account, so the outside account's own
stable id is stored on it, as an observed fact like ``status``. For GitHub it is the
numeric user id, which never changes (the login can).

Why: two Piper accounts could bind one GitHub login, and a Disconnect on either
revoked the whole grant at GitHub, silently ending the other's. With the id stored,
the connect can refuse a second binding of the same login.

Nullable, no default: every existing row is NULL, which reads as "unknown" and never
blocks anything. A plain index, and NO unique constraint, by ruling: the check stays
in code at the one write, and a constraint would make the background fill fail at the
database instead of counting.

Schema only. This migration fills no row. Existing grants get their id from the
background refresh pass, one read each with the grant's own token.

Additive: one nullable column and one index. Downgrade drops both.

Revision ID: x2457extid
Revises: w2474owner
Create Date: 2026-12-03
"""

import sqlalchemy as sa

from alembic import op

# revision identifiers, used by Alembic.
revision = "x2457extid"
down_revision = "w2474owner"
branch_labels = None
depends_on = None

INDEX = "ix_connector_bindings_external_account_id"


def upgrade() -> None:
    op.add_column(
        "connector_bindings",
        sa.Column("external_account_id", sa.String(length=64), nullable=True),
    )
    op.create_index(INDEX, "connector_bindings", ["external_account_id"], unique=False)


def downgrade() -> None:
    op.drop_index(INDEX, table_name="connector_bindings")
    op.drop_column("connector_bindings", "external_account_id")
