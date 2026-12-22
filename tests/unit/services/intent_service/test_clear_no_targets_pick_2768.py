"""Issue 2768: a clear ask that names no to-do gets a question, not a false sentence.

Measured on main, 2026-12-21 (18 whole turns): the router read ``clear my to-dos`` as
``clear_todos`` with ``["all"]``, but ``clear_todos`` is not live, so the reading was
dropped and the classifier's copy of the turn reached ``run_clear_todos`` with no
targets. It answered ``Nothing matched after the exceptions. Nothing has been
changed.``, though nobody had named an exception.

Arch (mail 01MADQZNYTZ55CZ2JK5KZB1F7K): with no targets and no exclusions the handler
does not know which to-dos are meant. It asks which, over the numbered list, with the
pick armed. It never infers "all". CXO's opening (mail 01MADR825DZV63SW6NW1KTRJEQ).

Layer: the real ``IntentService.process_intent`` and clear flow. Replaced: the to-do
service (a list in memory) and the classifier's result. No model is called.
"""

import pytest

from services.intent_service import clear_todos as ct
from services.intent_service.delete_todo_pick import CLEAR_SHOWN_ROWS_QUESTION
from tests.unit.services.intent_service.test_numbered_delete_always_asks_2675 import (  # noqa: F401
    _USER,
    _say,
    _session,
    _todo,
    service,
    todos,
)

OPENING = "I'm not sure which to-do you mean to clear. Here they are:"
EXCEPTIONS = "Nothing matched after the exceptions. Nothing has been changed."
LEFT_OUT = 'Nothing matched after leaving out "urgent task". Nothing has been changed.'
LIVE = "complete_todo,delete_todo"


@pytest.fixture(autouse=True)
def _live(monkeypatch):
    monkeypatch.setenv("PIPER_INVERSION_LIVE_CATEGORIES", LIVE)


def _armed(service, sid):
    return service.workflow_offer_service.peek_pending_offer(sid, user_id=_USER)


@pytest.mark.asyncio
@pytest.mark.parametrize("targets", [None, []], ids=["no args", "empty targets"])
@pytest.mark.parametrize("message", ["clear my to-dos", "clear all my to-dos"])
async def test_a_clear_that_names_nothing_asks_which(monkeypatch, service, todos, targets, message):
    """Fails before the fix: the reply was the exceptions sentence and nothing was armed."""
    sid = _session()

    out = await _say(
        monkeypatch, service, sid, message, router_targets=targets, action="clear_todos"
    )

    assert out.message == (
        f'{OPENING}\n\n1. "urgent task"\n2. "renew the domain"\n3. "book the venue"\n\n'
        f"{CLEAR_SHOWN_ROWS_QUESTION}"
    )
    assert EXCEPTIONS not in out.message
    assert todos["deleted"] == [] and todos["completed"] == []
    assert _armed(service, sid) is not None  # a pick, over the shown lines


@pytest.mark.asyncio
async def test_identical_titles_are_one_line_with_their_count(monkeypatch, service, todos):
    todos["todos"][:] = [_todo("call mom") for _ in range(4)] + [_todo("call mom tomorrow")]
    sid = _session()

    out = await _say(monkeypatch, service, sid, "clear my to-dos", action="clear_todos")

    assert out.message.startswith(f"{OPENING}\n\n1. ")
    assert out.message.count("call mom") == 2  # two lines, not five
    assert "4" in out.message.splitlines()[2]
    assert todos["deleted"] == [] and todos["completed"] == []


@pytest.mark.asyncio
async def test_it_never_infers_all(monkeypatch, service, todos):
    """The verb question over every row is what ``["all"]`` gets; no targets must not."""
    sid = _session()

    named = await _say(
        monkeypatch,
        service,
        _session(),
        "clear my to-dos",
        router_targets=["all"],
        action="clear_todos",
    )
    bare = await _say(monkeypatch, service, sid, "clear my to-dos", action="clear_todos")

    assert named.message.startswith("You want to clear 3 to-dos:")
    assert not bare.message.startswith("You want to clear")
    assert not (_armed(service, sid)["pending_action"] or {}).get(ct.CLEAR_TODOS_RESOLVER_MARKER)


@pytest.mark.asyncio
async def test_a_named_exception_that_leaves_nothing_is_named(monkeypatch, service, todos):
    """CXO (mail 01MADSFG2DS8RE2ZBVQD6BBKDD): the sentence names what was left out."""
    from services.domain.models import Intent
    from services.shared_types import IntentCategory

    sid = _session()
    message = "clear urgent task except urgent task"
    intent = Intent(
        category=IntentCategory.EXECUTION,
        action="clear_todos",
        original_message=message,
        confidence=0.95,
        context={
            "original_message": message,
            "inversion_args": {"targets": ["name:urgent task"], "exclude": ["name:urgent task"]},
        },
    )

    out = await ct.run_clear_todos(intent, sid, _USER, service)

    assert out.message == LEFT_OUT
    assert _armed(service, sid) is None


@pytest.mark.asyncio
async def test_exclusions_with_no_targets_get_the_pick(monkeypatch, service, todos):
    """Arch (mail 01MADTW48HNVYY2QDT1KYJQ005): an exclusion alone does not say what to
    clear. Code does not read "everything except" into it, and it must not say that an
    exclusion left nothing."""
    from services.domain.models import Intent
    from services.shared_types import IntentCategory

    sid = _session()
    message = "clear my to-dos except urgent task"
    intent = Intent(
        category=IntentCategory.EXECUTION,
        action="clear_todos",
        original_message=message,
        confidence=0.95,
        context={"original_message": message, "inversion_args": {"exclude": ["name:urgent task"]}},
    )

    out = await ct.run_clear_todos(intent, sid, _USER, service)

    assert out.message.startswith(f"{OPENING}\n\n1. ")
    assert "leaving out" not in out.message and EXCEPTIONS not in out.message
    assert todos["deleted"] == [] and todos["completed"] == []
    assert _armed(service, sid) is not None


def test_the_sentence_never_renders_an_empty_name():
    """With no exclusion to name it says CXO's fallback (mail 01MADYWKS2XMZTD39R3KY34EF8),
    never the old sentence about exceptions nobody named."""
    said = ct._nothing_left_sentence([])
    assert said == "I couldn't find a to-do that matches that. Nothing has been changed."
    assert said != EXCEPTIONS and '""' not in said


def test_two_exclusions_are_joined_with_and():
    assert ct._nothing_left_sentence(["name:urgent task", "2"]) == (
        'Nothing matched after leaving out "urgent task" and "2". Nothing has been changed.'
    )


@pytest.mark.asyncio
async def test_an_empty_list_still_says_there_is_nothing_to_clear(monkeypatch, service, todos):
    todos["todos"][:] = []

    out = await _say(monkeypatch, service, _session(), "clear my to-dos", action="clear_todos")

    assert out.message.startswith("You have no ")
