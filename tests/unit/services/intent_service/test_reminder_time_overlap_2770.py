"""Issue 2770: a time word inside an unrelated command is not the answer to "when?".

With "When should I remind you?" open, ``show my calendar for tomorrow`` carried
``tomorrow``, so the handler bound it and saved the pending reminder (reproduced on
main, 2026-12-21: 3 of 3 such commands saved). The handler looked for a time word
before it asked whether the message was another command.

Arch's rule (mail 01MADPM2PCF7E1JRC87DW1GKG0): only when the message carries a time
word AND is command-shaped, the shared armed-turn consult is asked. No concrete
operation, or the reminder's own operation, binds as before. Any other operation at or
above the threshold releases: nothing is saved, the message routes normally, and the
reply starts with CXO's line (mail 01MADPJFAHAY1JZBBT2K5MK3GQ).

Layer: the real ``IntentService.process_intent``, the real handler, consult and floor.
Replaced: the to-do service (a list in memory, creates recorded), the classifier's
result, the router model (a fixed decision per test, callers recorded) and the floor's
model client. Not a served chat; no model is called.
"""

from types import SimpleNamespace
from uuid import uuid4

import pytest

from services.intent_service import inversion_router as ir
from services.intent_service import released_question as rq
from services.intent_service import todo_handlers as th
from tests.unit.services.intent_service.test_numbered_delete_always_asks_2675 import (  # noqa: F401
    _USER,
    _say,
    service,
    todos,
)
from tests.unit.services.intent_service.test_open_question_read_claim_2755 import (  # noqa: F401
    _ask,
    router,
)
from tests.unit.services.intent_service.test_released_whole_turn_2746 import (  # noqa: F401
    ARMING_SET,
    ENV,
    MODEL_REPLY,
    _clean,
    model,
)

FIRST = "remind me to review the beta notes at 25:99"
ASKS_WHEN = "When should I remind you?"
SENTENCE = "I haven't saved that reminder."
LINE = "I haven't saved that reminder. Nothing has been changed."
LIST_HEAD = "You have 3 open to-dos. Here they are:"

COMMANDS = [
    "show my calendar for tomorrow",
    "show my to-dos due tomorrow",
    "list my meetings at 3pm",
]
ANSWERS = ["set it for 3pm", "make it tomorrow at 9", "put it at noon"]


@pytest.fixture
def saves(monkeypatch):
    """Every reminder the turn saves."""
    from services.todo.todo_management_service import TodoManagementService

    made = []

    async def _create(self, **kwargs):
        made.append(kwargs)
        return SimpleNamespace(id=uuid4(), text=kwargs.get("text"))

    monkeypatch.setattr(TodoManagementService, "create_todo", _create)
    return made


async def _arm(monkeypatch, service, first=FIRST):
    monkeypatch.setenv(ENV, ARMING_SET)
    sid = f"sess-2770-{uuid4()}"
    out = await _say(monkeypatch, service, sid, first, action="create_reminder")
    assert ASKS_WHEN in out.message, out.message
    armed = SimpleNamespace(svc=service, sid=sid, user=_USER)
    record = service.workflow_offer_service.peek_pending_offer(sid, user_id=_USER)
    assert record["pending_action"]["kind"] == th.REMINDER_TIME_QUESTION_KIND
    return armed


def _open(armed):
    return armed.svc.workflow_offer_service.peek_pending_offer(armed.sid, user_id=armed.user)


@pytest.mark.asyncio
@pytest.mark.parametrize("message", COMMANDS)
async def test_a_command_with_a_time_word_saves_nothing_and_is_answered(
    monkeypatch, service, todos, router, model, saves, message
):
    """The router reads each as the list operation here; what it reads on the served
    page is the measured run's subject."""
    armed = await _arm(monkeypatch, service)

    out = await _ask(armed, monkeypatch, router, message=message)

    assert saves == [], saves
    assert router.from_handler == [message]  # the handler asked
    assert router.from_consult == [message]  # a READ: the live consult ran
    assert out.message.startswith(f"{LINE}\n\n{LIST_HEAD}"), out.message
    assert out.message.count(SENTENCE) == 1
    assert model.calls == 0
    assert _open(armed) is None


@pytest.mark.asyncio
@pytest.mark.parametrize("message", ANSWERS)
async def test_a_command_shaped_answer_the_router_reads_as_the_reminder_saves(
    monkeypatch, service, todos, router, model, saves, message
):
    """The one positive reading: ``create_reminder`` at or above the threshold."""
    armed = await _arm(monkeypatch, service)
    router.handler = router.consult = ("operation", "create_reminder", {})

    out = await _ask(armed, monkeypatch, router, message=message)

    assert router.from_handler == [message]
    assert len(saves) == 1 and saves[0]["text"] == "review the beta notes", saves
    assert saves[0]["reminder_date"] is not None
    assert "Reminder saved" in out.message
    assert SENTENCE not in out.message


