"""The document index's chunks, as a delete sees them (issue 2816).

Opening the index here never creates a store and never embeds: a delete only lists chunk
ids and removes them. ``DocumentIngester`` is the writer; it is not imported, so a delete
in a process with no embedding key still works.

A chunk's id is ``<base id>_chunk_<i>``; the base id is on the document's ``documents``
row (``chromadb_base_id``), which is why that row is the only handle to its chunks.
"""

from __future__ import annotations

from pathlib import Path
from typing import List, Optional

COLLECTION = "pm_knowledge"
# The file chromadb's persistent store keeps its index in. Its absence means no store.
STORE_FILE = "chroma.sqlite3"


def base_id_of(chunk_id: str) -> str:
    """``pdf_ab12_chunk_3`` is a chunk of ``pdf_ab12``."""
    return chunk_id.rsplit("_chunk_", 1)[0]


class ChunkIndex:
    """One open index collection. ``collection`` needs ``get(include=[])`` and ``delete(ids=)``."""

    def __init__(self, collection) -> None:  # type: ignore[no-untyped-def]
        self._collection = collection

    def chunk_ids(self, base_id: str) -> List[str]:
        if not base_id:
            return []
        ids = self._collection.get(include=[]).get("ids", [])
        return [i for i in ids if base_id_of(i) == base_id]

    def delete_chunks(self, base_id: str) -> int:
        """Delete every chunk of ``base_id``; the count deleted. An error is the caller's."""
        ids = self.chunk_ids(base_id)
        if ids:
            self._collection.delete(ids=ids)
        return len(ids)


def open_chunk_index(path: Optional[Path] = None) -> Optional[ChunkIndex]:
    """The app's index, or ``None`` when there is none: no folder, no store in the
    folder, or no collection in the store.

    "There is none" is an answer: nothing was ever indexed, so there are no chunks. A
    store that exists and cannot be opened is not that answer, and the error is raised.

    Opening a chromadb client on a folder with no store creates one, so the store's own
    file is looked for first and the client is opened only when it is there (HOST,
    2026-12-25): a delete writes nothing to a folder that held no index.
    """
    if path is None:
        from services.infrastructure.data_paths import document_index_path

        path = document_index_path()
    path = Path(path)
    if not (path / STORE_FILE).is_file():
        return None
    import chromadb  # noqa: PLC0415 - only a process that has an index pays for the import

    client = chromadb.PersistentClient(
        path=str(path), settings=chromadb.config.Settings(anonymized_telemetry=False)
    )
    # Collection objects in this chromadb, plain names in later ones.
    names = {getattr(c, "name", c) for c in client.list_collections()}
    if COLLECTION not in names:
        return None
    # No embedding function: get and delete never embed.
    return ChunkIndex(client.get_collection(name=COLLECTION, embedding_function=None))
