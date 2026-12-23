"""Issue 2771: one router read where a pending question is dropped.

``process_intent`` pops the session's pending question. When the message is not an
answer, the question is dropped and the message routes on. The live consult stood down
on every such turn unless a handler had marked it, so a list asked for while a question
was open was written by the conversation model (issue 2769's census: 26 of 34 question
kinds dropped with no mark).

The design (``docs/internal/architecture/design-records/2771-one-router-read-where-a-
question-is-dropped-2026-12-21.md``; Arch, mail 01MADPW41B0B3BTST853JJR9C9): at the
drop, one reads-only router read marks the turn when the message is a registered READ.
The consult then runs and dispatches through its own gates. A dropped question whose
declared effect is WRITE or DESTRUCTIVE also says the release line (Arch, mail
01MADQZNYTZ55CZ2JK5KZB1F7K; CXO, mail 01MADQBFSQ1126C43HRB9RHC49).

One test for each road in the census: the generic seam with no handler (the consent
check), a plain offer with no ``pending_action``, and a handler that asks the shared
consult and drops the answer (the reminder's task question).

Layer: the real ``IntentService.process_intent``, the real handlers, consult and floor.
Replaced: the to-do service (a list in memory), the classifier's result, the router
model (a fixed decision per caller, callers recorded) and the floor's model client.
Not a served chat; no model is called.
"""

import pathlib
import subprocess
from uuid import uuid4

import pytest

from services.intent import intent_service as chat
from services.intent_service import inversion_live as il
from services.intent_service import released_question as rq
from services.intent_service.acceptance import declared_axes_for_workflow
from services.shared_types import EffectClass
from tests.unit.services.intent_service.test_numbered_delete_always_asks_2675 import (  # noqa: F401
    _USER,
    _say,
    _show_the_list,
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
    LINE,
    MODEL_REPLY,
    _clean,
    model,
)

ASK = "show my to-dos"
LIST_HEAD = "You have 3 open to-dos. Here they are:"
# Issue 2770's line, CXO's words; ruling A says it on the task question's release too.
NOT_SAVED_SENTENCE = "I haven't saved that reminder."
NOT_SAVED_LINE = "I haven't saved that reminder. Nothing has been changed."


def _consent_check():
    """The generic seam: no handler of its own. Declared DESTRUCTIVE (the shared
    confirm carrier)."""
    return {
        "workflow_type": "confirm_pending_action",
        "question": "Before I do that: is it okay to delete it? (yes/no)",
        "pending_action": {
            "kind": "consent_check",
            "action": "delete_todo",
            "summary": 'delete the to-do "urgent task"',
        },
        "decline_message": "Okay — I haven't deleted anything.",
    }


def _plain_offer():
    """A soft offer: a workflow type and nothing else."""
    return {"workflow_type": "meeting", "trigger_message": "we should meet about this"}


def _armed(service, record):
    from types import SimpleNamespace

    sid = f"sess-2771-{uuid4()}"
    service.workflow_offer_service.set_pending_offer(sid, record, user_id=_USER)
    return SimpleNamespace(svc=service, sid=sid, user=_USER)


def _open(armed):
    return armed.svc.workflow_offer_service.peek_pending_offer(armed.sid, user_id=armed.user)


def _says_the_line(workflow_type):
    axes = declared_axes_for_workflow(workflow_type)
    return axes is not None and axes[0] in (EffectClass.WRITE, EffectClass.DESTRUCTIVE)


# ── The three roads ──────────────────────────────────────────────────────────────


@pytest.mark.asyncio
async def test_a_list_on_a_dropped_consent_check_is_the_operations_reply_with_the_line(
    monkeypatch, service, todos, router, model
):
    """One "yes" from a delete: the list is shown and the person hears it is off."""
    monkeypatch.setenv(ENV, ARMING_SET)
    armed = _armed(service, _consent_check())
    assert _says_the_line("confirm_pending_action")

    out = await _ask(armed, monkeypatch, router)

    assert router.from_handler == [ASK]  # the read at the drop, once
    assert router.from_consult == [ASK]  # and the consult ran on it
    assert out.message.startswith(f"{LINE}\n\n{LIST_HEAD}"), out.message
    assert model.calls == 0
    assert todos["deleted"] == []
    assert _open(armed) is None


