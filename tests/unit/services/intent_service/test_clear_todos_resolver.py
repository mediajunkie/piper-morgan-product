"""Clear-family build plan piece 2 (2026-10-07) — ``clear_todos``, the
RESOLVER rail entry (Arch's ruling 2026-10-06; CXO's strings, same date).

``clear_todos`` mutates nothing: it resolves the ambiguous "clear/handle/
take care of/reset" verb (the #1605 three-variant question, or the user's
stored default) against the router's ``inversion_args``, then re-enters the
action-dispatch rail as a concrete ``complete_todo`` or ``delete_todo``
Intent carrying the SAME args, via ``workflow_dispatcher.dispatch_workflow``
— never calling ``todo_handlers`` directly, so the concrete op's own gates
(consent, the #1190 enumerating confirm) run unchanged.

Layer (m-43): handler/dispatcher-level tests. ``dispatch_workflow`` and the
rail registry are REAL (registered via ``register_default_workflows``) so
the re-entry is genuinely exercised end to end through
``run_complete_todo_workflow`` / ``run_delete_todo_workflow`` and
``todo_handlers.handle_complete_todo_targets`` / ``handle_delete_todo_
targets``; only ``todo_service`` (DB), the offer store, the session
context, and the verified-inference store are mocked. No LLM, no DB.
"""

from datetime import datetime, timedelta, timezone
from unittest.mock import AsyncMock, MagicMock
from uuid import uuid4

import pytest

from services.domain.models import Intent, IntentCategory, Todo
from services.intent_service import clear_todos as ct
from services.intent_service import reminder_clear as rc
from services.intent_service import todo_handlers as th
from services.intent_service import workflow_entries as we
from services.intent_service.conversation_context import NumberedList
from services.intent_service.destructive_confirm import CONFIRMED_CONTEXT_KEY
from services.intent_service.todo_handlers import (
    BATCH_COMPLETE_IDS_KEY,
    BATCH_COMPLETE_LEFT_KEY,
    BATCH_COMPLETE_TEXTS_KEY,
    TodoIntentHandlers,
)
from services.shared_types import EffectClass

we.register_default_workflows()  # idempotent — the rail must be populated

_NOW = datetime.now(timezone.utc)
_USER_ID = str(uuid4())


def _due(text: str, minutes_ago: int) -> Todo:
    t = Todo(text=text, priority="medium")
    t.id = str(uuid4())
    t.reminder_date = _NOW - timedelta(minutes=minutes_ago)
    t.completed = False
    return t


@pytest.fixture
def four():
    return [
        _due("check the test card again", 400),
        _due("check the test card again", 300),
        _due("review the pr", 200),
        _due("revise the pr", 100),
    ]


@pytest.fixture
def intent_service(four, monkeypatch):
    svc = MagicMock()
    th_instance = TodoIntentHandlers()
    th_instance.todo_service = AsyncMock()
    th_instance.todo_service.list_todos = AsyncMock(return_value=four)
    th_instance.todo_service.complete_todo = AsyncMock(return_value=MagicMock())
    th_instance.todo_service.delete_todo = AsyncMock(return_value=True)
    svc.todo_handlers = th_instance

    # A REAL in-memory offer store (not a dumb MagicMock): the stored-delete
    # branch PEEKS what it just armed in order to overwrite its question —
    # a mock with a fixed return value wouldn't reflect that write. Spied
    # (side_effect=) so call-count/call_args assertions still work.
    from services.intent_service.soft_invocation import WorkflowOfferService

    real_offers = WorkflowOfferService()
    offers = MagicMock(wraps=real_offers)
    offers.set_pending_offer = MagicMock(side_effect=real_offers.set_pending_offer)
    offers.peek_pending_offer = MagicMock(side_effect=real_offers.peek_pending_offer)
    offers.get_and_clear_pending_offer = MagicMock(
        side_effect=real_offers.get_and_clear_pending_offer
    )
    svc.workflow_offer_service = offers

    ctx = MagicMock()
    ctx.last_numbered_list = None
    monkeypatch.setattr(
        "services.intent_service.conversation_context.get_or_create_context",
        lambda session_id, user_id=None: ctx,
    )
    svc._session_ctx = ctx
    return svc


