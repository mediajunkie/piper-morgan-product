"""Issue 2773, the narrow step: on the router's road, a create with no title writes
nothing, arms nothing, and says so.

``create a to-do for tomorrow`` stored a to-do titled ``for tomorrow`` (the regex
extractor's reading; 6 of 6 on main in the 2026-12-22 run). Arch's ruling (mail
01MAFYHTZPJNTZKT2DBK0B626W): no question is armed, because an armed one cannot tell a
title from a non-answer on the router's reading; the reply is a statement that asks
for the whole to-do in one message, and that message goes the ordinary road.

Layer: the real ``IntentService.process_intent`` and handlers. Replaced: the to-do
service (a list in memory) and the classifier's result (the router's road is entered
with fixed arguments). Not a served chat; no model is called.
"""

from types import SimpleNamespace
from uuid import uuid4

import pytest

from services.domain.models import Intent, Todo
from services.intent_service import todo_no_title
from services.intent_service.temporal_utils import read_due_date
from services.shared_types import IntentCategory
from tests.unit.services.intent_service.test_numbered_delete_always_asks_2675 import (  # noqa: F401
    _USER,
    service,
    todos,
)

MESSAGE = "create a to-do for tomorrow"
LINE = (
    "I haven't added anything yet. Tell me what it should say in one message, "
    "for example: 'add a to-do to call the dentist tomorrow'."
)


def line_with(date_words):
    return (
        "I haven't added anything yet. Tell me what it should say in one message, "
        f"and say the date ({date_words}) again, "
        "for example: 'add a to-do to call the dentist tomorrow'."
    )


@pytest.fixture
def created(monkeypatch, todos):
    """Record every create; the row is a real ``Todo`` so the reply formatter runs."""
    from services.todo.todo_management_service import TodoManagementService

    made = []

    async def _create(self, user_id, text, priority="medium", **kwargs):
        row = Todo(id=str(uuid4()), text=text, priority=priority, status="pending", completed=False)
        if kwargs.get("due_date") is not None:
            row.due_date = kwargs["due_date"]
        made.append({"text": text, **kwargs})
        todos["todos"].append(row)
        return row

    monkeypatch.setattr(TodoManagementService, "create_todo", _create)
    return made


async def _send(monkeypatch, service, sid, message, args):
    """Fix the classifier's result: ``create_todo`` on the router's road, with ``args``
    as the router's arguments (``None``: the classifier's road, no arguments)."""
    context = {"original_message": message}
    if args is not None:
        context["inversion_args"] = dict(args)
    intent = Intent(
        category=IntentCategory.EXECUTION,
        action="create_todo",
        original_message=message,
        confidence=0.95,
        context=context,
    )

    async def _classify_multiple(msg, context=None, user_id=None, session_id=None):
        return SimpleNamespace(
            intents=[intent],
            is_multi_intent=False,
            has_greeting=False,
            has_substantive_intent=True,
            primary_intent=intent,
            secondary_intents=[],
        )

    monkeypatch.setattr(service.intent_classifier, "classify_multiple", _classify_multiple)
    return await service.process_intent(message=message, session_id=sid, user_id=_USER)


def _sid():
    return f"sess-2773n-{uuid4()}"


