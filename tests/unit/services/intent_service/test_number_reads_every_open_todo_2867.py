"""Issue 2867: a number, with a reminder due, reads every open to-do.

Concept: the due reminders are what ``all`` means; they are not the list a number is read against.

Served on beta 9e9895bb84 (Web, 2026-12-27): an account with thirty open to-dos, one
of them a due reminder. ``complete 2`` with no list shown answered ``I haven't shown
you a numbered list yet. Here are your to-dos:`` and then one line, the due reminder.

The cause (reproduced the same day, whole turn): ``TodoIntentHandlers._name_pools``
gave the due reminders as the pool for every ask that was not a name, so a position
or a range was read against them. Measured before the change, with one reminder due
and one upcoming:

- no list shown, ``complete 2``, ``delete 9``, ``delete 1 and 2``: the reply listed
  the one due reminder under "Here are your to-dos";
- after "show my reminders" (two lines), ``complete 2``: ``Number 2 isn't on your list
  any more. You have 1``, while line 2 sat on the list;
- after "show my to-dos" (four lines), ``complete 9``: ``You have 1``;
- after "show my reminders", ``delete 1-2``: the confirm asked about line 1 and said
  nothing of line 2.

CXO's rule (2026-12-27, mail 01MAW1V761CZDYVQ0P6RC6E481): the opening is a claim
about what follows, so what follows is every open to-do, numbered, in the lines and
order "show my to-dos" uses. The due-reminders rule of 2026-10-06 stays on ``all``.

Layer: the real ``IntentService.process_intent`` with the classifier's result fixed
per turn and the to-do store a list in memory (the fixtures of
``test_numbered_delete_always_asks_2675.py``). No router model, no served chat.
"""

from datetime import datetime, timedelta, timezone

import pytest

from services.intent_service.todo_handlers import TodoIntentHandlers, _reads_the_due_reminders
from tests.unit.services.intent_service.test_numbered_delete_always_asks_2675 import (  # noqa: F401
    _USER,
    _classified,
    _session,
    _todo,
    service,
    todos,
)

CANOE, FENCE, MOM, PASSPORT, GATE = (
    "wax the canoe",
    "mend the fence",
    "call mom",
    "renew passport",
    "paint the gate",
)
NO_LIST_TODOS = "I haven't shown you a numbered list yet. Here are your to-dos:"
NO_LIST_REMINDERS = "I haven't shown you a numbered list yet. Here are your reminders:"
COMPLETE_TAIL = (
    "Which one should I complete? Say the number or the name, "
    "or 'never mind' to leave them alone."
)
DELETE_TAIL = (
    "Which one should I delete? Say the number or the name, " "or 'never mind' to leave them alone."
)


def _rows(upcoming: bool = False):
    """Undated rows around a reminder that is due (line 3), as "show my to-dos"
    orders them. ``upcoming`` adds a reminder that is not due yet."""
    due = _todo(MOM)
    due.reminder_date = datetime.now(timezone.utc) - timedelta(days=3)
    rows = [_todo(CANOE), _todo(FENCE), due]
    if upcoming:
        later = _todo(PASSPORT)
        later.reminder_date = datetime.now(timezone.utc) + timedelta(days=3)
        rows.append(later)
    return rows + [_todo(GATE)]


def _numbered(*titles):
    return "\n".join(f'{n}. "{t}"' for n, t in enumerate(titles, 1))


async def _say(monkeypatch, service, sid, message, targets, action):
    _classified(monkeypatch, service, message, router_targets=targets, action=action)
    return await service.process_intent(message=message, session_id=sid, user_id=_USER)


@pytest.mark.parametrize(
    "tokens,expected",
    [
        (["all"], True),
        (["ALL"], True),
        (['"all"'], True),
        (["all", "2"], True),
        (["all", f"name:{MOM}"], True),
        ([], True),
        (["  "], True),
        (["1"], False),
        (["#2"], False),
        (["1-3"], False),
        (["last"], False),
        ([f"name:{MOM}"], False),
        ([MOM, f"name:{GATE}"], False),
        ([f"name:{MOM}", "2"], False),
    ],
)
def test_only_all_or_nothing_named_reads_the_due_reminders(tokens, expected):
    assert _reads_the_due_reminders(tokens) is expected


# ── no list shown ──


@pytest.mark.asyncio
@pytest.mark.parametrize("message,targets", [("complete 2", ["2"]), ("complete 9", ["9"])])
async def test_complete_a_number_with_no_list_shown_lists_every_open_todo(
    monkeypatch, service, todos, message, targets
):
    todos["todos"] = _rows()
    sid = _session()
    out = await _say(monkeypatch, service, sid, message, targets, "complete_todo")
    assert out.message == "\n\n".join(
        [NO_LIST_TODOS, _numbered(CANOE, FENCE, MOM, GATE), COMPLETE_TAIL]
    )
    assert todos["completed"] == []
    # The numbers in the reply are the session's list: a number said next binds.
    out = await service.process_intent(message="2", session_id=sid, user_id=_USER)
    assert todos["completed"] == [FENCE], out.message


