"""2703: ``project_integrations.config`` keeps only the keys named for the row's type.

Follows b2651split. A data migration: no table, column, index or constraint changes.

Issue 2703 (Arch's ruling and HOST's custody lines, 2026-12-18): the routes now accept and
return only the keys named for each integration type. This brings the rows stored before
that into the same shape. For every row it removes from ``config`` each key that is not on
its type's list, and writes the row back only when something was removed.

- It touches one column of one table. No row is deleted and no other column is written.
- A ``config`` that is not an object becomes an empty object.
- It is idempotent: a second run finds nothing to remove and writes 0 rows.
- The list is written out here on purpose, so a later change to the application's list
  cannot change what this revision did.

Run it after the routes that refuse other keys are served, so nothing re-enters.

Downgrade does nothing: the removed keys are not kept anywhere, by design.

Revision ID: c2703keys
Revises: b2651split
Create Date: 2026-12-18
"""

import json

import sqlalchemy as sa

from alembic import op

# revision identifiers, used by Alembic.
revision = "c2703keys"
down_revision = "b2651split"
branch_labels = None
depends_on = None

# Keyed by the lower-cased type, which matches both the enum's name and its value.
KEPT_KEYS = {
    "github": frozenset({"repository"}),
    "jira": frozenset({"url", "project_key"}),
    "linear": frozenset({"team_id"}),
    "slack": frozenset({"channel"}),
}


def kept(type_text, config):
    """``config`` with every key outside its type's list removed; ``{}`` if not an object."""
    if isinstance(config, str):
        try:
            config = json.loads(config)
        except ValueError:
            return {}
    if not isinstance(config, dict):
        return {}
    allowed = KEPT_KEYS.get(str(type_text).rsplit(".", 1)[-1].lower(), frozenset())
    return {key: value for key, value in config.items() if key in allowed}


def scrub_rows(bind) -> int:
    """Rewrite the rows that hold another key. Returns how many rows were written."""
    rows = bind.execute(
        sa.text("SELECT id, CAST(type AS TEXT) AS type, config FROM project_integrations")
    ).fetchall()
    written = 0
    for row_id, type_text, config in rows:
        before = config
        if isinstance(before, str):
            try:
                before = json.loads(before)
            except ValueError:
                before = None
        after = kept(type_text, config)
        if before == after:
            continue
        bind.execute(
            sa.text("UPDATE project_integrations SET config = :config WHERE id = :id").bindparams(
                sa.bindparam("config", type_=sa.JSON)
            ),
            {"config": after, "id": row_id},
        )
        written += 1
    return written


def upgrade() -> None:
    # Prints a count only: no id, no key name, no value.
    written = scrub_rows(op.get_bind())
    print(f"c2703keys: project_integrations rows rewritten: {written}")


def downgrade() -> None:
    pass
