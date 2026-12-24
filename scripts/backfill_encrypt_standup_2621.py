"""2621 backfill: encrypt the existing plaintext rows of standup_conversations' five content columns.

Concept: docs/internal/operations/encryption-backfills.md

The ORM types changed in 2621 (no DDL: the columns stay Text and JSONB). New writes are encrypted;
a plain row still reads back, so the deploy is safe while rows are mixed. This converts the rows
written before it. HOST's conditions (01M9JNMBND) and Arch's (01M9JN27KM), in order:

1. **Count-only by default.** With no flag it prints, per column, the rows with content and the
   rows not yet ciphertext, and writes nothing. Writing needs ``--write``.
2. **Refuses without the key, and refuses a key the app does not use.** Before writing it
   round-trips a throwaway value and decrypts one value the app already encrypted
   (conversation_turns.user_message, encrypted since 358-B). A wrong key stops it before any write.
3. **Reads back before a batch counts.** Every row it writes is read back raw, decrypted and
   compared with the value it started from; one mismatch rolls the batch back and stops.
4. **Prints no content.** Output is column names and counts. Errors print their class only, since a
   message can echo a value. Nothing is copied to a file or a table.
5. **Idempotent, no OFFSET.** An encrypted row stops matching the plaintext filter; a re-run
   converts nothing.
6. **Runs on beta by xian's hand** (through Exec), after the build is promoted and read. It makes no
   outbound call.

A value is ciphertext when it carries the types' own marker (``MARKER`` from
services/security/encrypted_types.py): a Text value that starts with it, or a JSONB string that
starts with it, which is exactly what ``EncryptedString`` and ``EncryptedJSON`` write.

    POSTGRES_PORT=5433 venv/bin/python -m scripts.backfill_encrypt_standup_2621
    ENCRYPTION_MASTER_KEY=<base64-32B> POSTGRES_PORT=5433 \
        venv/bin/python -m scripts.backfill_encrypt_standup_2621 --write

The database comes from ``DATABASE_URL`` when set (as on beta), else the ``POSTGRES_*`` variables.
"""

from __future__ import annotations

import argparse
import asyncio
import json
import sys

from sqlalchemy import text
from sqlalchemy.ext.asyncio import create_async_engine

from services.database.session_factory import _get_database_url
from services.security.encrypted_types import MARKER
from services.security.field_encryption import FieldEncryptionService

TABLE = "standup_conversations"

# (column, context label) — MUST mirror the EncryptedString / EncryptedJSON contexts in models.py.
TEXT_TARGETS = [("current_standup", "standup_conversations.current_standup")]
JSON_TARGETS = [
    ("turns", "standup_conversations.turns"),
    ("context", "standup_conversations.context"),
    ("standup_versions", "standup_conversations.standup_versions"),
    ("partial_capture", "standup_conversations.partial_capture"),
]

# A value the app already encrypted, to prove the key is the app's (condition 2).
KEY_PROBE = ("conversation_turns", "user_message", "conversation_turns.user_message")


class BackfillStopped(Exception):
    """Raised to stop the run; its message never holds row content."""


def _plain_filter_text(column: str) -> str:
    return f"{column} IS NOT NULL AND {column} <> '' AND {column} NOT LIKE :marker"


def _plain_filter_json(column: str) -> str:
    return (
        f'"{column}" IS NOT NULL AND NOT ('
        f"jsonb_typeof(\"{column}\"::jsonb) = 'string' "
        f"AND (\"{column}\"::jsonb #>> '{{}}') LIKE :marker)"
    )


def _has_content_text(column: str) -> str:
    return f"{column} IS NOT NULL AND {column} <> ''"


def _has_content_json(column: str) -> str:
    return f'"{column}" IS NOT NULL'


async def count_by_column(conn, table: str = TABLE) -> dict[str, dict[str, int]]:
    """Per column: rows with content, and rows whose value is not ciphertext. Selects no value."""
    out: dict[str, dict[str, int]] = {}
    targets = [(c, _has_content_text(c), _plain_filter_text(c)) for c, _ in TEXT_TARGETS] + [
        (c, _has_content_json(c), _plain_filter_json(c)) for c, _ in JSON_TARGETS
    ]
    for column, has_content, plain in targets:
        total = (
            await conn.execute(text(f"SELECT count(*) FROM {table} WHERE {has_content}"))
        ).scalar_one()
        not_encrypted = (
            await conn.execute(
                text(f"SELECT count(*) FROM {table} WHERE {plain}"), {"marker": MARKER + "%"}
            )
        ).scalar_one()
        out[column] = {"rows": total, "not_encrypted": not_encrypted}
    return out


def require_encryptor() -> FieldEncryptionService:
    enc = FieldEncryptionService.from_env()
    if enc is None:
        raise BackfillStopped("ENCRYPTION_MASTER_KEY is unset; refusing to write")
    return enc


