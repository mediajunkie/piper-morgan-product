"""Issue 2872: the clear ask that names nothing says "due reminders" over the due ones.

Concept: with one reminder due and one upcoming and no list shown, ``clear`` answered
"I haven't shown you a numbered list yet. Here are your reminders:" over the due
reminder only. The heading claimed more than the list showed. CXO's ruling (mail
01MAWAQY6V8YCEDEWSEX6DWR1N; Arch and PPM agreeing): reword the heading, do not widen
the list. A clear that names nothing acts on what is due now.

- the unnamed ask over the due reminders opens with CXO's words;
- a numbered ask (``clear 2``) lists every reminder under "Here are your reminders:",
  which is then true, and is unchanged;
- a reminder ask with none due lists every reminder under the standing opening;
- a to-do ask keeps issue 2768's opening.

Layer: the clear handler (``run_clear_todos``) with the to-do service a list in
memory (the fixtures of ``test_delete_clear_names_every_open_todo_2823``). Not a
served chat.
"""

from datetime import datetime, timedelta, timezone

import pytest

from services.intent_service import clear_todos as ct
from services.intent_service import conversation_context as cc
from services.intent_service.clear_todos import DUE_REMINDERS_OPENING, NO_TARGETS_OPENING
from services.intent_service.reminder_copy import NO_LIST_OPENING
from tests.unit.services.intent_service.test_delete_clear_names_every_open_todo_2823 import (  # noqa: F401
    USER,
    _intent,
    _stored_verb,
    _todo,
    rows,
    service,
)

REMINDERS_OPENING = NO_LIST_OPENING.format(plural="reminders")
QUESTION = "Which one do you mean? Say the number or the name, or 'never mind' to leave them alone."


def _upcoming(text="renew passport"):
    row = _todo(text)
    row.reminder_date = datetime.now(timezone.utc) + timedelta(days=3)
    return row


def _one_due_one_upcoming():
    return [_todo("wax the canoe"), _todo("call mom", due=True), _upcoming()]


async def _clear(monkeypatch, service, message, targets):
    cc.get_or_create_context("s1", USER).last_numbered_list = None
    _stored_verb(monkeypatch, None)
    result = await ct.run_clear_todos(_intent("clear_todos", message, targets), "s1", USER, service)
    return result.message


def test_the_words_are_cxos():
    assert DUE_REMINDERS_OPENING == (
        "I haven't shown you a numbered list yet. Here are your due reminders:"
    )


@pytest.mark.asyncio
@pytest.mark.parametrize("message", ["clear", "clear my reminders"])
async def test_the_unnamed_ask_over_the_due_reminders_says_due(monkeypatch, service, rows, message):
    rows[:] = _one_due_one_upcoming()
    reply = await _clear(monkeypatch, service, message, [])
    assert reply.startswith(DUE_REMINDERS_OPENING + "\n\n")
    assert REMINDERS_OPENING not in reply
    assert '1. "call mom"' in reply
    assert "renew passport" not in reply and "wax the canoe" not in reply
    assert reply.endswith(QUESTION)


@pytest.mark.asyncio
@pytest.mark.parametrize("message", ["clear 2", "clear reminder 2"])
async def test_the_numbered_ask_lists_every_reminder_under_the_standing_opening(
    monkeypatch, service, rows, message
):
    rows[:] = _one_due_one_upcoming()
    reply = await _clear(monkeypatch, service, message, ["2"])
    assert reply.startswith(REMINDERS_OPENING + "\n\n")
    assert DUE_REMINDERS_OPENING not in reply
    assert '1. "call mom"' in reply and '2. "renew passport"' in reply


@pytest.mark.asyncio
async def test_a_reminder_ask_with_none_due_keeps_the_standing_opening(monkeypatch, service, rows):
    """The pool is every open to-do here, the list is every reminder, and the
    standing heading is true."""
    rows[:] = [_todo("wax the canoe"), _upcoming()]
    reply = await _clear(monkeypatch, service, "clear my reminders", [])
    assert reply.startswith(REMINDERS_OPENING + "\n\n")
    assert DUE_REMINDERS_OPENING not in reply
    assert '1. "renew passport"' in reply


@pytest.mark.asyncio
@pytest.mark.parametrize("due", [True, False])
async def test_a_to_do_ask_keeps_the_2768_opening(monkeypatch, service, rows, due):
    rows[:] = _one_due_one_upcoming() if due else [_todo("wax the canoe"), _upcoming()]
    reply = await _clear(monkeypatch, service, "clear my to-dos", [])
    assert reply.startswith(NO_TARGETS_OPENING + "\n\n")
    assert "due reminders" not in reply


def test_the_opening_is_chosen_by_noun_and_pool():
    assert ct._no_targets_opening("reminder", "due reminders") == DUE_REMINDERS_OPENING
    assert ct._no_targets_opening("reminder", "active todos") is None
    assert ct._no_targets_opening("todo", "due reminders") == NO_TARGETS_OPENING
    assert ct._no_targets_opening("todo", "active todos") == NO_TARGETS_OPENING
