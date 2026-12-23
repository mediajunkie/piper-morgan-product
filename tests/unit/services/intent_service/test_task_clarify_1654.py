"""#1654 — the no-task clarify ask now ARMS a carrier; its answer binds.

PM live 2026-08-18 (during #1648): handle_create_reminder's OTHER honest ask
— the no-task clarify, "I didn't catch what you'd like to be reminded about",
hit twice via the colon-form parse misses — armed NOTHING, so the answer (a
bare task phrase) orphaned into the routing chain: #1648's class, one
question earlier. The fix mirrors the #1648 time-question carrier with a
task-question kind (``reminder_task_question``): the ask arms; the next
turn's answer binds as the TASK; then either the time is already known from
the original message (rare) and the REAL save runs, or the flow chains into
the EXISTING #1648 time question — the full two-question recovery.

The colon-form PARSE miss itself stays #1606/corpus — these tests only pin
that the ask, once fired, holds its answer.

Layer honesty (m-43): the e2e classes drive the REAL
``IntentService.process_intent`` with an explosive LLM — every pinned turn
must resolve deterministically (offer seam or pre-classifier), because the
live failures happened exactly when a turn escaped to the LLM lane. The
turn-handler classes drive ``handle_reminder_task_turn`` at its seam.
"""

from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, patch
from uuid import UUID, uuid4

import pytest

from services.domain.models import Intent
from services.intent.intent_service import IntentService
from services.intent_service.classifier import IntentClassifier
from services.intent_service.soft_invocation import WorkflowOfferService
from services.intent_service.todo_handlers import (
    _TASK_REASK_TAIL,
    _TIME_ASK,
    CLARIFY_REMINDER_TASK_WORKFLOW,
    REMINDER_TASK_QUESTION_KIND,
    REMINDER_TIME_QUESTION_KIND,
    TodoIntentHandlers,
    build_reminder_task_offer,
    handle_reminder_task_turn,
)
from services.intent_service.workflow_entries import register_default_workflows
from services.shared_types import IntentCategory

GATE = "services.intent_service.collaboration_gate"

_USER = "3f7b8a52-1654-4b00-9e00-000000001654"

# PM's transcript shape: the colon-form miss fires the no-task ask. The
# colon form itself isn't pre-classifier-claimed for "remind me:" (that
# parse gap is #1606) — "set a reminder: …" IS claimed deterministically,
# so it is the e2e trigger that reaches the handler with the LLM explosive.
NO_TASK_NO_TIME = "set a reminder: check the oven"
NO_TASK_TIME_KNOWN = "set a reminder: at 3pm tomorrow"
NO_TASK_TIME_UNBINDABLE = "set a reminder: at 25:99"


class _ExplosiveLLM:
    """Any attribute access = the classifier consulted the LLM. Every pinned
    turn must resolve deterministically — the live orphans happened when
    these turns escaped to the LLM lane and the floor claimed them."""

    def __getattr__(self, name):
        raise AssertionError(
            f"LLM boundary touched ({name}) — #1654 turns must resolve "
            "deterministically (offer seam / pre-classifier)"
        )


@pytest.fixture
def svc():
    register_default_workflows()
    clf = IntentClassifier(llm_service=_ExplosiveLLM())
    return IntentService(intent_classifier=clf)


@pytest.fixture(autouse=True)
def _default_armed_consult_binds(monkeypatch):
    """#1886(b): every reminder-task answer turn now runs the shared
    stateless armed-turn router consult (``armed_turn_consult.
    classify_armed_reply``) before binding — replacing this carrier's old
    PreClassifier-only release. Default here to a ``none`` router outcome
    (→ BIND) so tests whose whole point is something else (binding,
    chaining, decline, the explosive-LLM discipline) don't spend a real
    router call or hit the ``_ExplosiveLLM`` sentinel. Tests that need a
    DIFFERENT consult outcome override ``ir.route`` themselves via the SAME
    ``monkeypatch`` fixture instance — their own ``setattr`` call runs
    after this one and wins for the rest of that test."""
    from services.intent_service import inversion_router as ir
    from services.intent_service.inversion_router import RoutingDecision

    async def _route(message, session_state=None, **kwargs):
        # Issue 2782: the reminder task question takes a reply as the task only on a
        # positive create_reminder reading. This stub gives one to that question's own
        # consult, known by the line it passes, and "none" to every other read.
        summary = getattr(session_state, "pending_offer_summary", None) or ""
        if "waiting for what the reminder should say" in summary:
            return RoutingDecision(
                outcome="operation", operation="create_reminder", confidence=0.95
            )
        return RoutingDecision(outcome="none")

    monkeypatch.setattr(ir, "route", _route)


