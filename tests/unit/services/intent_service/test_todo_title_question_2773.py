"""Issue 2773, step 1: on the router's road, a create with no title asks.

``create a to-do for tomorrow`` stored a to-do titled ``for tomorrow`` (the regex
extractor's reading). Arch's rule (mail 01MAFFJAEJ94KWT4D9YWB77WST): when the turn
carries the router's arguments and they hold no title, ask CXO's question, keep the
date, write nothing, and never fall to the regex.

Layer: the real ``IntentService.process_intent`` and handlers. Replaced: the to-do
service (a list in memory), the classifier's result (the router's road is entered with
fixed arguments), the router model on the answer turn (a fixed decision) and the
floor's model client. Not a served chat; no model is called.
"""

from types import SimpleNamespace
from uuid import uuid4

import pytest

from services.domain.models import Intent, Todo
from services.intent_service import todo_title_question as tq
from services.intent_service.acceptance import declared_axes_for_workflow
from services.shared_types import EffectClass, IntentCategory
from tests.unit.services.intent_service.test_numbered_delete_always_asks_2675 import (  # noqa: F401
    _USER,
    service,
    todos,
)
from tests.unit.services.intent_service.test_open_question_read_claim_2755 import (  # noqa: F401
    router,
)
from tests.unit.services.intent_service.test_released_whole_turn_2746 import (  # noqa: F401
    ARMING_SET,
    ENV,
    LINE,
    model,
)

MESSAGE = "create a to-do for tomorrow"
ASK_WITH_DATE = (
    "What should the to-do say? I'll keep the date (tomorrow). Say 'never mind' to leave it."
)
ASK_PLAIN = "What should the to-do say? Say 'never mind' to leave it."
REASK_LEAD = "Nothing has been added yet."
DECLINE = "Okay — I haven't added a to-do. Nothing has been changed."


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


def _create_turn(monkeypatch, service, message, args):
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


async def _send(monkeypatch, service, sid, message, args):
    _create_turn(monkeypatch, service, message, args)
    return await service.process_intent(message=message, session_id=sid, user_id=_USER)


def _open(service, sid):
    return service.workflow_offer_service.peek_pending_offer(sid, user_id=_USER)


def _sid():
    return f"sess-2773-{uuid4()}"


# ── The ask ──────────────────────────────────────────────────────────────────────


@pytest.mark.asyncio
@pytest.mark.parametrize("key", tq.DUE_WORD_KEYS)
async def test_a_create_with_a_date_and_no_title_asks_and_keeps_the_date(
    monkeypatch, service, todos, created, key
):
    sid = _sid()

    out = await _send(monkeypatch, service, sid, MESSAGE, {key: "tomorrow"})

    assert out.message == ASK_WITH_DATE
    assert created == []  # nothing written
    record = _open(service, sid)
    assert record["pending_action"]["kind"] == tq.TODO_TITLE_QUESTION_KIND
    assert record["pending_action"]["due_words"] == "tomorrow"
    assert record["question"] == ASK_WITH_DATE
    assert record["decline_message"] == DECLINE
    assert out.intent_data.get(tq.PENDING_FLAG) is True


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "message,args",
    [
        ("add a to-do", {}),  # no date at all
        ("create a to-do", {"due": "tomorrow"}),  # a date word the person did not say
    ],
)
async def test_with_no_date_the_question_and_the_way_out_are_asked(
    monkeypatch, service, todos, created, message, args
):
    sid = _sid()

    out = await _send(monkeypatch, service, sid, message, args)

    assert out.message == ASK_PLAIN
    assert created == []
    assert _open(service, sid)["pending_action"]["due_words"] == ""
    assert _open(service, sid)["pending_action"]["unread_due_words"] == ""


# CXO (mail 01MAFT78N68KYRB8DPMFEJ0KGS): the date goes in parentheses as the router gave
# it, so every form reads. Each is pinned through both turns. The last three are the
# forms the reader was widened for (Arch, mail 01MAFT9EC5AWJJNHSQYEVS80HK).
DATE_FORMS = ["tomorrow", "today", "next friday", "next week", "on friday", "in 2 days"]
DATE_FORMS += ["due tomorrow", "friday", "by friday", "Monday"]


@pytest.mark.asyncio
@pytest.mark.parametrize("form", DATE_FORMS)
async def test_every_readable_date_form_is_kept_shown_and_stored(
    monkeypatch, service, todos, created, router, model, form
):
    from services.intent_service.temporal_utils import read_kept_due_date

    sid = _sid()
    asked = await _send(monkeypatch, service, sid, f"create a to-do {form}", {"due": form})

    assert asked.message == (
        f"What should the to-do say? I'll keep the date ({form}). Say 'never mind' to leave it."
    )
    assert created == []

    await _answer(monkeypatch, service, router, sid, "call the dentist")

    assert [row["text"] for row in created] == ["call the dentist"]
    assert created[0]["due_date"].date() == read_kept_due_date(form).date()


