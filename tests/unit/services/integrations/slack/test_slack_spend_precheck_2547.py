"""Issue 2547 (Arch, mail 01M98HY5Y2): Slack's entry asks the same question before a
turn as the chat route.

LAYER: ``SlackResponseHandler.handle_spatial_event`` with the Slack client, the stored
key and the account's stored row replaced by stand-ins. No Slack, no model.
DENOMINATOR: a linked sender at the limit; a count that can't be read; a sender under
the limit; a sender with no key (no account is bound, so the check is not asked).
The turns run in a shared channel, where the line is shown to the sender only (the
sender-only row, ``test_slack_spend_lines_sender_only_2547.py``).
"""

import uuid
from unittest.mock import AsyncMock

import pytest

from services.llm import spend_cap as sc
from tests.unit.services.integrations.slack.test_slack_inbound_key_binding_1809 import (
    STORED_SENDER_KEY,
    _handler,
    _query_intent,
    _slack_context,
    _spatial_event,
    _stored_key,
)
from tests.unit.services.llm.test_account_spend_cap_2547 import FakeStore
from tests.unit.web.test_account_spend_reply_2547 import CAP_FIRST, UNREADABLE_FIRST


@pytest.fixture
def store(monkeypatch):
    fake = FakeStore()
    monkeypatch.setattr(sc, "_account_store", lambda: fake)
    sc._account_reserved.clear()
    sc._account_unrecorded.clear()
    yield fake
    sc._account_reserved.clear()
    sc._account_unrecorded.clear()


SENDER = "U2547SENDER"  # the sender's Slack member id


async def _turn(key=STORED_SENDER_KEY):
    """Returns the handler, the text posted in the channel, and the text shown to the
    sender only. The channel here is a shared one (its id starts with ``C``), so since
    the sender-only change the spending-limit line is shown to the sender alone."""
    handler = _handler()
    handler.slack_client.send_ephemeral = AsyncMock(return_value={"ok": True})
    # A channel of its own per turn: the handler folds a second reply to one channel
    # into a summary line, which is not what these tests read.
    context = _slack_context(SENDER, f"C-2547-{uuid.uuid4().hex[:6]}")
    handler._get_slack_context_from_spatial_event = AsyncMock(return_value=context)
    # The sender is a Slack member (an id a sender-only message can be shown to), linked
    # to a Piper account. The link lookup is a database read; it is stood in for here.
    handler._resolve_piper_principal = AsyncMock(return_value=str(uuid.uuid4()))
    handler.intent_classifier.classify = AsyncMock(return_value=_query_intent())
    with _stored_key(key):
        await handler.handle_spatial_event(_spatial_event())
    sent = handler.slack_client.send_message.await_args
    text = " ".join(str(a) for a in list(sent.args) + list(sent.kwargs.values())) if sent else ""
    private = handler.slack_client.send_ephemeral.await_args
    private_text = private.kwargs["text"] if private else ""
    handler.sender_shown_to = private.kwargs["user"] if private else None
    return handler, text, private_text


@pytest.mark.asyncio
async def test_a_sender_at_their_limit_gets_the_line_and_no_step_runs(store):
    store.counted = 10.0
    handler, text, private_text = await _turn()
    # Issue 2547, the sender-only row: in a shared channel the line is shown to the
    # sender alone and nothing is posted in the channel. (This test asserted
    # ``CAP_FIRST in text``, the channel post, before that row was built.)
    assert private_text == CAP_FIRST and handler.sender_shown_to == SENDER
    assert text == ""
    handler.intent_classifier.classify.assert_not_awaited()


@pytest.mark.asyncio
async def test_a_count_that_cannot_be_read_stops_the_turn_with_its_own_line(store):
    store.fail_read = True
    handler, text, private_text = await _turn()
    assert private_text == UNREADABLE_FIRST and handler.sender_shown_to == SENDER
    assert text == ""
    handler.intent_classifier.classify.assert_not_awaited()


@pytest.mark.asyncio
async def test_a_sender_under_their_limit_runs_as_before(store):
    handler, text, private_text = await _turn()
    handler.intent_classifier.classify.assert_awaited()
    assert "spending limit" not in text and "spending count" not in text
    assert private_text == ""


@pytest.mark.asyncio
async def test_a_keyless_sender_binds_no_account_so_the_check_is_not_asked(store):
    store.counted = 10.0
    handler, text, private_text = await _turn(key=None)
    handler.intent_classifier.classify.assert_awaited()
    assert "spending limit" not in text and private_text == ""
    assert store.period_reads == 0
