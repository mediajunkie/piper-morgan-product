"""Issue 2873: "delete 9" with no list shown binds no row.

Concept: a number binds only to a line the person was shown, on a delete as on a complete.

Served on beta 10a5c8d640 (Web, 2026-12-27, mail 01MAWF6MZF4PGPBXHNR5MYVBR7): an
account with thirty open to-dos, no list shown. ``delete 9`` answered ``Delete the
to-do "draft the launch checklist"? (yes/no)``, a row the person had never seen at 9.
Issue 2867's pins used five rows, so 9 was past the end and the fault
did not show.

The cause (Arch, mail 01MAWF94T3NT93BSM0G0HD5HNZ): the delete gate's number leg
(``destructive_confirm.build_todo_delete_confirmation``) armed the confirm for the
Nth row in stored order when no list was recorded. Ruled: with no list shown the
gate passes through and arms nothing; the handler lists every open to-do, numbered,
and asks which.

Layer: the real ``IntentService.process_intent`` with the classifier's result fixed
per turn and the to-do store a list in memory (the fixtures of
``test_numbered_delete_always_asks_2675.py``); and the gate called directly. No
router model, no served chat.
"""

import pytest

from services.domain.models import Intent
from services.intent_service import destructive_confirm as dc
from services.shared_types import IntentCategory
from tests.unit.services.intent_service.test_number_reads_every_open_todo_2867 import (
    DELETE_TAIL,
    NO_LIST_TODOS,
    _say,
    _show_todos,
)
from tests.unit.services.intent_service.test_numbered_delete_always_asks_2675 import (  # noqa: F401
    _USER,
    _session,
    _todo,
    service,
    todos,
)

TITLES = [f"errand {chr(ord('a') + n)}" for n in range(12)]


def _twelve():
    return [_todo(title) for title in TITLES]


def _pending_kind(service, sid):
    offer = service.workflow_offer_service.peek_pending_offer(sid)
    return ((offer or {}).get("pending_action") or {}).get("kind")


@pytest.mark.asyncio
@pytest.mark.parametrize("number", ["9", "2", "12"])
@pytest.mark.parametrize("road", ["router", "classifier"])
async def test_a_number_in_range_with_no_list_shown_lists_the_todos_and_binds_no_row(
    monkeypatch, service, todos, number, road
):
    """Before: ``Delete the to-do "errand i"? (yes/no)`` for ``delete 9``."""
    todos["todos"] = _twelve()
    sid = _session()
    targets = [number] if road == "router" else None
    out = await _say(monkeypatch, service, sid, f"delete {number}", targets, "delete_todo")
    assert out.message.startswith(NO_LIST_TODOS + "\n\n"), out.message
    assert f'1. "{TITLES[0]}"' in out.message and f'9. "{TITLES[8]}"' in out.message
    assert out.message.endswith(DELETE_TAIL)
    assert "(yes/no)" not in out.message and "Delete the to-do" not in out.message
    assert _pending_kind(service, sid) != dc.DESTRUCTIVE_CONFIRM_KIND
    assert todos["deleted"] == []


@pytest.mark.asyncio
async def test_two_numbers_with_no_list_shown_list_the_todos_too(monkeypatch, service, todos):
    """CXO's row on issue 2873: ``delete 1 and 2``."""
    todos["todos"] = _twelve()
    sid = _session()
    out = await _say(monkeypatch, service, sid, "delete 1 and 2", ["1", "2"], "delete_todo")
    assert out.message.startswith(NO_LIST_TODOS + "\n\n"), out.message
    assert out.message.endswith("I can delete one to-do at a time for now. " + DELETE_TAIL)
    assert "(yes/no)" not in out.message
    assert _pending_kind(service, sid) != dc.DESTRUCTIVE_CONFIRM_KIND
    assert todos["deleted"] == []


@pytest.mark.asyncio
async def test_a_yes_after_the_list_deletes_nothing(monkeypatch, service, todos):
    """The reply asked which one. A yes names none, so no row goes."""
    todos["todos"] = _twelve()
    sid = _session()
    await _say(monkeypatch, service, sid, "delete 9", ["9"], "delete_todo")
    await _say(monkeypatch, service, sid, "yes", None, "delete_todo")
    assert todos["deleted"] == []


@pytest.mark.asyncio
@pytest.mark.parametrize("road", ["router", "classifier"])
async def test_after_the_list_is_shown_a_number_binds_the_line_shown(
    monkeypatch, service, todos, road
):
    """Unchanged: line 2 as shown gets the one-row question."""
    todos["todos"] = _twelve()
    sid = _session()
    _show_todos(sid, todos["todos"])
    targets = ["2"] if road == "router" else None
    out = await _say(monkeypatch, service, sid, "delete 2", targets, "delete_todo")
    assert out.message == f'Delete the to-do "{TITLES[1]}"? (yes/no)'
    assert todos["deleted"] == []


class _Handlers:
    """What the gate reads from the handlers: the number in the message and the list."""

    def __init__(self, rows):
        from services.intent_service.todo_handlers import TodoIntentHandlers

        self._extract_todo_id = TodoIntentHandlers._extract_todo_id.__get__(self)
        self.todo_service = self
        self._rows = rows

    async def list_todos(self, user_id=None, include_completed=False):
        return list(self._rows)


@pytest.mark.asyncio
@pytest.mark.parametrize("message", ["delete 9", "delete to-do 2", "delete todo 12"])
async def test_the_gate_passes_a_number_through_when_no_list_was_shown(message):
    """Mutation: with the stored-order branch back, the gate arms the Nth stored row."""
    intent = Intent(
        category=IntentCategory.EXECUTION,
        action="delete_todo",
        original_message=message,
        confidence=0.95,
        context={"original_message": message},
    )
    gate = await dc.build_todo_delete_confirmation(intent, _Handlers(_twelve()), _USER, _session())
    assert gate.passthrough is True
    assert gate.offer is None
