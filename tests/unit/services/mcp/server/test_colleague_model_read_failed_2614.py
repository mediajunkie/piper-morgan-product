"""2614: the MCP colleague model reports a failed read as failed, never as empty.

Arch's shape (issue comment, 12-10): match ``_profile_payload``'s field-level contract. A failed
confirmed-preferences read gives ``verified: null`` with ``verified_status: "read_failed"`` and no
note; a failed priorities read (the call raises, or returns with ``preferences_read_failed``) gives
``priorities: null`` with ``priorities_status: "read_failed"``. "nothing confirmed yet" only after a
read that succeeded and found nothing. The rule: fail-closed for decisions, fail-visible for reports.

LAYER: the resource function ``_read_colleague_model`` called directly, with the caller and both
reads stubbed (the 2218 pattern). ``test_resources_unit2.py`` keeps the MCP round trip.
"""

from __future__ import annotations

import json
import uuid

import pytest

import services.intent_service.collaboration_gate as collaboration_gate
from services.mcp.server import resources
from services.user_context_service import UserContext, user_context_service

CALLER = uuid.UUID("dddddddd-dddd-dddd-dddd-dddddddddddd")
CONFIRMED = {
    "verified_inferences": {
        "reminder_clear_verb:done": {
            "value": "complete",
            "verified_at": "2026-09-01T00:00:00+00:00",
        }
    }
}


def _stub(monkeypatch, *, prefs=None, prefs_error=None, ctx=None, ctx_error=None):
    async def _load_preferences(user_id):
        if prefs_error:
            raise prefs_error
        return prefs if prefs is not None else {}

    async def _get_user_context(session_id=None, user_id=None):
        if ctx_error:
            raise ctx_error
        return ctx if ctx is not None else UserContext(user_id=CALLER, priorities=["ship it"])

    monkeypatch.setattr(collaboration_gate, "_load_preferences", _load_preferences)
    monkeypatch.setattr(user_context_service, "get_user_context", _get_user_context)
    monkeypatch.setattr(resources, "current_user_id", lambda: str(CALLER))


async def _payload() -> dict:
    return json.loads(await resources._read_colleague_model())


@pytest.mark.asyncio
async def test_a_failed_preferences_read_reads_as_failed_not_empty(monkeypatch):
    _stub(monkeypatch, prefs_error=RuntimeError("storage down"))
    p = await _payload()
    assert p["verified"] is None
    assert p["verified_status"] == "read_failed"
    assert "note" not in p  # "nothing confirmed yet" would be false
    assert p["priorities"] == ["ship it"] and "priorities_status" not in p


@pytest.mark.asyncio
async def test_a_raising_priorities_read_reads_as_failed_not_empty(monkeypatch):
    _stub(monkeypatch, prefs=CONFIRMED, ctx_error=RuntimeError("context down"))
    p = await _payload()
    assert p["priorities"] is None
    assert p["priorities_status"] == "read_failed"
    assert p["verified"][0]["key"] == "reminder_clear_verb:done"


@pytest.mark.asyncio
async def test_a_context_flagged_preferences_read_failed_withholds_its_priorities(monkeypatch):
    """The service returns its fallback with the flag set instead of raising; its priorities
    are not the person's and must not pass through as real."""
    ctx = UserContext(user_id=CALLER, priorities=["config priority"], preferences_read_failed=True)
    _stub(monkeypatch, prefs=CONFIRMED, ctx=ctx)
    p = await _payload()
    assert p["priorities"] is None
    assert p["priorities_status"] == "read_failed"


@pytest.mark.asyncio
async def test_an_empty_successful_read_still_says_nothing_confirmed_yet(monkeypatch):
    _stub(monkeypatch, prefs={})
    p = await _payload()
    assert p["verified"] == []
    assert p["note"] == "nothing confirmed yet"
    assert "verified_status" not in p and "priorities_status" not in p
