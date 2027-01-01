"""Issue 2820: a due date given with a to-do survives the "which project?" question.

Arch 2026-12-24 (mail 01MAN99HFW13J8Z27AVBPJ2BHD): the question's record binds the
due value the direct create would store, read once when the question is asked; the
answer writes it and says it, and nothing reads a date again on the answer turn.
CXO (mail 01MAN9T5TGZSRB39KRG0KFSGXQ): the question's words do not change; the reply
after the answer says the date in the direct create's clause; a row stored with a
date and a reply that does not say it, or the reverse, is the fault.

LAYER: the create entry, the three question builders and their completions through
their own functions, with the todo service, the project read and the person's time
zone replaced at one seam each. Nothing here calls a router or a database.
DENOMINATOR: the three questions (numbered pick, name answer, no projects), each
asked through the entry and answered; a request with no date; two titles; a re-ask;
a bound value that is not a date.
"""

import types
from datetime import datetime
from unittest.mock import AsyncMock, MagicMock

import pytest

from services.consciousness.todo_consciousness import said_date
from services.domain.models import Intent
from services.intent_service import todo_project_attach as attach
from services.intent_service import workflow_entries
from services.intent_service.temporal_utils import _anchor_now, read_due_date
from services.intent_service.todo_handlers import TodoIntentHandlers
from services.shared_types import IntentCategory

USER = "11111111-1111-1111-1111-111111111111"
ZONE = "America/Los_Angeles"
MSG = "add a to-do to call the dentist tomorrow in the Atlas project"
ARGS = {"text": "call the dentist", "due": "tomorrow", "project": "Atlas"}
TITLE = "call the dentist"


def _project(pid, name):
    return types.SimpleNamespace(id=pid, name=name)


def _handlers():
    h = TodoIntentHandlers.__new__(TodoIntentHandlers)
    calls = []

    async def create_todo(**kwargs):
        calls.append(kwargs)
        return types.SimpleNamespace(
            id=f"t-{len(calls)}",
            text=kwargs["text"],
            priority=kwargs.get("priority", "medium"),
            completed=False,
        )

    h.todo_service = MagicMock()
    h.todo_service.create_todo = AsyncMock(side_effect=create_todo)
    h._calls = calls
    return h


def _intent(message=MSG, args=None):
    return Intent(
        original_message=message,
        category=IntentCategory.EXECUTION,
        action="create_todo",
        confidence=0.95,
        context={"original_message": message, "inversion_args": dict(args or ARGS)},
    )


@pytest.fixture
def world(monkeypatch):
    """The person's projects, their time zone, and the record the entry armed."""
    state = types.SimpleNamespace(projects=[], armed=[])

    async def _active(user_id):
        return list(state.projects) if str(user_id) == USER else []

    async def _zone(user_id):
        return ZONE

    def _arm(intent_service, record, session_id, user_id):
        state.armed.append(record)
        return True

    monkeypatch.setattr(attach, "_active_projects", _active)
    monkeypatch.setattr("services.utils.user_timezone.get_user_timezone", _zone)
    monkeypatch.setattr(attach, "arm_pick", _arm)
    return state


def _expected():
    """The direct create's own reading of "tomorrow" in the person's zone."""
    due = read_due_date("tomorrow", user_timezone=ZONE)
    assert due is not None
    return due, _anchor_now(ZONE).year


def _due_reply(sentence, due, year):
    return f"{sentence[:-1]}, due {said_date(due, year)}."


async def _ask(svc, intent=None):
    return await workflow_entries.run_create_todo_workflow(
        "s1", USER, {"intent": intent or _intent(), "intent_service": svc}
    )


def _no_second_reading(handlers):
    """After the ask, any reading of a date is a failure: the answer writes the bound value.

    Step 0 (issue 2945): the handler's one road to a reading is ``_decide_create_due``
    (the two helpers this used to replace are gone, so replacing them checked nothing).
    The answer turn takes the bound value from the record and never goes back to it."""
    assert not hasattr(handlers, "_read_router_due_date")
    assert not hasattr(handlers, "_router_due_date")
    handlers._decide_create_due = AsyncMock(side_effect=AssertionError("date read again"))


class TestTheNumberedPick:
    async def test_the_question_binds_the_date_and_the_answer_writes_and_says_it(self, world):
        world.projects = [_project("p1", "Atlas"), _project("p2", "atlas")]
        svc = types.SimpleNamespace(todo_handlers=_handlers())
        due, year = _expected()

        asked = await _ask(svc)
        assert svc.todo_handlers._calls == []
        record = world.armed[0]
        assert record["pending_action"]["due"] == due.isoformat()
        assert record["pending_action"]["this_year"] == year
        # CXO: the question's words do not mention the date.
        assert "due" not in asked.message and "tomorrow" not in asked.message

        _no_second_reading(svc.todo_handlers)
        turn = await attach.handle_todo_project_pick_turn(record, "1", "s1", USER, svc)
        call = svc.todo_handlers._calls[0]
        assert call["text"] == TITLE and call["project_id"] == "p1"
        assert call["due_date"] == due
        assert turn["message"] == _due_reply("I've added 'call the dentist' to Atlas.", due, year)
        assert f"due {due:%A}, {due:%B} {due.day}" in turn["message"]

    async def test_a_request_with_no_date_binds_none_and_is_unchanged(self, world):
        world.projects = [_project("p1", "Atlas"), _project("p2", "atlas")]
        svc = types.SimpleNamespace(todo_handlers=_handlers())
        message = "add a to-do to call the dentist in the Atlas project"
        await _ask(svc, _intent(message, {"text": TITLE, "project": "Atlas"}))
        record = world.armed[0]
        assert record["pending_action"]["due"] is None
        assert record["pending_action"]["this_year"] is None

        turn = await attach.handle_todo_project_pick_turn(record, "2", "s1", USER, svc)
        assert "due_date" not in svc.todo_handlers._calls[0]
        assert turn["message"] == "I've added 'call the dentist' to atlas."


