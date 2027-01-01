"""Issue 2735: an ordinal answer to a grouped delete confirm binds one copy in code
(CXO's ruling, mail 01MAA9VSVH18EMYEQTQNN0FZSP; Arch's conditions (a) to (d), mail
01MAAABJQNM13D4DKSHC3T3HN7).

Served 2026-12-20: after "Delete one of your 4 "call mom" to-dos? (yes/no)", "the first
one" released the confirm and the floor's model wrote the next question itself.

Drives the REAL ``IntentService.process_intent``; only the LLM boundary (a legacy
``delete_todo`` emission) and the to-do store are replaced, as in
``test_named_line_pick_2219.py``. A turn that reached the model would not return the
exact code-written lines asserted here.
"""

import json
from datetime import datetime, timezone
from uuid import uuid4

import pytest

from services.domain.models import Intent, IntentCategory, Todo
from services.intent.intent_service import IntentService
from services.intent_service.classifier import IntentClassifier
from services.intent_service.destructive_confirm import (
    CONFIRM_PENDING_ACTION_WORKFLOW,
    DESTRUCTIVE_CONFIRM_KIND,
    GROUP_COPY_IDS_KEY,
    RESOLVED_TODO_CONTEXT_KEY,
)
from services.intent_service.grouped_confirm_ordinal import (
    PAST_GROUP_REASKED_KEY,
    handle_grouped_confirm_ordinal_turn,
    ordinal_only_position,
)
from services.intent_service.todo_handlers import TodoIntentHandlers
from services.intent_service.workflow_entries import register_default_workflows

_USER = "3f7b8a52-2735-4c00-9e00-000000002735"
_GROUP = 'Delete one of your 3 "review prs" to-dos? (yes/no)'
_ONE = 'Delete the to-do "review prs"? (yes/no)'


class _Emission:
    async def complete(self, task_type=None, **kwargs):
        return json.dumps(
            {
                "category": "execution",
                "action": "delete_todo",
                "confidence": 0.9,
                "reasoning": "delete a todo",
            }
        )


def _todo(text, due=None):
    return Todo(
        id=str(uuid4()),
        text=text,
        priority="medium",
        status="pending",
        completed=False,
        due_date=due,
    )


def _day(d):
    return datetime(2026, 12, d, tzinfo=timezone.utc)  # an all-day due date


def _store(monkeypatch, dues=(None, None, None)):
    from services.todo.todo_management_service import TodoManagementService

    t = [
        _todo("urgent task"),
        _todo("review prs", dues[0]),
        _todo("review prs", dues[1]),
        _todo("review prs", dues[2]),
        _todo("call mom"),
    ]
    state = {"todos": t, "deleted": [], "sid": f"e2e-2735-{uuid4()}"}

    async def _list_todos(self, user_id, include_completed=False):
        return [x for x in state["todos"] if x.id not in set(state["deleted"])]

    async def _delete(self, todo_id, user_id):
        state["deleted"].append(str(todo_id))
        return True

    monkeypatch.setattr(TodoManagementService, "list_todos", _list_todos)
    monkeypatch.setattr(TodoManagementService, "delete_todo", _delete)
    # Shown lines: 1 urgent task, 2 review prs (×3), 3 call mom.
    lines = [[t[0]], [t[1], t[2], t[3]], [t[4]]]
    TodoIntentHandlers._remember_numbered_list(
        state["sid"],
        _USER,
        "todos",
        [line[0].id for line in lines],
        [line[0].text for line in lines],
        groups=[[x.id for x in line] for line in lines],
    )
    return state


@pytest.fixture
def store(monkeypatch):
    return _store(monkeypatch)


@pytest.fixture
def dated(monkeypatch):
    # Copies of one group that differ in due date: Dec 17, none, Dec 19.
    return _store(monkeypatch, dues=(_day(17), None, _day(19)))


def _service():
    register_default_workflows()
    return IntentService(intent_classifier=IntentClassifier(llm_service=_Emission()))