@pytest.mark.asyncio
async def test_the_routers_road_and_the_classifiers_road_show_the_same_list(
    monkeypatch, service, todos
):
    """The issue: the roads showed different lists for the same words."""
    replies = []
    for targets in (["2"], None):
        todos["todos"] = _rows()
        out = await _say(monkeypatch, service, _session(), "complete 2", targets, "complete_todo")
        replies.append(out.message)
    assert replies[0] == replies[1]


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "message,targets,lead",
    [
        ("delete 9", ["9"], ""),
        ("delete 1 and 2", ["1", "2"], "I can delete one to-do at a time for now. "),
    ],
)
async def test_delete_with_no_list_shown_lists_every_open_todo(
    monkeypatch, service, todos, message, targets, lead
):
    todos["todos"] = _rows()
    out = await _say(monkeypatch, service, _session(), message, targets, "delete_todo")
    assert out.message == "\n\n".join(
        [NO_LIST_TODOS, _numbered(CANOE, FENCE, MOM, GATE), lead + DELETE_TAIL]
    )
    assert todos["deleted"] == []


@pytest.mark.asyncio
async def test_a_reminder_ask_lists_the_reminders_due_or_not(monkeypatch, service, todos):
    """Said with "reminder", the list is the reminders, never the undated rows. It is
    every reminder, soonest first; before, only the ones already due."""
    todos["todos"] = _rows(upcoming=True)
    out = await _say(
        monkeypatch, service, _session(), "complete reminder 2", ["2"], "complete_todo"
    )
    assert out.message == "\n\n".join([NO_LIST_REMINDERS, _numbered(MOM, PASSPORT), COMPLETE_TAIL])
    assert todos["completed"] == []


@pytest.mark.asyncio
async def test_a_list_of_one_line_shows_its_number(monkeypatch, service, todos):
    """The reply asks for a number, so the one line carries its number."""
    todos["todos"] = [_rows()[2]]
    out = await _say(monkeypatch, service, _session(), "complete 2", ["2"], "complete_todo")
    assert out.message == "\n\n".join([NO_LIST_TODOS, _numbered(MOM), COMPLETE_TAIL])


# ── ``all`` is unchanged ──


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "message,action,question",
    [
        ("complete all", "complete_todo", f'Mark "{MOM}" as done? (yes/no)'),
        ("delete all", "delete_todo", f'Delete the to-do "{MOM}"? (yes/no)'),
    ],
)
async def test_all_still_means_the_due_reminders(
    monkeypatch, service, todos, message, action, question
):
    todos["todos"] = _rows(upcoming=True)
    out = await _say(monkeypatch, service, _session(), message, ["all"], action)
    assert out.message == question
    assert todos["completed"] == [] and todos["deleted"] == []


# ── a list was shown: a number means the line the person saw ──


def _show_reminders(sid, rows):
    """What "show my reminders" records: the reminders, due then upcoming, no groups."""
    shown = [t for t in rows if t.reminder_date is not None]
    TodoIntentHandlers._remember_numbered_list(
        sid, _USER, "reminders", [t.id for t in shown], [t.text for t in shown]
    )


def _show_todos(sid, rows):
    """What "show my to-dos" records: one line per row, with its groups."""
    TodoIntentHandlers._remember_numbered_list(
        sid,
        _USER,
        "todos",
        [t.id for t in rows],
        [t.text for t in rows],
        groups=[[t.id] for t in rows],
    )


@pytest.mark.asyncio
async def test_a_number_on_the_reminders_list_reaches_a_reminder_that_is_not_due(
    monkeypatch, service, todos
):
    """Before: ``Number 2 isn't on your list any more. You have 1``."""
    todos["todos"] = _rows(upcoming=True)
    sid = _session()
    _show_reminders(sid, todos["todos"])
    out = await _say(monkeypatch, service, sid, "complete 2", ["2"], "complete_todo")
    assert todos["completed"] == [PASSPORT], out.message
    assert "isn't on your list" not in out.message


@pytest.mark.asyncio
async def test_a_number_past_the_end_gets_the_whole_list_with_its_true_count(
    monkeypatch, service, todos
):
    """Before: ``There's no number 9 in your to-dos. You have 1``."""
    todos["todos"] = _rows(upcoming=True)
    sid = _session()
    _show_todos(sid, todos["todos"])
    out = await _say(monkeypatch, service, sid, "complete 9", ["9"], "complete_todo")
    assert out.message == "\n\n".join(
        [
            "There's no number 9 in your to-dos. You have 5:",
            _numbered(CANOE, FENCE, MOM, PASSPORT, GATE),
            COMPLETE_TAIL,
        ]
    )
    assert todos["completed"] == []


@pytest.mark.asyncio
async def test_a_delete_range_on_the_reminders_list_names_every_line_of_it(
    monkeypatch, service, todos
):
    """Before: ``Delete the reminder "call mom"? (yes/no)``, with no word about line 2."""
    todos["todos"] = _rows(upcoming=True)
    sid = _session()
    _show_reminders(sid, todos["todos"])
    out = await _say(monkeypatch, service, sid, "delete 1-2", ["1-2"], "delete_todo")
    assert f'1. "{MOM}"' in out.message and f'2. "{PASSPORT}"' in out.message
    assert out.message.startswith("I can delete one reminder at a time for now.")
    assert todos["deleted"] == []