def _pending_offers(service):
    return service.workflow_offer_service._pending_offers


def _mock_todo_service(svc):
    """Swap the real DB-backed TodoManagementService for a mock that records
    the write. The seam under test is binding/chaining, not persistence."""
    mock = MagicMock()
    mock.create_todo = AsyncMock(return_value=SimpleNamespace(id=uuid4(), text="whatever"))
    mock.list_todos = AsyncMock(return_value=[])
    svc.todo_handlers.todo_service = mock
    return mock


async def _fire_no_task_ask(svc, sid, message=NO_TASK_NO_TIME):
    """Turn 1: a deterministically-claimed reminder ask whose task can't be
    extracted — the honest no-task clarify, now arming the carrier."""
    with patch(f"{GATE}._load_preferences", new=AsyncMock(return_value={})):
        return await svc.process_intent(message=message, session_id=sid, user_id=_USER)


def _route_reminder_creation_via_inversion(monkeypatch):
    """#1595 Phase 3 (2026-09-27): REMINDER_PATTERNS deleted — "set a
    reminder: …" no longer claims at the pre-classifier. Routes a FRESH
    (unarmed) turn to create_reminder via the Inversion instead (live flag
    + a deterministic stub router — no LLM call, the explosive-LLM
    discipline above still holds via a different deterministic surface).

    #1886(b): the stub is message-SHAPED, not blanket, because
    ``handle_reminder_task_turn``'s answer turn now ALSO calls ``ir.route``
    (the shared armed-turn consult) — a blanket "always create_reminder
    @0.95" reply would RELEASE every answer turn too (any operation at/above
    threshold releases now, not just READ), re-breaking exactly what this
    class pins. Only the turn-1-shaped "set a reminder: …" trigger gets the
    create_reminder reply; every other message (the armed answer turns)
    gets NONE, i.e. bind — the pre-#1886(b) behavior this class's tests
    assert on."""
    from services.intent_service import inversion_live

    monkeypatch.setenv(inversion_live.LIVE_CATEGORIES_ENV, "create_reminder")

    from services.intent_service import inversion_router as ir
    from services.intent_service.inversion_router import RoutingDecision

    async def _route(message, session_state=None, **kwargs):
        if (message or "").strip().lower().startswith("set a reminder"):
            return RoutingDecision(
                outcome="operation", operation="create_reminder", confidence=0.95
            )
        # Issue 2782: the reminder task question takes a reply as the task only on a
        # positive create_reminder reading. This stub gives one to that question's own
        # consult, known by the line it passes, and "none" to every other read.
        summary = getattr(session_state, "pending_offer_summary", None) or ""
        if "waiting for what the reminder should say" in summary:
            return RoutingDecision(
                outcome="operation", operation="create_reminder", confidence=0.95
            )
        return RoutingDecision(outcome="none")

    monkeypatch.setattr(ir, "route", _route)


def _stub_classify_once(svc, monkeypatch, message, *, category, action):
    """⚠️ DISCOVERED GAP (#1595 Phase 3, 2026-09-27): a turn that arrives
    while a reminder offer is still armed can't reach the Inversion either
    — consult_inversion_live's turn_had_pending_offer guard stands it down
    unconditionally (same mechanism documented in
    test_action_fabrication_1648.py's restatement test). Before Phase 3
    this fell back to the pre-classifier deterministically; now it depends
    on the free-form LLM classifier in PRODUCTION, not just here. Stubbed
    to prove the downstream seam logic is unaffected — not a claim that
    this shape still routes deterministically live."""
    svc.intent_classifier.classify = AsyncMock(
        return_value=Intent(
            category=category,
            action=action,
            confidence=1.0,
            original_message=message,
            context={"original_message": message},
        )
    )


