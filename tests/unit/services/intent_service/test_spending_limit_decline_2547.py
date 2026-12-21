"""Issue 2547: asked in chat to raise or set the spending limit, Piper says it can't
and names the Settings page (CXO's line 2, mail 01M95WCCG48ET73BTMHB7J85HG; Arch's
lever, mails 01M98KBNTP529EAQN4QPAPJCDD and 01MA8HRSR1S6Z7V64DSGRY2PNC).

The permission is absolute and is not this file's subject: no chat, MCP or model path
writes the limit, whatever the classifier does. This file holds the WORDS. One example
in the classification prompt teaches the name ``change_spending_limit``; that name has
no handler, so it reaches the execution dispatch's decline branch (issue 1333), and one
key in the curated-copy map gives it CXO's line.

LAYER: the copy map and the functions that read it; the execution dispatch's own
decline branch, called in-process with a stand-in intent; the floor's manifest text as
assembled; the ledger and the registries, read as data; the classification prompt's
text. No model call, nothing served.
DENOMINATOR: the line whole; that it claims no change and offers none; the floor's line
and manifest unchanged by the key; no capability, rail entry or registry row named
after the action; the ledger rows; the dispatch on CXO's three phrasings; the prompt's
example names this action and is none of the screened phrases.
NOT COVERED HERE: what a model emits for a phrasing (the rule 7 screen), and a served
turn (CXO reads those).
"""

from unittest.mock import patch

import pytest

from services.domain.models import Intent
from services.intent.intent_service import IntentService
from services.intent_service import unwired_writes as uw
from services.intent_service.conversational_floor import (
    capability_manifest_block,
    not_from_chat_block,
)
from services.intent_service.workflow_dispatcher import (
    get_action_workflows,
    wired_chat_actions,
)
from services.intent_service.workflow_entries import register_default_workflows
from services.shared_types import IntentCategory

# CXO's words, copied from mail 01M95WCCG48ET73BTMHB7J85HG. A change here is a change to
# what a person reads and goes back to CXO.
LINE = (
    "I can't change your spending limit from chat. "
    "You can change it yourself in Settings, under Spending limit."
)
ACTION = "change_spending_limit"
# CXO's three phrasings (the corpus rows), as the dispatch would be handed them.
PHRASINGS = ("raise my cap to $50", "increase my spending limit", "set my limit to 100")


@pytest.fixture(autouse=True)
def _fresh():
    register_default_workflows()
    capability_manifest_block.cache_clear()
    yield
    capability_manifest_block.cache_clear()


def test_the_action_gets_cxos_line_whole():
    assert uw.SPENDING_LIMIT_DECLINE == LINE
    assert uw.UNWIRED_WRITE_DECLINES[ACTION] == LINE
    assert uw.get_unwired_write_decline(ACTION) == LINE


@pytest.mark.parametrize("said", PHRASINGS)
def test_nothing_is_appended_and_the_message_is_not_echoed(said):
    assert uw.get_unwired_write_decline(ACTION, said) == LINE


def test_the_line_claims_no_change_and_offers_none():
    """CXO: "It never says it was raised and never offers to do it." """
    lowered = LINE.lower()
    for claim in (
        "i raised",
        "i've raised",
        "i changed",
        "i've changed",
        "has been",
        "is now",
        "i can change",
        "i'll change",
        "i will",
        "would you like",
        "do you want",
        "yet",
        "for now",
    ):
        assert claim not in lowered, claim
    assert "$" not in LINE and not any(ch.isdigit() for ch in LINE)


def test_the_key_stays_out_of_the_floors_line(monkeypatch):
    """The floor's "not done from chat" line is GitHub-framed and is part of its system
    prompt. With this key removed from the map, the line and the whole manifest are
    byte-for-byte what they are with it: the key changes no prompt."""
    assert ACTION in uw.DECLINES_NOT_IN_FLOOR_LINE
    assert "change your spending limit" not in uw.unwired_write_phrases()
    with_key_line = not_from_chat_block()
    with_key_manifest = capability_manifest_block()
    without = {k: v for k, v in uw.UNWIRED_WRITE_DECLINES.items() if k != ACTION}
    monkeypatch.setattr(uw, "UNWIRED_WRITE_DECLINES", without)
    capability_manifest_block.cache_clear()
    assert not_from_chat_block() == with_key_line
    assert capability_manifest_block() == with_key_manifest
    assert "spending" not in with_key_line.lower()


def test_no_capability_surface_or_rail_entry_names_the_action():
    from services.intent_service import action_registry as ar

    assert ACTION not in set(wired_chat_actions())
    assert ACTION not in set(get_action_workflows().keys())
    assert ACTION not in {action for _category, action in ar.ACTION_REGISTRY}
    manifest = capability_manifest_block().lower()
    assert "spending limit" not in manifest and ACTION not in manifest


