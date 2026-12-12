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
- ``secure_credentials.uuid_not_a_current_user``: credential rows whose name holds a UUID that
  is no row in ``users`` (a row left by an erased account would read here; Arch, 12-11).
- ``secure_credentials.no_uuid_in_name``: rows whose name holds no UUID at all (a shared or
  system credential). Per-person names are ``<account id>_<provider>_api_key``. Until 12-11 the two
  were one line, ``without_an_account_id``.
- ``secure_credentials.name``: the names of the rows in those two counts, reduced to their kind
  (HOST, 12-11): every UUID reads ``<uuid>``; of the other parts, only known provider and generic
  words print (``KNOWN_WORDS``); a run of digits reads ``<number>`` and anything else ``<other>``,
  so a username or an email address never prints. Identical lines print once with their number.
  The name is the row's label, never its value: no other column is selected. At most 25 lines.
- ``<table>.<column>.holding_markup`` (HOST and Exec, 12-12, after issue 2632 closed): for each
  stored name, title or description a page shows, how many rows hold something a browser could
  read as markup: a tag opening (``<`` then a letter, ``/`` or ``!``), a handler (a word starting
  ``on``, then ``=``), or ``javascript:``. A bare ``<`` or ``&`` does not count ("a < b"). A count
  above 0 is a lead, not proof of misuse. The counts cover every row ever stored, not a window.
  No value, row id or owner is selected. Standup text is not counted: it is encrypted at rest,
  and a count would mean decrypting it.

Each count stands alone: an error prints ``<name>: error <class>`` and the rest still run.
"""

from __future__ import annotations

import argparse
import asyncio
import re
import sys
from pathlib import Path

from sqlalchemy import text
from sqlalchemy.ext.asyncio import create_async_engine

from services.database.session_factory import _get_database_url
from services.security.encrypted_types import MARKER

UUID_SQL = "[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}"
NO_CURRENT_USER = (
    "NOT EXISTS (SELECT 1 FROM users u WHERE strpos(lower(c.name), lower(u.id::text)) > 0)"
)
# The names behind the two credential counts. One column, the label; never a value.
CREDENTIAL_NAMES = f"SELECT c.name FROM secure_credentials c WHERE {NO_CURRENT_USER}"
MAX_NAME_LINES = 25

_UUID = re.compile(UUID_SQL, re.IGNORECASE)
# HOST, 12-11: a name shows its kind and never a username. Only these words are printed as they
# are: the provider words the code builds names from, and the generic ones around them. Any other
# part of a name prints as a placeholder for what it looks like.
KNOWN_WORDS = frozenset(
    "access anthropic api app bot calendar cli client fly gemini github google id installation "
    "key mcp mux notion oauth openai perplexity platform refresh secret session shared slack "
    "system token webhook".split()
)


def masked_name(name: str) -> str:
    """A credential row's label reduced to its kind: known words kept, everything else replaced.

    Each UUID reads ``<uuid>``. The rest is split on ``_``: a known word stays, a run of digits
    reads ``<number>``, anything else reads ``<other>``. Repeats of one placeholder collapse, so a
    username or an email address, however many parts it has, prints as a single ``<other>``.
    """
    parts: list[str] = []
    for token in _UUID.sub("\x00", str(name)).split("_"):
        for piece in re.split("(\x00)", token):
            if piece == "":
                continue
            if piece == "\x00":
                shown = "<uuid>"
            elif piece.lower() in KNOWN_WORDS:
                shown = piece.lower()
            elif piece.isdigit():
                shown = "<number>"
            else:
                shown = "<other>"
            if not (shown.startswith("<") and parts and parts[-1] == shown):
                parts.append(shown)
    return "_".join(parts)


def masked_name_lines(names: list[str]) -> list[str]:
    """One line per distinct masked name with its number, sorted; capped, with the remainder said."""
    counts: dict[str, int] = {}
    for name in names:
        key = masked_name(str(name))
        counts[key] = counts.get(key, 0) + 1
    lines = [f"secure_credentials.name: {k} x{n}" for k, n in sorted(counts.items())]
    if len(lines) > MAX_NAME_LINES:
        rest = len(lines) - MAX_NAME_LINES
        lines = lines[:MAX_NAME_LINES] + [f"secure_credentials.name: ...and {rest} more"]
    return lines


QUERIES = [
    ("repositories.deactivated", "SELECT count(*) FROM repositories WHERE is_active = false"),
    ("work_items.rows", "SELECT count(*) FROM work_items"),
    (
        "work_items.naming_a_project",
        "SELECT count(*) FROM work_items WHERE project_id IS NOT NULL AND project_id <> ''",
    ),
    (
        "secure_credentials.uuid_not_a_current_user",
        f"SELECT count(*) FROM secure_credentials c WHERE c.name ~* '{UUID_SQL}' AND {NO_CURRENT_USER}",
    ),
    (
        "secure_credentials.no_uuid_in_name",
        f"SELECT count(*) FROM secure_credentials c WHERE c.name !~* '{UUID_SQL}'",
    ),
    (
        "feedback.conversation_context_not_empty",
        "SELECT count(*) FROM feedback WHERE conversation_context IS NOT NULL "
        "AND conversation_context::text NOT IN ('{}', 'null')",
    ),
]
# HOST, 12-12: the narrow match. Postgres regular expression, case-insensitive (``~*``);
# ``\m`` is the start of a word, so "decision = yes" and "option=1" do not count.
MARKUP_SQL = r"(<[a-z/!]|\mon[a-z]+\s*=|javascript\s*:)"
# (table, column): the stored text that issues 2632 and 2636 made pages show as text.
MARKUP_FIELDS = [
    ("lists", "name"),
    ("lists", "description"),
    ("projects", "name"),
    ("projects", "description"),
    ("items", "text"),  # to-do titles and list item text
    ("todo_items", "description"),
    ("mcp_oauth_clients", "client_name"),
    ("project_integrations", "name"),
    ("repositories", "full_name"),
    ("repositories", "display_name"),
    ("repositories", "description"),
]
QUERIES += [
    (
        f"{table}.{column}.holding_markup",
        f"SELECT count(*) FROM {table} WHERE {column} ~* '{MARKUP_SQL}'",
    )
    for table, column in MARKUP_FIELDS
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
                rows = (await conn.execute(text(CREDENTIAL_NAMES))).fetchall()
                for line in masked_name_lines([r[0] for r in rows]):
                    print(line)
            except Exception as exc:  # the class only
                print(f"secure_credentials.name: error {type(exc).__name__}")
                await conn.rollback()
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