# ---------------------------------------------------------------------------
# 1. PM's transcript shape, pinned e2e — the ask arms; the answer binds.
# ---------------------------------------------------------------------------


class TestNoTaskClarifyEndToEnd:
    pytestmark = pytest.mark.asyncio

    @pytest.fixture(autouse=True)
    def _inversion_routes_reminder_creation(self, monkeypatch):
        _route_reminder_creation_via_inversion(monkeypatch)

    async def test_no_task_ask_arms_the_task_question(self, svc):
        sid = "e2e-1654-arm"
        _mock_todo_service(svc)
        r1 = await _fire_no_task_ask(svc, sid)
        assert "I didn't catch what you'd like to be reminded about" in r1.message
        stored = next(iter(_pending_offers(svc).values()))
        assert stored["pending_action"]["kind"] == REMINDER_TASK_QUESTION_KIND
        assert stored["pending_action"]["original_message"] == NO_TASK_NO_TIME
        # #1665: the armed record carries the rendered ask verbatim.
        assert stored["question"] == r1.message
        # The belt flag rides the result (soft-offer clobber protection).
        assert r1.intent_data.get("reminder_task_question_pending") is True
        assert r1.requires_clarification is True

    async def test_bare_task_answer_chains_into_the_time_question(self, svc):
        """The core AC: a bare task phrase binds and produces the chained
        time question — never an orphaned turn (explosive LLM proves the
        turn resolved at the offer seam)."""
        sid = "e2e-1654-chain"
        mock = _mock_todo_service(svc)
        await _fire_no_task_ask(svc, sid)

        r2 = await svc.process_intent(message="buy milk", session_id=sid, user_id=_USER)
        mock.create_todo.assert_not_awaited()  # no time yet — nothing saved
        assert "**buy milk**" in r2.message
        assert _TIME_ASK in r2.message
        stored = next(iter(_pending_offers(svc).values()))
        assert stored["pending_action"]["kind"] == REMINDER_TIME_QUESTION_KIND
        assert stored["pending_action"]["task_text"] == "buy milk"
        # #1665: the chained arm stores the one rendered time ask.
        assert stored["question"] == _TIME_ASK
        assert r2.intent_data.get("reminder_task_bound") is True
        assert r2.intent_data.get("reminder_time_question_pending") is True

    async def test_full_two_question_recovery(self, svc):
        """The AC chaining test: task answer → time question armed → time
        answer → REAL save (row write + 📅 line), offers drained."""
        sid = "e2e-1654-recovery"
        mock = _mock_todo_service(svc)
        await _fire_no_task_ask(svc, sid)
        await svc.process_intent(message="buy milk", session_id=sid, user_id=_USER)

        r3 = await svc.process_intent(message="at 3pm tomorrow", session_id=sid, user_id=_USER)
        mock.create_todo.assert_awaited_once()
        kwargs = mock.create_todo.await_args.kwargs
        assert kwargs["text"] == "buy milk"
        assert kwargs["reminder_date"] is not None
        assert (kwargs["reminder_date"].hour, kwargs["reminder_date"].minute) == (15, 0)
        assert "Reminder saved" in r3.message
        assert "📅" in r3.message
        assert _pending_offers(svc) == {}

    async def test_answer_carrying_its_own_time_saves_directly(self, svc):
        """An answer that names task AND time ("buy milk at 3pm tomorrow")
        needs no second question — the REAL save runs in one turn, with the
        time expression shed from the saved text."""
        sid = "e2e-1654-answer-time"
        mock = _mock_todo_service(svc)
        await _fire_no_task_ask(svc, sid)
        r2 = await svc.process_intent(
            message="buy milk at 3pm tomorrow", session_id=sid, user_id=_USER
        )
        mock.create_todo.assert_awaited_once()
        kwargs = mock.create_todo.await_args.kwargs
        assert kwargs["text"] == "buy milk"
        assert kwargs["reminder_date"].hour == 15
        assert "Reminder saved" in r2.message
        assert "📅" in r2.message
        assert _pending_offers(svc) == {}

    async def test_time_already_known_saves_on_task_answer(self, svc):
        """The rare half of the AC: the original message carried a bindable
        time ("set a reminder: at 3pm tomorrow" — task lost, time parsed) —
        the task answer completes it and the REAL save runs, no second
        question."""
        sid = "e2e-1654-time-known"
        mock = _mock_todo_service(svc)
        r1 = await _fire_no_task_ask(svc, sid, message=NO_TASK_TIME_KNOWN)
        assert "I didn't catch what you'd like to be reminded about" in r1.message

        r2 = await svc.process_intent(message="check the oven", session_id=sid, user_id=_USER)
        mock.create_todo.assert_awaited_once()
        kwargs = mock.create_todo.await_args.kwargs
        assert kwargs["text"] == "check the oven"
        assert kwargs["reminder_date"].hour == 15
        assert "Reminder saved" in r2.message
        assert "📅" in r2.message
        assert _pending_offers(svc) == {}

    async def test_unbindable_original_time_chains_with_honest_echo(self, svc):
        """Original carried an explicit-but-unbindable time (at 25:99): the
        task binds, and the chain echoes the inability honestly — never a
        silently-guessed default (#1490 invariant)."""
        sid = "e2e-1654-unbindable-orig"
        mock = _mock_todo_service(svc)
        await _fire_no_task_ask(svc, sid, message=NO_TASK_TIME_UNBINDABLE)
        r2 = await svc.process_intent(message="check the oven", session_id=sid, user_id=_USER)
        mock.create_todo.assert_not_awaited()
        assert "25:99" in r2.message
        assert _TIME_ASK in r2.message
        stored = next(iter(_pending_offers(svc).values()))
        assert stored["pending_action"]["kind"] == REMINDER_TIME_QUESTION_KIND
        assert stored["pending_action"]["task_text"] == "check the oven"

    async def test_imperative_verb_task_phrase_binds(self, svc):
        """The discrimination pin: "check in with the team" is this ask's
        own example copy AND starts with a supplement-regex verb head — it
        must BIND as the task (the #1654 carrier discriminates by
        pre-classifier claim, not by is_command_shaped, precisely so
        imperative task phrases survive)."""
        sid = "e2e-1654-imperative"
        mock = _mock_todo_service(svc)
        await _fire_no_task_ask(svc, sid)
        r2 = await svc.process_intent(
            message="check in with the team", session_id=sid, user_id=_USER
        )
        mock.create_todo.assert_not_awaited()
        assert "**check in with the team**" in r2.message
        assert _TIME_ASK in r2.message
        stored = next(iter(_pending_offers(svc).values()))
        assert stored["pending_action"]["task_text"] == "check in with the team"

    async def test_off_intent_command_releases_and_routes(self, svc, monkeypatch):
        """The carrier's off-intent rule: a command releases the question
        via the pop and routes normally (here the deterministic
        reminders-list handler answers).

        #1899 (2026-09-27) RESTORES the pin #1595 Phase 3 narrowed: "list my
        reminders" no longer claims at the pre-classifier
        (REMINDER_QUERY_PATTERNS deleted — see the prior version of this
        test's docstring for the discovered-gap record), but the carrier's
        reads-only release now recovers it — ``handle_reminder_task_turn``'s
        second oracle (``inversion_live.read_op_claims_turn``) consults the
        router DIRECTLY, bypassing ``consult_inversion_live``'s
        ``turn_had_pending_offer`` stand-down (exactly the erosion #1899
        closes), and releases on the live-flagged READ verdict the stub
        below supplies.

        Once released, the REST of this turn's routing still hits that same
        ``turn_had_pending_offer`` stand-down — a DIFFERENT, documented seam
        #1899 doesn't touch (the pop already happened this turn) — which
        takes the turn to the LLM classifier lane. Stubbed once (the same
        idiom ``test_full_restatement_routes_normally`` uses for the same
        reason) so the turn stays deterministic and this test proves the
        RELEASE, not the classifier's judgment."""
        from services.intent_service import inversion_live
        from services.intent_service import inversion_router as ir
        from services.intent_service.inversion_router import RoutingDecision

        sid = "e2e-1654-offintent"
        mock = _mock_todo_service(svc)
        await _fire_no_task_ask(svc, sid)

        # #1899: override the class fixture's write-only stub — this turn's
        # answer is a READ, and it needs its OWN live-flag group
        # (read_status) alongside create_reminder's (turn 1 already
        # consumed that stub; this rewires ir.route for turn 2 only).
        monkeypatch.setenv(inversion_live.LIVE_CATEGORIES_ENV, "create_reminder,read_status")

        async def _route(message, session_state=None, **kwargs):
            return RoutingDecision(
                outcome="operation", operation="list_reminders_query", confidence=0.95
            )

        monkeypatch.setattr(ir, "route", _route)
        _stub_classify_once(
            svc,
            monkeypatch,
            "list my reminders",
            category=IntentCategory.QUERY,
            action="list_reminders_query",
        )
        r2 = await svc.process_intent(message="list my reminders", session_id=sid, user_id=_USER)
        mock.create_todo.assert_not_awaited()
        assert "saved reminders" in r2.message
        # The task question is gone — abandoned, not re-armed.
        for stored in _pending_offers(svc).values():
            assert stored["pending_action"].get("kind") != REMINDER_TASK_QUESTION_KIND

    async def test_decline_drops_honestly(self, svc):
        sid = "e2e-1654-decline"
        mock = _mock_todo_service(svc)
        await _fire_no_task_ask(svc, sid)
        r2 = await svc.process_intent(message="no", session_id=sid, user_id=_USER)
        mock.create_todo.assert_not_awaited()
        assert "Nothing was saved" in r2.message
        assert _pending_offers(svc) == {}

    async def test_bare_yes_reasks_and_rearms(self, svc):
        """A bare "yes" doesn't answer "what?" — honest re-ask, re-armed,
        never a silent abandon into the routing chain (#1648 direction 2)."""
        sid = "e2e-1654-bare-yes"
        mock = _mock_todo_service(svc)
        await _fire_no_task_ask(svc, sid)
        r2 = await svc.process_intent(message="yes", session_id=sid, user_id=_USER)
        mock.create_todo.assert_not_awaited()
        assert "No reminder has been saved yet" in r2.message
        assert _TASK_REASK_TAIL in r2.message
        stored = next(iter(_pending_offers(svc).values()))
        assert stored["pending_action"]["kind"] == REMINDER_TASK_QUESTION_KIND
        # #1665: the re-armed record's question is the re-ask tail.
        assert stored["question"] == _TASK_REASK_TAIL

    async def test_pure_time_answer_reasks_for_the_task(self, svc):
        """Answering the TASK question with a bare time ("at 3pm") re-asks —
        the time expression must never be saved AS the task."""
        sid = "e2e-1654-pure-time"
        mock = _mock_todo_service(svc)
        await _fire_no_task_ask(svc, sid)
        r2 = await svc.process_intent(message="at 3pm", session_id=sid, user_id=_USER)
        mock.create_todo.assert_not_awaited()
        assert "reads as a time" in r2.message
        stored = next(iter(_pending_offers(svc).values()))
        assert stored["pending_action"]["kind"] == REMINDER_TASK_QUESTION_KIND

    async def test_full_restatement_routes_normally(self, svc, monkeypatch):
        """A full restatement carries its own task AND time — it must route
        through the real handler (re-extracting both), not bind here.

        #1595 Phase 3 (2026-09-27): the restatement no longer claims at the
        pre-classifier (REMINDER_PATTERNS deleted); this armed turn is also
        out of the Inversion's reach (see _stub_classify_once's docstring —
        the same discovered gap test_action_fabrication_1648.py's
        restatement test surfaces) — classification stubbed to prove the
        real create_reminder handler still re-extracts task+time correctly."""
        sid = "e2e-1654-restate"
        mock = _mock_todo_service(svc)
        await _fire_no_task_ask(svc, sid)
        _stub_classify_once(
            svc,
            monkeypatch,
            "remind me to call the vet at 3pm tomorrow",
            category=IntentCategory.EXECUTION,
            action="create_reminder",
        )
        with patch(f"{GATE}._load_preferences", new=AsyncMock(return_value={})):
            r2 = await svc.process_intent(
                message="remind me to call the vet at 3pm tomorrow",
                session_id=sid,
                user_id=_USER,
            )
        mock.create_todo.assert_awaited_once()
        assert mock.create_todo.await_args.kwargs["text"] == "call the vet"
        assert "Reminder saved" in r2.message
        assert "📅" in r2.message