async def _turn(service, state, message):
    return await service.process_intent(message=message, session_id=state["sid"], user_id=_USER)


def _armed(service, state):
    return service.workflow_offer_service.peek_pending_offer(state["sid"], _USER)


def _record(service, state):
    return _armed(service, state)["pending_action"]["intent"].context[RESOLVED_TODO_CONTEXT_KEY]


# ── the armed group confirm carries the copies' ids, in list order ──


@pytest.mark.asyncio
async def test_a_shown_grouped_line_arms_the_confirm_with_its_copies_ids(store):
    service = _service()
    confirm = await _turn(service, store, "delete todo 2")
    assert confirm.message == _GROUP
    rec = _record(service, store)
    assert rec["copies"] == 3
    assert rec[GROUP_COPY_IDS_KEY] == [store["todos"][i].id for i in (1, 2, 3)]
    assert store["deleted"] == []


@pytest.mark.asyncio
async def test_the_pick_path_arms_the_same_record(store):
    """A named delete over several lines asks the pick; picking the grouped line arms
    the group confirm through ``_arm_bound_delete``, with the same ids list."""
    service = _service()
    store["todos"].append(_todo("review prs for alpha"))
    pick = await _turn(service, store, "delete the review prs todos")
    assert "review prs (×3)" in pick.message
    confirm = await _turn(service, store, "review prs")
    assert confirm.message == _GROUP
    assert _record(service, store)[GROUP_COPY_IDS_KEY] == [store["todos"][i].id for i in (1, 2, 3)]


# ── CXO: the ordinal binds that copy, by list order; code asks the one-row confirm ──


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "answer, copy",
    [
        ("the first one", 1),
        ("the second one", 2),
        ("the third one", 3),
        ("the last one", 3),
        ("second", 2),
        ("the 2nd one", 2),
        ("#3", 3),
        ("the third one, please", 3),
    ],
)
async def test_an_ordinal_asks_the_one_row_confirm_and_yes_deletes_that_copy(store, answer, copy):
    service = _service()
    assert (await _turn(service, store, "delete todo 2")).message == _GROUP
    one = await _turn(service, store, answer)
    assert one.message == _ONE  # no date: the copies do not differ
    assert store["deleted"] == []
    rec = _record(service, store)
    assert rec["todo_id"] == store["todos"][copy].id  # Arch (a): bound by id
    assert "copies" not in rec and GROUP_COPY_IDS_KEY not in rec  # a one-row record
    done = await _turn(service, store, "yes")
    assert store["deleted"] == [store["todos"][copy].id]
    assert done.message == 'Deleted the to-do "review prs".'


@pytest.mark.asyncio
async def test_no_after_the_one_row_confirm_deletes_nothing(store):
    service = _service()
    await _turn(service, store, "delete todo 2")
    await _turn(service, store, "the second one")
    declined = await _turn(service, store, "no")
    assert (
        declined.message
        == 'Okay — I won\'t delete the to-do "review prs". Nothing has been changed.'
    )
    assert store["deleted"] == [] and _armed(service, store) is None


# ── issue 2807: a group whose copies differ in due date ──
#
# CXO's ruling on 2735 gave such a group the copy's date in the one-row confirm. Since
# issue 2794 a list line is one title and one due day, so no list shows that group.
# Issue 2807 (Arch) removed the date words: when the recorded copies no longer fall on
# one day, the ordinal gets the list-changed reply and no copy is armed. The three
# tests that asserted the dated confirm are replaced by this one.


