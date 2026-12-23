"""Issue 2786: the release line on the road where the conversation model writes the reply.

Measured in issue 2750's run of 2026-12-22: with the clear verb question open ("mark
them done, or delete them?"), ``thanks, that's helpful`` got a model-written reply that
promised to clear the to-dos, and no word that the question was off (6 of 6 on both
arms). Two causes, both from source (Lead, mail 01MAG4KZY5FZZ0Z2AQX45RZWN7):

1. The verb question's declared ``effect`` is READ, so the release line never applied to
   it. Four kinds of reader use ``effect``, so it stays. The entry now declares what its
   answer leads to (``answer_leads_to``), and only the release line reads that.
2. The release line needed a READ to have taken the turn. ``thanks`` is not one: the
   conversation model takes the turn. A second mark covers that road.

Arch's ruling (mail 01MAG4Y2FD1AS7Z4KYVPCY0X4N), HOST's three conditions (mail
01MAG4S4C7619JCMMW0MB0YV88), CXO's rule (mail 01MAG4Y583CSP5176WWA56X5SP), PPM's rows
(mail 01MAG4ZHB2JEWQEC4AMTT074TP).

What these pins do NOT show: that the model's reply after the line makes no promise.
That is CXO's bar, measured with a real model in the 2750 rerun.

Layer: the real ``IntentService.process_intent``, the real handlers and floor. Replaced:
the to-do service (a list in memory), the classifier's result, the router model (a fixed
decision) and the floor's model client. Not a served chat; no model is called.
"""

import inspect
import pathlib
from types import SimpleNamespace
from uuid import uuid4

import pytest

from services.intent import intent_service as chat
from services.intent_service import conversational_floor as floor_module
from services.intent_service import offer_principal
from services.intent_service import released_question as rq
from services.intent_service.acceptance import declared_axes_for_workflow
from services.intent_service.workflow_dispatcher import get_registered_workflows
from services.intent_service.workflow_entries import register_default_workflows
from services.shared_types import EffectClass, Outwardness
from tests.unit.services.intent_service.test_dropped_question_read_2771 import (  # noqa: F401
    OWN_LINE_KINDS,
    _armed,
    _consent_check,
    _open,
    _plain_offer,
)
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
    LINE,
    MODEL_REPLY,
    _arm,
    _clean,
    _still_armed,
    model,
)

THANKS = "thanks, that's helpful"
VERB_QUESTION = "clarify_reminder_clear_verb"
CORRECTION_WINDOW = "reminder_clear_correction"
LINE_THEN_REPLY = f"{LINE}\n\n{MODEL_REPLY}"
# What the router said of the message in the measured run, and the two ways it says
# "no operation".
THANKS_READINGS = [("operation", "thanks", {}), ("none", None, {}), ("clarify", None, {})]


# ── The road: a question that leads to a write, dropped, and the model replies ───────


@pytest.mark.asyncio
async def test_thanks_on_the_clear_verb_question_opens_with_the_release_line(
    monkeypatch, service, todos, router, model
):
    """The measured turn. Before this change the reply was the model's alone."""
    armed = await _arm("clear's verb question", monkeypatch, service, todos)
    assert _still_armed(armed)["workflow_type"] == VERB_QUESTION
    router.handler = router.consult = ("operation", "thanks", {})

    out = await _ask(armed, monkeypatch, router, message=THANKS)

    assert out.message == LINE_THEN_REPLY
    assert model.calls == 1
    assert _still_armed(armed) is None
    assert armed.written() == []


@pytest.mark.asyncio
async def test_reversal_without_the_set_site_the_model_replies_alone(
    monkeypatch, service, todos, router, model
):
    """Take the one set site out and the turn is the one measured."""
    monkeypatch.setattr(floor_module, "note_floor_takes_turn", lambda: None)
    armed = await _arm("clear's verb question", monkeypatch, service, todos)
    router.handler = router.consult = ("operation", "thanks", {})

    out = await _ask(armed, monkeypatch, router, message=THANKS)

    assert out.message == MODEL_REPLY


@pytest.mark.asyncio
async def test_reversal_without_the_declared_consequence_the_model_replies_alone(
    monkeypatch, service, todos, router, model
):
    """The verb question's ``effect`` is READ. Without ``answer_leads_to`` it leads to
    no write as far as the line knows, and nothing is said."""
    register_default_workflows()
    monkeypatch.setattr(get_registered_workflows()[VERB_QUESTION], "answer_leads_to", None)
    armed = await _arm("clear's verb question", monkeypatch, service, todos)
    router.handler = router.consult = ("operation", "thanks", {})

    out = await _ask(armed, monkeypatch, router, message=THANKS)

    assert out.message == MODEL_REPLY