def test_the_plain_create_path_reads_a_bare_weekday_as_before():
    """The widening is for kept words only. The create path's reader is unchanged, so
    issue 2524's pins stand; its weekday forms are issue 2704."""
    from services.intent_service.temporal_utils import read_due_date, read_kept_due_date

    for words in ("friday", "by friday"):
        assert read_due_date(words) is None
        assert read_kept_due_date(words) == read_due_date("on friday")
    for words in ("this friday", "tomorrow at 3pm", "friday the 13th", "sometime"):
        assert read_kept_due_date(words) is None


@pytest.mark.asyncio
@pytest.mark.parametrize("words", ["sometime", "tomorrow at 3pm", "this friday"])
async def test_date_words_that_cannot_be_read_are_said_and_no_date_is_stored(
    monkeypatch, service, todos, created, router, model, words
):
    """Never dropped in silence (PPM's row 18, CXO's sentence). ``tomorrow at 3pm`` is
    refused whole: a to-do carries a date, not a time, and the sentence quotes all of
    it."""
    sid = _sid()
    asked = await _send(monkeypatch, service, sid, f"create a to-do for {words}", {"due": words})

    assert asked.message == (
        f"What should the to-do say? I couldn't read \"{words}\" as a date, so I'll add it "
        "without one. Say 'never mind' to leave it."
    )
    assert _open(service, sid)["pending_action"]["due_words"] == ""

    out = await _answer(monkeypatch, service, router, sid, "call the dentist")

    assert [row["text"] for row in created] == ["call the dentist"]
    assert "due_date" not in created[0]
    assert out.message == "I've added 'call the dentist' to your list."


@pytest.mark.asyncio
@pytest.mark.parametrize("args", [None, {"text": "call the dentist"}])
async def test_the_example_in_the_fallback_line_works_as_written(
    monkeypatch, service, todos, created, args
):
    """CXO's condition on ``NOT_ARMED_LINE``: never an example that fails."""
    assert "'add to-do: call the dentist'" in tq.NOT_ARMED_LINE

    await _send(monkeypatch, service, _sid(), "add to-do: call the dentist", args)

    assert [row["text"] for row in created] == ["call the dentist"]


@pytest.mark.asyncio
async def test_when_the_question_cannot_be_kept_open_nothing_is_asked(
    monkeypatch, service, todos, created
):
    def _fail(*a, **k):
        raise RuntimeError("store down")

    monkeypatch.setattr(service.workflow_offer_service, "set_pending_offer", _fail)
    sid = _sid()

    out = await _send(monkeypatch, service, sid, MESSAGE, {"due": "tomorrow"})

    assert out.message == (
        "I haven't added anything yet. Tell me what it should say in one message, "
        "for example: 'add to-do: call the dentist'."
    )
    assert created == []


@pytest.mark.asyncio
async def test_reversal_without_the_ask_the_regex_title_is_stored(
    monkeypatch, service, todos, created
):
    """Reversal: take the check out and the old title comes back."""
    monkeypatch.setattr(tq, "router_gave_no_title", lambda handlers, intent, original: False)
    sid = _sid()

    await _send(monkeypatch, service, sid, MESSAGE, {"due": "tomorrow"})

    assert [row["text"] for row in created] == ["for tomorrow"]
    assert _open(service, sid) is None


@pytest.mark.asyncio
async def test_a_router_title_is_created_as_before(monkeypatch, service, todos, created):
    sid = _sid()

    out = await _send(monkeypatch, service, sid, "add a to-do to call mom", {"text": "call mom"})

    assert [row["text"] for row in created] == ["call mom"]
    assert "call mom" in out.message
    assert _open(service, sid) is None


@pytest.mark.asyncio
async def test_the_classifiers_road_is_unchanged_in_step_1(monkeypatch, service, todos, created):
    """No router arguments on the turn: step 2 of the issue, not this change. The
    regex title is still stored, and this pin says so until step 2 lands."""
    sid = _sid()

    await _send(monkeypatch, service, sid, MESSAGE, None)

    assert [row["text"] for row in created] == ["for tomorrow"]


# ── The answer ───────────────────────────────────────────────────────────────────