# ---------------------------------------------------------------------------
# 2. Turn-handler seam — edges the e2e layer can't reach cleanly.
# ---------------------------------------------------------------------------


def _fake_service(todo_service=None):
    return SimpleNamespace(
        workflow_offer_service=WorkflowOfferService(),
        todo_handlers=SimpleNamespace(todo_service=todo_service),
    )


def _offer(original_message=NO_TASK_NO_TIME, question="what should it say?"):
    return build_reminder_task_offer(original_message, _USER, question=question)


class TestTaskTurnHandlerSeam:
    pytestmark = pytest.mark.asyncio

    async def test_leading_to_is_stripped_from_the_answer(self):
        """Answers often echo the ask's phrasing: "to buy milk" → task
        "buy milk"."""
        fake = _fake_service()
        result = await handle_reminder_task_turn(
            _offer(),
            "to buy milk",
            session_id="s-1654-to",
            user_id=_USER,
            intent_service=fake,
        )
        assert result is not None
        assert "**buy milk**" in result["message"]
        stored = fake.workflow_offer_service.peek_pending_offer("s-1654-to")
        assert stored["pending_action"]["task_text"] == "buy milk"

    async def test_principal_mismatch_holds_off(self):
        fake = _fake_service()
        result = await handle_reminder_task_turn(
            _offer(),
            "buy milk",
            session_id="s-1654-principal",
            user_id=str(uuid4()),  # a DIFFERENT principal
            intent_service=fake,
        )
        assert result is not None
        assert "nothing has been saved" in result["message"].lower()
        assert result["intent_data"].get("principal_mismatch") is True

    async def test_save_failure_is_honest_and_holds_the_time_question(self):
        """A failed write surfaces as an HONEST failure (never a success
        claim), and the flow holds at the #1648 time question with the task
        still bound — the retry is one short answer away."""
        broken = MagicMock()
        broken.create_todo = AsyncMock(side_effect=RuntimeError("db down"))
        fake = _fake_service(broken)
        result = await handle_reminder_task_turn(
            _offer(original_message=NO_TASK_TIME_KNOWN),
            "check the oven",
            session_id="s-1654-savefail",
            user_id=_USER,
            intent_service=fake,
        )
        assert result is not None
        assert "I had trouble saving it just now" in result["message"]
        assert "Reminder saved" not in result["message"]
        stored = fake.workflow_offer_service.peek_pending_offer("s-1654-savefail")
        assert stored["pending_action"]["kind"] == REMINDER_TIME_QUESTION_KIND
        assert stored["pending_action"]["task_text"] == "check the oven"

    async def test_empty_and_broken_payload_fall_through(self):
        fake = _fake_service()
        assert (
            await handle_reminder_task_turn(
                _offer(),
                "   ",
                session_id="s-1654-empty",
                user_id=_USER,
                intent_service=fake,
            )
            is None
        )

    async def test_arm_failure_keeps_the_ask_honest(self):
        """#1654 chain-arm failure: the reply never claims a binding that
        isn't there — the fallback tail teaches the fresh restatement."""
        exploding = SimpleNamespace(
            workflow_offer_service=SimpleNamespace(
                set_pending_offer=MagicMock(side_effect=RuntimeError("store down"))
            ),
            todo_handlers=SimpleNamespace(todo_service=None),
        )
        result = await handle_reminder_task_turn(
            _offer(),
            "buy milk",
            session_id="s-1654-armfail",
            user_id=_USER,
            intent_service=exploding,
        )
        assert result is not None
        assert "couldn't keep the question open" in result["message"]
        assert result["intent_data"].get("reminder_time_question_pending") is False

    async def test_read_op_release_via_inversion_router(self, monkeypatch):
        """#1886(b): a high-confidence READ verdict from the shared
        armed-turn consult releases the turn — "list my reminders" stopped
        claiming at the pre-classifier once REMINDER_QUERY_PATTERNS was
        deleted (#1595 Phase 3); the consult (ungated by the live-dispatch
        flag — it never dispatches) recovers it. The env var below is now
        vestigial (#1886(b)'s consult doesn't read it at all) — left set to
        prove that explicitly: release happens with or without it."""
        from services.intent_service import inversion_live
        from services.intent_service import inversion_router as ir
        from services.intent_service.inversion_router import RoutingDecision

        monkeypatch.setenv(inversion_live.LIVE_CATEGORIES_ENV, "read_status")

        async def _route(message, session_state=None, **kwargs):
            return RoutingDecision(
                outcome="operation", operation="list_reminders_query", confidence=0.95
            )

        monkeypatch.setattr(ir, "route", _route)
        fake = _fake_service()
        result = await handle_reminder_task_turn(
            _offer(),
            "list my reminders",
            session_id="s-1899-read-release",
            user_id=_USER,
            intent_service=fake,
        )
        assert result is None

    async def test_write_op_now_releases_per_1886b(self, monkeypatch):
        """#1886(b) SUPERSEDES #1899's READ-verdict-only rule for this
        carrier: Arch's armed-turn ruling releases on ANY operation at/above
        the live-consult threshold, read or write — "two copies of 'release
        or bind' are how they drift" (Arch), and CXO agreed the SAME fix
        applies to the reminder-task carrier. "buy milk" scored at
        create_todo @1.0 now RELEASES (previously bound — see the #1899-era
        docstring this replaces). No live-categories flag is set here at
        all: #1886(b)'s consult is UNGATED by PIPER_INVERSION_LIVE_CATEGORIES
        (that flag governs DISPATCH; this consult never dispatches)."""
        from services.intent_service import inversion_router as ir
        from services.intent_service.inversion_router import RoutingDecision

        async def _route(message, session_state=None, **kwargs):
            return RoutingDecision(outcome="operation", operation="create_todo", confidence=1.0)

        monkeypatch.setattr(ir, "route", _route)
        fake = _fake_service()
        result = await handle_reminder_task_turn(
            _offer(),
            "buy milk",
            session_id="s-1886b-write-releases",
            user_id=_USER,
            intent_service=fake,
        )
        assert result is None

    async def test_state_question_shape_still_skips_the_router(self, monkeypatch):
        """Precision on cost, #1886(b) era: contract axis (a) (a terminal
        "?"/interrogative-opener shape is a STATE_QUESTION, never an
        acceptance) is checked BEFORE the #1886(b) consult, so a
        question-shaped turn still never spends a router call — not because
        a pre-classifier claimed it (that mechanism is gone from this
        carrier, replaced by the shared armed-turn consult), but because
        the acceptance predicate's own axis-(a) gate returns None first.

        Pre-#1886(b) history: this test used to pin "a phrase surface 1
        claims deterministically releases without a router call" (first
        "show my todos"/TODO_QUERY_PATTERNS, then "give me my standup"/
        STATUS_PATTERNS, then "what branch are we on?"/
        LOCAL_GIT_STATUS_PATTERNS as #1595 Phase 3 kept deleting the
        pre-classifier's literals). The pre-classifier release is now gone
        entirely from this carrier (superseded by the shared consult); this
        test is renamed and re-grounded in the mechanism that NOW holds for
        a question-shaped turn specifically — the phrase stays "what branch
        are we on?" only because it's a real, terminal-"?" sentence."""
        from services.intent_service import inversion_router as ir
        from services.intent_service.inversion_router import RoutingDecision

        calls = []

        async def _route(message, session_state=None, **kwargs):
            calls.append(message)
            return RoutingDecision(
                outcome="operation", operation="list_reminders_query", confidence=0.95
            )

        monkeypatch.setattr(ir, "route", _route)
        fake = _fake_service()
        result = await handle_reminder_task_turn(
            _offer(),
            "what branch are we on?",
            session_id="s-1886b-state-question-cost",
            user_id=_USER,
            intent_service=fake,
        )
        assert result is None
        assert calls == []
        assert calls == []