def _clear_intent(targets, exclude=None, message="clear my reminders"):
    args = {"targets": targets}
    if exclude is not None:
        args["exclude"] = exclude
    ctx = {"original_message": message, "inversion_args": args}
    return Intent(
        category=IntentCategory.EXECUTION,
        action="clear_todos",
        original_message=message,
        confidence=0.9,
        context=ctx,
    )


def _stub_router(monkeypatch, *, outcome="operation", operation=None, confidence=None, args=None):
    """Stubs the SAME ``inversion_router.route`` the generalized #1886(b)
    armed-turn consult (``armed_turn_consult.classify_armed_reply``) calls
    — mirrors ``test_armed_turn_consult_1886.py``'s own ``_stub_route``
    helper. Deterministic, no LLM, no network."""
    from services.intent_service import inversion_router as ir
    from services.intent_service.inversion_router import RoutingDecision

    async def _route(message, session_state=None, **kwargs):
        return RoutingDecision(
            outcome=outcome,
            operation=operation if outcome == "operation" else None,
            confidence=confidence,
            args=dict(args or {}),
        )

    monkeypatch.setattr(ir, "route", _route)


def _always_live(op: str) -> bool:
    return True


@pytest.fixture(autouse=True)
def _live_by_default(monkeypatch):
    monkeypatch.setattr(ct, "_op_is_live_eligible", _always_live)


@pytest.fixture
def no_stored(monkeypatch):
    monkeypatch.setattr(
        "services.intent_service.verified_inference.get_verified_inference",
        AsyncMock(return_value=None),
    )


def _stored(monkeypatch, value):
    monkeypatch.setattr(
        "services.intent_service.verified_inference.get_verified_inference",
        AsyncMock(return_value={"value": value}),
    )


class TestUnresolved:
    @pytest.mark.asyncio
    async def test_unresolved_strikes_the_verb_clause(self, intent_service, no_stored):
        intent = _clear_intent(["name:nonexistent reminder"])
        result = await ct.run_clear_todos(intent, "s1", _USER_ID, intent_service)
        # #2318 (CXO 11-07 12:47, option (a)): the verb-neutral question, ARMED as
        # the clear pick over the rows shown; the verb question follows the line.
        assert result.requires_clarification is True
        assert result.message.endswith(
            "\n\nWhich one do you mean? Say the number or the name, or 'never mind' "
            "to leave them alone."
        )
        # the verb-neutral tail only — never "mark it done" / "delete it" /
        # "clear it"
        for word in ("mark", "delete", "clear it"):
            assert word not in result.message
        _sid, offer = intent_service.workflow_offer_service.set_pending_offer.call_args.args[:2]
        assert offer["pending_action"]["kind"] == "delete_todo_pick_question"
        assert offer["pending_action"]["verb"] == "clear"

    @pytest.mark.asyncio
    async def test_unresolved_with_some_picked_promises_only_what_state_holds(
        self, intent_service, no_stored, four
    ):
        intent = _clear_intent(["name:review the pr", "name:nonexistent"])
        result = await ct.run_clear_todos(intent, "s1", _USER_ID, intent_service)
        assert "Nothing has been changed. Say it again with the right name or number." in (
            result.message
        )


