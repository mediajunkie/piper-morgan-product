"""Issue 2725: a chat turn's session id is the client's own or minted for that request.

Before: a request body with no ``session_id`` got the shared literal
``"default_session"``, a ``null`` reached the service as ``None``, and three route
guards skipped their conversation writes for the literal. Now the route mints a fresh
id for an absent, null, blank or non-string value, returns it in the response, and
treats the turn like any other.

Pinned here, at the route-call layer (the database is mocked, as in the neighbouring
1838 and 1532 route tests):
- each session-less request gets its own valid UUID, passed to the service and returned;
- a client's own id passes through unchanged;
- a signed-in session-less turn creates one conversation row the person owns;
- the three paths that save a refused turn (1807 keyless, spend stop) now save for a
  session-less signed-in request;
- an anonymous session-less request writes nothing (HOST's condition, 2026-12-19): no
  conversation row at the route, and the repository refuses to create one with no owner.
"""

from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock
from uuid import UUID, uuid4

import pytest

import web.api.routes.intent as intent_route
from services.database import repositories as repos_module
from services.database import session_factory as sf
from services.llm import account_spend_words, spend_cap
from services.llm.request_key import UserLLMKeyRequiredError
from web.api.routes.intent import process_intent

USER_ID = str(uuid4())
_ABSENT = object()

# What a client may send in place of a usable id.
SESSION_LESS = [_ABSENT, None, "", "   ", 0, 123, [], {}]
SESSION_LESS_IDS = ["absent", "null", "empty", "blank", "zero", "number", "list", "object"]


def _claims(sub):
    return SimpleNamespace(
        sub=sub, workspace_id=None, user_email="user@example.com", session_id=None
    )


def _result():
    return MagicMock(
        message="hi there",
        intent_data={},
        workflow_id=None,
        requires_clarification=False,
        clarification_type=None,
        suggestions=[],
        preferences={},
        error=None,
        error_type=None,
        async_work_started=False,
    )


def _mock_request(session_value=_ABSENT, header_key=None, message="hello there"):
    body = {"message": message}
    if session_value is not _ABSENT:
        body["session_id"] = session_value
    req = MagicMock()
    req.json = AsyncMock(return_value=body)
    req.headers = MagicMock()
    req.headers.get = MagicMock(
        side_effect=lambda name, default=None: header_key if name == "X-User-Api-Key" else default
    )
    req.cookies = {}
    req.state = SimpleNamespace()
    req.app.state.intent_service = MagicMock()
    req.app.state.intent_service.process_intent = AsyncMock(return_value=_result())
    return req


@pytest.fixture
def db_session(monkeypatch):
    """The route's fresh database session, answering "no such conversation yet"."""
    session = MagicMock()
    session.get = AsyncMock(return_value=None)
    session.add = MagicMock()
    session.commit = AsyncMock()
    cm = MagicMock()
    cm.__aenter__ = AsyncMock(return_value=session)
    cm.__aexit__ = AsyncMock(return_value=None)
    monkeypatch.setattr(sf.AsyncSessionFactory, "session_scope_fresh", lambda: cm)
    monkeypatch.setattr(sf.AsyncSessionFactory, "session_scope_no_autocommit", lambda: cm)
    return session


@pytest.fixture
def key_ok(monkeypatch):
    monkeypatch.setattr(
        intent_route, "resolve_user_llm_binding", AsyncMock(return_value={"anthropic": "sk-test"})
    )
    monkeypatch.setattr(spend_cap, "precheck_account_turn", AsyncMock(return_value=None))


@pytest.fixture
def saved_turns(monkeypatch):
    calls = []

    async def _next(self, conversation_id, is_admin=False):
        return 1

    async def _save(self, turn, is_admin=False, user_id=None):
        calls.append((turn, user_id))

    monkeypatch.setattr(repos_module.ConversationRepository, "get_next_turn_number", _next)
    monkeypatch.setattr(repos_module.ConversationRepository, "save_turn", _save)
    return calls


def _service_session_id(req):
    return req.app.state.intent_service.process_intent.await_args.kwargs["session_id"]


@pytest.mark.asyncio
@pytest.mark.parametrize("value", SESSION_LESS, ids=SESSION_LESS_IDS)
async def test_session_less_signed_in_turn_gets_its_own_id(value, db_session, key_ok):
    req = _mock_request(value)
    response = await process_intent(req, current_user=_claims(USER_ID))

    minted = _service_session_id(req)
    assert isinstance(minted, str)
    assert str(UUID(minted)) == minted  # a real UUID, never a shared word
    assert response["session_id"] == minted  # the client can keep it and continue
    # A valid id means the request context builds, which the old literal never did.
    ctx = req.app.state.intent_service.process_intent.await_args.kwargs["ctx"]
    assert ctx is not None and str(ctx.conversation_id) == minted
    # One conversation row, owned by the person who sent the turn.
    assert db_session.add.call_count == 1
    row = db_session.add.call_args.args[0]
    assert row.id == minted and row.user_id == USER_ID
    assert response["conversation_created"] is True