# ---------------------------------------------------------------------------
# 3. The offer record + generic-accept landing (wiring), mirroring #1648's.
# ---------------------------------------------------------------------------


class TestReminderTaskOfferWiring:
    def test_offer_record_shape(self):
        offer = build_reminder_task_offer(NO_TASK_NO_TIME, _USER)
        assert offer["workflow_type"] == CLARIFY_REMINDER_TASK_WORKFLOW
        pa = offer["pending_action"]
        assert pa["kind"] == REMINDER_TASK_QUESTION_KIND
        assert pa["original_message"] == NO_TASK_NO_TIME
        assert pa["user_id"] == _USER
        assert "Nothing was saved" in offer["decline_message"]
        # Strings only — the payload must snapshot cleanly (no datetimes).
        assert all(v is None or isinstance(v, str) for v in pa.values()), pa

    def test_clarify_workflow_registered_offer_seam_only(self):
        register_default_workflows()
        from services.intent_service.workflow_dispatcher import (
            get_action_workflows,
            get_registered_workflows,
        )

        registered = get_registered_workflows()
        assert "clarify_reminder_task" in registered
        # Offer-seam only: never rail-dispatchable from a classified action.
        assert "clarify_reminder_task" not in get_action_workflows()

    def test_task_question_is_not_a_confirm_kind(self):
        """#1664 table pin: the task question is an OPEN question — it must
        never render '(yes/no)' framing via offer_is_confirm."""
        from services.intent_service import destructive_confirm as dc

        assert REMINDER_TASK_QUESTION_KIND not in dc._CONFIRM_KINDS
        assert dc.offer_is_confirm(build_reminder_task_offer(NO_TASK_NO_TIME, _USER)) is False

    @pytest.mark.asyncio
    async def test_no_task_arm_stores_what_it_says(self):
        """#1665 at the arm site, driven through the real handler: the armed
        record's question IS the returned message (one render)."""
        fake = _fake_service()
        handlers = TodoIntentHandlers()
        from services.domain.models import Intent
        from services.shared_types import IntentCategory

        message = await handlers.handle_create_reminder(
            Intent(
                category=IntentCategory.EXECUTION,
                action="create_reminder",
                confidence=1.0,
                original_message=NO_TASK_NO_TIME,
                context={},
            ),
            "sess-1654-1665",
            UUID(_USER),
            intent_service=fake,
        )
        stored = fake.workflow_offer_service.peek_pending_offer("sess-1654-1665")
        assert stored is not None
        assert stored["question"] == message
        assert stored["pending_action"]["kind"] == REMINDER_TASK_QUESTION_KIND


