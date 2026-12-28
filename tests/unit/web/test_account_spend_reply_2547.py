"""Issue 2547: what a person reads when their spending limit stops Piper.

LAYER: (1) the words module, plain calls; (2) ``IntentService.process_intent``'s real
tail (where code-placed lines are appended and the turn is stored), with the turn's
own work replaced by a stand-in that can mark a refusal; (3) the chat route function
with a stand-in service and a stand-in for the account's stored row; (4) one document
route's error mapping. No served turn, no browser, no model.
DENOMINATOR: the six refusal lines and the warning, word for word; which form is
chosen (a call was sent first, none was, a warning, nothing); the stored turn holds
what the person saw; the check before the turn (at the limit, count unreadable, under
the limit, nobody signed in); the turn's persistence; the document route's line.
"""

from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, patch
from uuid import uuid4

import pytest

import web.api.routes.intent as intent_route
from services.database import repositories as repos_module
from services.database import session_factory as sf
from services.llm import account_spend_words as words
from services.llm import request_key as rk
from services.llm import spend_cap as sc
from tests.unit.services.llm.test_account_spend_cap_2547 import ACCOUNT, MODEL, FakeStore

USER_ID = str(uuid4())

# CXO's words, copied from mails 01M95X4Q36 and 01M98GFH7N. A change here is a change
# to what a person reads and goes back to CXO.
CAP_FIRST = (
    "I've stopped for now: this would take you past your spending limit for today. "
    "Nothing was sent. You can change the limit in Settings, under Spending limit."
)
CAP_PART_WAY = (
    "I stopped part way: the rest would take you past your spending limit for today. "
    "What's above is as far as I got. You can change the limit in Settings, under Spending limit."
)
CAP_AFTER_HANDLER = (
    "I couldn't use a model for the rest of this: it would take you past your spending "
    "limit for today. What's above was done without one. You can change the limit in "
    "Settings, under Spending limit."
)
UNREADABLE_FIRST = (
    "I couldn't check your spending count just now, so I haven't made this request. "
    "Nothing was sent. Please try again in a little while."
)
UNREADABLE_PART_WAY = (
    "I stopped part way because I couldn't check your spending count. "
    "What's above is as far as I got. Please try again in a little while."
)
WARNING_83 = "You've used about 83% of your spending limit for today."


@pytest.fixture
def store(monkeypatch):
    fake = FakeStore()
    monkeypatch.setattr(sc, "_account_store", lambda: fake)
    sc._account_reserved.clear()
    sc._account_unrecorded.clear()
    yield fake
    sc._account_reserved.clear()
    sc._account_unrecorded.clear()


def bound(account=ACCOUNT):
    return rk.request_api_key({"anthropic": "person-key"}, account_id=account)


# --- (1) the words ------------------------------------------------------------------


def test_the_lines_are_cxos_word_for_word():
    assert words.refusal_line("cap", "first") == CAP_FIRST
    assert words.refusal_line("cap", "part_way") == CAP_PART_WAY
    assert words.refusal_line("cap", "after_handler") == CAP_AFTER_HANDLER
    assert words.refusal_line("unreadable", "first") == UNREADABLE_FIRST
    assert words.refusal_line("unreadable", "part_way") == UNREADABLE_PART_WAY
    assert words.warning_line(83) == WARNING_83


def test_no_line_promises_more_than_the_count_is():
    """CXO's served bar: none says "never over", "exact" or "your bill", and only the
    forms where nothing ran say nothing was sent."""
    every = [
        words.refusal_line(kind, form)
        for kind in ("cap", "unreadable")
        for form in ("first", "part_way", "after_handler")
    ] + [words.warning_line(80)]
    for line in every:
        low = line.lower()
        assert "never" not in low and "exact" not in low and "bill" not in low, line
    for kind in ("cap", "unreadable"):
        assert "Nothing was sent" in words.refusal_line(kind, "first")
        for form in ("part_way", "after_handler"):
            assert "Nothing was sent" not in words.refusal_line(kind, form)


