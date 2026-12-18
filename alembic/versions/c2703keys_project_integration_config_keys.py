"""2703: ``project_integrations.config`` keeps only the keys named for the row's type.

Follows b2651split. A data migration: no table, column, index or constraint changes.

Issue 2703 (Arch's ruling and HOST's custody lines, 2026-12-18): the routes now accept and
return only the keys named for each integration type. This brings the rows stored before
that into the same shape. For every row it removes from ``config`` each key that is not on
its type's list, and writes the row back only when something was removed.

- It touches one column of one table. No row is deleted and no other column is written.
- A row whose ``config`` is not an object is left alone and counted.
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
    """An object ``config`` with every key outside its type's list removed."""
    allowed = KEPT_KEYS.get(str(type_text).rsplit(".", 1)[-1].lower(), frozenset())
    return {key: value for key, value in config.items() if key in allowed}


def scrub_rows(bind):
    """Rewrite the rows that hold another key.

    Returns ``(written, not_object)``: how many rows were written, and how many were left
    alone because their ``config`` is not an object (Arch, 2026-12-18: those are counted,
    not changed).
    """
    rows = bind.execute(
        sa.text("SELECT id, CAST(type AS TEXT) AS type, config FROM project_integrations")
    ).fetchall()
    written = not_object = 0
    for row_id, type_text, config in rows:
        if isinstance(config, str):
            try:
                config = json.loads(config)
            except ValueError:
                config = None
        if not isinstance(config, dict):
            not_object += 1
            continue
        after = kept(type_text, config)
        if after == config:
            continue
        bind.execute(
            sa.text("UPDATE project_integrations SET config = :config WHERE id = :id").bindparams(
                sa.bindparam("config", type_=sa.JSON)
            ),
            {"config": after, "id": row_id},
        )
        written += 1
    return written, not_object


def upgrade() -> None:
    # Prints counts only: no id, no key name, no value.
    written, not_object = scrub_rows(op.get_bind())
    print(
        f"c2703keys: project_integrations rows rewritten: {written}; "
        f"left alone, config not an object: {not_object}"
    )


def downgrade() -> None:
    pass