def _confidence(monkeypatch, router, value):
    """The router double answers at 0.95; this lowers what the handler's read sees."""
    inner = router.route

    async def _route(message, session_state=None, **kwargs):
        decision = await inner(message, session_state, **kwargs)
        return ir.RoutingDecision(
            outcome=decision.outcome,
            operation=decision.operation,
            confidence=value,
            rationale="",
            args=dict(decision.args or {}),
        )

    monkeypatch.setattr(ir, "route", _route)


# CXO, verbatim (mail 01MAF8SACAXHM8QV9GXFR59XBS). A drifted word is a bug.
REASK = (
    "Nothing has been saved yet for **review the beta notes** — I wasn't sure that was "
    "the time for it. Tell me when (for example: 'at 3pm tomorrow' or 'in 2 hours'), or "
    "say 'never mind' to drop it."  # the tail's exit word: issue 2779
)

NOT_POSITIVE = [
    (("none", None, {}), 0.95),
    (("clarify", None, {}), 0.6),
    (("operation", "create_reminder", {}), 0.75),  # its own operation, under the threshold
    (("operation", "create_todo", {}), 0.75),  # measured 2026-12-22: this saved 6 of 6
]


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "reading,confidence",
    NOT_POSITIVE,
    ids=["none", "clarify", "own operation under the threshold", "another under the threshold"],
)
async def test_a_reading_that_is_not_positive_asks_again_and_saves_nothing(
    monkeypatch, service, todos, router, model, saves, reading, confidence
):
    """Arch's ruling 3 (mail 01MAF8FGDG8N5V6GFTTGMZTYAP): no reading is not a positive
    reading. The time question is asked again, armed for the same task, and the next
    bare time saves once."""
    armed = await _arm(monkeypatch, service)
    router.handler = router.consult = reading
    _confidence(monkeypatch, router, confidence)

    out = await _ask(armed, monkeypatch, router, message="list my meetings at 3pm")

    assert saves == [], saves
    assert out.message == REASK
    assert SENTENCE not in out.message and "Nothing has been changed" not in out.message
    assert model.calls == 0
    record = _open(armed)
    assert record["pending_action"]["kind"] == th.REMINDER_TIME_QUESTION_KIND
    assert record["pending_action"]["task_text"] == "review the beta notes"

    after = await _ask(armed, monkeypatch, router, message="3pm")

    assert len(saves) == 1 and saves[0]["text"] == "review the beta notes", saves
    assert "Reminder saved" in after.message
    assert _open(armed) is None


@pytest.mark.asyncio
async def test_the_re_ask_cuts_a_long_task_at_sixty_characters(
    monkeypatch, service, todos, router, model, saves
):
    """CXO: the task as the person wrote it, cut at 60 characters then "…". The armed
    task itself is not cut: the next bare time saves the whole of it."""
    task = "review the beta notes and send every open question to the whole design group"
    assert len(task) > th.TIME_UNSURE_TASK_CHARS
    armed = await _arm(monkeypatch, service, first=f"remind me to {task} at 25:99")
    router.handler = router.consult = ("clarify", None, {})

    out = await _ask(armed, monkeypatch, router, message="list my meetings at 3pm")

    assert saves == []
    assert f"**{task[:60]}…** — {th.TIME_UNSURE_DETAIL}" in out.message
    assert task not in out.message

    await _ask(armed, monkeypatch, router, message="3pm")

    assert len(saves) == 1 and saves[0]["text"] == task, saves


@pytest.mark.asyncio
async def test_a_write_of_another_kind_releases_and_is_not_marked(
    monkeypatch, service, todos, router, model, saves
):
    """``create a to-do for tomorrow`` must not save the reminder. The write is not
    dispatched from here: the consult stands down and the turn routes as it always did
    (here the fixed classifier sends it to the floor, which cannot write, so the whole
    line is true)."""
    armed = await _arm(monkeypatch, service)
    router.handler = ("operation", "create_todo", {})
    message = "create a to-do for tomorrow"

    out = await _ask(armed, monkeypatch, router, message=message)

    assert saves == []
    assert router.from_handler == [message]
    assert router.from_consult == []
    assert out.message == f"{LINE}\n\n{MODEL_REPLY}"
    assert _open(armed) is None


@pytest.mark.asyncio
@pytest.mark.parametrize("message", ["tomorrow at 9", "at 3pm tomorrow", "friday at noon"])
async def test_an_answer_that_is_not_command_shaped_asks_no_router(
    monkeypatch, service, todos, router, model, saves, message
):
    """HOST's condition: the ordinary answer costs no call."""
    armed = await _arm(monkeypatch, service)

    out = await _ask(armed, monkeypatch, router, message=message)

    assert router.from_handler == [] and router.from_consult == []
    assert len(saves) == 1, out.message
    assert SENTENCE not in out.message