@pytest.mark.asyncio
async def test_the_form_is_chosen_from_what_the_turn_did(store):
    assert words.spend_lines_for_turn() == []  # nothing bound
    with bound():
        assert words.spend_lines_for_turn() == []  # nothing happened
    store.counted = 10.0
    with bound():  # the turn's first model call is refused
        with pytest.raises(sc.AccountSpendCapReached):
            await sc.reserve_account_call(MODEL, 3000, 500)
        assert words.spend_lines_for_turn() == [CAP_AFTER_HANDLER]
    store.counted, store.cap = 0.0, 0.02
    with bound():  # one call sent, the next refused
        r = await sc.reserve_account_call(MODEL, 300, 50)
        await sc.settle_account_call(r, None)
        store.counted = 0.02
        with pytest.raises(sc.AccountSpendCapReached):
            await sc.reserve_account_call(MODEL, 300, 50)
        assert words.spend_lines_for_turn() == [CAP_PART_WAY]
    store.counted, store.cap, store.fail_read = 0.0, 10.0, True
    with bound():
        with pytest.raises(sc.AccountSpendUnreadable):
            await sc.reserve_account_call(MODEL, 300, 50)
        assert words.spend_lines_for_turn() == [words.refusal_line("unreadable", "after_handler")]
    store.fail_read, store.crossed = False, 83
    with bound():
        r = await sc.reserve_account_call(MODEL, 300, 50)
        await sc.settle_account_call(r, {"input_tokens": 10, "output_tokens": 1})
        assert words.spend_lines_for_turn() == [WARNING_83]


# --- (2) the reply's tail in process_intent -------------------------------------------


async def _turn(during, message="I've added 'Renew parking permit' to your list."):
    """Run ``process_intent``'s real tail around a stand-in for the turn's own work."""
    import services.configuration.personalization_service as ps
    from services.intent.intent_service import IntentService
    from services.intent_service import conversation_context as cc

    svc = IntentService.__new__(IntentService)
    svc.conversation_manager = None
    svc.logger = MagicMock()

    async def internal(**kw):
        await during()
        return SimpleNamespace(
            success=True,
            message=message,
            intent_data={"category": "execution", "action": "create_todo"},
            requires_clarification=False,
            error=None,
            error_type=None,
        )

    svc._process_intent_internal = internal
    svc._observe_action_verb = MagicMock()
    svc._record_session_activity = AsyncMock()
    svc._save_conversation_turn = AsyncMock()
    fake_ps = SimpleNamespace(maybe_consume_first_response_notice=AsyncMock(return_value=None))
    sid = "sess-2547-" + uuid4().hex[:8]
    with (
        patch(
            "services.intent_service.todo_handlers.TodoIntentHandlers.get_due_reminder_rows",
            AsyncMock(return_value=[]),
        ),
        patch.object(ps, "personalization_service", fake_ps),
    ):
        result = await svc.process_intent("add a todo", session_id=sid, user_id=ACCOUNT)
    kw = svc._save_conversation_turn.call_args.kwargs
    in_memory = cc.get_or_create_context(kw["session_id"], user_id=kw["user_id"]).turns[-1]
    return result.message, kw["assistant_response"], in_memory.response


@pytest.mark.asyncio
async def test_a_first_call_refusal_after_a_handler_replied_appends_and_never_replaces(store):
    store.counted = 9.999  # under the limit, but the next call's estimate doesn't fit

    async def router_refused_then_a_handler_acted():
        try:
            await sc.reserve_account_call(MODEL, 3000, 500)
        except sc.SpendCapReached:
            pass  # the reply paths swallow it and fall through to the legacy chain

    with bound():
        shown, stored, in_memory = await _turn(router_refused_then_a_handler_acted)
    assert shown == "I've added 'Renew parking permit' to your list.\n\n" + CAP_AFTER_HANDLER
    assert stored == in_memory == shown


@pytest.mark.asyncio
async def test_a_refusal_after_a_sent_call_appends_the_part_way_form(store):
    store.cap = 0.02

    async def one_piece_then_refused():
        r = await sc.reserve_account_call(MODEL, 300, 50)
        await sc.settle_account_call(r, None)
        store.counted = 0.02
        try:
            await sc.reserve_account_call(MODEL, 300, 50)
        except sc.SpendCapReached:
            pass

    with bound():
        shown, stored, _ = await _turn(one_piece_then_refused, message="Section 1 covers the tide.")
    assert shown == "Section 1 covers the tide.\n\n" + CAP_PART_WAY == stored


@pytest.mark.asyncio
async def test_the_80_percent_line_is_appended_once_to_the_reply_that_crossed_it(store):
    async def a_call_that_crosses():
        store.crossed = 83
        r = await sc.reserve_account_call(MODEL, 300, 50)
        await sc.settle_account_call(r, {"input_tokens": 10, "output_tokens": 1})
        store.crossed = None

    async def a_later_call():
        r = await sc.reserve_account_call(MODEL, 300, 50)
        await sc.settle_account_call(r, {"input_tokens": 10, "output_tokens": 1})

    with bound():
        shown, stored, _ = await _turn(a_call_that_crosses, message="Done.")
    assert shown == "Done.\n\n" + WARNING_83 == stored
    with bound():
        shown, _, _ = await _turn(a_later_call, message="Done.")
    assert shown == "Done."