class TestNoStoredDefault:
    @pytest.mark.asyncio
    async def test_variant_one_with_set_and_carve_out(self, intent_service, no_stored, four):
        """RECORDED: no-stored, 3 items, with a carve-out."""
        intent = _clear_intent(["1-3"], exclude=["3"])
        intent_service._session_ctx.last_numbered_list = NumberedList(
            kind="reminders", ids=[t.id for t in four], texts=[t.text for t in four]
        )
        result = await ct.run_clear_todos(intent, "s1", _USER_ID, intent_service)
        assert result.requires_clarification is True
        assert result.message == (
            'You want to clear 2 reminders: "check the test card again" (2 items). '
            'Leaving "review the pr" and "revise the pr" as is. '
            "Before I touch these — when you say 'clear' on a reminder, do you want "
            "me to mark it done, or delete it? I'll remember for next time. "
            'Say "forget my clear preference" to undo that.'
        )
        intent_service.workflow_offer_service.set_pending_offer.assert_called_once()
        _sid, offer = intent_service.workflow_offer_service.set_pending_offer.call_args.args[:2]
        assert offer["question"] == result.message
        pa = offer["pending_action"]
        assert pa["kind"] == rc.CLEAR_VERB_QUESTION_KIND
        assert pa[ct.CLEAR_TODOS_RESOLVER_MARKER] is True
        assert len(pa["clear_target_ids"]) == 2

    @pytest.mark.asyncio
    async def test_variant_one_one_item_no_carve_out_no_leaving_line(
        self, intent_service, no_stored
    ):
        only = [_due("review the pr", 100)]
        intent_service.todo_handlers.todo_service.list_todos = AsyncMock(return_value=only)
        intent = _clear_intent(["name:review the pr"])
        result = await ct.run_clear_todos(intent, "s1", _USER_ID, intent_service)
        assert result.message == (
            'You want to clear the reminder "review the pr". '
            "Before I touch these — when you say 'clear' on a reminder, do you want "
            "me to mark it done, or delete it? I'll remember for next time. "
            'Say "forget my clear preference" to undo that.'
        )
        assert "Leaving" not in result.message

    @pytest.mark.asyncio
    async def test_a_named_todo_reads_todo_in_the_lead_and_in_the_question_2830(
        self, intent_service, no_stored
    ):
        """Issue 2830 (CXO, mail 01MANTYZHW0HA85AWDFG1VM36T): one thing, one name. Before:
        the lead said "the to-do" and the question said "on a reminder"."""
        only = [_due("sort the plinth", 100)]
        intent_service.todo_handlers.todo_service.list_todos = AsyncMock(return_value=only)
        intent = _clear_intent(["name:sort the plinth"], message="clear the sort the plinth todo")
        result = await ct.run_clear_todos(intent, "s1", _USER_ID, intent_service)
        assert result.message == (
            'You want to clear the to-do "sort the plinth". '
            "Before I touch these — when you say 'clear' on a to-do, do you want "
            "me to mark it done, or delete it? I'll remember for next time. "
            'Say "forget my clear preference" to undo that.'
        )

    @pytest.mark.asyncio
    async def test_guard_returns_none_when_either_op_not_live(
        self, intent_service, no_stored, monkeypatch
    ):
        monkeypatch.setattr(ct, "_op_is_live_eligible", lambda op: op == "complete_todo")
        intent = _clear_intent(["name:review the pr"])
        result = await ct.run_clear_todos(intent, "s1", _USER_ID, intent_service)
        assert result is None


class TestStoredDone:
    @pytest.mark.asyncio
    async def test_one_item_completes_with_disclosure(self, intent_service, monkeypatch, four):
        """RECORDED: stored = done, 1 item."""
        _stored(monkeypatch, rc.VALUE_COMPLETE)
        # Issue 2513: the person names the item in their own words. The helper's
        # default message ("clear my reminders") never held the title, and a title
        # only the router supplied now gets the one-item confirm first.
        intent = _clear_intent(["name:review the pr"], message="clear review the pr")
        result = await ct.run_clear_todos(intent, "s1", _USER_ID, intent_service)
        assert result.requires_clarification is False
        intent_service.todo_handlers.todo_service.complete_todo.assert_awaited_once()
        assert result.message.endswith(
            "That's what 'clear' has meant for you. " "Say so if you meant delete this time."
        )

    @pytest.mark.asyncio
    async def test_multi_item_confirm_is_complete_todos_own_unchanged(
        self, intent_service, monkeypatch, four
    ):
        """CXO ruling 2: 2+ or a carve-out arms complete_todo's OWN
        enumerating confirm with NO extra clause."""
        _stored(monkeypatch, rc.VALUE_COMPLETE)
        intent = _clear_intent(["1-3"])
        intent_service._session_ctx.last_numbered_list = NumberedList(
            kind="reminders", ids=[t.id for t in four], texts=[t.text for t in four]
        )
        result = await ct.run_clear_todos(intent, "s1", _USER_ID, intent_service)
        assert result.requires_clarification is True
        assert result.message == (
            'Complete 3 reminders: "check the test card again" (2 items) and '
            '"review the pr"? Leaving "revise the pr" as is. (yes/no)'
        )
        assert "clear" not in result.message.lower()
        intent_service.todo_handlers.todo_service.complete_todo.assert_not_awaited()
        _sid, offer = intent_service.workflow_offer_service.set_pending_offer.call_args.args[:2]
        bound = offer["pending_action"]["intent"]
        assert bound.context.get(ct.VIA_CLEAR_VERB_CONTEXT_KEY) == "clear"

    @pytest.mark.asyncio
    async def test_confirmed_reentry_appends_disclosure_to_the_summary(self, intent_service, four):
        """The "yes" turn to the confirm above re-enters
        handle_complete_todo_targets directly (as run_confirm_pending_
        action_workflow would), with via_clear_verb carried on the bound
        Intent's context — the summary gets the disclosure appended."""
        picked = four[:3]
        ctx = {
            "inversion_args": {"targets": []},
            CONFIRMED_CONTEXT_KEY: True,
            BATCH_COMPLETE_IDS_KEY: [t.id for t in picked],
            BATCH_COMPLETE_TEXTS_KEY: [t.text for t in picked],
            BATCH_COMPLETE_LEFT_KEY: [four[3].text],
            ct.VIA_CLEAR_VERB_CONTEXT_KEY: "clear",
        }
        intent = Intent(
            category=IntentCategory.EXECUTION,
            action="complete_todo",
            original_message="",
            confidence=1.0,
            context=ctx,
        )
        msg, armed = await intent_service.todo_handlers.handle_complete_todo_targets(
            intent, "s1", _USER_ID, intent_service.workflow_offer_service, _USER_ID
        )
        assert armed is False
        assert msg.endswith(
            "That's what 'clear' has meant for you. Say so if you meant delete this time."
        )
        assert msg.startswith("Marked 3 to-dos done:")