@pytest.mark.asyncio
@pytest.mark.parametrize("reading", THANKS_READINGS, ids=["thanks", "none", "clarify"])
async def test_a_dropped_destructive_confirm_opens_with_the_release_line(
    monkeypatch, service, todos, router, model, reading
):
    """The rule is the declared consequence, not a list of kinds: the consent check
    (declared DESTRUCTIVE, no closing line of its own) gets the line on this road too,
    whatever the router made of the message."""
    monkeypatch.setenv(ENV, ARMING_SET)
    armed = _armed(service, _consent_check())
    router.handler = router.consult = reading

    out = await _ask(armed, monkeypatch, router, message=THANKS)

    assert out.message == LINE_THEN_REPLY
    assert todos["deleted"] == [] and todos["completed"] == []
    assert _open(armed) is None


@pytest.mark.asyncio
@pytest.mark.parametrize("reading", THANKS_READINGS, ids=["thanks", "none", "clarify"])
async def test_a_dropped_question_that_leads_to_no_write_says_no_line(
    monkeypatch, service, todos, router, model, reading
):
    """A plain conversational drop, as today."""
    monkeypatch.setenv(ENV, ARMING_SET)
    armed = _armed(service, _plain_offer())
    router.handler = router.consult = reading

    out = await _ask(armed, monkeypatch, router, message=THANKS)

    assert out.message == MODEL_REPLY


@pytest.mark.asyncio
async def test_no_question_open_says_no_line(monkeypatch, service, todos, router, model):
    armed = SimpleNamespace(svc=service, sid=f"sess-2786-{uuid4()}", user=_USER)
    router.handler = router.consult = ("operation", "thanks", {})

    out = await _ask(armed, monkeypatch, router, message=THANKS)

    assert out.message == MODEL_REPLY


@pytest.mark.asyncio
@pytest.mark.parametrize("kind", sorted(OWN_LINE_KINDS))
async def test_a_dropped_confirm_with_its_own_line_still_says_only_that(
    monkeypatch, service, todos, router, model, kind
):
    """2771's rule holds on this road: a record with its own closing line says that
    line and never the release line as well."""
    monkeypatch.setenv(ENV, ARMING_SET)
    armed, own_line = await OWN_LINE_KINDS[kind](monkeypatch, service, todos)
    router.handler = router.consult = ("operation", "thanks", {})

    out = await _ask(armed, monkeypatch, router, message=THANKS)

    assert LINE not in out.message
    assert out.message.count(own_line) == 1, out.message
    assert todos["deleted"] == [] and todos["completed"] == []


# ── A turn that writes carries neither mark ──────────────────────────────────────────


def _marks_at_the_end_of_the_turn(monkeypatch):
    """Record both marks where ``process_intent`` reads them, before they are cleared."""
    seen = []
    real = chat.apply_release_line

    def _spy(intent_service, result, session_id, user_id):
        seen.append({"release": rq.released_this_turn(), "floor": rq.floor_took_drop_this_turn()})
        return real(intent_service, result, session_id, user_id)

    monkeypatch.setattr(chat, "apply_release_line", _spy)
    return seen


@pytest.mark.asyncio
async def test_a_turn_that_dispatches_a_write_carries_neither_mark(
    monkeypatch, service, todos, router, model
):
    """A destructive confirm is open, and the message is another write. The confirm is
    dropped and the write is dispatched. Neither mark is set and no line is said."""
    monkeypatch.setenv(ENV, ARMING_SET)
    armed = _armed(service, _consent_check())
    seen = _marks_at_the_end_of_the_turn(monkeypatch)

    out = await _say(
        monkeypatch,
        service,
        armed.sid,
        "mark renew the domain done",
        router_targets=["name:renew the domain"],
        action="complete_todo",
    )

    assert todos["completed"] == ["renew the domain"], out.message
    assert seen == [{"release": False, "floor": False}]
    assert LINE not in out.message
    assert model.calls == 0


@pytest.mark.asyncio
async def test_reversal_a_mark_set_at_the_drop_would_ride_the_write_turn(
    monkeypatch, service, todos, router, model
):
    """Set the mark at the drop instead of where the model takes the turn, and the
    write turn carries it. The line is still not said: the turn's own result is a
    write, and ``apply_release_line`` checks that separately."""

    def _mark_at_the_drop(pending_offer):
        rq._floor_took_drop.set(True)

    monkeypatch.setattr(rq, "_note_write_question_dropped", _mark_at_the_drop)
    monkeypatch.setenv(ENV, ARMING_SET)
    armed = _armed(service, _consent_check())
    seen = _marks_at_the_end_of_the_turn(monkeypatch)

    out = await _say(
        monkeypatch,
        service,
        armed.sid,
        "mark renew the domain done",
        router_targets=["name:renew the domain"],
        action="complete_todo",
    )

    assert todos["completed"] == ["renew the domain"], out.message
    assert seen == [{"release": False, "floor": True}]
    assert LINE not in out.message