class TestTheNameAnswer:
    async def test_no_match_binds_the_date_and_the_named_project_gets_it(self, world):
        world.projects = [_project("p1", "Zephyr"), _project("p2", "Launch")]
        svc = types.SimpleNamespace(todo_handlers=_handlers())
        due, year = _expected()

        await _ask(svc)
        record = world.armed[0]
        assert record["pending_action"]["due"] == due.isoformat()

        _no_second_reading(svc.todo_handlers)
        turn = await attach.handle_todo_project_pick_turn(record, "Zephyr", "s1", USER, svc)
        call = svc.todo_handlers._calls[0]
        assert call["project_id"] == "p1" and call["due_date"] == due
        assert turn["message"] == _due_reply("I've added 'call the dentist' to Zephyr.", due, year)

    async def test_a_reask_by_number_keeps_the_bound_date(self, world):
        world.projects = [_project("p1", "Zephyr"), _project("p2", "zephyr")]
        refs = [
            attach.ProjectRef(id="p1", name="Zephyr"),
            attach.ProjectRef(id="p2", name="zephyr"),
        ]
        first = attach.build_not_found_offer(
            USER, "Atlas", refs, [TITLE], "medium", MSG, "2026-12-25T00:00:00+00:00", 2026
        )
        svc = types.SimpleNamespace(todo_handlers=_handlers())
        turn = await attach.handle_todo_project_pick_turn(first, "Zephyr", "s1", USER, svc)
        assert turn["requires_clarification"] is True and svc.todo_handlers._calls == []
        second = world.armed[0]["pending_action"]
        assert second["due"] == "2026-12-25T00:00:00+00:00" and second["this_year"] == 2026


class TestNoProjects:
    async def test_the_yes_writes_the_bound_date_with_no_project_and_says_it(self, world):
        world.projects = []
        svc = types.SimpleNamespace(todo_handlers=_handlers())
        due, year = _expected()

        await _ask(svc)
        payload = world.armed[0]["pending_action"]
        assert payload["due"] == due.isoformat() and payload["this_year"] == year

        _no_second_reading(svc.todo_handlers)
        out = await attach.run_create_todo_without_project_workflow(
            "s1", USER, {"pending_action": payload, "intent_service": svc}
        )
        call = svc.todo_handlers._calls[0]
        assert "project_id" not in call and call["due_date"] == due
        assert out["message"] == _due_reply(
            "I've added 'call the dentist' without a project.", due, year
        )


class TestWordsThatDoNotReadAsADate:
    async def test_nothing_is_bound_and_nothing_is_stored(self, world):
        """Issue 2524's rule, unchanged: due words the reader cannot read bind no date."""
        # Issue 2928: "by Friday" reads now, so the premise uses words that still do
        # not ("afternoon" is a part of the day; storing only the date would drop it).
        words = "by Friday afternoon"
        assert read_due_date(words) is None  # today's reader; this pins the premise
        world.projects = [_project("p1", "Atlas"), _project("p2", "atlas")]
        svc = types.SimpleNamespace(todo_handlers=_handlers())
        message = f"add a to-do to call the dentist {words} in the Atlas project"
        await _ask(svc, _intent(message, {"text": TITLE, "due": words, "project": "Atlas"}))
        record = world.armed[0]
        assert record["pending_action"]["due"] is None
        await attach.handle_todo_project_pick_turn(record, "1", "s1", USER, svc)
        assert "due_date" not in svc.todo_handlers._calls[0]


class TestWhatIsNotADate:
    async def test_two_titles_store_no_date_and_say_none(self):
        h = _handlers()
        reply = await h.create_titles_in_project(
            ["a b", "c d"],
            "s1",
            USER,
            "medium",
            attach.ProjectRef(id="p1", name="Atlas"),
            due_date=datetime(2026, 12, 25),
            this_year=2026,
        )
        assert all("due_date" not in call for call in h._calls)
        assert "due" not in reply

    @pytest.mark.parametrize("raw", [None, "", "Friday", 20261225, {"d": 1}])
    def test_a_bound_value_that_is_not_a_date_is_no_date(self, raw):
        assert attach.bound_due({"due": raw, "this_year": 2026}) == (None, None)

    def test_a_bound_date_reads_back_with_its_year(self):
        due, year = attach.bound_due({"due": "2027-01-08T00:00:00+00:00", "this_year": 2026})
        assert (due.year, due.month, due.day, year) == (2027, 1, 8, 2026)
        # The year is said when it is not the person's current year (CXO 2026-12-18).
        assert said_date(due, year) == "Friday, January 8, 2027"