class TestStoredDelete:
    @pytest.mark.asyncio
    async def test_one_item_confirm_is_variant_three(self, intent_service, monkeypatch):
        """RECORDED: stored = delete, 1 item (a pool of exactly one — no
        Leaving line, CXO's D1 shape mirrored)."""
        only = [_due("review the pr", 100)]
        intent_service.todo_handlers.todo_service.list_todos = AsyncMock(return_value=only)
        _stored(monkeypatch, rc.VALUE_DELETE)
        intent = _clear_intent(["name:review the pr"])
        result = await ct.run_clear_todos(intent, "s1", _USER_ID, intent_service)
        assert result.requires_clarification is True
        assert result.message == (
            "You've set 'clear' to mean delete — " 'delete the reminder "review the pr"? (yes/no)'
        )
        intent_service.todo_handlers.todo_service.delete_todo.assert_not_awaited()
        _sid, offer = intent_service.workflow_offer_service.set_pending_offer.call_args.args[:2]
        assert offer["question"] == result.message

    @pytest.mark.asyncio
    async def test_multi_item_stored_delete_is_capped_issue_2019(
        self, intent_service, monkeypatch, four
    ):
        """Issue 2019 (xian 2026-10-14): stored 'clear' = delete over 2+
        items re-enters delete_todo (real dispatch), whose handler caps the
        set — nothing deleted, CXO's capped reply (was the variant-3
        enumerating confirm). #2318 (CXO 11-07): the cap now arms the #1987
        pick over the capped lines, labelled as shown, and asks CXO's question."""
        _stored(monkeypatch, rc.VALUE_DELETE)
        intent = _clear_intent(["1-3"], exclude=["3"])
        intent_service._session_ctx.last_numbered_list = NumberedList(
            kind="reminders", ids=[t.id for t in four], texts=[t.text for t in four]
        )
        result = await ct.run_clear_todos(intent, "s1", _USER_ID, intent_service)
        assert result.message == (
            "I can delete one reminder at a time for now. You asked about these:\n"
            '1. "check the test card again"\n'
            '2. "check the test card again"\n'
            "\n"
            "Which one should I delete first? Say the number or the name, or 'never mind' "
            "to leave them alone."
        )
        assert result.requires_clarification is True
        intent_service.todo_handlers.todo_service.delete_todo.assert_not_awaited()
        from services.intent_service.delete_todo_pick import DELETE_PICK_KIND

        intent_service.workflow_offer_service.set_pending_offer.assert_called_once()
        _sid, offer = intent_service.workflow_offer_service.set_pending_offer.call_args.args[:2]
        assert offer["pending_action"]["kind"] == DELETE_PICK_KIND
        assert offer["pending_action"]["pick_labels"] == [1, 2]
        assert offer["question"] == result.message


