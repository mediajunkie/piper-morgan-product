"""Issue 2547: in Slack, the spending-limit lines reach the sender only.

In a shared channel a line such as "You've used about 83% of your spending limit for
today." tells everyone there about one person's spend (HOST 01M98N84MP, CXO 01M98NEH20).
The lines are recorded by the code that puts them into a reply
(``IntentProcessingResult.spend_lines``, Arch 01MA8ETT3B8RA9XKQ9WJ6TBXR6); the Slack
handler takes exactly those off the reply and sends them by ``chat.postEphemeral``.

LAYER: ``SlackResponseHandler._send_slack_response`` and ``_process_through_orchestration``
with the Slack client replaced by a stand-in, and ``process_intent``'s real tail for the
producer sites. No Slack, no model, no database.
DENOMINATOR: the split itself (suffix, whole, a line elsewhere in the text, no line);
a channel with one appended line, the 80% line, a whole-reply refusal, a thread; a
direct message; the send refused by Slack, raising, and with no Slack member id; what
the audit row, the log and the consolidation buffer hold; the three producer sites in
``process_intent`` and the file summary's line; the check before the turn.
NOT COVERED: Slack itself (whether an ephemeral message is shown to one member is
Slack's behaviour), and the installed app's scopes.
"""

import contextlib
import logging
import uuid
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from services.domain.models import Intent
from services.integrations.slack.response_handler import (
    MESSAGE_CONSOLIDATION_BUFFER,
    SlackResponseHandler,
    _is_direct_message,
    _split_spend_lines,
)
from services.intent.intent_service import IntentProcessingResult
from services.llm import request_key as rk
from services.llm import spend_cap as sc
from services.shared_types import IntentCategory
from tests.unit.services.llm.test_account_spend_cap_2547 import ACCOUNT, MODEL, FakeStore
from tests.unit.web.test_account_spend_reply_2547 import (
    CAP_FIRST,
    CAP_PART_WAY,
    NO_ANSWER,
    WARNING_83,
    _turn_that_raises,
)

SENDER = "U2547SENDER"
OWNER = "11111111-2222-3333-4444-555555555555"
ANSWER = "Here is what I found so far: three items are due this week."


# --- the split ------------------------------------------------------------------------


def test_the_part_way_line_is_cut_off_the_end_and_the_channel_text_is_the_answer_alone():
    """CXO's condition (01MA8FA080QTT78PHA7CSP0HM0): the cut, read once as words."""
    reply = f"{ANSWER}\n\n{CAP_PART_WAY}"
    channel_text, sender_text = _split_spend_lines(reply, [CAP_PART_WAY])
    assert channel_text == "Here is what I found so far: three items are due this week."
    assert sender_text == (
        "I stopped part way: the rest would take you past your spending limit for today. "
        "What's above is as far as I got. You can change the limit in Settings, under "
        "Spending limit."
    )


def test_a_line_that_is_the_whole_reply_leaves_nothing_for_the_channel():
    assert _split_spend_lines(CAP_FIRST, [CAP_FIRST]) == ("", CAP_FIRST)


def test_a_recorded_line_somewhere_else_in_the_reply_sends_the_whole_reply_to_the_sender():
    """It can't be cut where the producer didn't put it, and it must not be posted."""
    reply = f"About your limit: {CAP_FIRST} Anything else?"
    assert _split_spend_lines(reply, [CAP_FIRST]) == ("", reply)


def test_a_reply_without_the_recorded_line_is_left_alone():
    assert _split_spend_lines(ANSWER, [WARNING_83]) == (ANSWER, None)


def test_a_reply_that_only_quotes_similar_words_is_not_cut():
    """Nothing is recognised by wording: only the recorded text counts."""
    reply = "The cap message says you have used about 83% of your limit."
    assert _split_spend_lines(reply, [WARNING_83]) == (reply, None)


