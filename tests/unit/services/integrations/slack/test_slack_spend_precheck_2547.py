"""Issue 2547 (Arch, mail 01M98HY5Y2): Slack's entry asks the same question before a
turn as the chat route.

LAYER: ``SlackResponseHandler.handle_spatial_event`` with the Slack client, the stored
key and the account's stored row replaced by stand-ins. No Slack, no model.
DENOMINATOR: a linked sender at the limit; a count that can't be read; a sender under
the limit; a sender with no key (no account is bound, so the check is not asked).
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


async def _turn(key=STORED_SENDER_KEY):
    handler = _handler()
    # A channel of its own per turn: the handler folds a second reply to one channel
    # into a summary line, which is not what these tests read.
    context = _slack_context(str(uuid.uuid4()), f"C-2547-{uuid.uuid4().hex[:6]}")
    handler._get_slack_context_from_spatial_event = AsyncMock(return_value=context)
    handler.intent_classifier.classify = AsyncMock(return_value=_query_intent())
    with _stored_key(key):
        await handler.handle_spatial_event(_spatial_event())
    sent = handler.slack_client.send_message.await_args
    text = " ".join(str(a) for a in list(sent.args) + list(sent.kwargs.values())) if sent else ""
    return handler, text


@pytest.mark.asyncio
async def test_a_sender_at_their_limit_gets_the_line_and_no_step_runs(store):
    store.counted = 10.0
    handler, text = await _turn()
    assert CAP_FIRST in text
    handler.intent_classifier.classify.assert_not_awaited()


@pytest.mark.asyncio
async def test_a_count_that_cannot_be_read_stops_the_turn_with_its_own_line(store):
    store.fail_read = True
    handler, text = await _turn()
    assert UNREADABLE_FIRST in text
    handler.intent_classifier.classify.assert_not_awaited()


@pytest.mark.asyncio
async def test_a_sender_under_their_limit_runs_as_before(store):
    handler, text = await _turn()
    handler.intent_classifier.classify.assert_awaited()
    assert "spending limit" not in text and "spending count" not in text


@pytest.mark.asyncio
async def test_a_keyless_sender_binds_no_account_so_the_check_is_not_asked(store):
    store.counted = 10.0
    handler, text = await _turn(key=None)
    handler.intent_classifier.classify.assert_awaited()
    assert "spending limit" not in text
    assert store.period_reads == 0