@pytest.mark.asyncio
async def test_a_turn_with_no_refusal_and_no_warning_is_unchanged(store):
    async def nothing():
        return None

    with bound():
        shown, stored, _ = await _turn(nothing, message="Here you go.")
    assert shown == stored == "Here you go."


@pytest.mark.asyncio
async def test_a_refused_turn_where_nothing_replied_gets_the_first_form_whole(store):
    """CXO (mail 01M98HWGWR): with no reply there is no "above", so nothing is appended;
    the whole reply is the first form, once."""
    store.counted = 9.999

    async def refused_and_nothing_replied():
        try:
            await sc.reserve_account_call(MODEL, 3000, 500)
        except sc.SpendCapReached:
            pass

    with bound():
        shown, stored, in_memory = await _turn(refused_and_nothing_replied, message="")
    assert shown == stored == in_memory == CAP_FIRST


@pytest.mark.asyncio
async def test_an_empty_reply_after_a_sent_call_gets_the_no_answer_line(store):
    store.cap = 0.02

    async def one_call_then_refused():
        r = await sc.reserve_account_call(MODEL, 300, 50)
        await sc.settle_account_call(r, None)
        store.counted = 0.02
        with pytest.raises(sc.AccountSpendCapReached):
            await sc.reserve_account_call(MODEL, 300, 50)

    with bound():
        shown, stored, _ = await _turn(one_call_then_refused, message="")
    assert shown == stored == NO_ANSWER


NO_ANSWER = (
    "I stopped part way: the rest would take you past your spending limit for today, so I "
    "don't have an answer to give you. You can change the limit in Settings, under "
    "Spending limit."
)


async def _turn_that_raises(during, error):
    """``process_intent``'s real wrapper and tail around a turn whose own work RAISES."""
    import services.configuration.personalization_service as ps
    from services.intent.intent_service import IntentService
    from services.intent_service import conversation_context as cc

    svc = IntentService.__new__(IntentService)
    svc.conversation_manager = None
    svc.logger = MagicMock()

    async def internal(**kw):
        await during()
        raise error

    svc._process_intent_internal = internal
    svc._observe_action_verb = MagicMock()
    svc._record_session_activity = AsyncMock()
    svc._save_conversation_turn = AsyncMock()
    fake_ps = SimpleNamespace(maybe_consume_first_response_notice=AsyncMock(return_value=None))
    sid = "sess-2547-" + uuid4().hex[:8]
    with (
        patch(
            "services.intent_service.todo_handlers.TodoIntentHandlers.get_due_reminder_rows",
            AsyncMock(return_value=[]),
        ),
        patch.object(ps, "personalization_service", fake_ps),
    ):
        result = await svc.process_intent("what's on my list?", session_id=sid, user_id=ACCOUNT)
    kw = svc._save_conversation_turn.call_args.kwargs
    in_memory = cc.get_or_create_context(kw["session_id"], user_id=kw["user_id"]).turns[-1]
    return result, kw["assistant_response"], in_memory.response


@pytest.mark.asyncio
async def test_a_refusal_that_escapes_the_turn_is_cxos_first_form_not_a_generic_error(store):
    """Served on beta 2026-12-07 (Web, mail 01M99872HQ): the count was under the limit,
    the turn's first model call did not fit, and the refusal escaped the turn. The
    person read "An unexpected error occurred. Please try again later." They must read
    the first form, alone, and the turn must be stored."""
    store.counted, store.cap = 0.043, 0.05
    raised = {}

    async def first_call_refused():
        try:
            await sc.reserve_account_call(MODEL, 30_000, 4000)
        except sc.SpendCapReached as refusal:
            raised["error"] = refusal

    with bound():
        result, stored, in_memory = await _turn_that_raises(
            first_call_refused, sc.AccountSpendCapReached("escaped", part_way=False)
        )
    assert raised  # the call really was refused
    assert result.message == stored == in_memory == CAP_FIRST
    assert "unexpected error" not in result.message.lower()
    assert (result.success, result.error_type) == (False, "spend_limit")


