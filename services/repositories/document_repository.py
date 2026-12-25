"""Repository for knowledge-base documents (ADR-071 P2, #1238).

Owner-anchoring for the ChromaDB doc store: the `documents` table is the
canonical relational row each ChromaDB document needs (the store itself is
ChromaDB-only). This repo upserts a row per ingested document and answers the
read-authorization question — which documents a principal may read — as a set of
`chromadb_base_id`s the caller intersects with ChromaDB query results (the
`is_global_pm_domain` marker lives on the row, not in ChromaDB metadata — Arch
ruling 2026-06-16).
"""

from __future__ import annotations

import os
from typing import List, Optional, Set, Union
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from services.database.models import DocumentDB, User


def _as_uuid_or_none(value: Union[str, UUID, None]) -> Optional[UUID]:
    """Parse a principal (str | UUID | None) to UUID, or None if malformed.

    #1252 P7 / ADR-071: the principal is a users.id UUID, but a non-UUID legacy
    identifier must NOT raise — it simply can't match a UUID owner_id, so the
    caller treats None as "no owner match" (→ global-only reads). Graceful
    boundary guard, not the D5 degradation ternary.
    """
    if isinstance(value, UUID):
        return value
    try:
        return UUID(value)
    except (ValueError, TypeError, AttributeError):
        return None


async def resolve_pm_owner_id(session: AsyncSession) -> Optional[UUID]:
    """Resolve the configured PM's users.id — the doc-store owner for CLI ingest + backfill.

    Resolution order (#1260, ADR-071 D7 prerequisite — replaces the old hardcoded
    ``username == 'xian'`` literal with server-owned config, ADR-066 D7):
      1. env ``PIPER_PM_USER_ID`` (explicit override), if a valid UUID
      2. the user named by ``PiperConfigLoader.load_pm_identity_config()`` (the
         "PM Identity" section of ``PIPER.user.md`` — single-tenant shape today;
         ADR-071 D7 names the evolution to a tenant principal, same config seam)
      3. None — graceful. ``owner_id`` is provenance; reads still work via
         ``is_global_pm_domain``, so an unresolved PM never breaks readability.
    """
    override = os.environ.get("PIPER_PM_USER_ID")
    parsed = _as_uuid_or_none(override) if override else None
    if parsed is not None:
        return parsed

    from services.configuration.piper_config_loader import piper_config_loader

    username = piper_config_loader.load_pm_identity_config()
    if not username:
        return None
    result = await session.execute(select(User.id).where(User.username == username))
    return _as_uuid_or_none(result.scalar_one_or_none())


class DocumentOwnedByAnotherError(ValueError):
    """Issue 2465: an upsert named a base id whose anchor row another owner holds."""


