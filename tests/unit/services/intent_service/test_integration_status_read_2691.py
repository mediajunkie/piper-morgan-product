"""Issue 2691: "is GitHub connected?" lands on its own READ entry and gets the status reply.

Arch 2026-12-16 (01M9ZXDD4A, 01M9ZY2FQM), CXO (01M9ZXCNS0, 01M9ZY19ZY). The classifier's
``check_integration_status`` / ``get_integration_status`` land on one router-visible READ
entry that calls the existing ``CanonicalHandlers._format_integration_setup_guidance``.
No new words: every reply here is compared with that function's own.

LAYER: the entry point through its own function and through the real ``process_intent``
with the classification stubbed, the status service replaced at its one seam
(``IntegrationStatusService.get_all``). The registry and the derived router grammar read
as built. No router call, no model call, no database.
DENOMINATOR: both names; four connectors in three states (12); a wording with no setup
verb; no connector named and two named (the general list); missing context; three
categories through ``process_intent``; the registry row, the flip group and the grammar.
"""

import types
from unittest.mock import AsyncMock, patch

import pytest

from services.domain.models import Intent
from services.intent_service import integration_status_read as isr
from services.intent_service import workflow_entries
from services.intent_service.canonical_handlers import CanonicalHandlers
from services.shared_types import IntentCategory

SEAM = "services.integrations.integration_status_service.IntegrationStatusService.get_all"
REASON = "services.integrations.integration_status_service.github_stale_binding_reason"
USER = "26910000-0000-4000-8000-000000002691"
BOTH = list(isr.CLASSIFIER_ACTION_NAMES)
OK = {"configured": True, "via": "keychain", "healthy": True, "last_check": "x", "last_error": None}
OFF = {"configured": False, "via": None, "healthy": None, "last_check": None, "last_error": None}
STALE = {
    "configured": True,
    "via": "oauth_binding_stale",
    "healthy": False,
    "last_check": None,
    "last_error": None,
}
STATES = {"connected": OK, "not connected": OFF, "stale grant": STALE}
ASKS = {
    "github": "is github connected?",
    "calendar": "is my calendar connected?",
    "notion": "is notion connected?",
    "slack": "is slack connected?",
}


def _statuses(named=None, state=None):
    statuses = {name: dict(OFF) for name in ASKS}
    if named:
        statuses[named] = dict(state)
    return statuses


class _ExplosiveLLM:
    def __getattr__(self, name):
        raise AssertionError(f"LLM boundary touched ({name})")


@pytest.fixture
def service():
    from services.intent.intent_service import IntentService
    from services.intent_service.classifier import IntentClassifier

    workflow_entries.register_default_workflows()
    with patch("services.intent.intent_service.LearningHandler"):
        with patch("services.intent.intent_service.ConversationKnowledgeGraphIntegration"):
            return IntentService(intent_classifier=IntentClassifier(llm_service=_ExplosiveLLM()))


def _intent(message, action=BOTH[0], category=IntentCategory.QUERY):
    return Intent(
        category=category,
        action=action,
        original_message=message,
        confidence=0.95,
        context={"original_message": message},
    )


async def _entry_reply(service, message, statuses, action=BOTH[0]):
    with (
        patch(SEAM, new=AsyncMock(return_value=statuses)),
        patch(REASON, new=AsyncMock(return_value=None)),
    ):
        result = await isr.run_check_integration_status_workflow(
            "s-2691",
            USER,
            {"intent": _intent(message, action), "intent_service": service},
        )
    return result.message


async def _function_reply(message, statuses):
    with (
        patch(SEAM, new=AsyncMock(return_value=statuses)),
        patch(REASON, new=AsyncMock(return_value=None)),
    ):
        result = await CanonicalHandlers()._format_integration_setup_guidance(
            USER, original_message=message
        )
    return result["message"]


class TestTheEntry:
    def test_both_names_share_one_read_entry(self):
        from services.intent_service.workflow_dispatcher import get_action_workflows
        from services.shared_types import EffectClass, Outwardness

        workflow_entries.register_default_workflows()
        rail = get_action_workflows()
        first, second = (rail[name] for name in BOTH)
        assert first is second
        assert first.entry_point is isr.run_check_integration_status_workflow
        assert first.effect is EffectClass.READ
        assert first.outwardness is Outwardness.PRIVATE
        assert first.action_triggered is True
        assert first.description == isr.DESCRIPTION

    def test_no_flip_group_and_no_registry_row(self):
        """Arch 01M9ZY2FQM: a group or a registry category would let a live flag
        sweep the entry in. Only a flip by its own name can make it live."""
        from services.intent_service.action_registry import ACTION_REGISTRY
        from services.intent_service.workflow_dispatcher import get_action_workflows

        workflow_entries.register_default_workflows()
        assert getattr(get_action_workflows()[BOTH[0]], "flip_group", None) is None
        assert not [key for key in ACTION_REGISTRY if key[1] in BOTH]

    def test_the_router_grammar_shows_it_once_and_keeps_its_neighbours(self):
        from services.intent_service.inversion_router import derive_routing_grammar

        grammar = derive_routing_grammar()
        by_name = {op.name: op for op in grammar.operations}
        assert BOTH[0] in by_name
        assert BOTH[1] not in by_name  # an alias, collapsed onto the canonical name
        assert by_name[BOTH[0]].description == isr.DESCRIPTION
        assert "get_contextual_guidance" in by_name
        assert "get_capabilities" in by_name

    def test_the_description_is_cxos_words(self):
        assert isr.DESCRIPTION == (
            "Whether an integration is connected right now: "
            "'is GitHub connected?', 'is my calendar connected?'. "
            "'Can you…?' and 'do you support…?' questions are capability questions, not this."
        )