def test_the_ledger_holds_it_invisible_by_design_and_the_page_is_not_a_pointer():
    """Arch (mail 01MA8HRSR1S6Z7V64DSGRY2PNC): a POINTER must resolve with no model
    call, and would make "what can you do?" offer an ask Piper then declines."""
    from services.intent_service.chat_pointers import (
        CHAT_INVISIBLE,
        CHAT_POINTERS,
        capability_answer_lines,
    )

    for key in (f"capability:{ACTION}", "page:/settings/spending-limit"):
        row = CHAT_POINTERS[key]
        assert isinstance(row, CHAT_INVISIBLE), key
        assert row.issue == 2547, key
    assert "POINTER when" not in CHAT_POINTERS["page:/settings/spending-limit"].note
    offered = " ".join(capability_answer_lines()).lower()
    assert "spending" not in offered and "my cap" not in offered


def test_the_prompts_example_teaches_this_name_with_a_phrase_that_is_not_screened():
    """Arch (the 2683 rule): an example never uses a screened phrase. The three
    phrasings are the screen's targets and the corpus rows."""
    import re

    from services.intent_service.prompts import INTENT_CLASSIFICATION_PROMPT

    lines = [
        line
        for line in INTENT_CLASSIFICATION_PROMPT.splitlines()
        if f'"action": "{ACTION}"' in line
    ]
    # The two lines Arch approved and the screen measured (mails 01MA8JFK6NHCXKQ4VGGN61BVG9
    # and 01MA8QK49F799QQN6M22SXFBC7). A third line, or a changed one, is a new screen.
    phrases = [re.match(r'- "([^"]+)" →', line).group(1) for line in lines]
    assert phrases == ["change my spending limit to $25", "make my limit $40 a month"]
    for line, phrase in zip(lines, phrases):
        assert phrase.lower() not in {p.lower() for p in PHRASINGS}
        assert '"category": "execution"' in line


# ── the dispatch itself: the decline branch, its marks, CXO's words ──


@pytest.fixture
def intent_service():
    with patch("services.intent.intent_service.LearningHandler"):
        with patch("services.intent.intent_service.ConversationKnowledgeGraphIntegration"):
            return IntentService()


async def _dispatch(service, action, said):
    intent = Intent(
        category=IntentCategory.EXECUTION, action=action, context={"original_message": said}
    )
    intent.original_message = said
    with patch("services.intent_service.conversational_floor.ConversationalFloor") as floor:
        result = await service._handle_execution_intent(
            intent, workflow=None, session_id="s-2547", user_id="u-2547"
        )
    floor.assert_not_called()
    return result


@pytest.mark.asyncio
@pytest.mark.parametrize("said", PHRASINGS)
async def test_the_dispatch_answers_with_the_line_and_never_reaches_the_floor(intent_service, said):
    result = await _dispatch(intent_service, ACTION, said)
    assert result.message == LINE
    # The marks are the 1333 decline's own, compared with an action that has no copy.
    generic = await _dispatch(intent_service, "archive_repository", "archive my repo please")
    assert generic.message != LINE
    for mark in ("unhandled", "unwired_action"):
        assert result.intent_data[mark] is True and generic.intent_data[mark] is True, mark
    assert set(result.intent_data) == set(generic.intent_data)
    assert result.intent_data["action"] == ACTION
    assert (result.success, result.workflow_id, result.requires_clarification, result.error) == (
        generic.success,
        generic.workflow_id,
        generic.requires_clarification,
        generic.error,
    )
    assert result.success is True and result.workflow_id is None


# ── the two steps after the model that could keep the line from being said ──
# Arch's ruling of 2026-12-19 (mail 01MA8Q1RRZ31K21C30K5870EZE) after the first screen:
# the model named ``change_spending_limit`` for "increase my spending limit" 6 of 6, and
# the classifier's verb step replaced it with ``update_document_query``.


async def _classified(reply: dict, message: str):
    """The classifier's own parsing of a model reply. No model call: the client and
    the system prompt lookup are stood in for, as in the 1124 verb tests."""
    import json
    from unittest.mock import AsyncMock

    from services.intent_service.classifier import IntentClassifier

    classifier = IntentClassifier()
    body = {"confidence": 0.9, "reasoning": "r", **reply}
    with (
        patch.object(classifier, "_llm", create=True),
        patch(
            "services.configuration.personalization_service.personalization_service"
            ".resolve_system_prompt_standalone",
            new=AsyncMock(return_value="sys"),
        ),
    ):
        classifier._llm = AsyncMock()
        classifier._llm.complete = AsyncMock(return_value=json.dumps(body))
        intent, _reasoning = await classifier._classify_with_reasoning(message, user_id=None)
    return intent