@pytest.mark.parametrize(
    "context, expected",
    [
        ({"channel_id": "D0123ABC"}, True),
        # A flag never makes a channel private: only the channel id counts. These two
        # rows expected True for the first and did not exist for the second before the
        # ``is_dm`` branch was removed (HOST and Arch, 2026-12-19).
        ({"channel_id": "C0123ABC", "is_dm": True}, False),
        ({"channel_id": "G0123ABC", "is_dm": True}, False),
        ({"is_dm": True}, False),
        ({"channel_id": "D0123ABC", "is_dm": False}, True),
        ({"channel_id": "C0123ABC"}, False),
        ({"channel_id": "G0123ABC"}, False),
        ({}, False),
    ],
)
def test_only_a_direct_message_is_treated_as_private(context, expected):
    assert _is_direct_message(context) is expected


# --- the handler ----------------------------------------------------------------------


def _handler(ephemeral=None):
    handler = SlackResponseHandler(
        spatial_adapter=MagicMock(),
        intent_classifier=MagicMock(),
        slack_client=MagicMock(),
        intent_service=MagicMock(),
    )
    handler.slack_client.send_message = AsyncMock(return_value={"ok": True})
    handler.slack_client.send_ephemeral = ephemeral or AsyncMock(return_value={"ok": True})
    return handler


def _context(channel=None, **extra):
    return {
        "user_id": SENDER,
        "connector_user_id": OWNER,
        "workspace_id": "T2547",
        # A channel of its own per test: the handler folds a second reply to one
        # channel into a summary line, which is not what these tests read.
        "channel_id": channel or f"C2547{uuid.uuid4().hex[:6].upper()}",
        **extra,
    }


def _result(message, lines, whole=False):
    return {
        "type": "workflow_result",
        "result": {"message": message},
        "intent": None,
        "spend_lines": lines,
        "spend_lines_whole": whole,
    }


class _CapturingSession:
    def __init__(self, rows):
        self._rows = rows

    def add(self, row):
        self._rows.append(row)

    async def commit(self):
        return None


# The real ``log_consequential_action`` runs in this file (the suite's default stub checks
# the site key and writes nothing); its database session is stood in for below.
pytestmark = pytest.mark.consequential_audit_db


@pytest.fixture(autouse=True)
def audit():
    """The audit rows the turn wrote, as the real ``log_consequential_action`` built
    them. Only the database session is stood in for, so no test here writes a row, and
    an unregistered site key or a bad status raises as it would when served."""
    rows = []

    @contextlib.asynccontextmanager
    async def scope(*args, **kwargs):
        yield _CapturingSession(rows)

    with patch("services.database.session_factory.AsyncSessionFactory.session_scope_fresh", scope):
        yield rows


def _channel_texts(handler):
    return [c.kwargs.get("text") for c in handler.slack_client.send_message.await_args_list]


@pytest.mark.asyncio
async def test_in_a_channel_the_answer_is_posted_and_the_line_goes_to_the_sender(audit):
    handler, context = _handler(), _context()
    await handler._send_slack_response(
        _result(f"{ANSWER}\n\n{CAP_PART_WAY}", [CAP_PART_WAY]), context
    )
    assert _channel_texts(handler) == [ANSWER]
    handler.slack_client.send_ephemeral.assert_awaited_once_with(
        channel=context["channel_id"],
        user=SENDER,
        text=CAP_PART_WAY,
        user_id=OWNER,
        thread_ts=None,
    )


@pytest.mark.asyncio
async def test_the_80_percent_line_never_reaches_the_channel(audit):
    handler, context = _handler(), _context()
    await handler._send_slack_response(_result(f"{ANSWER}\n\n{WARNING_83}", [WARNING_83]), context)
    assert _channel_texts(handler) == [ANSWER]
    assert handler.slack_client.send_ephemeral.await_args.kwargs["text"] == WARNING_83


@pytest.mark.asyncio
async def test_a_refusal_that_is_the_whole_reply_posts_nothing_in_the_channel(audit):
    """CXO (01MA8FA080QTT78PHA7CSP0HM0): the channel shows nothing from Piper, and no
    neutral public line stands in for it."""
    handler, context = _handler(), _context()
    out = await handler._send_slack_response(_result(CAP_FIRST, [CAP_FIRST], whole=True), context)
    handler.slack_client.send_message.assert_not_awaited()
    assert handler.slack_client.send_ephemeral.await_args.kwargs["text"] == CAP_FIRST
    assert out["sender_only"] is True and out["response_content"] == ""