class DocumentRepository:
    """Data access for the `documents` anchor table (#1238)."""

    def __init__(self, session: AsyncSession):
        self.session = session

    async def upsert_document(
        self,
        chromadb_base_id: str,
        owner_id: Union[str, UUID, None] = None,
        is_global_pm_domain: bool = False,
        title: Optional[str] = None,
        source: Optional[str] = None,
    ) -> DocumentDB:
        """Insert a document row, or update it in place if the base_id exists.

        Idempotent by ``chromadb_base_id`` (safe for re-ingest + backfill re-runs).
        Caller owns the transaction (flush here; commit via session_scope()).
        """
        owner_uuid = _as_uuid_or_none(owner_id)
        if owner_uuid is None:
            # 2009: documents.owner_id is NOT NULL (tier A scoping column). Say so
            # here rather than at flush; the ingest anchor logs it and leaves the
            # doc unanchored (fail-safe, invisible to scoped reads).
            raise ValueError(
                f"documents.owner_id is NOT NULL (2009): no resolvable owner for "
                f"{chromadb_base_id!r} (got {owner_id!r})"
            )
        row = await self.get_by_base_id(chromadb_base_id)
        if row is None:
            # Issue 2813: a row written by base id alone is an operator ingest's. (D3b
            # will index an upload through its own row, which already has a kind.)
            row = DocumentDB(chromadb_base_id=chromadb_base_id, source_kind="operator")
            self.session.add(row)
        elif row.owner_id is not None and _as_uuid_or_none(row.owner_id) != owner_uuid:
            # Issue 2465 (Arch, 2026-12-04): the row is one per base id, and the base id
            # is 32 bits of the file's content. Without this, a second person ingesting
            # the same file (or one whose base id collides) took the anchor: the first
            # person lost their document and the second read its chunks. Refuse. The
            # ingest anchor logs it and leaves the new ingest unanchored, so it is
            # invisible to scoped reads (the 2009 fail-safe). The message names no owner.
            raise DocumentOwnedByAnotherError(
                f"documents row for {chromadb_base_id!r} belongs to another owner; "
                "not reassigned (2465)"
            )
        row.owner_id = owner_uuid
        row.is_global_pm_domain = bool(is_global_pm_domain)
        if title is not None:
            row.title = title
        if source is not None:
            row.source = source
        await self.session.flush()
        return row

    async def get_by_base_id(self, chromadb_base_id: str) -> Optional[DocumentDB]:
        result = await self.session.execute(
            select(DocumentDB).where(DocumentDB.chromadb_base_id == chromadb_base_id)
        )
        return result.scalar_one_or_none()

    async def get_readable_base_ids(self, principal_owner_id: Union[str, UUID, None]) -> Set[str]:
        """Return the set of chromadb_base_ids the principal may read.

        Readable = ``is_global_pm_domain`` is true (D1 exemption — preserves
        PM-domain shared-reasoning-context reads) OR ``owner_id == principal``.
        A None/non-UUID principal sees global-only (m-40 graceful — a non-UUID
        can't match a UUID owner). The caller intersects this set with ChromaDB
        query results.
        """
        principal = _as_uuid_or_none(principal_owner_id)
        # Issue 2813: only a row in the index has a base id. Rows for uploads and saved
        # outputs that are not indexed are not this reader's.
        stmt = select(DocumentDB.chromadb_base_id).where(DocumentDB.chromadb_base_id.isnot(None))
        if principal is None:
            stmt = stmt.where(DocumentDB.is_global_pm_domain.is_(True))
        else:
            stmt = stmt.where(
                (DocumentDB.is_global_pm_domain.is_(True)) | (DocumentDB.owner_id == principal)
            )
        result = await self.session.execute(stmt)
        return {base_id for base_id in result.scalars().all() if base_id}

    async def list_for_owner(self, principal_owner_id: Union[str, UUID, None]) -> List[DocumentDB]:
        """The principal's OWN documents (owner == principal), newest-first.

        For the personal Radar surface (#1238 "the user's documents") — owner-scoped,
        intentionally NOT including is_global_pm_domain docs (those are shared
        reasoning-context for the reads, not personal-radar items; a user's Radar shows
        their own docs, not the global PM knowledge base). None/non-UUID principal → []
        (m-40 graceful — a non-UUID can't own anything).

        Issue 2813: indexed rows only, which is what this returned before every upload
        and saved output had a row. Whether Radar should show those is a later product
        decision (Arch, CXO, PPM, 2026-12-24), not a side effect of the record.
        """
        principal = _as_uuid_or_none(principal_owner_id)
        if principal is None:
            return []
        result = await self.session.execute(
            select(DocumentDB)
            .where(DocumentDB.owner_id == principal)
            .where(DocumentDB.chromadb_base_id.isnot(None))
            .order_by(DocumentDB.updated_at.desc())
        )
        return list(result.scalars().all())

    # --- issue 2814: the record of an upload and of a saved output -------------------
    # Each adds to the caller's session and flushes; the caller commits, so the record
    # and the row it records are written together or not at all.

    async def record_upload(
        self,
        uploaded_file_id: str,
        owner_id: Union[str, UUID, None],
        content_sha256: Optional[str] = None,
    ) -> DocumentDB:
        """The ``documents`` row of a new upload. Never global, never indexed here."""
        owner_uuid = _as_uuid_or_none(owner_id)
        if owner_uuid is None:
            raise ValueError("documents.owner_id is NOT NULL: an upload's owner is not a user id")
        row = DocumentDB(
            owner_id=owner_uuid,
            is_global_pm_domain=False,
            source_kind="uploaded",
            uploaded_file_id=uploaded_file_id,
            content_sha256=content_sha256,
        )
        self.session.add(row)
        await self.session.flush()
        return row

    async def record_saved_output(
        self, artifact_id: str, owner_id: Union[str, UUID, None]
    ) -> DocumentDB:
        """The ``documents`` row of a new saved output. Never global, never indexed here."""
        owner_uuid = _as_uuid_or_none(owner_id)
        if owner_uuid is None:
            raise ValueError(
                "documents.owner_id is NOT NULL: a saved output's owner is not a user id"
            )
        row = DocumentDB(
            owner_id=owner_uuid,
            is_global_pm_domain=False,
            source_kind="generated",
            artifact_id=artifact_id,
        )
        self.session.add(row)
        await self.session.flush()
        return row

    async def delete_for_upload(
        self, uploaded_file_id: str, owner_id: Union[str, UUID, None]
    ) -> Optional[str]:
        """Delete an upload's record before the upload itself (the link is RESTRICT).

        ``owner_id`` is the upload's own owner, which the caller has in hand: the record
        is found by its link and its owner together. Returns the row's index base id, or
        None when it has none or there is no row.
        """
        return await self._delete_linked(DocumentDB.uploaded_file_id == uploaded_file_id, owner_id)

    async def delete_for_saved_output(
        self, artifact_id: str, owner_id: Union[str, UUID, None]
    ) -> Optional[str]:
        """Delete a saved output's record before the saved output itself. ``owner_id`` is
        the saved output's own owner."""
        return await self._delete_linked(DocumentDB.artifact_id == artifact_id, owner_id)

    async def count_holding_base_id(self, chromadb_base_id: str) -> int:
        """How many rows hold this base id, whoever owns them (issue 2816).

        Asked after a row's delete is flushed, so the answer is "how many others". Not
        owner-scoped on purpose: a row of anyone's that holds the base id keeps the chunks.
        """
        result = await self.session.execute(
            select(func.count())
            .select_from(DocumentDB)
            .where(DocumentDB.chromadb_base_id == chromadb_base_id)
        )
        return int(result.scalar_one())

    async def _delete_linked(self, link, owner_id: Union[str, UUID, None]) -> Optional[str]:
        owner_uuid = _as_uuid_or_none(owner_id)
        if owner_uuid is None:
            return None  # an owner that is not a user's id cannot own a record
        row = (
            await self.session.execute(
                select(DocumentDB).where(DocumentDB.owner_id == owner_uuid).where(link)
            )
        ).scalar_one_or_none()
        if row is None:
            return None
        base_id = row.chromadb_base_id
        await self.session.delete(row)
        await self.session.flush()
        return base_id