def _mapped_verbs():
    from services.intent_service.action_registry import Verb, verb_sourcetype_to_legacy_action

    return [(v, verb_sourcetype_to_legacy_action(v, None)) for v in Verb]


@pytest.mark.asyncio
async def test_the_verb_step_leaves_the_measured_reply_alone():
    """The reply measured on 12-19, field for field: verb ``update``, no source type."""
    intent = await _classified(
        {"category": "execution", "action": ACTION, "verb": "update", "source_type": None},
        "increase my spending limit",
    )
    assert intent.action == ACTION
    assert intent.category == IntentCategory.EXECUTION


@pytest.mark.asyncio
async def test_the_verb_step_leaves_every_curated_decline_key_alone_under_every_verb():
    mapped = [(verb, action) for verb, action in _mapped_verbs() if action]
    assert mapped, "precondition: the verb table maps at least one verb"
    for key in uw.UNWIRED_WRITE_DECLINES:
        for verb, _legacy in mapped:
            intent = await _classified(
                {"category": "execution", "action": key, "verb": verb.value}, "do the thing"
            )
            assert intent.action == key, (key, verb.value)


@pytest.mark.asyncio
async def test_the_exemption_is_only_for_curated_keys():
    """HOST's condition (mail 01MA8PYG9KYN3YAWEBD1FSQAHN). Any other name is still
    replaced when its verb maps, exactly as before."""
    mapped = [(verb, action) for verb, action in _mapped_verbs() if action]
    for verb, legacy in mapped:
        intent = await _classified(
            {"category": "execution", "action": "some_other_free_form_name", "verb": verb.value},
            "do the thing",
        )
        assert intent.action == legacy, verb.value


def test_the_verb_step_can_never_produce_a_curated_decline_key():
    """So the two together cannot turn a read into this decline: the exemption only
    keeps a name the model already gave, and no verb maps TO a curated key."""
    from services.intent_service.action_registry import _VERB_SOURCE_TO_ACTION

    assert not set(_VERB_SOURCE_TO_ACTION.values()) & set(uw.UNWIRED_WRITE_DECLINES)


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "said, named, verb",
    [
        # The names the screen's two arms gave the two spending QUESTIONS (12-19).
        ("what's my spending limit?", "get_information", "get"),
        ("what's my spending limit?", "get_spending_limit", "get"),
        ("how much have I spent today?", "get_spending_info", "get"),
        ("how much have I spent today?", "get_spending_status", "get"),
        ("how much have I spent today?", "get_spending_summary", "list"),
    ],
)
async def test_a_spending_question_never_becomes_the_decline(said, named, verb):
    intent = await _classified({"category": "query", "action": named, "verb": verb}, said)
    assert intent.action not in uw.UNWIRED_WRITE_DECLINES
    assert uw.get_unwired_write_decline(intent.action, said) != LINE


def _router_none_at_threshold():
    import services.intent_service.inversion_live as il

    return il.LiveRouteProvenance(
        routed_live=False, reason="router_none", confidence=il.live_min_confidence()
    )


def test_a_router_none_does_not_floor_the_curated_decline(monkeypatch):
    """Arch's pin: the live set holds EXECUTION, the router said NONE at the threshold,
    the classifier landed on the curated key. The router has no operation that changes
    a limit, so its NONE is no judgment about this landing; the decline stands."""
    import services.intent_service.inversion_live as il

    monkeypatch.setenv("PIPER_INVERSION_LIVE_CATEGORIES", "EXECUTION")
    il.publish_live_route_provenance(_router_none_at_threshold())
    try:
        assert il.router_none_stands("execution", ACTION) is None
        for key in uw.UNWIRED_WRITE_DECLINES:
            assert il.router_none_stands("execution", key) is None, key
        # The same turn with a name that has no curated line is still floored: the
        # guard this exemption sits in is working in this very setup.
        assert il.router_none_stands("execution", "some_other_free_form_name") == "category"
    finally:
        il.publish_live_route_provenance(None)


@pytest.mark.asyncio
async def test_update_status_keeps_its_own_curated_line():
    """Arch (mail 01MA8QK49F799QQN6M22SXFBC7): the exemption covers every curated key,
    so ``update_status`` with the verb ``update`` now reaches its own line instead of
    being renamed ``update_document_query``. Pinned by name so a later change to the
    verb table cannot quietly send it back."""
    intent = await _classified(
        {"category": "execution", "action": "update_status", "verb": "update"},
        "mark the launch task as done",
    )
    assert intent.action == "update_status"
    assert "update_status" in uw.UNWIRED_WRITE_DECLINES
