"""Connector-binding repository (RECONNECT WS-2, #1229).

Data access for `connector_bindings` — the per-user MCP-server binding store (ADR-070 D3:
Piper stores bindings only, never raw creds). Mirrors ConnectorConfigRepository (#1199): the
caller owns the transaction (this layer flushes; the session scope commits). Anchored to
`owner_id` (ADR-071 D2); credential-free (D3 — the MCP server owns OAuth/tokens).

Read/write asymmetry is deliberate: reads degrade gracefully (a None/non-UUID owner → None,
m-40), but writes are STRICT (a binding must belong to the settled identity — `owner_id` is
NOT NULL, so a write with a None/non-UUID owner raises rather than silently no-op).

`upsert()` also enforces ADR-070 Amendment A1/A3 shape on `mcp_server_ref` for the four
managed-connector keys (#1850) — see `binding_write_guard.py` for the validator and the
reject-vs-normalize rationale.
"""

from __future__ import annotations

from typing import Optional, Union
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from services.connectors.binding_write_guard import validate_mcp_server_ref
from services.database.models import ConnectorBinding


def _as_uuid_or_none(value: Union[str, UUID, None]) -> Optional[UUID]:
    """Parse a principal (str | UUID | None) to UUID, or None if malformed (m-40 graceful)."""
    if isinstance(value, UUID):
        return value
    try:
        return UUID(value)
    except (ValueError, TypeError, AttributeError):
        return None