def test_the_lines_are_the_ruled_statements_and_not_questions():
    assert todo_no_title.no_title_line() == LINE
    assert todo_no_title.no_title_line("tomorrow") == line_with("tomorrow")
    for line in (LINE, line_with("tomorrow")):
        assert not line.rstrip().endswith("?")  # nothing is armed, so nothing is asked
        assert "never mind" not in line  # nothing is open, so there is nothing to leave
        assert "keep" not in line  # no date was kept


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "message,args,said",
    [
        (MESSAGE, {"due": "tomorrow"}, line_with("tomorrow")),
        # the key the router used 5 of 6 on 12-22, then the one it used once
        (MESSAGE, {"when": "tomorrow"}, line_with("tomorrow")),
        (MESSAGE, {"due_date": "tomorrow"}, line_with("tomorrow")),
        # Issue 2843 (CXO, mail 01MAQWKWW4546YNJY5G6PNB6PQ): a bare weekday is not read
        # and "on friday" is, so the line gives that form; saying it again would loop.
        (
            "create a to-do for friday",
            {"due": "friday"},
            "I haven't added anything yet. Tell me what it should say in one message, "
            'and say the date as "on friday" or like "Dec 28", '
            "for example: 'add a to-do to call the dentist tomorrow'.",
        ),
        # words the date reader refuses are still quoted, whole, never dropped
        (
            "create a to-do for tomorrow at 3pm",
            {"due": "tomorrow at 3pm"},
            line_with("tomorrow at 3pm"),
        ),
        # Issue 2843 (CXO, mail 01MAQTE1G15ABNCNHGHM1BRM93): words nothing reads now get
        # the line that names the forms that work; saying them again would loop.
        (
            "create a to-do for sometime",
            {"when": "sometime"},
            "I haven't added anything yet. I couldn't read \"sometime\" as a date. Tell me "
            'what it should say in one message, with the date as a day or like "Dec 28", '
            "for example: 'add a to-do to call the dentist tomorrow'.",
        ),
        # no date words at all
        ("add a to-do", {}, LINE),
        # a date word the person did not say is not said back to them
        ("create a to-do", {"due": "tomorrow"}, LINE),
    ],
)
async def test_a_create_with_no_title_writes_nothing_and_arms_nothing(
    monkeypatch, service, todos, created, message, args, said
):
    sid = _sid()

    out = await _send(monkeypatch, service, sid, message, args)

    assert out.message == said
    assert out.success is True
    assert created == []
    assert service.workflow_offer_service.peek_pending_offer(sid, user_id=_USER) is None


@pytest.mark.asyncio
async def test_reversal_without_the_check_the_leftover_words_are_stored(
    monkeypatch, service, todos, created
):
    """The fault this replaces, so the pin above is known to bite."""
    monkeypatch.setattr(todo_no_title, "router_gave_no_title", lambda handlers, intent: False)

    out = await _send(monkeypatch, service, _sid(), MESSAGE, {"due": "tomorrow"})

    assert not out.message.startswith("I haven't added anything yet.")
    assert [c["text"] for c in created] == ["for tomorrow"]


@pytest.mark.asyncio
async def test_the_whole_to_do_in_one_message_stores_the_title_and_the_date(
    monkeypatch, service, todos, created
):
    """The example in both lines, as written (CXO's condition, Arch's pin): the next
    message, said whole, is an ordinary create."""
    out = await _send(
        monkeypatch,
        service,
        _sid(),
        "add a to-do to call the dentist tomorrow",
        {"text": "call the dentist", "due": "tomorrow"},
    )

    assert "add a to-do to call the dentist tomorrow" in LINE
    assert not out.message.startswith("I haven't added anything yet.")
    assert [c["text"] for c in created] == ["call the dentist"]
    assert created[0]["due_date"].date() == read_due_date("tomorrow").date()


@pytest.mark.asyncio
async def test_with_no_router_reading_the_classifiers_road_is_unchanged(
    monkeypatch, service, todos, created
):
    out = await _send(monkeypatch, service, _sid(), MESSAGE, None)

    assert not out.message.startswith("I haven't added anything yet.")


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "args",
    [{"task": "buy oat milk"}, {"items": ["buy oat milk"]}, {"titles": ["buy oat milk"]}],
)
async def test_any_title_from_the_router_is_not_no_title(args):
    from services.intent_service.todo_handlers import TodoIntentHandlers

    intent = SimpleNamespace(context={"inversion_args": args})

    assert todo_no_title.router_gave_no_title(TodoIntentHandlers, intent) is False