# ── One "nothing happened" sentence a reply (CXO 01MAFHND24M29WWASMF5MHTP1M) ─────────
#
# The dropped-confirm line (``dropped_confirm.py``) already closes the reply when a
# one-item or batch to-do write confirm is dropped. Measured on 2771's first tip, the
# release line was said as well on the two batch kinds, 12 of 12. Where the older line
# applies it now stands alone; the release line is withheld.

NOTHING_CHANGED = "Nothing has been changed."


def _session_armed(service, sid):
    from types import SimpleNamespace

    return SimpleNamespace(svc=service, sid=sid, user=_USER)


async def _arm_one_item_delete(monkeypatch, service, todos):
    sid = f"sess-2771-{uuid4()}"
    _show_the_list(sid, todos)
    asked = await _say(monkeypatch, service, sid, "delete to-do 1", router_targets=["1"])
    assert asked.message == 'Delete the to-do "urgent task"? (yes/no)', asked.message
    return _session_armed(service, sid), 'I haven\'t deleted "urgent task".'


async def _arm_batch_delete(monkeypatch, service, todos):
    from uuid import UUID

    from services.domain.models import Intent
    from services.shared_types import IntentCategory

    sid = f"sess-2771-{uuid4()}"
    message = "delete urgent task"
    intent = Intent(
        category=IntentCategory.EXECUTION,
        action="delete_todo",
        original_message=message,
        confidence=0.95,
        context={"original_message": message, "inversion_args": {"targets": ["name:urgent task"]}},
    )
    out = await service.todo_handlers.handle_delete_todo_targets(
        intent, sid, UUID(_USER), service.workflow_offer_service, _USER
    )
    assert out is not None and out[1] is True, out
    return _session_armed(service, sid), 'I haven\'t deleted "urgent task".'


async def _arm_batch_complete(monkeypatch, service, todos):
    sid = f"sess-2771-{uuid4()}"
    _show_the_list(sid, todos)
    asked = await _say(
        monkeypatch,
        service,
        sid,
        "complete to-dos 2 and 3",
        router_targets=["2", "3"],
        action="complete_todo",
    )
    assert "?" in asked.message, asked.message
    return _session_armed(service, sid), "I haven't marked those 2 as done."


OWN_LINE_KINDS = {
    "destructive_action_confirmation": _arm_one_item_delete,
    "todo_batch_delete": _arm_batch_delete,
    "todo_batch_complete": _arm_batch_complete,
}


@pytest.mark.asyncio
@pytest.mark.parametrize("kind", sorted(OWN_LINE_KINDS))
async def test_a_dropped_confirm_with_its_own_line_says_nothing_happened_once(
    monkeypatch, service, todos, router, model, kind
):
    """A list asked for on a dropped delete or complete confirm: the list, then the
    older line. The release line is not said."""
    monkeypatch.setenv(ENV, ARMING_SET)
    armed, own_line = await OWN_LINE_KINDS[kind](monkeypatch, service, todos)
    record = _open(armed)
    assert (record.get("pending_action") or {}).get("kind") == kind, record
    assert _says_the_line(record.get("workflow_type"))  # declared WRITE or DESTRUCTIVE

    out = await _ask(armed, monkeypatch, router)

    assert out.message.startswith(LIST_HEAD), out.message
    assert out.message.rstrip().endswith(own_line), out.message
    assert LINE not in out.message
    assert NOTHING_CHANGED not in out.message
    assert out.message.count("I haven't") == 1, out.message
    assert model.calls == 0
    assert todos["deleted"] == [] and todos["completed"] == []
    assert _open(armed) is None