class TestIssue2019VerbAnswerReentry:
    """Issue 2019 on the clear_todos re-entry after the user answers the
    "mark them done, or delete them?" question — REAL dispatch (no spy), so
    the answer runs through run_delete_todo_workflow / run_complete_todo_
    workflow and the handlers' own gates."""

    @pytest.mark.asyncio
    async def test_delete_answer_on_two_items_is_capped(self, intent_service, monkeypatch, four):
        monkeypatch.setattr(
            "services.intent_service.verified_inference.store_verified_inference",
            AsyncMock(return_value=True),
        )
        _stub_router(monkeypatch, outcome="operation", operation="delete_todo", confidence=0.95)
        payload = _bound_payload([four[2].id, four[3].id], [four[2].text, four[3].text])
        result = await ct.handle_clear_todos_verb_answer(
            payload, "delete them", "s1", _USER_ID, intent_service
        )
        assert result["message"] == (
            "I can delete one reminder at a time for now. You asked about these:\n"
            '1. "review the pr"\n'
            '2. "revise the pr"\n'
            "\n"
            "Which one should I delete first? Say the number or the name, or 'never mind' "
            "to leave them alone."
        )
        # #2318 (CXO 11-07): the cap arms the #1987 pick over the capped lines.
        assert result.get("requires_clarification") is True
        intent_service.todo_handlers.todo_service.delete_todo.assert_not_awaited()
        from services.intent_service.delete_todo_pick import DELETE_PICK_KIND, PICK_PENDING_FLAG

        _sid, offer = intent_service.workflow_offer_service.set_pending_offer.call_args.args[:2]
        assert offer["pending_action"]["kind"] == DELETE_PICK_KIND
        assert offer["pending_action"]["pick_texts"] == ["review the pr", "revise the pr"]
        assert result["intent_data"][PICK_PENDING_FLAG] is True

    @pytest.mark.asyncio
    async def test_delete_answer_on_one_item_still_arms_the_named_confirm(
        self, intent_service, monkeypatch, four
    ):
        monkeypatch.setattr(
            "services.intent_service.verified_inference.store_verified_inference",
            AsyncMock(return_value=True),
        )
        _stub_router(monkeypatch, outcome="operation", operation="delete_todo", confidence=0.95)
        payload = _bound_payload([four[2].id], [four[2].text])
        result = await ct.handle_clear_todos_verb_answer(
            payload, "delete it", "s1", _USER_ID, intent_service
        )
        assert result["message"] == 'Delete the reminder "review the pr"? (yes/no)'
        assert result["requires_clarification"] is True
        armed = intent_service.workflow_offer_service.peek_pending_offer("s1")
        assert armed["pending_action"]["kind"] == "todo_batch_delete"
        intent_service.todo_handlers.todo_service.delete_todo.assert_not_awaited()

    @pytest.mark.asyncio
    async def test_mark_done_answer_on_two_items_is_uncapped(
        self, intent_service, monkeypatch, four
    ):
        """Mark done on a bulk set stays uncapped: complete_todo's own
        enumerating confirm arms for both items."""
        monkeypatch.setattr(
            "services.intent_service.verified_inference.store_verified_inference",
            AsyncMock(return_value=True),
        )
        _stub_router(monkeypatch, outcome="operation", operation="complete_todo", confidence=0.95)
        payload = _bound_payload([four[2].id, four[3].id], [four[2].text, four[3].text])
        result = await ct.handle_clear_todos_verb_answer(
            payload, "mark them done", "s1", _USER_ID, intent_service
        )
        assert result["message"].startswith(
            'Complete 2 reminders: "review the pr" and "revise the pr"?'
        )
        assert "one reminder at a time" not in result["message"]
        armed = intent_service.workflow_offer_service.peek_pending_offer("s1")
        assert armed["pending_action"]["kind"] == "todo_batch_complete"


