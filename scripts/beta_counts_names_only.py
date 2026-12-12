"""Names-only counts on beta for HOST's custody record. Read-only: it selects counts, never a value.

Concept: docs/internal/operations/encryption-backfills.md

HOST asked (01M9K25Q6X, 12-11) for one command xian runs on beta instead of hand-typed database
commands. Every line it prints is a name and a number. It writes nothing and prints no value: the
one value it selects, each upload's stored path, is used only to open the file and is never printed.
On any error it prints the error's class only (a message can echo a value), like the 2621 backfill.

    fly ssh console -a piper-morgan -C "python -m scripts.beta_counts_names_only"

Counts:
- ``repositories.deactivated``: rows with ``is_active = false`` (2619: these are rows someone once
  asked the API to delete; since 2619 nothing writes that flag).
- ``work_items.rows`` and ``work_items.naming_a_project``: the closed work-items table (12-09).
- ``secure_credentials.without_an_account_id``: credential rows whose name contains no user's id
  (per-person names are ``<account id>_<provider>_api_key``).
- ``feedback.conversation_context_not_empty``: feedback rows whose ``conversation_context`` holds
  anything (2622: the one route that writes feedback never passes it, so the service stores ``{}``;
  0 here lets the conversation purge's census allow-list the column; HOST's find, 12-11).
- ``uploaded_files.encrypted`` / ``.plain`` / ``.missing_on_disk``: for each row's ``storage_path``,
  the first seven bytes are compared with the ``PMENC1:`` marker the storage seam writes (the same
  test ``read_file_from_storage`` uses), and nothing more is read or printed (Arch, 12-11).
- ``chroma.pm_knowledge``: ``.count()`` on the app's document collection, which reads no document;
  "absent" when the store's folder or the collection does not exist (``get_collection``, never
  ``get_or_create``, and no client is opened on a missing folder, which would create it).

Each count stands alone: an error prints ``<name>: error <class>`` and the rest still run.
"""

from __future__ import annotations

import argparse
import asyncio
import sys
from pathlib import Path

from sqlalchemy import text
from sqlalchemy.ext.asyncio import create_async_engine

from services.database.session_factory import _get_database_url
from services.security.encrypted_types import MARKER

QUERIES = [
    ("repositories.deactivated", "SELECT count(*) FROM repositories WHERE is_active = false"),
    ("work_items.rows", "SELECT count(*) FROM work_items"),
    (
        "work_items.naming_a_project",
        "SELECT count(*) FROM work_items WHERE project_id IS NOT NULL AND project_id <> ''",
    ),
    (
        "secure_credentials.without_an_account_id",
        "SELECT count(*) FROM secure_credentials c WHERE NOT EXISTS "
        "(SELECT 1 FROM users u WHERE strpos(c.name, u.id::text) > 0)",
    ),
    (
        "feedback.conversation_context_not_empty",
        "SELECT count(*) FROM feedback WHERE conversation_context IS NOT NULL "
        "AND conversation_context::text NOT IN ('{}', 'null')",
    ),
]
STORAGE_PATHS = "SELECT storage_path FROM uploaded_files WHERE storage_path IS NOT NULL"


async def database_counts(conn) -> dict[str, int | str]:
    out: dict[str, int | str] = {}
    for name, sql in QUERIES:
        try:
            out[name] = (await conn.execute(text(sql))).scalar_one()
        except Exception as exc:  # the class only
            out[name] = f"error {type(exc).__name__}"
            await conn.rollback()
    return out


def file_marker_counts(paths: list[str]) -> dict[str, int]:
    """Per stored path: starts with the marker, does not, or is missing. Paths are never printed."""
    marker = MARKER.encode("ascii")
    out = {
        "uploaded_files.encrypted": 0,
        "uploaded_files.plain": 0,
        "uploaded_files.missing_on_disk": 0,
    }
    for raw in paths:
        path = Path(raw)
        if not path.is_file():
            out["uploaded_files.missing_on_disk"] += 1
            continue
        with path.open("rb") as fh:
            key = (
                "uploaded_files.encrypted"
                if fh.read(len(marker)) == marker
                else "uploaded_files.plain"
            )
        out[key] += 1
    return out


def chroma_count(store: Path) -> int | str:
    """``pm_knowledge``'s item count without reading a document; "absent" if there is none.

    HOST: no client is opened unless Chroma's database file is already there, since opening one
    on an empty folder creates a store (a write on beta's volume). chromadb 0.4.22 names that file
    ``chroma.sqlite3`` (chromadb/db/impl/sqlite.py). Arch: only a missing collection (chromadb's
    ValueError) reads "absent"; any other failure reaches the caller and prints as an error.
    """
    if not (store / "chroma.sqlite3").is_file():
        return "absent"
    import chromadb

    client = chromadb.PersistentClient(
        path=str(store), settings=chromadb.config.Settings(anonymized_telemetry=False)
    )
    try:
        collection = client.get_collection("pm_knowledge")
    except ValueError:  # chromadb 0.4.22: the collection does not exist
        return "absent"
    return collection.count()


async def _main() -> int:
    engine = create_async_engine(_get_database_url(), pool_size=1, max_overflow=0)
    try:
        async with engine.connect() as conn:
            for name, n in (await database_counts(conn)).items():
                print(f"{name}: {n}")
            try:
                paths = [r[0] for r in (await conn.execute(text(STORAGE_PATHS))).fetchall()]
                counts: dict[str, int | str] = dict(file_marker_counts(paths))
            except Exception as exc:  # the class only
                counts = {"uploaded_files": f"error {type(exc).__name__}"}
            for name, n in counts.items():
                print(f"{name}: {n}")
    finally:
        await engine.dispose()
    try:
        from services.infrastructure.data_paths import document_index_path

        print(f"chroma.pm_knowledge: {chroma_count(Path(document_index_path()))}")
    except Exception as exc:  # the class only
        print(f"chroma.pm_knowledge: error {type(exc).__name__}")
    return 0


if __name__ == "__main__":
    argparse.ArgumentParser(description="Names-only counts on beta (read-only)").parse_args()
    try:
        sys.exit(asyncio.run(_main()))
    except Exception as exc:  # the class only; a message can echo a value
        print(f"STOPPED: {type(exc).__name__}", file=sys.stderr)
        sys.exit(1)