# ── The marks ────────────────────────────────────────────────────────────────────────


def test_the_floor_mark_needs_the_drop_and_never_sets_the_read_mark():
    rq.take_released()
    rq.note_floor_takes_turn()  # no question was dropped this turn
    assert rq.floor_took_drop_this_turn() is False

    rq._note_write_question_dropped({"workflow_type": "clarify_reminder_task"})  # leads to a read
    rq.note_floor_takes_turn()
    assert rq.floor_took_drop_this_turn() is False

    rq._note_write_question_dropped({"workflow_type": "no_such_workflow"})
    rq.note_floor_takes_turn()
    assert rq.floor_took_drop_this_turn() is False

    rq._note_write_question_dropped({"workflow_type": VERB_QUESTION})
    assert rq.floor_took_drop_this_turn() is False  # the drop alone sets nothing
    rq.note_floor_takes_turn()
    assert rq.floor_took_drop_this_turn() is True
    assert rq.read_claimed_this_turn() is False
    assert rq.released_this_turn() is False
    assert rq.armed_turn({"kind": "any"}, False) is True  # the consult still stands down

    assert rq.take_released() is False  # the release mark was never set
    assert rq.floor_took_drop_this_turn() is False  # cleared with the others
    rq.note_floor_takes_turn()
    assert rq.floor_took_drop_this_turn() is False  # and so is the fact of the drop


def test_the_line_on_the_floor_road_needs_the_floors_own_result():
    """The mark alone says nothing. The turn's own result must be the floor's."""

    def _turn(intent_data, **several):
        rq.take_released()
        rq._note_write_question_dropped({"workflow_type": VERB_QUESTION})
        rq.note_floor_takes_turn()
        result = SimpleNamespace(message="reply", intent_data=intent_data, **several)
        offers = SimpleNamespace(peek_pending_offer=lambda session_id, user_id=None: None)
        rq.apply_release_line(
            SimpleNamespace(workflow_offer_service=offers), result, f"s-{uuid4()}", _USER
        )
        return result.message

    assert _turn({"action": "thanks", "floor_hit": True}) == f"{LINE}\n\nreply"
    # a turn of several asks never says it, even with the floor's own flag on its result
    assert _turn({"action": "thanks", "floor_hit": True, "multi_intent_inversion": True}) == "reply"
    assert _turn({"action": "thanks", "floor_hit": True}, multi_intent_orchestrated=True) == "reply"
    assert (
        _turn(
            {"action": "thanks", "floor_hit": True},
            secondary_intents=[{"category": "execution", "action": "create_todo"}],
        )
        == "reply"
    )
    assert _turn({"action": "thanks"}) == "reply"
    assert _turn({"action": "thanks", "floor_hit": False}) == "reply"
    assert _turn({"action": "complete_todo", "floor_hit": True}) == "reply"  # a registered write
    assert _turn({"category": "execution", "action": "thanks", "floor_hit": True}) == "reply"
    assert _turn(None) == "reply"


@pytest.mark.parametrize(
    "workflow_type, leads",
    [
        (VERB_QUESTION, True),
        (CORRECTION_WINDOW, True),
        ("confirm_pending_action", True),  # declared DESTRUCTIVE: the fallback to effect
        ("standup_complete_todo", True),  # declared WRITE
        ("clarify_reminder_task", False),  # declared READ, no consequence declared
        ("no_such_workflow", False),
        (None, False),
    ],
)
def test_what_a_question_leads_to(workflow_type, leads):
    assert rq._leads_to_a_write(workflow_type) is leads


# ── The other readers of the declared effect see what they saw ───────────────────────


@pytest.mark.parametrize("workflow_type", [VERB_QUESTION, CORRECTION_WINDOW])
def test_the_declared_effect_of_the_two_entries_is_unchanged(workflow_type):
    """Acceptance and the generic seam read ``declared_axes_for_workflow``; the
    principal check reads ``_declares_non_read_effect``. Both see READ, as before."""
    assert declared_axes_for_workflow(workflow_type) == (EffectClass.READ, Outwardness.PRIVATE)
    assert offer_principal._declares_non_read_effect({"workflow_type": workflow_type}) is False
    assert get_registered_workflows()[workflow_type].answer_leads_to is EffectClass.DESTRUCTIVE


def test_only_these_two_entries_declare_a_consequence():
    register_default_workflows()
    declared = {k for k, e in get_registered_workflows().items() if e.answer_leads_to is not None}
    assert declared == {VERB_QUESTION, CORRECTION_WINDOW}


