"""The names-only counts script HOST asked for (12-11): counts only, no values, read-only.

LAYER: the file counter on a temporary directory; the database counts on real Postgres (the shared
``db_session`` fixture), with the query text checked for writes and value selects.
"""

from __future__ import annotations

import re

from scripts.beta_counts_names_only import (
    QUERIES,
    chroma_count,
    database_counts,
    file_marker_counts,
)
from services.security.encrypted_types import MARKER


def test_every_query_selects_a_count_and_writes_nothing():
    for name, sql in QUERIES:
        assert sql.upper().startswith("SELECT COUNT(*) FROM"), name
        assert not re.search(r"\b(INSERT|UPDATE|DELETE|DROP|ALTER|TRUNCATE)\b", sql.upper()), name


def test_file_marker_counts_by_stored_path(tmp_path):
    enc = tmp_path / "enc.bin"
    enc.write_bytes(MARKER.encode() + b"ciphertext")
    plain = tmp_path / "plain.txt"
    plain.write_bytes(b"plain words")
    empty = tmp_path / "empty"
    empty.write_bytes(b"")
    paths = [str(enc), str(plain), str(empty), str(tmp_path / "gone.pdf")]

    assert file_marker_counts(paths) == {
        "uploaded_files.encrypted": 1,
        "uploaded_files.plain": 2,
        "uploaded_files.missing_on_disk": 1,
    }


def test_chroma_count_never_creates_a_store_or_a_collection(tmp_path):
    missing = tmp_path / "no-store"
    assert chroma_count(missing) == "absent"
    assert not missing.exists()  # no client was opened on it

    import chromadb

    store = tmp_path / "store"
    store.mkdir()
    assert chroma_count(store) == "absent"  # an empty folder: no client opened (HOST)
    assert list(store.iterdir()) == []  # nothing was created in it

    client = chromadb.PersistentClient(
        path=str(store), settings=chromadb.config.Settings(anonymized_telemetry=False)
    )
    assert chroma_count(store) == "absent"  # a store now, but no pm_knowledge collection
    assert "pm_knowledge" not in [c.name for c in client.list_collections()]

    client.create_collection("pm_knowledge").add(
        ids=["a", "b"], embeddings=[[0.0, 1.0], [1.0, 0.0]]
    )
    assert chroma_count(store) == 2


async def test_database_counts_run_and_return_numbers_only(db_session):
    conn = await db_session.connection()
    counts = await database_counts(conn)
    assert set(counts) == {name for name, _ in QUERIES}
    assert all(isinstance(n, int) and n >= 0 for n in counts.values())