@pytest.mark.asyncio
async def test_an_escaped_refusal_after_a_sent_call_never_says_nothing_was_sent(store):
    store.cap = 0.02

    async def one_call_then_refused():
        r = await sc.reserve_account_call(MODEL, 300, 50)
        await sc.settle_account_call(r, None)
        store.counted = 0.02
        with pytest.raises(sc.AccountSpendCapReached):
            await sc.reserve_account_call(MODEL, 300, 50)

    with bound():
        result, stored, _ = await _turn_that_raises(
            one_call_then_refused, RuntimeError("whatever the fallback raised")
        )
    assert result.message == stored == NO_ANSWER
    assert "Nothing was sent" not in result.message and "above" not in result.message


@pytest.mark.asyncio
async def test_a_failure_with_no_spend_refusal_is_raised_as_before(store):
    async def nothing():
        return None

    with bound():
        with pytest.raises(RuntimeError, match="provider is down"):
            await _turn_that_raises(nothing, RuntimeError("provider is down"))
    # and with nobody signed in
    with pytest.raises(RuntimeError, match="provider is down"):
        await _turn_that_raises(nothing, RuntimeError("provider is down"))


# --- (3) the chat route's check before the turn ---------------------------------------


def _claims(sub):
    return SimpleNamespace(sub=sub, workspace_id=None, user_email="u@example.com", session_id=None)


def _request(session_id, message="what's on my list?"):
    req = MagicMock()
    req.json = AsyncMock(return_value={"message": message, "session_id": session_id})
    req.headers = MagicMock()
    req.headers.get = MagicMock(return_value=None)
    req.cookies = {}
    req.state = SimpleNamespace()
    req.app.state.intent_service = MagicMock()
    req.app.state.intent_service.process_intent = AsyncMock(
        return_value=SimpleNamespace(
            message="You have 2 todos.",
            intent_data={},
            workflow_id=None,
            requires_clarification=False,
            clarification_type=None,
            suggestions=[],
            preferences={},
            async_work_started=False,
            error=None,
            error_type=None,
        )
    )
    return req


@pytest.fixture
def route(monkeypatch):
    """The chat route with its database and key lookup replaced; records saved turns."""
    session = MagicMock()
    session.get = AsyncMock(return_value=None)
    session.add = MagicMock()
    session.commit = AsyncMock()
    cm = MagicMock()
    cm.__aenter__ = AsyncMock(return_value=session)
    cm.__aexit__ = AsyncMock(return_value=None)
    monkeypatch.setattr(sf.AsyncSessionFactory, "session_scope_fresh", lambda: cm)
    monkeypatch.setattr(sf.AsyncSessionFactory, "session_scope_no_autocommit", lambda: cm)
    monkeypatch.setattr(
        intent_route,
        "resolve_user_llm_binding",
        AsyncMock(return_value={"anthropic": "person-key"}),
    )
    saved = []

    async def next_number(self, conversation_id, is_admin=False):
        return 1

    async def save_turn(self, turn, is_admin=False, user_id=None):
        saved.append((turn, user_id))

    monkeypatch.setattr(repos_module.ConversationRepository, "get_next_turn_number", next_number)
    monkeypatch.setattr(repos_module.ConversationRepository, "save_turn", save_turn)
    return saved


@pytest.mark.asyncio
async def test_at_the_limit_the_turn_is_not_run_and_the_reply_is_cxos_line(store, route):
    store.counted = 10.0
    session_id = str(uuid4())
    req = _request(session_id)
    reply = await intent_route.process_intent(req, current_user=_claims(USER_ID))
    assert reply["message"] == CAP_FIRST
    assert reply["error_type"] == "spend_limit_reached"
    req.app.state.intent_service.process_intent.assert_not_called()
    (turn, owner) = route[0]
    assert (owner, turn.user_message, turn.assistant_response) == (
        USER_ID,
        "what's on my list?",
        CAP_FIRST,
    )


@pytest.mark.asyncio
async def test_an_unreadable_count_stops_the_turn_with_its_own_line(store, route):
    store.fail_read = True
    req = _request(str(uuid4()))
    reply = await intent_route.process_intent(req, current_user=_claims(USER_ID))
    assert reply["message"] == UNREADABLE_FIRST
    assert reply["error_type"] == "spend_count_unreadable"
    req.app.state.intent_service.process_intent.assert_not_called()