@pytest.mark.asyncio
@pytest.mark.parametrize("answer", ["the first one", "the second one", "the third one"])
async def test_an_ordinal_on_a_group_whose_copies_differ_in_day_gets_the_list_changed_reply(
    dated, answer
):
    from services.intent_service.line_day_check import LINE_DAY_CHANGED_FLAG
    from services.intent_service.reminder_copy import LIST_CHANGED_OPENING

    service = _service()
    assert (await _turn(service, dated, "delete todo 2")).message == _GROUP
    out = await _turn(service, dated, answer)
    assert out.message.startswith(LIST_CHANGED_OPENING)
    assert out.intent_data[LINE_DAY_CHANGED_FLAG] is True
    assert "(yes/no)" not in out.message  # no confirm on a copy
    # The list as it stands: the three copies are three lines now.
    assert out.message.count('"review prs"') == 3
    assert dated["deleted"] == []
    # What is armed is a delete pick over the fresh list, never a confirm on a copy.
    armed = _armed(service, dated)
    assert armed["workflow_type"] != "confirm_pending_action"
    await _turn(service, dated, "yes")
    assert dated["deleted"] == []


@pytest.mark.asyncio
@pytest.mark.parametrize("zone_now, changed", [("America/Los_Angeles", False), ("UTC", True)])
async def test_a_zone_change_between_the_confirm_and_the_ordinal_2807(
    monkeypatch, zone_now, changed
):
    """Arch's test on this path. Three copies due at 20:00 UTC on Dec 27 and at 04:00
    and 05:00 UTC on Dec 28 all fall on Dec 27 in Los Angeles: one line. Answered
    there, the ordinal asks the one-row confirm for that copy. Answered after the zone
    changed to UTC they fall on two days: the list-changed reply. Nothing is deleted
    either way, and after the change no copy is armed."""
    from services.intent_service.line_day_check import LINE_DAY_CHANGED_FLAG
    from services.intent_service.reminder_copy import LIST_CHANGED_OPENING
    from services.utils import datetime_utils

    zone = {"name": "America/Los_Angeles"}

    async def _zone(user_id):
        return zone["name"]

    monkeypatch.setattr(datetime_utils, "user_timezone_name", _zone)
    state = _store(
        monkeypatch,
        dues=(
            datetime(2026, 12, 27, 20, 0, tzinfo=timezone.utc),
            datetime(2026, 12, 28, 4, 0, tzinfo=timezone.utc),
            datetime(2026, 12, 28, 5, 0, tzinfo=timezone.utc),
        ),
    )
    service = _service()
    assert (await _turn(service, state, "delete todo 2")).message == _GROUP
    zone["name"] = zone_now
    out = await _turn(service, state, "the second one")
    if changed:
        assert out.message.startswith(LIST_CHANGED_OPENING)
        assert out.intent_data[LINE_DAY_CHANGED_FLAG] is True
        assert _armed(service, state)["workflow_type"] != "confirm_pending_action"
    else:
        assert out.message == _ONE
        assert _record(service, state)["todo_id"] == state["todos"][2].id
    assert state["deleted"] == []


# ── issue 2807 (CXO, mail 01MASE8X0V35HA8X0P9F5P2TCT): the group's confirm is never
# said again with date words that are no longer the line's day ──


def _person_year():
    """The year on the clock of a person with no stored zone, which is the clock the
    product reads for these rows (``datetime_utils.DEFAULT_USER_TIMEZONE``)."""
    from zoneinfo import ZoneInfo

    from services.utils.datetime_utils import DEFAULT_USER_TIMEZONE

    return datetime.now(ZoneInfo(DEFAULT_USER_TIMEZONE)).year


def _due_words(d):
    """The date words the product says for a December 2026 day. The year rule (issue
    2794) adds the year once the person's year is past it, so from 2027-01-01 the confirm
    reads "Dec 19, 2026". The words were written as a bare "Dec 19" and two tests here
    failed from that day on."""
    from services.intent_service.reminder_copy import due_short

    return due_short(_day(d).date(), this_year=_person_year())


_GROUP_DATED = f'Delete one of your 3 "review prs" to-dos (due {_due_words(19)})? (yes/no)'


def _shared_title_store(monkeypatch):
    """The three copies on Dec 19 and a fourth "review prs" on Dec 25: another line
    shares the title, so the group's confirm names its line by date."""
    state = _store(monkeypatch, dues=(_day(19), _day(19), _day(19)))
    state["todos"].append(_todo("review prs", _day(25)))
    return state