class TestReentryUsesDispatchWorkflowWithSameArgs:
    @pytest.mark.asyncio
    async def test_complete_reentry_carries_the_same_args(self, intent_service, monkeypatch):
        captured = {}

        async def spy(workflow_type, session_id, user_id=None, context=None, resume=False):
            captured["workflow_type"] = workflow_type
            captured["args"] = context["intent"].context.get("inversion_args")
            captured["original_message"] = context["intent"].original_message
            captured["resolved_marker"] = context["intent"].context.get(
                rc.CLEAR_FAMILY_RESOLVED_KEY
            )
            from services.intent.intent_service import IntentProcessingResult

            return IntentProcessingResult(
                success=True, message="stub", intent_data={}, requires_clarification=False
            )

        monkeypatch.setattr("services.intent_service.workflow_dispatcher.dispatch_workflow", spy)
        _stored(monkeypatch, rc.VALUE_COMPLETE)
        intent = _clear_intent(["name:review the pr"], exclude=["name:revise the pr"])
        await ct.run_clear_todos(intent, "s1", _USER_ID, intent_service)
        assert captured["workflow_type"] == "complete_todo"
        assert captured["args"] == {
            "targets": ["name:review the pr"],
            "exclude": ["name:revise the pr"],
        }
        # Arch's 2026-10-07 ruling, point 2: the message is NOT blanked, and
        # the re-entered Intent carries the code-written stand-down marker.
        assert captured["original_message"] == "clear my reminders"
        assert captured["resolved_marker"] is True

    @pytest.mark.asyncio
    async def test_delete_reentry_carries_the_same_args(self, intent_service, monkeypatch):
        captured = {}

        async def spy(workflow_type, session_id, user_id=None, context=None, resume=False):
            captured["workflow_type"] = workflow_type
            captured["args"] = context["intent"].context.get("inversion_args")
            captured["original_message"] = context["intent"].original_message
            captured["resolved_marker"] = context["intent"].context.get(
                rc.CLEAR_FAMILY_RESOLVED_KEY
            )
            from services.intent.intent_service import IntentProcessingResult

            return IntentProcessingResult(
                success=True, message="stub", intent_data={}, requires_clarification=True
            )

        monkeypatch.setattr("services.intent_service.workflow_dispatcher.dispatch_workflow", spy)
        _stored(monkeypatch, rc.VALUE_DELETE)
        intent = _clear_intent(["name:review the pr"])
        await ct.run_clear_todos(intent, "s1", _USER_ID, intent_service)
        assert captured["workflow_type"] == "delete_todo"
        assert captured["args"] == {"targets": ["name:review the pr"]}
        assert captured["original_message"] == "clear my reminders"
        assert captured["resolved_marker"] is True


def _bound_payload(ids, texts, message="clear my reminders"):
    return {
        "kind": rc.CLEAR_VERB_QUESTION_KIND,
        ct.CLEAR_TODOS_RESOLVER_MARKER: True,
        "clear_target_ids": list(ids),
        "clear_target_texts": list(texts),
        "original_message": message,
    }