async def _asked(monkeypatch, service, todos, args=None):
    sid = _sid()
    out = await _send(monkeypatch, service, sid, MESSAGE, args or {"due": "tomorrow"})
    assert out.message == ASK_WITH_DATE
    return sid


async def _answer(monkeypatch, service, router, sid, text, decision=("none", None, {})):
    """The answer turn. ``decision`` is what the armed-turn consult's router returns."""
    router.measuring = True
    router.handler = decision
    _create_turn(monkeypatch, service, text, None)
    return await service.process_intent(message=text, session_id=sid, user_id=_USER)


@pytest.mark.asyncio
async def test_the_answer_is_the_title_as_typed_with_the_kept_date(
    monkeypatch, service, todos, created, router, model
):
    from services.intent_service.temporal_utils import read_due_date

    sid = await _asked(monkeypatch, service, todos)

    out = await _answer(monkeypatch, service, router, sid, "Call the dentist")

    assert [row["text"] for row in created] == ["Call the dentist"]
    assert created[0]["due_date"] is not None
    assert created[0]["due_date"].date() == read_due_date("tomorrow").date()
    assert "Call the dentist" in out.message
    assert _open(service, sid) is None
    assert model.calls == 0


@pytest.mark.asyncio
async def test_with_no_kept_date_the_reply_names_no_date(
    monkeypatch, service, todos, created, router, model
):
    """CXO's check: the reply never names a date the stored row does not carry."""
    sid = _sid()
    asked = await _send(monkeypatch, service, sid, "add a to-do", {})
    assert asked.message == ASK_PLAIN

    out = await _answer(monkeypatch, service, router, sid, "call the dentist")

    assert [row["text"] for row in created] == ["call the dentist"]
    assert "due_date" not in created[0]
    assert out.message == "I've added 'call the dentist' to your list."


@pytest.mark.asyncio
@pytest.mark.parametrize("word", ["never mind", "no"])
async def test_never_mind_and_no_decline_with_cxos_words(
    monkeypatch, service, todos, created, router, model, word
):
    sid = await _asked(monkeypatch, service, todos)

    out = await _answer(monkeypatch, service, router, sid, word)

    assert out.message == DECLINE
    assert created == []
    assert _open(service, sid) is None
    assert model.calls == 0


@pytest.mark.asyncio
async def test_a_bare_yes_asks_again_and_writes_nothing(
    monkeypatch, service, todos, created, router, model
):
    sid = await _asked(monkeypatch, service, todos)

    out = await _answer(monkeypatch, service, router, sid, "yes")

    assert out.message == f"{REASK_LEAD} {ASK_WITH_DATE}"
    assert created == []
    assert _open(service, sid)["pending_action"]["due_words"] == "tomorrow"


@pytest.mark.asyncio
async def test_an_uncertain_reading_asks_again_and_writes_nothing(
    monkeypatch, service, todos, created, router, model
):
    sid = await _asked(monkeypatch, service, todos)

    out = await _answer(
        monkeypatch, service, router, sid, "the dentist thing", decision=("clarify", None, {})
    )

    assert out.message == f"{REASK_LEAD} {ASK_WITH_DATE}"
    assert created == []
    assert _open(service, sid) is not None


@pytest.mark.asyncio
async def test_a_list_asked_for_drops_the_question_with_the_release_line(
    monkeypatch, service, todos, created, router, model
):
    """Another command while the question is open: the consult releases, issue 2771's
    drop reuses its reading, the list runs, and the WRITE-effect question says the
    release line. The kept date goes nowhere."""
    monkeypatch.setenv(ENV, ARMING_SET)
    sid = await _asked(monkeypatch, service, todos)
    from tests.unit.services.intent_service.test_open_question_read_claim_2755 import _ask

    armed = SimpleNamespace(svc=service, sid=sid, user=_USER)
    out = await _ask(armed, monkeypatch, router)

    assert out.message.startswith(f"{LINE}\n\nYou have 3 open to-dos."), out.message
    assert created == []
    assert _open(service, sid) is None
    assert model.calls == 0


def test_the_question_is_registered_as_a_write():
    axes = declared_axes_for_workflow(tq.CLARIFY_TODO_TITLE_WORKFLOW)
    assert axes is not None and axes[0] is EffectClass.WRITE


def test_the_words_are_cxos():
    assert tq.title_question("tomorrow") == ASK_WITH_DATE
    assert tq.title_question("") == ASK_PLAIN
    assert tq.title_question("", "friday the 13th") == (
        "What should the to-do say? I couldn't read \"friday the 13th\" as a date, so I'll add "
        "it without one. Say 'never mind' to leave it."
    )
    assert tq.TITLE_DECLINE == DECLINE