class ConnectorBindingRepository:
    """Data access for the `connector_bindings` table (WS-2)."""

    def __init__(self, session: AsyncSession):
        self.session = session

    async def get(
        self, owner_id: Union[str, UUID, None], connector: str
    ) -> Optional[ConnectorBinding]:
        """The (owner, connector) binding row, or None.

        A None/non-UUID owner can't match a UUID `owner_id`, so it returns None
        (graceful read boundary, not an error).
        """
        owner = _as_uuid_or_none(owner_id)
        if owner is None:
            return None
        result = await self.session.execute(
            select(ConnectorBinding).where(
                ConnectorBinding.owner_id == owner,
                ConnectorBinding.connector == connector,
            )
        )
        return result.scalar_one_or_none()

    async def upsert(
        self,
        owner_id: Union[str, UUID, None],
        connector: str,
        *,
        mcp_server_ref: Optional[str] = None,
        status: Optional[str] = None,
        capability_profile: Optional[dict] = None,
        is_native_legacy: Optional[bool] = None,
        external_account_id: Optional[str] = None,
    ) -> ConnectorBinding:
        """Insert the (owner, connector) binding, or update its fields in place.

        Issue 2457: ``external_account_id`` is written WITH every status write through
        here, the way ``status_reason`` is cleared: a (re)bind stores the id of the
        account just connected (None when it could not be read, so an old id never
        survives onto a new connection), and an unbind clears it.

        Idempotent by unique(owner_id, connector). The caller owns the transaction (flush here;
        commit via the session scope). Raises ValueError on a None/non-UUID owner — a binding
        MUST belong to the settled identity (`owner_id` NOT NULL, ADR-071 D2). Only the fields
        passed (non-None) are updated; omitted fields keep their existing/default value. Stores
        NO credential material (D3 — the MCP server owns OAuth/tokens).
        """
        owner = _as_uuid_or_none(owner_id)
        if owner is None:
            raise ValueError("connector binding requires a valid owner_id (UUID)")
        if mcp_server_ref is not None:
            # ADR-070 Amendment A1/A3 (#1850): validate BEFORE any row is created
            # or mutated, so a rejected write never adds a half-written row or
            # touches an existing one (checked ahead of self.get()/session.add()
            # deliberately — not just ahead of the assignment below).
            validate_mcp_server_ref(connector, mcp_server_ref)
        row = await self.get(owner, connector)
        if row is None:
            row = ConnectorBinding(owner_id=owner, connector=connector)
            self.session.add(row)
        if mcp_server_ref is not None:
            row.mcp_server_ref = mcp_server_ref
        if status is not None:
            row.status = status
            # #2342: a status write through upsert is a (re)bind or an unbind; either
            # way the old reason no longer describes the row.
            row.status_reason = None
            # Issue 2457: and the outside account is the one this write names, or none.
            # Any other status written through here leaves it as it was.
            if status == "bound":
                row.external_account_id = (external_account_id or "").strip() or None
            elif status == "unbound":
                row.external_account_id = None
        if capability_profile is not None:
            row.capability_profile = dict(capability_profile)
        if is_native_legacy is not None:
            row.is_native_legacy = is_native_legacy
        await self.session.flush()
        return row

    async def set_status(
        self,
        owner_id: Union[str, UUID, None],
        connector: str,
        status: str,
        *,
        reason: Optional[str] = None,
    ) -> Optional[ConnectorBinding]:
        """Update just the binding's status (bound/unbound/unreachable/stale). Returns the row,
        or None if no binding exists for (owner, connector) — status is a no-op without a binding
        (you can't be 'bound' before connect() creates the row).

        #2342: ``reason`` is written with the status every time, so a status change
        without a reason clears the stored one (``status_reason`` never outlives the
        state it explained).
        """
        owner = _as_uuid_or_none(owner_id)
        if owner is None:
            return None
        row = await self.get(owner, connector)
        if row is None:
            return None
        row.status = status
        row.status_reason = reason
        if status == "unbound":
            # Issue 2457: cleared in the same write that takes the binding UNBOUND, so
            # a disconnected account no longer holds the outside account.
            row.external_account_id = None
        await self.session.flush()
        return row

    async def other_owners_holding(
        self,
        connector: str,
        external_account_id: Optional[str],
        *,
        excluding_owner: Union[str, UUID, None],
    ) -> list:
        """Issue 2457: owner ids of OTHER accounts whose ``connector`` binding is to the
        same outside account and is BOUND or STALE. Empty for an unknown id (None or
        blank): unknown never matches and never blocks.

        STALE counts (Arch 2026-12-03): a Disconnect on a stale account still revokes
        the whole grant at the provider, which would end a second account's access.
        UNBOUND never counts. Whether each holder still has a grant stored is the
        caller's check (this table holds no credential)."""
        wanted = (external_account_id or "").strip()
        if not wanted:
            return []
        excluded = _as_uuid_or_none(excluding_owner)
        result = await self.session.execute(
            select(ConnectorBinding.owner_id).where(
                ConnectorBinding.connector == connector,
                ConnectorBinding.external_account_id == wanted,
                ConnectorBinding.status.in_(("bound", "stale")),
            )
        )
        return [row[0] for row in result.all() if row[0] != excluded]

    async def shared_external_account_count(self, connector: str) -> int:
        """Issue 2457 (Arch 2026-12-03, mail 01M8ZJF0HA): how many outside accounts are
        held by TWO OR MORE owners whose ``connector`` binding is BOUND or STALE, right
        now. A number only: no id, owner or login leaves this method. A binding with
        no stored id, or one that is UNBOUND, never counts."""
        result = await self.session.execute(
            select(ConnectorBinding.external_account_id)
            .where(
                ConnectorBinding.connector == connector,
                ConnectorBinding.external_account_id.is_not(None),
                ConnectorBinding.external_account_id != "",
                ConnectorBinding.status.in_(("bound", "stale")),
            )
            .group_by(ConnectorBinding.external_account_id)
            .having(func.count(func.distinct(ConnectorBinding.owner_id)) >= 2)
        )
        return len(result.all())

    async def fill_external_account_id(
        self, owner_id: Union[str, UUID, None], connector: str, external_account_id: str
    ) -> bool:
        """Issue 2457, the background fill: store the outside account's id on a BOUND
        binding that has none. True when it wrote. It never overwrites a stored id and
        never touches a binding that is not BOUND (the fill only fills)."""
        wanted = (external_account_id or "").strip()
        owner = _as_uuid_or_none(owner_id)
        if not wanted or owner is None:
            return False
        row = await self.get(owner, connector)
        if row is None or row.status != "bound" or row.external_account_id:
            return False
        row.external_account_id = wanted
        await self.session.flush()
        return True