@pytest.mark.asyncio
async def test_a_past_size_ordinal_says_the_dated_confirm_again_while_its_day_is_true(
    monkeypatch,
):
    state = _shared_title_store(monkeypatch)
    service = _service()
    assert (await _turn(service, state, "delete todo 2")).message == _GROUP_DATED
    again = await _turn(service, state, "the tenth one")
    assert again.message == _GROUP_DATED
    assert state["deleted"] == []


@pytest.mark.asyncio
async def test_a_past_size_ordinal_does_not_repeat_a_stored_day_that_is_no_longer_true(
    monkeypatch,
):
    """The line's copies all move to Dec 20 after the confirm is armed (what a zone
    change does to a whole line; the dates are set here directly). The confirm's
    stored question says Dec 19. It is not said again: the list as it stands, with the
    day as it is now, and nothing deleted."""
    from services.intent_service.line_day_check import LINE_DAY_CHANGED_FLAG
    from services.intent_service.reminder_copy import LIST_CHANGED_OPENING

    state = _shared_title_store(monkeypatch)
    service = _service()
    assert (await _turn(service, state, "delete todo 2")).message == _GROUP_DATED
    for copy in state["todos"][1:4]:
        copy.due_date = _day(20)
    out = await _turn(service, state, "the tenth one")
    assert out.message.startswith(LIST_CHANGED_OPENING)
    assert out.intent_data[LINE_DAY_CHANGED_FLAG] is True
    assert "Dec 19" not in out.message and "Dec 20" in out.message
    assert state["deleted"] == []


# ── CXO / Arch (b): an ordinal past the group re-asks the group's confirm ──


@pytest.mark.asyncio
@pytest.mark.parametrize("answer", ["the fourth one", "the tenth one", "#7"])
async def test_an_ordinal_past_the_group_asks_the_group_confirm_again(store, answer):
    service = _service()
    await _turn(service, store, "delete todo 2")
    before = dict(_record(service, store))
    again = await _turn(service, store, answer)
    assert again.message == _GROUP
    assert store["deleted"] == []
    assert _record(service, store) == before  # the same record; nothing new armed
    # The group's confirm still works as it did: a yes deletes one copy, the first.
    await _turn(service, store, "yes")
    assert store["deleted"] == [store["todos"][1].id]


@pytest.mark.asyncio
async def test_a_second_past_size_ordinal_in_a_row_releases_the_confirm(store):
    """Arch (01MAAF66KM8SAZ2TJTPA73W2M8): one past-size answer re-asks; two release.
    It cannot repeat forever, and nothing is deleted on the way out."""
    service = _service()
    await _turn(service, store, "delete todo 2")
    first = await _turn(service, store, "the fifth one")
    assert first.message == _GROUP
    assert _armed(service, store)["pending_action"][PAST_GROUP_REASKED_KEY] is True
    second = await _turn(service, store, "the fifth one")
    assert second.message != _GROUP
    # The group's confirm is gone. The released turn goes on as any message does (in
    # this harness it is read as a new delete ask and gets a pick); whatever is armed
    # now is not the confirm, and holds no copy list.
    left = _armed(service, store)
    assert left is None or left.get("workflow_type") != "confirm_pending_action"
    assert store["deleted"] == []
    # Released means released: a yes now reaches nothing.
    await _turn(service, store, "yes")
    assert store["deleted"] == []


@pytest.mark.asyncio
async def test_a_good_ordinal_after_one_past_size_answer_still_binds(store):
    service = _service()
    await _turn(service, store, "delete todo 2")
    await _turn(service, store, "the fifth one")
    one = await _turn(service, store, "the third one")
    assert one.message == _ONE
    await _turn(service, store, "yes")
    assert store["deleted"] == [store["todos"][3].id]


@pytest.mark.asyncio
async def test_the_handler_returns_none_on_the_second_past_size_answer(store):
    service = _service()
    await _turn(service, store, "delete todo 2")
    await _turn(service, store, "#9")
    armed = _armed(service, store)
    out = await handle_grouped_confirm_ordinal_turn(
        armed, "#9", session_id=store["sid"], user_id=_USER, intent_service=service
    )
    assert out is None


