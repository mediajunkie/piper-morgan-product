"""2621 backfill: encrypt the existing plaintext rows of standup_conversations' five content columns.

Concept: docs/internal/operations/encryption-backfills.md

The ORM types changed in 2621 (no DDL: the columns stay Text and JSONB). New writes are encrypted;
a plain row still reads back, so the rollout is safe while rows are mixed. This converts the rows
written before it, using the two recipes already run on beta:

- ``current_standup`` (Text): 358-B's ``backfill_column``;
- ``turns``, ``context``, ``standup_versions``, ``partial_capture`` (JSONB): 1305's
  ``backfill_full_value``.

Idempotent and resumable: an encrypted row no longer matches the plaintext filter, so batches advance
without OFFSET and a re-run converts nothing. REFUSES to run without ``ENCRYPTION_MASTER_KEY``.

``--count`` needs no key and changes nothing: for each column it prints how many rows are not
ciphertext. Names only, no values. Arch's condition: run it before and after; after must be 0 on all
five.

    POSTGRES_PORT=5433 venv/bin/python -m scripts.backfill_encrypt_standup_2621 --count
    ENCRYPTION_MASTER_KEY=<base64-32B> POSTGRES_PORT=5433 \
        venv/bin/python -m scripts.backfill_encrypt_standup_2621
    POSTGRES_PORT=5433 venv/bin/python -m scripts.backfill_encrypt_standup_2621 --count

The database comes from ``DATABASE_URL`` when set (as on beta), else the ``POSTGRES_*`` variables.
"""

from __future__ import annotations

import argparse
import asyncio

from sqlalchemy import text
from sqlalchemy.ext.asyncio import create_async_engine

from scripts.backfill_encrypt_content_358b import backfill_column
from scripts.backfill_encrypt_json_1305 import backfill_full_value, require_encryptor
from services.database.session_factory import _get_database_url
from services.security.encrypted_types import MARKER

TABLE = "standup_conversations"

# (column, context label) — MUST mirror the EncryptedString / EncryptedJSON contexts in models.py.
TEXT_TARGETS = [("current_standup", "standup_conversations.current_standup")]
JSON_TARGETS = [
    ("turns", "standup_conversations.turns"),
    ("context", "standup_conversations.context"),
    ("standup_versions", "standup_conversations.standup_versions"),
    ("partial_capture", "standup_conversations.partial_capture"),
]


async def count_plaintext(conn, table: str = TABLE) -> dict[str, int]:
    """Rows per column whose value is not ciphertext. NULL and '' are not content and not counted.

    ``table`` exists for the test, which runs against a temporary copy of the table.
    """
    counts: dict[str, int] = {}
    for column, _ in TEXT_TARGETS:
        counts[column] = (
            await conn.execute(
                text(
                    f"SELECT count(*) FROM {table} WHERE {column} IS NOT NULL "
                    f"AND {column} <> '' AND {column} NOT LIKE :marker"
                ),
                {"marker": MARKER + "%"},
            )
        ).scalar_one()
    for column, _ in JSON_TARGETS:
        counts[column] = (
            await conn.execute(
                text(
                    f'SELECT count(*) FROM {table} WHERE "{column}" IS NOT NULL AND NOT ('
                    f"  jsonb_typeof(\"{column}\"::jsonb) = 'string' "
                    f"  AND (\"{column}\"::jsonb #>> '{{}}') LIKE :marker)"
                ),
                {"marker": MARKER + "%"},
            )
        ).scalar_one()
    return counts


async def backfill_all(conn, encryptor, table: str = TABLE) -> dict[str, int]:
    done: dict[str, int] = {}
    for column, context in TEXT_TARGETS:
        done[column] = await backfill_column(conn, table, column, context, encryptor)
    for column, context in JSON_TARGETS:
        done[column] = await backfill_full_value(conn, table, column, context, encryptor)
    return done


async def _main(count_only: bool) -> None:
    encryptor = None if count_only else require_encryptor()
    engine = create_async_engine(_get_database_url(), pool_size=1, max_overflow=0)
    try:
        async with engine.connect() as conn:
            if not count_only:
                for column, n in (await backfill_all(conn, encryptor)).items():
                    print(f"{TABLE}.{column}: encrypted {n} rows")
            for column, n in (await count_plaintext(conn)).items():
                print(f"{TABLE}.{column}: {n} rows not encrypted")
    finally:
        await engine.dispose()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--count", action="store_true", help="count only; change nothing")
    asyncio.run(_main(parser.parse_args().count))