def _service_sources():
    root = pathlib.Path(chat.__file__).resolve().parents[2]
    for folder in ("services", "web"):
        for path in sorted((root / folder).rglob("*.py")):
            yield path.relative_to(root).as_posix(), path.read_text()


def test_the_declared_consequence_is_read_in_one_module():
    """Ratchet. ``answer_leads_to`` is declared on the entry class, set on entries and
    read by the release line. A new reader is a new ruling."""
    names = {path for path, text in _service_sources() if "answer_leads_to" in text}
    assert names == {
        "services/intent_service/released_question.py",
        "services/intent_service/workflow_dispatcher.py",
        "services/intent_service/workflow_entries.py",
    }
    readers = {path for path, text in _service_sources() if ".answer_leads_to" in text}
    assert readers == {"services/intent_service/released_question.py"}
    assert inspect.getsource(rq).count(".answer_leads_to") == 2  # one expression, in one helper
    assert ".answer_leads_to" in inspect.getsource(rq._leads_to_a_write)


def test_the_floor_mark_has_one_set_site():
    """Ratchet (Arch; HOST's first condition). The mark is set in one function, that
    function is called from one place, where the conversation model is about to write
    a reply, and it takes nothing from its caller. The READ mark's own set site is
    as it was."""
    calls = {
        path: text.count("note_floor_takes_turn()")
        for path, text in _service_sources()
        if "note_floor_takes_turn()" in text
    }
    assert calls == {
        "services/intent_service/conversational_floor.py": 1,
        "services/intent_service/released_question.py": 1,  # the definition
    }
    respond = inspect.getsource(floor_module.ConversationalFloor.respond)
    assert respond.count("note_floor_takes_turn()") == 1

    whole = inspect.getsource(rq)
    assert whole.count("_floor_took_drop.set(True)") == 1
    assert "_floor_took_drop.set(True)" in inspect.getsource(rq.note_floor_takes_turn)
    assert whole.count("_write_question_dropped.set(True)") == 1
    assert whole.count("_note_write_question_dropped(") == 2  # the definition and the drop
    assert "_note_write_question_dropped(pending_offer)" in inspect.getsource(rq.read_at_drop)
    assert list(inspect.signature(rq.note_floor_takes_turn).parameters) == []

    assert whole.count("_read_claimed.set(True)") == 1
    assert "_read_claimed.set(True)" in inspect.getsource(rq.note_read_claimed)
    for new in (rq.note_floor_takes_turn, rq._note_write_question_dropped):
        assert "_read_claimed" not in inspect.getsource(new)
        assert "_released_this_turn" not in inspect.getsource(new)


# ── A turn of several asks ───────────────────────────────────────────────────────────


def test_the_several_asks_paths_mark_their_results_as_the_check_expects():
    """Ratchet on the trace (Arch's condition). The router's several-asks path takes
    its result's ``intent_data`` from the part that armed or from its first part, and
    marks it; the orchestrated path sets its own flag. If either stops doing so, the
    check in ``_several_asks`` no longer sees that turn and this fails."""
    source = pathlib.Path(chat.__file__).read_text()
    inversion = inspect.getsource(chat.IntentService._maybe_dispatch_multi_intent_inversion)
    assert "or (parts[0].intent_data if parts else {})" in inversion
    assert inversion.count('intent_data["multi_intent_inversion"] = True') == 1
    assert source.count("multi_intent_orchestrated=True") == 1
    assert source.count("_handle_floor_with_context(") == 3  # the definition and two callers
    assert inversion.count("await self._handle_floor_with_context(") == 1
    check = inspect.getsource(rq._several_asks)
    for marker in ("multi_intent_inversion", "multi_intent_orchestrated", "secondary_intents"):
        assert marker in check
    assert "not _several_asks(result, data)" in inspect.getsource(rq.apply_release_line)


def test_the_routers_several_asks_path_gets_the_armed_turn_fact():
    """The other half of the trace: the live consult is told when this turn popped a
    question (``armed_turn``), and the several-asks path runs only when that consult
    stood down for the split reason. ``test_armed_turn_never_reaches_the_sibling_path``
    (issue 1595, unit 4) pins the behaviour through a whole turn."""
    source = pathlib.Path(chat.__file__).read_text()
    assert source.count("turn_had_pending_offer=armed_turn(pending_offer, ") == 1
    assert rq.armed_turn({"kind": "any"}, False) is True
    rq._note_write_question_dropped({"workflow_type": VERB_QUESTION})
    rq.note_floor_takes_turn()
    assert rq.armed_turn({"kind": "any"}, False) is True  # the floor mark does not lift it
    rq.take_released()