# ── Arch (c): every answer this branch does not bind is released as before ──


@pytest.mark.parametrize(
    "answer",
    [
        "yes",
        "no",
        "never mind",
        "the overdue one",
        "delete the first one",
        "the first two",
        "the first and the third",
        "what's on my list?",
        "review prs",
        "",
    ],
)
def test_only_an_ordinal_only_answer_is_a_position(answer):
    assert ordinal_only_position(answer) is None


@pytest.mark.parametrize(
    "answer, position",
    [("the first one", 0), ("Second.", 1), ("the last one", -1), ("#2", 1), ("3", 2)],
)
def test_the_position_an_ordinal_only_answer_names(answer, position):
    assert ordinal_only_position(answer) == position


@pytest.mark.asyncio
async def test_yes_on_the_group_confirm_is_unchanged(store):
    service = _service()
    await _turn(service, store, "delete todo 2")
    done = await _turn(service, store, "yes")
    assert store["deleted"] == [store["todos"][1].id]
    assert done.message == 'Deleted one "review prs". 2 are left on your list.'


@pytest.mark.asyncio
async def test_no_on_the_group_confirm_is_unchanged(store):
    service = _service()
    await _turn(service, store, "delete todo 2")
    await _turn(service, store, "no")
    assert store["deleted"] == [] and _armed(service, store) is None


# ── Arch (d): a record stored before the change binds nothing by ordinal ──


def _old_record(copies, with_ids=None):
    resolved = {"todo_id": "a", "text": "review prs", "number": "2", "noun": "to-do"}
    if copies > 1:
        resolved["copies"] = copies
    if with_ids is not None:
        resolved[GROUP_COPY_IDS_KEY] = with_ids
    intent = Intent(
        category=IntentCategory.EXECUTION,
        action="delete_todo",
        original_message="delete todo 2",
        confidence=1.0,
        context={RESOLVED_TODO_CONTEXT_KEY: resolved},
    )
    return {
        "workflow_type": CONFIRM_PENDING_ACTION_WORKFLOW,
        "question": _GROUP,
        "pending_action": {
            "kind": DESTRUCTIVE_CONFIRM_KIND,
            "action": "delete_todo",
            "intent": intent,
            "summary": 'delete the to-do "review prs"',
        },
    }


class _NoService:
    """Any use of the service by a turn that must bind nothing fails the test."""

    def __getattr__(self, name):
        raise AssertionError(f"the handler touched intent_service.{name}")


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "record",
    [
        _old_record(3),  # armed before the change: a count, no ids
        _old_record(1),  # a one-row confirm
        _old_record(3, with_ids=["a"]),  # a list too short to be a group
    ],
)
async def test_a_record_without_the_group_s_ids_binds_nothing(record):
    out = await handle_grouped_confirm_ordinal_turn(
        record, "the first one", session_id="s", user_id=_USER, intent_service=_NoService()
    )
    assert out is None


@pytest.mark.asyncio
async def test_another_action_s_confirm_is_never_read(store):
    record = _old_record(3, with_ids=["a", "b", "c"])
    record["pending_action"]["action"] = "close_issue"
    out = await handle_grouped_confirm_ordinal_turn(
        record, "the first one", session_id="s", user_id=_USER, intent_service=_NoService()
    )
    assert out is None


# ── Arch (a): the row is re-read by id before the confirm is armed ──


@pytest.mark.asyncio
async def test_a_copy_gone_since_the_ask_arms_nothing(store):
    service = _service()
    await _turn(service, store, "delete todo 2")
    store["deleted"].append(store["todos"][2].id)  # the second copy goes meanwhile
    gone = await _turn(service, store, "the second one")
    assert "I can't find" in gone.message and "nothing has been deleted" in gone.message
    assert _armed(service, store) is None
    assert store["deleted"] == [store["todos"][2].id]