@pytest.mark.asyncio
@pytest.mark.parametrize("kind", sorted(OWN_LINE_KINDS))
async def test_reversal_without_the_own_line_check_both_lines_are_said(
    monkeypatch, service, todos, router, model, kind
):
    """Reversal: take the check out and the reply says it twice, as measured."""
    monkeypatch.setenv(ENV, ARMING_SET)
    armed, own_line = await OWN_LINE_KINDS[kind](monkeypatch, service, todos)
    monkeypatch.setattr(rq, "_has_own_closing_line", lambda pending_offer: False)

    out = await _ask(armed, monkeypatch, router)

    assert out.message.startswith(f"{LINE}\n\n{LIST_HEAD}"), out.message
    assert out.message.rstrip().endswith(own_line), out.message


def test_a_kind_with_no_line_of_its_own_keeps_the_release_line():
    """The consent check, a plain offer and a hand-built record are not one-item or
    batch to-do confirms, so the release line still applies to them (the whole-turn
    pin for the consent check is the first test in this file)."""
    assert rq._has_own_closing_line(_consent_check()) is False
    assert rq._has_own_closing_line(_plain_offer()) is False
    assert rq._has_own_closing_line(None) is False
    assert rq._has_own_closing_line({"question": 'Delete the to-do "x"? (yes/no)'}) is True


@pytest.mark.asyncio
async def test_a_list_on_a_dropped_plain_offer_is_the_operations_reply(
    monkeypatch, service, todos, router, model
):
    """No ``pending_action`` at all: the common case. The line follows the offer's
    declared effect, read from the registry here and not written into the test."""
    monkeypatch.setenv(ENV, ARMING_SET)
    armed = _armed(service, _plain_offer())

    out = await _ask(armed, monkeypatch, router)

    assert router.from_handler == [ASK]
    assert router.from_consult == [ASK]
    assert model.calls == 0
    head = f"{LINE}\n\n{LIST_HEAD}" if _says_the_line("meeting") else LIST_HEAD
    assert out.message.startswith(head), out.message
    assert _open(armed) is None


@pytest.mark.asyncio
async def test_a_list_on_the_reminders_task_question_is_the_operations_reply(
    monkeypatch, service, todos, router, model
):
    """The task question asks the shared armed-turn consult and drops the answer with
    no mark. The drop marks the turn from the consult's own reading: the router is
    asked once about the message, not twice (Arch, mail 01MAFB47NRY622203PC22RJ40Z).
    CXO's ruling A (mail 01MAFE260G1FAES4ZH898CSY9G): the reply opens with the 2770
    line, exact, then the list. It never also carries the release line."""
    monkeypatch.setenv(ENV, ARMING_SET)
    sid = f"sess-2771-{uuid4()}"
    asked = await _say(monkeypatch, service, sid, "remind me", action="create_reminder")
    assert asked.message.startswith("I didn't catch what you'd like to be reminded about.")
    from types import SimpleNamespace

    armed = SimpleNamespace(svc=service, sid=sid, user=_USER)
    assert not _says_the_line(_open(armed)["workflow_type"])

    out = await _ask(armed, monkeypatch, router)

    assert router.from_handler == [ASK]  # the question's consult; none at the drop
    assert router.from_consult == [ASK]
    assert out.message.startswith(f"{NOT_SAVED_LINE}\n\n{LIST_HEAD}"), out.message
    assert out.message.count(NOT_SAVED_SENTENCE) == 1
    assert LINE not in out.message
    assert model.calls == 0
    assert _open(armed) is None


async def _on_the_task_question(monkeypatch, service):
    from types import SimpleNamespace

    monkeypatch.setenv(ENV, ARMING_SET)
    sid = f"sess-2771-{uuid4()}"
    asked = await _say(monkeypatch, service, sid, "remind me", action="create_reminder")
    assert asked.message.startswith("I didn't catch what you'd like to be reminded about.")
    return SimpleNamespace(svc=service, sid=sid, user=_USER)