class TestTheReplyIsTheExistingFunctions:
    @pytest.mark.parametrize("name", list(ASKS))
    @pytest.mark.parametrize("state", list(STATES))
    async def test_each_connector_in_each_state(self, service, name, state):
        statuses = _statuses(name, STATES[state])
        reply = await _entry_reply(service, ASKS[name], statuses)
        assert reply == await _function_reply(ASKS[name], statuses)
        assert reply.strip()

    @pytest.mark.parametrize("action", BOTH)
    async def test_both_names_give_the_same_reply(self, service, action):
        reply = await _entry_reply(service, ASKS["github"], _statuses("github", OK), action)
        assert reply == "Yes, GitHub is connected."

    async def test_a_wording_with_no_setup_verb_gets_the_one_sentence(self, service):
        """The guidance door needs a setup verb; this entry does not go through it."""
        reply = await _entry_reply(service, "is my calendar hooked up?", _statuses("calendar", OK))
        assert reply == "Yes, Google Calendar is connected."

    @pytest.mark.parametrize(
        "message", ["are my integrations connected?", "is github or slack connected?"]
    )
    async def test_none_or_two_named_gets_the_general_list(self, service, message):
        statuses = _statuses("calendar", OK)
        reply = await _entry_reply(service, message, statuses)
        assert reply == await _function_reply(message, statuses)
        assert "Google Calendar" in reply

    async def test_the_message_is_read_from_the_context_when_the_attribute_is_empty(self, service):
        intent = _intent("")
        intent.context = {"original_message": ASKS["github"]}
        with (
            patch(SEAM, new=AsyncMock(return_value=_statuses("github", OK))),
            patch(REASON, new=AsyncMock(return_value=None)),
        ):
            result = await isr.run_check_integration_status_workflow(
                "s-2691", USER, {"intent": intent, "intent_service": service}
            )
        assert result.message == "Yes, GitHub is connected."

    async def test_missing_context_returns_none(self):
        assert await isr.run_check_integration_status_workflow("s", USER, {}) is None


class TestThroughProcessIntent:
    """The classifier's key reaches the entry whatever category it gives."""

    @pytest.mark.parametrize(
        "category",
        [
            IntentCategory.QUERY,
            IntentCategory.IDENTITY,
            IntentCategory.STATUS,
            IntentCategory.GUIDANCE,
        ],
    )
    @pytest.mark.parametrize("action", BOTH)
    async def test_any_category_reaches_the_entry(self, service, monkeypatch, category, action):
        message = ASKS["github"]

        async def _classify_multiple(msg, context=None, user_id=None, session_id=None):
            intent = _intent(msg, action, category)
            return types.SimpleNamespace(
                intents=[intent],
                is_multi_intent=False,
                has_greeting=False,
                has_substantive_intent=True,
                primary_intent=intent,
                secondary_intents=[],
            )

        monkeypatch.setattr(service.intent_classifier, "classify_multiple", _classify_multiple)
        with (
            patch(SEAM, new=AsyncMock(return_value=_statuses("github", OFF))),
            patch(REASON, new=AsyncMock(return_value=None)),
        ):
            result = await service.process_intent(
                message=message, session_id=f"s-2691-{category.value}-{action}", user_id=USER
            )
        assert result.message == (
            "No, GitHub isn't connected. You can connect it in Settings → Integrations → GitHub."
        )


class TestTheFloorGateException:
    """Arch 01M9ZZEHXF: the entry declares it may be reached under a floor-routed
    category; the gate reads that from the registry. Nothing else changes."""

    def test_only_this_entry_declares_it(self):
        from services.intent_service.workflow_dispatcher import get_action_workflows

        workflow_entries.register_default_workflows()
        declared = sorted(
            name
            for name, entry in get_action_workflows().items()
            if entry.reached_under_floor_categories
        )
        assert declared == sorted(BOTH)

    def test_the_field_is_refused_on_a_non_read_entry(self):
        from services.intent_service.workflow_dispatcher import WorkflowEntry
        from services.shared_types import EffectClass, Outwardness

        async def _entry(session_id, user_id=None, context=None):
            return None

        with pytest.raises(ValueError, match="READ entry only"):
            WorkflowEntry(
                entry_point=_entry,
                effect=EffectClass.WRITE,
                outwardness=Outwardness.PRIVATE,
                description="a write",
                action_triggered=True,
                reached_under_floor_categories=True,
            )

    def test_a_read_entry_without_the_field_still_floors_under_identity(self, service):
        """Today's behaviour for every other READ key: the floor gate keeps the turn."""
        from services.intent_service.workflow_dispatcher import (
            get_action_workflows,
            names_floor_reachable_read,
        )
        from services.shared_types import EffectClass

        other = next(
            name
            for name, entry in get_action_workflows().items()
            if entry.effect is EffectClass.READ and not entry.reached_under_floor_categories
        )
        intent = _intent("anything", other, IntentCategory.IDENTITY)
        assert names_floor_reachable_read(intent) is False
        assert service._should_route_to_floor(intent) is True

    @pytest.mark.parametrize("action", BOTH)
    def test_this_entry_is_not_sent_to_the_floor_and_is_not_marked_a_write(self, service, action):
        intent = _intent(ASKS["calendar"], action, IntentCategory.IDENTITY)
        assert service._should_route_to_floor(intent) is False
        assert service._names_write_rail_op(intent) is False
        assert service._is_floor_category_write(intent) is False
