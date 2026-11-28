"""Issue 2469, Arch's condition 2 on the LIVE path (mail 01M8J237E6, items 4a and 4b).

Once ``update_issue`` is live, the router picks the action. In two screened turns it
picks the right action and leaves out what the write needs:

(a) "change the status of issue #108 … to Done": no ``state`` arg from either model.
    The person meets today's clarify-first close question, and nothing is written.
(b) "change its title to Fix login" with no shown or created issue: gpt-4o-mini gives
    ``update_issue`` with a title and no number. The person meets the "not sure"
    statement (and the number ask if the handler is reached), and nothing is written.

"Nothing to write without a confirmed value and a gated number" has to hold on the
live path, not only through the handler. So each test goes through the real
``consult_inversion_live`` with ``UPDATE_ISSUE`` in the live set and the router stubbed
to the decision the screen recorded, then the entry's real write ask, then the real
handler. The allowlist name and the entry's key are on main (the flip commit); the
token is set only by the fixture, as it is set only by xian's hand on the host.

Layer: the consult, the write ask and the handler. Not the router's model (stubbed to
the screened decision), not GitHub (the write seam is a mock that must not be awaited).
"""

from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

import pytest

from services.intent_service import inversion_live, workflow_dispatcher
from services.intent_service.inversion_router import RoutingDecision
from services.intent_service.workflow_dispatcher import get_action_workflows
from services.intent_service.workflow_entries import register_default_workflows
from services.intent_service.write_confirm_words import (
    NOT_SURE_STATEMENT,
    WRITE_ASK_BOUND_KEY,
    WriteAskRequest,
    resolve_write_ask,
)
from tests.unit.services.intent_service.test_floor_category_write_2219 import (  # noqa: F401
    _USER,
    _service,
    boundary,
)
from tests.unit.services.intent_service.test_write_ask_binding_2304 import ROUTER

STATUS_ASK = "change the status of issue #108 in acme/web to Done"
NO_REFERENT_ASK = "change its title to Fix login"


@pytest.fixture
def update_issue_live(monkeypatch):
    """The live set for this test: the UPDATE_ISSUE token (the allowlist name and the
    entry's key are on main since the flip commit)."""
    register_default_workflows()
    monkeypatch.setenv(inversion_live.LIVE_CATEGORIES_ENV, "UPDATE_ISSUE")
    return get_action_workflows()["update_issue"]


def _router_says(monkeypatch, args):
    from services.intent_service import inversion_router

    async def _route(message, session_state=None, **kwargs):
        return RoutingDecision(
            outcome="operation", operation="update_issue", confidence=0.95, args=dict(args)
        )

    monkeypatch.setattr(inversion_router, "route", _route)


async def _live_turn(monkeypatch, entry, message, args, sid):
    """The consult, then the entry's write ask, then (when the ask arms nothing) the
    handler. Returns (intent, ask, handler result or None, the write mock)."""
    _router_says(monkeypatch, args)
    intent = await inversion_live.consult_inversion_live(
        message,
        session_id=None,
        user_id=None,
        intent_service=SimpleNamespace(intent_classifier=None),
    )
    assert intent is not None and intent.action == "update_issue", "the turn did not route live"
    assert intent.context["inversion_args"] == args
    intent.context = {**intent.context, "original_message": message, "user_id": _USER}
    service = _service(action="update_issue")
    wrote = AsyncMock()
    with (
        patch(f"{ROUTER}.initialize", new=AsyncMock()),
        patch(f"{ROUTER}.is_available", new=AsyncMock(return_value=True)),
        patch(f"{ROUTER}.update_issue", new=wrote),
    ):
        ask = await resolve_write_ask(
            entry,
            WriteAskRequest(
                intent=intent,
                message=message,
                intent_service=service,
                principal=_USER,
                session_id=sid,
                user_id=_USER,
            ),
        )
        result = None
        if ask.words is None:
            result = await service._handle_update_issue(intent, "wf-2469-live", sid, _USER)
    return intent, ask, result, wrote


@pytest.mark.asyncio
async def test_the_token_is_what_makes_the_turn_live(monkeypatch):
    """Without UPDATE_ISSUE in the live set the same decision does not route: the code
    being on main changes nothing until the token is set. (QUERY, the op's category,
    is not the token and is not set here either.)"""
    register_default_workflows()
    monkeypatch.delenv(inversion_live.LIVE_CATEGORIES_ENV, raising=False)
    _router_says(monkeypatch, {"issue_number": "108"})
    out = await inversion_live.consult_inversion_live(
        STATUS_ASK,
        session_id=None,
        user_id=None,
        intent_service=SimpleNamespace(intent_classifier=None),
    )
    assert out is None


def test_the_entry_declares_its_own_key_and_the_gate_mirrors_the_token():
    import sys
    from pathlib import Path

    register_default_workflows()
    entry = get_action_workflows()["update_issue"]
    assert entry.flip_write_allowlist_key == "update_issue"
    assert "update_issue" in workflow_dispatcher.FLIP_WRITE_ALLOWLIST
    assert workflow_dispatcher.flip_write_allowed(entry)
    sys.path.insert(0, str(Path(__file__).resolve().parents[4] / "scripts"))
    import inversion_phase3_deletion_gate as gate

    assert "UPDATE_ISSUE" in gate.CURRENT_LIVE_CATEGORIES


@pytest.mark.asyncio
async def test_a_status_change_with_no_state_arg_gets_the_close_question_and_writes_nothing(
    monkeypatch, update_issue_live, boundary
):
    """4a. Both router models gave this phrasing no ``state`` (screen, 2026-11-28)."""
    intent, ask, result, wrote = await _live_turn(
        monkeypatch, update_issue_live, STATUS_ASK, {"issue_number": "108"}, "s-2469-live-a"
    )
    wrote.assert_not_awaited()
    assert ask.words is None, "no field was named, so no change question may be armed"
    assert WRITE_ASK_BOUND_KEY not in intent.context
    assert result is not None and result.requires_clarification is True
    assert "#108" in result.message and "close" in result.message.lower()


@pytest.mark.asyncio
async def test_a_title_with_no_issue_to_put_it_on_is_refused_and_writes_nothing(
    monkeypatch, update_issue_live, boundary
):
    """4b. gpt-4o-mini routed this, stateless, with a title and no number."""
    intent, ask, result, wrote = await _live_turn(
        monkeypatch, update_issue_live, NO_REFERENT_ASK, {"title": "Fix login"}, "s-2469-live-b"
    )
    wrote.assert_not_awaited()
    assert ask.words is None and ask.reply == NOT_SURE_STATEMENT
    assert WRITE_ASK_BOUND_KEY not in intent.context
    # Reached anyway, the handler's own gate refuses: an ask for the number, no write.
    assert result is not None and result.success is False
    assert result.requires_clarification is True
    assert result.clarification_type == "issue_number_required"