@pytest.mark.asyncio
async def test_without_the_consults_reading_the_drop_asks_the_router_again(
    monkeypatch, service, todos, router, model
):
    """Reversal of the reuse: with the reading not kept, the same turn makes a second
    router read at the drop."""
    monkeypatch.setattr(rq, "note_consult_reading", lambda decision: None)
    armed = await _on_the_task_question(monkeypatch, service)

    out = await _ask(armed, monkeypatch, router)

    assert router.from_handler == [ASK, ASK]
    assert out.message.startswith(f"{NOT_SAVED_LINE}\n\n{LIST_HEAD}"), out.message


@pytest.mark.asyncio
async def test_a_write_the_consult_named_is_not_marked_and_not_read_again(
    monkeypatch, service, todos, router, model
):
    """The consult's reading goes through the same gates as a fresh read: a write is
    never marked, so the live consult stands down as before, and the router is still
    asked once."""
    armed = await _on_the_task_question(monkeypatch, service)
    router.handler = ("operation", "delete_todo", {})
    message = "delete the first one"

    out = await _ask(armed, monkeypatch, router, message=message)

    assert router.from_handler == [message]
    assert router.from_consult == []
    assert rq.read_claimed_this_turn() is False
    assert not out.message.startswith(LIST_HEAD)
    # Ruling A: the release says the 2770 line once and never the release line. Here
    # the fixed classifier sends the message to the conversation model, which changes
    # nothing, so the line is whole. (The first-sentence-only case, a turn that wrote
    # or left something armed, is the same function's and is pinned with issue 2770.)
    assert out.message.startswith(f"{NOT_SAVED_LINE}\n\n"), out.message
    assert out.message.count(NOT_SAVED_SENTENCE) == 1
    assert LINE not in out.message


def test_the_consults_reading_lasts_one_turn():
    rq.take_released()
    assert rq.consult_reading_this_turn() is None
    rq.note_consult_reading(object())
    assert rq.consult_reading_this_turn() is not None
    rq.take_released()
    assert rq.consult_reading_this_turn() is None


# ── What the read must not do ────────────────────────────────────────────────────


@pytest.mark.asyncio
async def test_a_write_named_at_the_drop_is_not_marked(monkeypatch, service, todos, router, model):
    """The consult stands down as it did, and the turn routes as it always did (here
    the fixed classifier sends it to the floor)."""
    monkeypatch.setenv(ENV, ARMING_SET)
    armed = _armed(service, _consent_check())
    router.handler = ("operation", "create_todo", {})
    message = "add a to-do to call the bank"

    out = await _ask(armed, monkeypatch, router, message=message)

    assert router.from_handler == [message]
    assert router.from_consult == []
    # Issue 2786: a model-written reply after a dropped write question opens with the line.
    assert out.message == f"{LINE}\n\n{MODEL_REPLY}"
    assert todos["deleted"] == []


@pytest.mark.asyncio
@pytest.mark.parametrize("reading", [("none", None, {}), ("clarify", None, {})])
async def test_a_message_the_router_names_nothing_for_is_not_marked(
    monkeypatch, service, todos, router, model, reading
):
    monkeypatch.setenv(ENV, ARMING_SET)
    armed = _armed(service, _plain_offer())
    router.handler = reading

    out = await _ask(armed, monkeypatch, router, message="thanks, that's helpful")

    assert router.from_consult == []
    assert out.message == MODEL_REPLY
    assert LINE not in out.message


@pytest.mark.asyncio
async def test_a_decline_asks_no_router(monkeypatch, service, todos, router, model):
    monkeypatch.setenv(ENV, ARMING_SET)
    armed = _armed(service, _consent_check())

    out = await _ask(armed, monkeypatch, router, message="no")

    assert router.from_handler == [] and router.from_consult == []
    assert out.message == "Okay — I haven't deleted anything."


@pytest.mark.asyncio
async def test_a_message_the_pre_classifier_claims_asks_no_router_at_the_drop(
    monkeypatch, service, todos, router, model
):
    from services.intent_service.pre_classifier import PreClassifier

    message = "hello"
    assert PreClassifier.pre_classify(message) is not None
    monkeypatch.setenv(ENV, ARMING_SET)
    armed = _armed(service, _plain_offer())

    await _ask(armed, monkeypatch, router, message=message)

    assert router.from_handler == []


