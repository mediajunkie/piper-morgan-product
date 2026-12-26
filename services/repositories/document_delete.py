"""Deleting a document: its record, the upload or saved output, its chunks, its bytes.

Issue 2816 (epic D2), ruled by Arch 2026-12-24 (mail 01MAN73QGNMMTT0GCH3P9PHDK9); HOST's
custody conditions in 01MAQC4XDRTFDHR5BVNGXJ5RS1. This is the one path that deletes an
upload or a saved output. The ``documents`` row links to each with RESTRICT, so a delete
that goes round this module is refused by the database.

What a delete removes, and what is left when a step fails:

1. the ``documents`` row, then the upload or saved-output row. Both are flushed, not
   committed: the database has checked them, and a rollback still puts both back.
2. the document's chunks in the index, when its row had a base id and no other row
   holds that base id.
3. for an upload, its bytes on disk.
4. the caller commits.

So the record's delete is committed only after its chunks are gone: the row, which is
the only handle to the chunks, never goes while they remain. Any step that fails raises,
the caller does not commit, and the rows stay. Two part-way states a person could meet,
both finished by deleting the document again (a missing file is not an error):

- step 3 fails after step 2: the rows and the bytes stay and the chunks are gone. The
  document is still listed and can be opened; search no longer finds it.
- the commit fails after step 3: the rows stay and the bytes are gone. The document is
  still listed and cannot be opened or downloaded.

The base id question fails closed (HOST): if "does another row hold this base id" cannot
be answered, no chunk is deleted and the delete stops with ``DocumentChunksNotDeleted``.
"""

from __future__ import annotations

from pathlib import Path
from typing import Callable, Optional

import structlog
from sqlalchemy.ext.asyncio import AsyncSession

from services.repositories.document_chunk_index import ChunkIndex, open_chunk_index
from services.repositories.document_repository import DocumentRepository

logger = structlog.get_logger(__name__)

IndexOpener = Callable[[], Optional[ChunkIndex]]


class DocumentChunksNotDeleted(RuntimeError):
    """The document's chunks were not deleted, so the document was not deleted either."""


class DocumentBytesNotDeleted(RuntimeError):
    """An upload's bytes could not be removed, so its rows were kept."""


def may_delete_chunks(other_rows_holding_base_id: int) -> bool:
    """Chunks go only when no other ``documents`` row holds their base id.

    ``chromadb_base_id`` is unique today, so the count is always 0 and this is always
    yes. It is asked anyway: an index restored from a backup, or a later change to that
    constraint, could put one base id on two rows, and then the first delete must leave
    the chunks for the second.

    Not a bug, do not "fix": a second person who ingested the same file was refused the
    row (issue 2465) and has none. Deleting the one row removes the chunks that second
    ingest also wrote. That person could never read them through a scoped search, so
    nothing they see changes, and no chunk outlives its only row (HOST, 2026-12-25).
    """
    return other_rows_holding_base_id == 0


async def delete_upload(
    session: AsyncSession,
    file_row,  # type: ignore[no-untyped-def]  # UploadedFileDB, already checked as the caller's to delete
    *,
    open_index: IndexOpener = open_chunk_index,
) -> int:
    """Delete an upload and everything derived from it. Returns the chunks deleted.

    The caller found ``file_row`` (and so decided who may delete it) and commits after.
    """
    storage_path = file_row.storage_path
    base_id = await DocumentRepository(session).delete_for_upload(
        str(file_row.id), file_row.owner_id
    )
    await session.delete(file_row)
    await session.flush()
    chunks = await _delete_chunks(session, base_id, open_index)
    _delete_bytes(storage_path)
    return chunks


async def delete_saved_output(
    session: AsyncSession,
    artifact_row,  # type: ignore[no-untyped-def]  # ArtifactDB, already checked as the caller's to delete
    *,
    open_index: IndexOpener = open_chunk_index,
) -> int:
    """Delete a saved output and everything derived from it. Returns the chunks deleted.

    A saved output's content is in its row, so there are no bytes. The caller commits.
    """
    base_id = await DocumentRepository(session).delete_for_saved_output(
        str(artifact_row.id), artifact_row.owner_id
    )
    await session.delete(artifact_row)
    await session.flush()
    return await _delete_chunks(session, base_id, open_index)


async def _delete_chunks(
    session: AsyncSession, base_id: Optional[str], open_index: IndexOpener
) -> int:
    if not base_id:
        return 0  # never indexed: no chunks to find
    try:
        others = await DocumentRepository(session).count_holding_base_id(base_id)
    except Exception as exc:
        logger.error("document_chunks_kept_base_id_unanswered", error_class=type(exc).__name__)
        raise DocumentChunksNotDeleted(
            "could not tell whether another document holds these chunks; none were deleted"
        ) from exc
    if not may_delete_chunks(others):
        logger.info("document_chunks_kept_base_id_shared", other_rows=others)
        return 0
    try:
        index = open_index()
        deleted = index.delete_chunks(base_id) if index is not None else 0
    except Exception as exc:
        logger.error("document_chunks_delete_failed", error_class=type(exc).__name__)
        raise DocumentChunksNotDeleted("the index could not delete this document's chunks") from exc
    logger.info("document_chunks_deleted", chunks=deleted)
    return deleted


def _delete_bytes(storage_path: Optional[str]) -> None:
    # Issue 1436: storage_path is nullable; a row with none has no bytes to remove.
    if not storage_path:
        return
    path = Path(storage_path)
    try:
        if path.exists():
            path.unlink()
    except OSError as exc:
        logger.error("document_bytes_delete_failed", error_class=type(exc).__name__)
        raise DocumentBytesNotDeleted("the upload's bytes could not be removed") from exc