@pytest.mark.asyncio
async def test_under_the_limit_the_turn_runs_as_before(store, route):
    req = _request(str(uuid4()))
    reply = await intent_route.process_intent(req, current_user=_claims(USER_ID))
    assert reply["message"] == "You have 2 todos."
    req.app.state.intent_service.process_intent.assert_awaited_once()
    assert route == []


@pytest.mark.asyncio
async def test_the_route_binds_the_signed_in_account_for_the_turn(store, route):
    seen = {}

    async def turn(**kw):
        seen["account"] = rk.request_account_id()
        return req.app.state.intent_service.process_intent.return_value

    req = _request(str(uuid4()))
    req.app.state.intent_service.process_intent = AsyncMock(side_effect=turn)
    await intent_route.process_intent(req, current_user=_claims(USER_ID))
    assert seen == {"account": USER_ID}


@pytest.mark.asyncio
async def test_a_refusal_that_escapes_process_intent_too_is_never_the_generic_line(store, route):
    """Arch (mail 01M998E8N3): every exit from the chat route reads the turn's mark,
    including the route's own catch-all, which is outside the key binding."""
    store.counted, store.cap = 0.043, 0.05

    async def turn(**kw):
        with pytest.raises(sc.AccountSpendCapReached):
            await sc.reserve_account_call(MODEL, 30_000, 4000)  # the first call doesn't fit
        raise RuntimeError("something outside process_intent's own handling")

    req = _request(str(uuid4()))
    req.app.state.intent_service.process_intent = AsyncMock(side_effect=turn)
    reply = await intent_route.process_intent(req, current_user=_claims(USER_ID))
    assert reply["message"] == CAP_FIRST
    assert reply["error_type"] == "spend_limit_reached"
    assert "unexpected error" not in reply["message"].lower()


@pytest.mark.asyncio
async def test_the_routes_catch_all_is_unchanged_when_nothing_is_marked(store, route):
    async def turn(**kw):
        raise RuntimeError("something else went wrong")

    req = _request(str(uuid4()))
    req.app.state.intent_service.process_intent = AsyncMock(side_effect=turn)
    reply = await intent_route.process_intent(req, current_user=_claims(USER_ID))
    # Issue 2882: the catch-all line is CXO's; this test still shows no spend line is added.
    assert reply["message"] == intent_route.UNKNOWN_FAILURE_LINE


@pytest.mark.asyncio
async def test_the_error_the_classifier_raises_for_a_refused_call_still_gets_the_line(store):
    """The escape point, read 2026-12-07 in ``services/intent_service/classifier.py``:
    the classifier turns ANY failure of its model call into
    ``IntentClassificationFailedError`` and raises it out of the turn. So the refusal's
    own type never reaches the wrapper; the mark does, and the reply is the line."""
    from services.api.errors import IntentClassificationFailedError

    store.counted, store.cap = 0.043, 0.05

    async def the_classifiers_call_is_refused():
        with pytest.raises(sc.AccountSpendCapReached):
            await sc.reserve_account_call(MODEL, 30_000, 4000)

    with bound():
        result, stored, _ = await _turn_that_raises(
            the_classifiers_call_is_refused,
            IntentClassificationFailedError(details={"original_error": "REFUSED"}),
        )
    assert result.message == stored == CAP_FIRST


def test_the_classifier_still_wraps_every_failure_which_is_why_the_mark_is_read():
    import inspect

    from services.intent_service.classifier import IntentClassifier

    source = inspect.getsource(IntentClassifier.classify)
    assert "raise IntentClassificationFailedError(" in source


# --- (4) a document route ---------------------------------------------------------------


def test_a_document_request_stopped_by_the_limit_gets_the_line_not_a_500():
    from web.api.routes import documents

    refused = sc.AccountSpendCapReached("internal text", part_way=False)
    http = documents._spend_refusal_http(refused, USER_ID)
    assert (http.status_code, http.detail) == (403, CAP_FIRST)
    unreadable = sc.AccountSpendUnreadable("internal text", part_way=False)
    http = documents._spend_refusal_http(unreadable, USER_ID)
    assert (http.status_code, http.detail) == (503, UNREADABLE_FIRST)


def test_every_document_route_that_binds_a_key_maps_the_refusal():
    import re
    from pathlib import Path

    source = Path(documents_path()).read_text()
    binds = len(re.findall(r"with request_api_key\(", source))
    maps = len(
        re.findall(r"except \(SpendCapReached, SpendCapUncounted\) as spend_refusal:", source)
    )
    assert binds == maps == 6


def documents_path():
    from web.api.routes import documents

    return documents.__file__