@pytest.mark.asyncio
async def test_in_a_thread_the_line_goes_to_the_sender_in_that_thread(audit):
    handler, context = _handler(), _context(thread_ts="1700000000.000100")
    await handler._send_slack_response(_result(f"{ANSWER}\n\n{WARNING_83}", [WARNING_83]), context)
    assert handler.slack_client.send_ephemeral.await_args.kwargs["thread_ts"] == (
        "1700000000.000100"
    )


@pytest.mark.asyncio
async def test_in_a_direct_message_nothing_changes(audit):
    """The sender is the only reader there: the reply is posted whole, as before."""
    handler, context = _handler(), _context(channel="D2547DIRECT")
    await handler._send_slack_response(
        _result(f"{ANSWER}\n\n{CAP_PART_WAY}", [CAP_PART_WAY]), context
    )
    assert _channel_texts(handler) == [f"{ANSWER}\n\n{CAP_PART_WAY}"]
    handler.slack_client.send_ephemeral.assert_not_awaited()


@pytest.mark.asyncio
async def test_a_reply_with_no_recorded_line_is_sent_as_before(audit):
    handler, context = _handler(), _context()
    await handler._send_slack_response(_result(ANSWER, []), context)
    assert _channel_texts(handler) == [ANSWER]
    handler.slack_client.send_ephemeral.assert_not_awaited()


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "ephemeral",
    [
        AsyncMock(return_value={"ok": False, "error": "user_not_in_channel"}),
        AsyncMock(side_effect=RuntimeError("connection dropped")),
    ],
    ids=["slack-refuses", "the-call-raises"],
)
async def test_when_the_sender_only_send_fails_the_line_is_never_posted(audit, ephemeral):
    """HOST, CXO and Arch (2026-12-19): log it, send nothing, never fall back to the
    channel. The sender gets no line that turn."""
    handler, context = _handler(ephemeral=ephemeral), _context()
    await handler._send_slack_response(
        _result(f"{ANSWER}\n\n{CAP_PART_WAY}", [CAP_PART_WAY]), context
    )
    assert _channel_texts(handler) == [ANSWER]

    whole, whole_context = _handler(ephemeral=ephemeral), _context()
    out = await whole._send_slack_response(
        _result(CAP_FIRST, [CAP_FIRST], whole=True), whole_context
    )
    whole.slack_client.send_message.assert_not_awaited()
    assert out["sender_only"] is False


@pytest.mark.asyncio
async def test_with_no_slack_member_id_for_the_sender_nothing_private_is_sent_anywhere(audit):
    """A sender known only by a Piper account id can't be shown an ephemeral message."""
    handler, context = _handler(), _context()
    context["user_id"] = str(uuid.uuid4())
    await handler._send_slack_response(_result(f"{ANSWER}\n\n{WARNING_83}", [WARNING_83]), context)
    assert _channel_texts(handler) == [ANSWER]
    handler.slack_client.send_ephemeral.assert_not_awaited()


@pytest.mark.asyncio
async def test_with_no_slack_client_the_private_send_reports_not_sent_and_writes_no_row(audit):
    """Nothing was attempted, so there is no send to record."""
    handler = _handler()
    handler.slack_client = None
    assert await handler._send_to_sender_only(WARNING_83, _context()) is False
    assert audit == []


@pytest.mark.asyncio
async def test_recorded_lines_missing_from_the_reply_post_it_as_it_is(audit):
    """Arch (01MA8ETT3B8RA9XKQ9WJ6TBXR6): if a later step changed the text and the lines
    are not in it, nothing leaks; the reply is posted and no ephemeral is sent."""
    handler, context = _handler(), _context()
    await handler._send_slack_response(_result(ANSWER, [WARNING_83]), context)
    assert _channel_texts(handler) == [ANSWER]
    handler.slack_client.send_ephemeral.assert_not_awaited()


