"""Issue 2819: a document ask in chat, from a signed-in person with no key, refuses.

The six ``/api/v1/documents`` routes are deleted by this issue, and with them the
routes' own keyless refusal (issue 1807's 403). Nobody reached those routes. What a
person does reach is chat, where a document ask (summarize, analyze, compare, a
question about a document) goes through the intent route. Its gate refuses before
any handler runs, so no document handler can spend a key the person does not have.

This pins that property for document asks by name (PPM, CXO and Arch, 2026-12-29):
the refusal is the setup line, and the intent service is never called.

LAYER: the intent route's own function with the key resolver forced to "no key",
the database and repositories mocked, as in ``test_keyless_exchange_persists_1838``.
It shows the gate's order, not a served turn.
"""

from __future__ import annotations

from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock
from uuid import uuid4

import pytest

import web.api.routes.intent as intent_route
from services.database import repositories as repos_module
from services.database import session_factory as sf
from services.llm.request_key import UserLLMKeyRequiredError
from web.api.routes.intent import process_intent

pytestmark = pytest.mark.unit

USER_ID = str(uuid4())

DOCUMENT_ASKS = [
    "summarize my_notes_v2.md",
    "analyze the document I uploaded",
    "compare my two documents",
    "what does my uploaded document say about the budget?",
]


def _claims(sub):
    return SimpleNamespace(
        sub=sub, workspace_id=None, user_email="user@example.com", session_id=None
    )


def _request(session_id, message):
    req = MagicMock()
    req.json = AsyncMock(return_value={"message": message, "session_id": session_id})
    req.headers = MagicMock()
    req.headers.get = MagicMock(return_value=None)
    req.cookies = {}
    req.state = SimpleNamespace()
    req.app.state.intent_service = MagicMock()
    req.app.state.intent_service.process_intent = AsyncMock()
    return req


@pytest.fixture
def keyless(monkeypatch):
    session = MagicMock()
    session.get = AsyncMock(return_value=None)
    session.add = MagicMock()
    session.commit = AsyncMock()
    cm = MagicMock()
    cm.__aenter__ = AsyncMock(return_value=session)
    cm.__aexit__ = AsyncMock(return_value=None)
    monkeypatch.setattr(sf.AsyncSessionFactory, "session_scope_fresh", lambda: cm)
    monkeypatch.setattr(sf.AsyncSessionFactory, "session_scope_no_autocommit", lambda: cm)

    async def _next_turn(self, conversation_id, is_admin=False):
        return 1

    async def _save_turn(self, turn, is_admin=False, user_id=None):
        return None

    monkeypatch.setattr(repos_module.ConversationRepository, "get_next_turn_number", _next_turn)
    monkeypatch.setattr(repos_module.ConversationRepository, "save_turn", _save_turn)
    monkeypatch.setattr(
        intent_route,
        "resolve_user_llm_binding",
        AsyncMock(side_effect=UserLLMKeyRequiredError()),
    )


@pytest.mark.asyncio
@pytest.mark.parametrize("ask", DOCUMENT_ASKS)
async def test_a_document_ask_with_no_key_refuses_with_the_setup_line(keyless, ask):
    req = _request(str(uuid4()), ask)

    result = await process_intent(req, current_user=_claims(USER_ID))

    assert result["error_type"] == "user_key_required"
    assert result["clarification_type"] == "user_key_required"
    # The setup line: it names a key of the person's own and where to add it.
    assert "key" in result["message"]
    assert "Settings" in result["message"]
    assert result["suggestions"] == ["Add your OpenAI or Anthropic key in Settings"]
    # No handler ran: the gate answers before the intent service is reached.
    req.app.state.intent_service.process_intent.assert_not_called()
