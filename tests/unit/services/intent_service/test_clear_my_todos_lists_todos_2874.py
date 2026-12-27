"""Issue 2874: "clear my to-dos" with a reminder due lists every open to-do.

Concept: a message that names to-dos reads the to-do list, never the due reminders alone under a to-do heading.

Measured before the change (2026-12-27, the whole turn through ``run_clear_todos``):
with one reminder due, one upcoming and an undated to-do, ``clear my to-dos``
answered ``I'm not sure which to-do you mean to clear. Here they are:`` and then one
line, the due reminder. CXO's choice (a) (mail 01MAWHXT35AA4204GJ150R6K1A): the to-do
noun reads every open to-do, as a position does since issue 2867. The due reminders
stay the pool for an ask that names no kind (``clear``) or says reminders.

Every open to-do includes a to-do that carries a reminder date: "show my to-dos"
lists those rows too.

Layer: the clear handler (``run_clear_todos``) with the to-do service a list in
memory (the fixtures of ``test_delete_clear_names_every_open_todo_2823``). Not a
served chat.
"""

from datetime import datetime, timedelta, timezone

import pytest

from services.intent_service import clear_todos as ct
from services.intent_service import conversation_context as cc
from services.intent_service.clear_todos import DUE_REMINDERS_OPENING, NO_TARGETS_OPENING
from tests.unit.services.intent_service.test_delete_clear_names_every_open_todo_2823 import (  # noqa: F401
    USER,
    _intent,
    _stored_verb,
    _todo,
    rows,
    service,
)

CANOE, FENCE, GATE, MOM, PASSPORT = (
    "wax the canoe",
    "mend the fence",
    "paint the gate",
    "call mom",
    "renew passport",
)


def _account():
    """Three undated to-dos around a reminder that is due and one that is upcoming."""
    later = _todo(PASSPORT)
    later.reminder_date = datetime.now(timezone.utc) + timedelta(days=3)
    return [_todo(CANOE), _todo(MOM, due=True), _todo(FENCE), later, _todo(GATE)]


async def _clear(monkeypatch, service, message):
    cc.get_or_create_context("s1", USER).last_numbered_list = None
    _stored_verb(monkeypatch, None)
    result = await ct.run_clear_todos(_intent("clear_todos", message, []), "s1", USER, service)
    return result.message


@pytest.mark.asyncio
@pytest.mark.parametrize("message", ["clear my to-dos", "clear my todos", "clear to-do"])
async def test_a_to_do_ask_with_a_reminder_due_lists_every_open_to_do(
    monkeypatch, service, rows, message
):
    """Before: one line, ``1. "call mom"``."""
    rows[:] = _account()
    reply = await _clear(monkeypatch, service, message)
    assert reply.startswith(NO_TARGETS_OPENING + "\n\n"), reply
    for number, title in enumerate([CANOE, MOM, FENCE, PASSPORT, GATE], 1):
        assert f'{number}. "{title}"' in reply, reply
    assert DUE_REMINDERS_OPENING not in reply


@pytest.mark.asyncio
@pytest.mark.parametrize("message", ["clear", "clear my reminders", "clear my tasks"])
async def test_an_ask_that_names_no_kind_or_says_reminders_keeps_the_due_reminders(
    monkeypatch, service, rows, message
):
    """``tasks`` is not a word the noun rule reads as to-do (``reminder_copy.said_noun``),
    so it names no kind. Pinned as it stands; widening that list is not this issue."""
    rows[:] = _account()
    reply = await _clear(monkeypatch, service, message)
    assert reply.startswith(DUE_REMINDERS_OPENING + "\n\n"), reply
    assert f'1. "{MOM}"' in reply
    for title in (CANOE, FENCE, PASSPORT, GATE):
        assert title not in reply


@pytest.mark.asyncio
async def test_a_number_after_the_to_do_list_picks_the_line_shown(monkeypatch, service, rows):
    """The list shown is the list a number is read against: line 3 is the fence."""
    rows[:] = _account()
    await _clear(monkeypatch, service, "clear my to-dos")
    shown = cc.get_or_create_context("s1", USER).last_numbered_list
    assert shown is not None
    assert [str(i) for i in shown.ids][2] == str(rows[2].id)