@pytest.mark.asyncio
async def test_the_audit_row_holds_ids_and_the_site_never_the_line(audit):
    """HOST (01MA8EZC1J1D8AWMJE5814F232): an audit row is a store, and the lines can
    carry a person's spend figure."""
    handler, context = _handler(), _context()
    await handler._send_slack_response(_result(f"{ANSWER}\n\n{WARNING_83}", [WARNING_83]), context)
    private = [r for r in audit if r.action == "slack.response.sender_only"]
    assert len(private) == 1
    row = private[0]
    assert row.resource_type == "slack_channel" and row.resource_id == context["channel_id"]
    assert str(row.user_id) == OWNER
    assert row.details == {"slack_user": SENDER}
    assert row.status == "success" and row.credits_spent is False
    assert row.message == "Slack sender-only reply"
    stored = repr([(r.action, r.message, r.details, r.resource_id) for r in audit])
    assert "83%" not in stored and "spending limit" not in stored
    # the channel post has its own row, as before
    assert [r.action for r in audit if r is not row] == ["slack.response.individual"]


def test_the_sender_only_send_is_a_censused_site_hidden_from_what_changed():
    from services.security.consequential_sites import (
        CONSEQUENTIAL_SITES,
        person_visible_site_keys,
    )

    site = CONSEQUENTIAL_SITES["slack.response.sender_only"]
    assert site.instrumented and site.external_message and site.hard_to_reverse
    assert site.client_method == "send_ephemeral" and not site.proactive
    assert "slack.response.sender_only" not in person_visible_site_keys()


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "ephemeral, status",
    [
        (AsyncMock(return_value={"ok": False, "error": "user_not_in_channel"}), "failed"),
        (AsyncMock(side_effect=ConnectionError("dropped")), "unconfirmed"),
    ],
    ids=["slack-refuses", "the-call-raises"],
)
async def test_a_failed_sender_only_send_still_writes_its_row(audit, ephemeral, status):
    handler, context = _handler(ephemeral=ephemeral), _context()
    await handler._send_slack_response(_result(f"{ANSWER}\n\n{WARNING_83}", [WARNING_83]), context)
    private = [r for r in audit if r.action == "slack.response.sender_only"]
    assert [r.status for r in private] == [status]
    assert "83%" not in repr([(r.message, r.details) for r in audit])


@pytest.mark.asyncio
async def test_no_log_line_and_no_buffer_entry_holds_the_line(audit, caplog):
    """Three channel turns: a line cut off the end, a line that is the whole reply, and
    recorded lines that are not in the reply. (A direct message's buffer holds its
    reply whole, as before; it is not read here.)"""
    handler = _handler()
    contexts = [_context(), _context(), _context()]
    with caplog.at_level(logging.DEBUG):
        await handler._send_slack_response(
            _result(f"{ANSWER}\n\n{WARNING_83}", [WARNING_83]), contexts[0]
        )
        await handler._send_slack_response(_result(CAP_FIRST, [CAP_FIRST], whole=True), contexts[1])
        await handler._send_slack_response(_result(ANSWER, [CAP_PART_WAY]), contexts[2])
    logged = " ".join(r.getMessage() for r in caplog.records)
    assert "83%" not in logged and "spending limit" not in logged
    buffered = repr(
        {
            key: entries
            for key, entries in MESSAGE_CONSOLIDATION_BUFFER.items()
            if key.split(":")[0] in {c["channel_id"] for c in contexts}
        }
    )
    assert ANSWER in buffered  # the channel's own text is there, so the read is not empty
    assert "83%" not in buffered and "spending limit" not in buffered