class TestPureTimeResidue1679:
    """#1679 — a pure-time extraction residue is NO task, never a title.

    'set a reminder for tomorrow at 3pm' matched the generic 'for'-form with
    group(1)='tomorrow at 3pm'; the trailing strip shed 'at 3pm' and the
    leading residue 'tomorrow' saved as a reminder literally titled
    'tomorrow' (live deterministic behavior, pre-classifier-claimed). Now the
    residue is recognized as pure time → extraction returns None → the #1654
    task-clarify carrier asks for the task.
    """

    def _handlers(self):
        from services.intent_service.todo_handlers import TodoIntentHandlers

        return TodoIntentHandlers.__new__(TodoIntentHandlers)

    def test_pure_time_residue_returns_none(self):
        h = self._handlers()
        assert h._extract_reminder_text("set a reminder for tomorrow at 3pm") is None
        assert h._extract_reminder_text("remind me about tomorrow") is None

    def test_real_tasks_still_extract(self):
        h = self._handlers()
        assert h._extract_reminder_text("remind me to buy milk tomorrow at 3pm") == "buy milk"
        assert h._extract_reminder_text("set a reminder to call the vendor") == "call the vendor"

    def test_task_containing_a_time_word_survives(self):
        # 'tomorrow' inside a real task is not a pure-time residue.
        h = self._handlers()
        assert (
            h._extract_reminder_text("remind me to prep tomorrow's agenda")
            == "prep tomorrow's agenda"
        )