@pytest.mark.asyncio
async def test_a_command_with_no_time_word_is_read_once_at_the_drop(
    monkeypatch, service, todos, router, model, saves
):
    """Until issue 2771 this question's plain command exit made no read and the model
    wrote the list. The handler still asks nothing; the one read at the drop marks the
    turn and the list operation answers. The question's declared effect is READ, so
    neither line is said."""
    armed = await _arm(monkeypatch, service)

    out = await _ask(armed, monkeypatch, router, message="show my to-dos")

    assert router.from_handler == ["show my to-dos"]  # the drop's read, once
    assert router.from_consult == ["show my to-dos"]
    assert saves == []
    assert out.message.startswith(LIST_HEAD), out.message
    assert SENTENCE not in out.message
    assert model.calls == 0


@pytest.mark.asyncio
async def test_without_the_check_the_command_saves_the_reminder(
    monkeypatch, service, todos, router, model, saves
):
    """Reversal: the fault as reproduced on main."""

    async def _always_save(*a, **kw):
        return th.TIME_READ_SAVE

    monkeypatch.setattr(th, "_read_command_shaped_time_answer", _always_save)
    armed = await _arm(monkeypatch, service)

    out = await _ask(armed, monkeypatch, router, message=COMMANDS[0])

    assert len(saves) == 1
    assert "Reminder saved" in out.message


def _result(intent_data, message="the reply"):
    return SimpleNamespace(message=message, intent_data=intent_data)


def test_on_a_turn_that_may_have_written_only_the_first_sentence_is_said(service):
    """ "Nothing has been changed" is said only when the turn is known not to have
    written, by the release line's own rule. The first sentence is true either way."""
    rq.note_reminder_not_saved()
    wrote = _result({"category": "execution", "action": "create_todo"})
    rq.apply_release_line(service, wrote, "sess-2770-w", _USER)
    assert wrote.message == f"{SENTENCE}\n\nthe reply"

    rq.note_reminder_not_saved()
    read = _result({"category": "query", "action": "list_todos_query"})
    rq.apply_release_line(service, read, "sess-2770-r", _USER)
    assert read.message == f"{LINE}\n\nthe reply"


def test_the_mark_lasts_one_turn_and_no_other_turn_says_the_line(service):
    rq.note_reminder_not_saved()
    rq.apply_release_line(service, _result({"action": "list_todos_query"}), "s-2770-a", _USER)
    later = _result({"category": "query", "action": "list_todos_query"})
    rq.apply_release_line(service, later, "s-2770-a", _USER)
    assert later.message == "the reply"


@pytest.mark.asyncio
async def test_the_handlers_read_shows_the_router_what_is_open(
    monkeypatch, service, todos, router, model, saves
):
    """The catalog candidate (Arch, mail 01MADT4QVS8ZY5ZP8YNGT1NSPK): the handler's own
    read carries the one code-held line that says a reminder is waiting for its time.
    The live consult's call is not this line's road."""
    armed = await _arm(monkeypatch, service)
    seen = []
    inner = router.route

    async def _route(message, session_state=None, **kwargs):
        seen.append((message, getattr(session_state, "pending_offer_summary", None)))
        return await inner(message, session_state, **kwargs)

    monkeypatch.setattr(ir, "route", _route)

    await _ask(armed, monkeypatch, router, message="list my meetings at 3pm")

    assert seen[0] == (
        "list my meetings at 3pm",
        'set a reminder for "review the beta notes"; waiting for the time',
    ), seen
    assert saves == []


def test_the_summary_line_is_the_records_own_and_none_without_one():
    record = th.build_reminder_time_offer("review the beta notes", "u")
    assert th._time_question_summary(record) == (
        'set a reminder for "review the beta notes"; waiting for the time'
    )
    assert th._time_question_summary({"pending_action": {}}) is None
    assert th._time_question_summary({}) is None


def test_the_shared_router_read_is_not_this_questions_road():
    """``read_op_claims_turn`` keeps its five callers and its contract: this question
    asks the shared armed-turn consult, once, naming its own operation."""
    import inspect

    source = inspect.getsource(th._read_command_shaped_time_answer)
    assert "read_op_claims_turn(" not in source
    assert source.count("await classify_armed_reply(") == 1
    assert "answering_operations=_TIME_ANSWER_OPERATIONS" in source
    assert "pending_offer_summary=pending_offer_summary" in source
    assert th._TIME_ANSWER_OPERATIONS == frozenset({"create_reminder"})
    handler = inspect.getsource(th.handle_reminder_time_turn)
    assert handler.count("_read_command_shaped_time_answer(") == 1
    gate = handler.split("_read_command_shaped_time_answer(")[0].rsplit("if (", 1)[1]
    assert "_has_time_signal(text)" in gate and "is_command_shaped(text)" in gate
    # the save is reached from this read only on its one positive reading
    after = handler.split("_read_command_shaped_time_answer(")[1]
    assert "if reading == TIME_READ_RELEASE:" in after and "if reading == TIME_READ_REASK:" in after
    positive = source.split("return TIME_READ_SAVE")[0].rsplit("\n    if ", 1)[1]
    assert "ArmedReplyOutcome.BIND" in positive and "in _TIME_ANSWER_OPERATIONS" in positive