@pytest.mark.asyncio
@pytest.mark.parametrize("value", SESSION_LESS, ids=SESSION_LESS_IDS)
async def test_two_session_less_requests_never_share_an_id(value, db_session, key_ok):
    first, second = _mock_request(value), _mock_request(value)
    await process_intent(first, current_user=_claims(USER_ID))
    await process_intent(second, current_user=_claims(str(uuid4())))
    assert _service_session_id(first) != _service_session_id(second)


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "client_id",
    ["3f0d0b5e-5c0a-4c57-9a55-0d6f0c2f7a11", "slack-C123", " padded ", "default_session"],
)
async def test_a_clients_own_id_passes_through_unchanged(client_id, db_session, key_ok):
    """Any non-blank string is the client's id, the old literal included: it is one more
    client-chosen string, and the 1532 owner check is what keeps two people apart on it."""
    req = _mock_request(client_id)
    response = await process_intent(req, current_user=_claims(USER_ID))
    assert _service_session_id(req) == client_id
    assert response["session_id"] == client_id
    assert db_session.add.call_args.args[0].id == client_id


@pytest.mark.asyncio
@pytest.mark.parametrize("value", SESSION_LESS, ids=SESSION_LESS_IDS)
async def test_keyless_refusal_is_saved_for_a_session_less_signed_in_turn(
    value, db_session, saved_turns, monkeypatch
):
    monkeypatch.setattr(
        intent_route,
        "resolve_user_llm_binding",
        AsyncMock(side_effect=UserLLMKeyRequiredError()),
    )
    req = _mock_request(value)
    response = await process_intent(req, current_user=_claims(USER_ID))

    assert response["error_type"] == "user_key_required"
    req.app.state.intent_service.process_intent.assert_not_called()
    assert len(saved_turns) == 1
    turn, owner = saved_turns[0]
    assert owner == USER_ID
    assert turn.conversation_id == response["session_id"]
    assert str(UUID(turn.conversation_id)) == turn.conversation_id
    assert turn.user_message == "hello there"
    assert turn.assistant_response == response["message"]


@pytest.mark.asyncio
async def test_spend_stop_is_saved_for_a_session_less_signed_in_turn(
    db_session, saved_turns, monkeypatch
):
    monkeypatch.setattr(
        intent_route, "resolve_user_llm_binding", AsyncMock(return_value={"anthropic": "sk-test"})
    )
    monkeypatch.setattr(spend_cap, "precheck_account_turn", AsyncMock(return_value="account_daily"))
    monkeypatch.setattr(account_spend_words, "precheck_line", lambda kind: "Spend stop line.")
    req = _mock_request()
    response = await process_intent(req, current_user=_claims(USER_ID))

    req.app.state.intent_service.process_intent.assert_not_called()
    assert len(saved_turns) == 1
    turn, owner = saved_turns[0]
    assert owner == USER_ID
    assert turn.conversation_id == response["session_id"]
    assert turn.assistant_response == response["message"] == "Spend stop line."


@pytest.mark.asyncio
@pytest.mark.parametrize("value", SESSION_LESS, ids=SESSION_LESS_IDS)
async def test_anonymous_session_less_turn_writes_no_conversation_row(
    value, db_session, saved_turns, key_ok
):
    """HOST's condition: a minted id never leads to a save for a turn with no principal.
    The anonymous caller here carries a request key, so the turn does reach the service."""
    req = _mock_request(value, header_key="sk-byoc-key")
    response = await process_intent(req, current_user=None)

    req.app.state.intent_service.process_intent.assert_awaited_once()
    kwargs = req.app.state.intent_service.process_intent.await_args.kwargs
    assert kwargs["user_id"] is None and kwargs["ctx"] is None
    assert str(UUID(kwargs["session_id"])) == kwargs["session_id"]
    assert response["session_id"] == kwargs["session_id"]
    db_session.get.assert_not_called()
    db_session.add.assert_not_called()
    assert saved_turns == []
    assert response["conversation_created"] is False


@pytest.mark.asyncio
async def test_repository_creates_no_conversation_for_a_minted_id_without_an_owner():
    """The data-layer half of the same condition (issue 840's refusal, pinned for a
    minted id): the service's own turn save cannot create an ownerless row either."""
    session = MagicMock()
    session.get = AsyncMock(return_value=None)
    session.add = MagicMock()
    session.commit = AsyncMock()
    repo = repos_module.ConversationRepository(session)

    await repo.ensure_conversation_exists(str(uuid4()), user_id=None)

    session.add.assert_not_called()
    session.commit.assert_not_called()


def test_no_shared_default_session_literal_in_the_chat_chain():
    """The literal is gone from the route, the service, the floor helpers and the boundary
    enforcer (whose label for a check with no session is now "no-session")."""
    import inspect

    import services.ethics.boundary_enforcer_refactored as enforcer
    import services.intent.intent_service as service_module
    import services.intent_service.cold_operation_floor as cold_floor
    import services.intent_service.unrun_query_action as unrun

    for module in (intent_route, service_module, cold_floor, unrun, enforcer):
        assert "default_session" not in inspect.getsource(module), module.__name__


def test_service_entry_points_require_a_session_id():
    import inspect

    from services.intent.intent_service import IntentService

    for name in ("process_intent", "_process_intent_internal", "_handle_unknown_intent"):
        parameter = inspect.signature(getattr(IntentService, name)).parameters["session_id"]
        assert parameter.default is inspect.Parameter.empty, name