@pytest.mark.asyncio
async def test_the_turns_recorded_lines_travel_with_its_reply(audit):
    """``_process_through_orchestration`` hands on what the producer recorded."""
    handler = _handler()
    handler._intent_service.process_intent = AsyncMock(
        return_value=IntentProcessingResult(
            success=True,
            message=f"{ANSWER}\n\n{WARNING_83}",
            intent_data={},
            spend_lines=[WARNING_83],
        )
    )
    # Only an EXECUTION intent reaches ``process_intent`` on this path; the others are
    # answered from templates, where no spending line can arise.
    context = {**_context(), "piper_user_id": OWNER, "content": "add a todo: renew permit"}
    context["user_id"] = f"U{uuid.uuid4().hex[:8].upper()}"  # its own rate-limit bucket
    intent = Intent(
        category=IntentCategory.EXECUTION,
        action="create_todo",
        original_message="add a todo: renew permit",
        confidence=0.9,
    )
    out = await handler._process_through_orchestration(intent, context)
    assert out["spend_lines"] == [WARNING_83] and out["spend_lines_whole"] is False
    assert out["result"] == {"message": f"{ANSWER}\n\n{WARNING_83}"}


def _execution_turn(result):
    handler = _handler()
    handler._intent_service.process_intent = AsyncMock(return_value=result)
    context = {**_context(), "piper_user_id": OWNER, "content": "add a todo: renew permit"}
    context["user_id"] = f"U{uuid.uuid4().hex[:8].upper()}"  # its own rate-limit bucket
    intent = Intent(
        category=IntentCategory.EXECUTION,
        action="create_todo",
        original_message="add a todo: renew permit",
        confidence=0.9,
    )
    return handler._process_through_orchestration(intent, context)


@pytest.mark.asyncio
async def test_a_turn_stopped_by_the_limit_is_not_dropped_on_the_way_to_the_sender(audit):
    """Before this change an unsuccessful result was dropped here, so a Slack sender
    whose turn was refused outright read nothing at all."""
    out = await _execution_turn(
        IntentProcessingResult(
            success=False,
            message=CAP_FIRST,
            intent_data={},
            error="spend_limit",
            error_type="spend_limit",
            spend_lines=[CAP_FIRST],
            spend_lines_whole=True,
        )
    )
    assert out["spend_lines"] == [CAP_FIRST] and out["spend_lines_whole"] is True
    assert out["result"] == {"message": CAP_FIRST}


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "result",
    [
        IntentProcessingResult(
            success=False, message="It broke.", intent_data={}, error_type="internal"
        ),
        # the error type alone, with nothing recorded, opens nothing
        IntentProcessingResult(
            success=False, message=CAP_FIRST, intent_data={}, error_type="spend_limit"
        ),
    ],
    ids=["another-failure", "nothing-recorded"],
)
async def test_every_other_unsuccessful_turn_is_dropped_as_before(audit, result):
    assert await _execution_turn(result) is None


@pytest.fixture
def store(monkeypatch):
    fake = FakeStore()
    monkeypatch.setattr(sc, "_account_store", lambda: fake)
    sc._account_reserved.clear()
    sc._account_unrecorded.clear()
    yield fake
    sc._account_reserved.clear()
    sc._account_unrecorded.clear()


# --- the producer: process_intent records what it put into the reply --------------------


def _bound():
    return rk.request_api_key({"anthropic": "person-key"}, account_id=ACCOUNT)


async def _turn(during, message):
    """``process_intent``'s real tail around a stand-in for the turn's own work, with a
    real result object. ``message`` is the handler's reply, or a callable that makes it
    after the turn's work has run. Returns the result and the stored reply."""
    import services.configuration.personalization_service as ps
    from services.intent.intent_service import IntentService

    svc = IntentService.__new__(IntentService)
    svc.conversation_manager = None
    svc.logger = MagicMock()

    async def internal(**kw):
        await during()
        return IntentProcessingResult(
            success=True,
            message=message() if callable(message) else message,
            intent_data={"category": "execution", "action": "create_todo"},
        )

    svc._process_intent_internal = internal
    svc._observe_action_verb = MagicMock()
    svc._record_session_activity = AsyncMock()
    svc._save_conversation_turn = AsyncMock()
    fake_ps = SimpleNamespace(maybe_consume_first_response_notice=AsyncMock(return_value=None))
    with (
        patch(
            "services.intent_service.todo_handlers.TodoIntentHandlers.get_due_reminder_rows",
            AsyncMock(return_value=[]),
        ),
        patch.object(ps, "personalization_service", fake_ps),
    ):
        result = await svc.process_intent(
            "add a todo", session_id="sess-2547-" + uuid.uuid4().hex[:8], user_id=ACCOUNT
        )
    return result, svc._save_conversation_turn.call_args.kwargs["assistant_response"]