# ── Reversal ─────────────────────────────────────────────────────────────────────


@pytest.mark.asyncio
async def test_without_the_read_the_model_writes_the_reply(
    monkeypatch, service, todos, router, model
):
    """The fault as it stood: the consult stands down and the model answers."""

    async def _no_read(*a, **kw):
        return None

    monkeypatch.setattr(il, "read_op_claims_turn", _no_read)
    monkeypatch.setenv(ENV, ARMING_SET)
    armed = _armed(service, _consent_check())

    out = await _ask(armed, monkeypatch, router)

    assert router.from_consult == []
    # Issue 2786: a model-written reply after a dropped write question opens with the line.
    assert out.message == f"{LINE}\n\n{MODEL_REPLY}"
    assert model.calls == 1


# ── The marks and the source ─────────────────────────────────────────────────────


def test_the_release_mark_follows_the_declared_effect_and_needs_the_read_mark():
    rq.take_released()
    rq.note_dropped_question_released("confirm_pending_action")
    assert rq.released_this_turn() is False  # no READ took the turn: nothing is said

    rq.note_read_claimed("list_todos_query")
    rq.note_dropped_question_released("clarify_reminder_task")  # declared READ
    assert rq.released_this_turn() is False
    rq.note_dropped_question_released("no_such_workflow")
    assert rq.released_this_turn() is False
    rq.note_dropped_question_released("standup_complete_todo")  # declared WRITE
    assert rq.released_this_turn() is True
    assert rq.take_released() is True
    assert rq.router_read_asked_this_turn() is False  # cleared with the other marks


def test_an_operation_brought_to_the_mark_counts_as_asked():
    """A handler whose own consult named a write leaves the turn unmarked, and the
    read at the drop does not ask the router a second time."""
    rq.take_released()
    rq.note_read_claimed("create_todo")
    assert rq.armed_turn({"kind": "any"}, False) is True
    assert rq.router_read_asked_this_turn() is True
    rq.take_released()
    rq.note_read_claimed(None)
    assert rq.router_read_asked_this_turn() is False


def test_the_read_at_the_drop_is_one_call_site_behind_its_guards():
    """The chat module calls the helper once, behind the two guards only it can see;
    the helper holds the read and the rest. The helper lives outside the chat module
    because that module is at its line ceiling (issue 2580)."""
    import inspect

    chat_source = pathlib.Path(chat.__file__).read_text()
    assert "read_op_claims_turn(" not in chat_source
    assert chat_source.count("await read_at_drop(") == 1
    caller_guard = chat_source.split("await read_at_drop(", 1)[0].rsplit("if not (", 1)[1]
    assert "_offer_survived_state_question" in caller_guard
    assert "_forwarded_release" in caller_guard

    helper = inspect.getsource(rq.read_at_drop)
    assert helper.count("await read_op_claims_turn(") == 1
    guards, after = helper.split("await read_op_claims_turn(", 1)
    for guard in (
        "not armed_turn(pending_offer, False)",
        "consulted is None and router_read_asked_this_turn()",
        "PreClassifier.pre_classify(message) is not None",
        "if consulted is not None:",
        "read_op_named_by(consulted, session_id=session_id)",
    ):
        assert guard in guards, guard
    consult_source = inspect.getsource(
        __import__(
            "services.intent_service.armed_turn_consult", fromlist=["x"]
        ).classify_armed_reply
    )
    assert consult_source.count("note_consult_reading(decision)") == 1
    call = after.split(")", 1)[0]
    assert "carrier_category" not in call  # the reads-only form
    root = pathlib.Path(__file__).resolve().parents[4]
    hits = subprocess.run(
        ["git", "grep", "-c", "await read_at_drop(", "--", "services"],
        cwd=root,
        capture_output=True,
        text=True,
    ).stdout.split()
    assert hits == ["services/intent/intent_service.py:1"]