async def verify_key(conn, encryptor: FieldEncryptionService, probe=KEY_PROBE) -> bool:
    """Condition 2. Round-trip a throwaway value, then decrypt one value the app wrote.

    Returns True when an app-written value was found and decrypted; False when there was none to
    check (the round trip still passed). Raises BackfillStopped on any mismatch.
    """
    sentinel = "2621 key check"
    if encryptor.decrypt(encryptor.encrypt(sentinel, "backfill.keycheck"), "backfill.keycheck") != (
        sentinel
    ):
        raise BackfillStopped("the key does not round-trip")
    table, column, context = probe
    token = (
        await conn.execute(
            text(f"SELECT {column} FROM {table} WHERE {column} LIKE :marker LIMIT 1"),
            {"marker": MARKER + "%"},
        )
    ).scalar_one_or_none()
    if token is None:
        return False
    try:
        encryptor.decrypt(token[len(MARKER) :], context)
    except Exception as exc:  # the class only; never the message
        raise BackfillStopped(
            f"the key does not decrypt a value the app wrote ({type(exc).__name__})"
        ) from None
    return True


async def _encrypt_column(conn, table, column, context, encryptor, is_json, batch, skipped) -> int:
    """Encrypt one column's plaintext rows, reading each back before the batch commits."""
    plain = _plain_filter_json(column) if is_json else _plain_filter_text(column)
    select_value = f'"{column}"::text' if is_json else column
    done = 0
    while True:
        rows = (
            await conn.execute(
                text(f"SELECT id, {select_value} FROM {table} WHERE {plain} LIMIT :lim"),
                {"marker": MARKER + "%", "lim": batch},
            )
        ).fetchall()
        if not rows:
            return done
        for rid, raw in rows:
            original = json.loads(raw) if is_json else raw
            payload = json.dumps(original, default=str) if is_json else original
            token = MARKER + encryptor.encrypt(payload, context)
            # HOST's and Arch's fix: the plain filter rides the UPDATE too. If the app saved this
            # standup since the SELECT (new code writes ciphertext), the row no longer matches,
            # nothing is written, and the newer value stands. Counted as skipped, not converted.
            if is_json:
                write = (
                    f'UPDATE {table} SET "{column}" = to_jsonb(CAST(:v AS text)) '
                    f"WHERE id = :id AND {plain}"
                )
            else:
                write = f"UPDATE {table} SET {column} = :v WHERE id = :id AND {plain}"
            written = await conn.execute(
                text(write), {"v": token, "id": rid, "marker": MARKER + "%"}
            )
            if written.rowcount == 0:
                skipped[column] = skipped.get(column, 0) + 1
                continue
            stored = (
                await conn.execute(
                    text(f"SELECT {select_value} FROM {table} WHERE id = :id"), {"id": rid}
                )
            ).scalar_one()
            stored_token = json.loads(stored) if is_json else stored
            back = encryptor.decrypt(stored_token[len(MARKER) :], context)
            if (json.loads(back) if is_json else back) != original:
                await conn.rollback()
                raise BackfillStopped(f"{column}: a row did not read back; batch rolled back")
            done += 1
        await conn.commit()


async def backfill_all(
    conn, encryptor, table: str = TABLE, batch: int = 200, skipped: dict[str, int] | None = None
) -> dict[str, int]:
    """Encrypt every plaintext row in the five columns; return rows converted per column.

    ``skipped`` (optional) collects, per column, rows the app re-saved between the SELECT and the
    UPDATE, which were left as the app wrote them. ``table`` exists for the test.
    """
    skipped = {} if skipped is None else skipped
    done: dict[str, int] = {}
    for column, context in TEXT_TARGETS:
        done[column] = await _encrypt_column(
            conn, table, column, context, encryptor, False, batch, skipped
        )
    for column, context in JSON_TARGETS:
        done[column] = await _encrypt_column(
            conn, table, column, context, encryptor, True, batch, skipped
        )
    return done


def _print_counts(label: str, counts: dict[str, dict[str, int]]) -> None:
    for column, c in counts.items():
        print(f"{label} {TABLE}.{column}: {c['rows']} rows, {c['not_encrypted']} not encrypted")


async def _main(write: bool) -> int:
    engine = create_async_engine(
        _get_database_url(), pool_size=1, max_overflow=0, hide_parameters=True
    )
    try:
        async with engine.connect() as conn:
            _print_counts("before" if write else "count", await count_by_column(conn))
            if not write:
                return 0
            encryptor = require_encryptor()
            checked = await verify_key(conn, encryptor)
            print(
                "key check: decrypted a value the app wrote"
                if checked
                else "key check: round trip only (no app-written ciphertext found to compare)"
            )
            skipped: dict[str, int] = {}
            for column, n in (await backfill_all(conn, encryptor, skipped=skipped)).items():
                print(
                    f"encrypted {TABLE}.{column}: {n} rows; "
                    f"{skipped.get(column, 0)} skipped (the app had already re-saved them)"
                )
            _print_counts("after", await count_by_column(conn))
        return 0
    finally:
        await engine.dispose()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="2621: encrypt standup conversations' content")
    parser.add_argument("--write", action="store_true", help="encrypt; without it, count only")
    try:
        sys.exit(asyncio.run(_main(parser.parse_args().write)))
    except BackfillStopped as stop:
        print(f"STOPPED: {stop}", file=sys.stderr)
        sys.exit(1)
    except Exception as exc:  # the class only; a message can echo a value
        print(f"STOPPED: {type(exc).__name__}", file=sys.stderr)
        sys.exit(1)