async def _one_call_then_refused(store):
    r = await sc.reserve_account_call(MODEL, 300, 50)
    await sc.settle_account_call(r, None)
    store.counted = store.cap
    with pytest.raises(sc.AccountSpendCapReached):
        await sc.reserve_account_call(MODEL, 300, 50)


@pytest.mark.asyncio
async def test_an_appended_line_is_recorded_and_the_reply_and_stored_turn_are_unchanged(store):
    store.cap = 0.02

    async def during():
        await _one_call_then_refused(store)

    with _bound():
        result, stored = await _turn(during, ANSWER)
    assert result.message == stored == f"{ANSWER}\n\n{CAP_PART_WAY}"
    assert result.spend_lines == [CAP_PART_WAY] and result.spend_lines_whole is False
    assert _split_spend_lines(result.message, result.spend_lines) == (ANSWER, CAP_PART_WAY)


@pytest.mark.asyncio
async def test_the_80_percent_line_is_recorded(store):
    store.crossed = 83

    async def during():
        r = await sc.reserve_account_call(MODEL, 300, 50)
        await sc.settle_account_call(r, None)

    with _bound():
        result, stored = await _turn(during, ANSWER)
    assert result.message == stored == f"{ANSWER}\n\n{WARNING_83}"
    assert result.spend_lines == [WARNING_83] and result.spend_lines_whole is False


@pytest.mark.asyncio
async def test_a_line_that_became_the_whole_reply_is_recorded_as_whole(store):
    store.cap = 0.02

    async def during():
        await _one_call_then_refused(store)

    with _bound():
        result, stored = await _turn(during, "")
    assert result.message == stored == NO_ANSWER
    assert result.spend_lines == [NO_ANSWER] and result.spend_lines_whole is True


@pytest.mark.asyncio
async def test_an_escaped_refusal_is_recorded_as_whole(store):
    store.counted, store.cap = 0.043, 0.05

    async def first_call_refused():
        with pytest.raises(sc.SpendCapReached):
            await sc.reserve_account_call(MODEL, 30_000, 4000)

    with _bound():
        result, _, _ = await _turn_that_raises(
            first_call_refused, sc.AccountSpendCapReached("escaped", part_way=False)
        )
    assert result.message == CAP_FIRST
    assert result.spend_lines == [CAP_FIRST] and result.spend_lines_whole is True


SUMMARY_STOPPED = (
    "I stopped part way through this file: finishing would take you past your spending "
    "limit for today, so I don't have a summary to give you. You can change the limit in "
    "Settings, under Spending limit."
)


@pytest.mark.asyncio
async def test_the_file_summarys_line_is_recorded_when_a_handler_replies_with_it(store):
    """The summary's refusal line is made in the words module and reaches the reply
    through a handler, not through the tail. The words module records what it handed
    out, and the tail puts it on the result when it is the reply."""
    from services.llm.account_spend_words import summary_refusal_for_turn

    store.cap = 0.02

    async def during():
        await _one_call_then_refused(store)

    with _bound():
        result, stored = await _turn(during, summary_refusal_for_turn)
    assert result.message == stored == SUMMARY_STOPPED
    assert result.spend_lines == [SUMMARY_STOPPED] and result.spend_lines_whole is True


@pytest.mark.asyncio
async def test_a_turn_with_no_line_records_nothing(store):
    async def during():
        return None

    with _bound():
        result, stored = await _turn(during, ANSWER)
    assert result.message == stored == ANSWER
    assert result.spend_lines == [] and result.spend_lines_whole is False