class TestAnswerTurnReentry:
    @pytest.mark.asyncio
    async def test_answer_turn_reenters_with_the_bound_ids(self, intent_service, monkeypatch):
        """The router names the answering operation (complete_todo) at/above
        threshold — Arch's generalized armed-turn consult BINDS it as the
        answer (point 3), with no refinement (no targets/exclude on this
        turn's args), so the full bound set carries through unchanged."""
        captured = {}

        async def spy(workflow_type, session_id, user_id=None, context=None, resume=False):
            captured["workflow_type"] = workflow_type
            captured["targets"] = context["intent"].context["inversion_args"]["targets"]
            captured["original_message"] = context["intent"].original_message
            captured["resolved_marker"] = context["intent"].context.get(
                rc.CLEAR_FAMILY_RESOLVED_KEY
            )
            from services.intent.intent_service import IntentProcessingResult

            return IntentProcessingResult(
                success=True, message="Marked done.", intent_data={}, requires_clarification=False
            )

        monkeypatch.setattr("services.intent_service.workflow_dispatcher.dispatch_workflow", spy)
        monkeypatch.setattr(
            "services.intent_service.verified_inference.store_verified_inference",
            AsyncMock(return_value=True),
        )
        _stub_router(monkeypatch, outcome="operation", operation="complete_todo", confidence=0.95)
        payload = _bound_payload(["id-1", "id-2"], ["review the pr", "revise the pr"])
        result = await ct.handle_clear_todos_verb_answer(
            payload, "mark them done", "s1", _USER_ID, intent_service
        )
        assert captured["workflow_type"] == "complete_todo"
        assert captured["targets"] == ["name:review the pr", "name:revise the pr"]
        assert result["message"] == "Marked done."
        assert result["intent_data"]["verb_default_stored"] == rc.VALUE_COMPLETE
        # Arch's 2026-10-07 ruling, point 2: message intact, marker present.
        assert captured["original_message"] == "clear my reminders"
        assert captured["resolved_marker"] is True

    @pytest.mark.asyncio
    async def test_answer_turn_refines_the_set_from_the_routers_own_args(
        self, intent_service, monkeypatch
    ):
        """ "delete them, but not the PR one" — the router names delete_todo
        (the answering operation) with its OWN ``exclude`` arg; the carrier
        refines the BOUND set by code (D2) and re-enters delete_todo with
        the narrowed set. The dispatched op's own confirm renders it."""
        captured = {}

        async def spy(workflow_type, session_id, user_id=None, context=None, resume=False):
            captured["workflow_type"] = workflow_type
            captured["targets"] = context["intent"].context["inversion_args"]["targets"]
            from services.intent.intent_service import IntentProcessingResult

            return IntentProcessingResult(
                success=True,
                message=(
                    'Delete 2 reminders: "check the test card again" and '
                    '"revise the pr"? (yes/no)'
                ),
                intent_data={},
                requires_clarification=True,
            )

        monkeypatch.setattr("services.intent_service.workflow_dispatcher.dispatch_workflow", spy)
        monkeypatch.setattr(
            "services.intent_service.verified_inference.store_verified_inference",
            AsyncMock(return_value=True),
        )
        _stub_router(
            monkeypatch,
            outcome="operation",
            operation="delete_todo",
            confidence=0.95,
            args={"exclude": ["name:review the pr"]},
        )
        payload = _bound_payload(
            ["id-1", "id-2", "id-3"],
            ["review the pr", "check the test card again", "revise the pr"],
        )
        result = await ct.handle_clear_todos_verb_answer(
            payload, "delete them, but not the PR one", "s1", _USER_ID, intent_service
        )
        assert captured["workflow_type"] == "delete_todo"
        assert captured["targets"] == [
            "name:check the test card again",
            "name:revise the pr",
        ]
        assert result["requires_clarification"] is True
        assert result["message"] == (
            'Delete 2 reminders: "check the test card again" and "revise the pr"? (yes/no)'
        )
        assert result["intent_data"]["verb_default_stored"] == rc.VALUE_DELETE

    @pytest.mark.asyncio
    async def test_clarify_on_the_verb_turn_falls_back_to_the_1605_parse_unrefined(
        self, intent_service, monkeypatch
    ):
        """The router answering CLARIFY is not informative for a yes/no verb
        question (Arch's shared-fallback rule) — the carrier falls back to
        the ORIGINAL #1605 crisp-claim regex parse, acting on the UNREFINED
        bound set (the full three items, not narrowed by anything)."""
        captured = {}

        async def spy(workflow_type, session_id, user_id=None, context=None, resume=False):
            captured["workflow_type"] = workflow_type
            captured["targets"] = context["intent"].context["inversion_args"]["targets"]
            from services.intent.intent_service import IntentProcessingResult

            return IntentProcessingResult(
                success=True, message="stub", intent_data={}, requires_clarification=False
            )

        monkeypatch.setattr("services.intent_service.workflow_dispatcher.dispatch_workflow", spy)
        monkeypatch.setattr(
            "services.intent_service.verified_inference.store_verified_inference",
            AsyncMock(return_value=True),
        )
        _stub_router(monkeypatch, outcome="clarify")
        payload = _bound_payload(
            ["id-1", "id-2", "id-3"],
            ["review the pr", "check the test card again", "revise the pr"],
        )
        result = await ct.handle_clear_todos_verb_answer(
            payload, "mark them done", "s1", _USER_ID, intent_service
        )
        assert captured["workflow_type"] == "complete_todo"
        assert captured["targets"] == [
            "name:review the pr",
            "name:check the test card again",
            "name:revise the pr",
        ]
        assert result["intent_data"]["verb_default_stored"] == rc.VALUE_COMPLETE

    @pytest.mark.asyncio
    async def test_confirm_args_are_ignored_by_the_verb_carrier_2098(
        self, intent_service, monkeypatch
    ):
        """#2098 (Arch's remedy ruling, 2026-11-02): args now ride a CONFIRM for
        display only. This carrier has not adopted the display rule, so a CLARIFY
        carrying a refinement still falls back to the #1605 parse on the UNREFINED
        bound set: it never acts on CONFIRM args."""
        captured = {}

        async def spy(workflow_type, session_id, user_id=None, context=None, resume=False):
            captured["targets"] = context["intent"].context["inversion_args"]["targets"]
            from services.intent.intent_service import IntentProcessingResult

            return IntentProcessingResult(
                success=True, message="stub", intent_data={}, requires_clarification=False
            )

        monkeypatch.setattr("services.intent_service.workflow_dispatcher.dispatch_workflow", spy)
        monkeypatch.setattr(
            "services.intent_service.verified_inference.store_verified_inference",
            AsyncMock(return_value=True),
        )
        _stub_router(monkeypatch, outcome="clarify", args={"exclude": ["name:review the pr"]})
        payload = _bound_payload(
            ["id-1", "id-2", "id-3"],
            ["review the pr", "check the test card again", "revise the pr"],
        )
        await ct.handle_clear_todos_verb_answer(
            payload, "mark them done", "s1", _USER_ID, intent_service
        )
        assert captured["targets"] == [
            "name:review the pr",
            "name:check the test card again",
            "name:revise the pr",
        ]

    @pytest.mark.asyncio
    async def test_unrelated_operation_above_threshold_releases(self, intent_service, monkeypatch):
        """An operation that is NOT in the verb carrier's answering set
        (complete_todo/delete_todo), named at/above threshold, means the
        user moved on to a brand-new ask — release, never bind or refine."""
        dispatch_spy = AsyncMock()
        monkeypatch.setattr(
            "services.intent_service.workflow_dispatcher.dispatch_workflow", dispatch_spy
        )
        _stub_router(monkeypatch, outcome="operation", operation="create_todo", confidence=0.9)
        payload = _bound_payload(["id-1", "id-2"], ["review the pr", "revise the pr"])
        result = await ct.handle_clear_todos_verb_answer(
            payload, "remind me to call mom at 5", "s1", _USER_ID, intent_service
        )
        assert result is None
        dispatch_spy.assert_not_awaited()

    @pytest.mark.asyncio
    async def test_dispatch_entry_point_delegates_through_the_marker(
        self, intent_service, monkeypatch
    ):
        """reminder_clear._handle_verb_answer_turn's added guard delegates
        to this module ONLY when the marker is set — the ratified #1605
        code below the guard is unreached for marker-bearing payloads."""
        called = {}

        async def fake_handler(
            payload, message, session_id, user_id, intent_service, armed_question=None
        ):
            called["hit"] = True
            return {"message": "delegated", "intent_data": {}}

        monkeypatch.setattr(ct, "handle_clear_todos_verb_answer", fake_handler)
        payload = {"kind": rc.CLEAR_VERB_QUESTION_KIND, ct.CLEAR_TODOS_RESOLVER_MARKER: True}
        out = await rc._handle_verb_answer_turn(payload, "anything", "s1", _USER_ID, intent_service)
        assert called.get("hit") is True
        assert out == {"message": "delegated", "intent_data": {}}


class TestMarkerStandDown:
    """Arch's 2026-10-07 ruling, point 2: a resolver-originated re-entry
    carries ``reminder_clear.CLEAR_FAMILY_RESOLVED_KEY`` and
    ``maybe_handle_clear_family`` must stand down unconditionally on it —
    even though ``original_message`` is (deliberately, per the same
    ruling) left intact as the SAME ambiguous "clear ..." text that caused
    the resolver to run in the first place."""

    @pytest.mark.asyncio
    async def test_stands_down_when_the_marker_is_present(self):
        intent = Intent(
            category=IntentCategory.EXECUTION,
            action="complete_todo",
            original_message="clear my reminders",
            confidence=0.9,
            context={"inversion_args": {"targets": []}, rc.CLEAR_FAMILY_RESOLVED_KEY: True},
        )
        result = await rc.maybe_handle_clear_family(
            MagicMock(), intent, "s1", _USER_ID, _USER_ID, EffectClass.WRITE
        )
        assert result is None
