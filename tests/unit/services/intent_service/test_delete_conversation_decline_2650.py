"""Issue 2650: "delete this conversation" gets its own words (Arch's ruling C, mail
01M9PERK86; CXO's sentence, mail 01M9P9KRXN).

The classifier names the ask ``delete_conversation`` or ``delete_chat``. Neither has a
handler, so both already reached the generic decline at dispatch (issue 1333: the
trigger is derived, not listed). This change adds two keys to the curated-copy map and
nothing else: no handler, no catalog op, no capability.

LAYER: the copy map and the functions that read it; the execution dispatch's own
decline branch, called in-process with a stand-in intent; the floor's manifest text as
assembled; the action registries, read as data. No model call, nothing served.
DENOMINATOR: both keys; the sentence whole; the marks of a curated decline against the
generic one; the floor's line and manifest unchanged by these keys; no capability
surface, rail entry or registry row named after either action; the near-miss
"delete my todo about the conversation with ..." has no decline key and delete_todo
stays wired.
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

SENTENCE = (
    "I can't delete a conversation from chat, and nothing was changed. To delete one, "
    "press the × beside its name in the list on the left. Piper asks before it deletes."
)
NAMES = ("delete_conversation", "delete_chat")


@pytest.fixture(autouse=True)
def _fresh():
    register_default_workflows()
    capability_manifest_block.cache_clear()
    yield
    capability_manifest_block.cache_clear()


@pytest.mark.parametrize("action", NAMES)
def test_both_names_get_cxos_sentence_whole(action):
    assert uw.UNWIRED_WRITE_DECLINES[action] == SENTENCE
    assert uw.get_unwired_write_decline(action) == SENTENCE
    # With the person's message: nothing is appended and the message is not echoed.
    said = "please delete this conversation about the vendor issue in owner/repo"
    assert uw.get_unwired_write_decline(action, said) == SENTENCE


def test_the_sentence_claims_no_delete_and_says_where():
    assert SENTENCE.startswith("I can't delete a conversation from chat, and nothing was changed.")
    assert "press the × beside its name in the list on the left" in SENTENCE
    lowered = SENTENCE.lower()
    for claim in ("i deleted", "i've deleted", "has been deleted", "i can delete", "i'll delete"):
        assert claim not in lowered, claim


def test_these_keys_stay_out_of_the_floors_line(monkeypatch):
    """The floor's "not done from chat" line is GitHub-framed and is part of its system
    prompt. With these two keys removed from the map, the line and the whole manifest
    are byte-for-byte what they are with them: the keys change no prompt."""
    # Issue 2547 added a third key to this set (the spending-limit decline, with its
    # own file); this test still holds the two conversation keys and the equality.
    assert uw.DECLINES_NOT_IN_FLOOR_LINE == frozenset(NAMES) | {"change_spending_limit"}
    assert "delete a conversation" not in uw.unwired_write_phrases()
    with_keys_line = not_from_chat_block()
    with_keys_manifest = capability_manifest_block()
    without = {k: v for k, v in uw.UNWIRED_WRITE_DECLINES.items() if k not in NAMES}
    monkeypatch.setattr(uw, "UNWIRED_WRITE_DECLINES", without)
    capability_manifest_block.cache_clear()
    assert not_from_chat_block() == with_keys_line
    assert capability_manifest_block() == with_keys_manifest
    assert "conversation" not in with_keys_line.lower()


def test_every_other_curated_decline_is_still_in_the_floors_line():
    listed = uw.unwired_write_phrases()
    expected = [
        uw.unwired_write_phrase(text)
        for action, text in uw.UNWIRED_WRITE_DECLINES.items()
        if action not in uw.DECLINES_NOT_IN_FLOOR_LINE
    ]
    assert listed == expected and None not in listed
    assert len(listed) == len(uw.UNWIRED_WRITE_DECLINES) - len(uw.DECLINES_NOT_IN_FLOOR_LINE)
    assert set(NAMES) <= uw.DECLINES_NOT_IN_FLOOR_LINE


def test_no_capability_surface_or_rail_entry_names_either_action():
    """Nothing Piper says it can do, and nothing the rail can run, is named after the
    ask. The copy map is read only by the decline and by the floor's line (above)."""
    from services.intent_service import action_registry as ar

    wired = set(wired_chat_actions())
    rail = set(get_action_workflows().keys())
    registry_actions = {action for _category, action in ar.ACTION_REGISTRY}
    for action in NAMES:
        assert action not in wired, action
        assert action not in rail, action
        assert action not in registry_actions, action
    manifest = capability_manifest_block().lower()
    assert "delete a conversation" not in manifest and "delete_conversation" not in manifest


def test_both_are_ledgered_invisible_by_design_and_never_as_a_pointer():
    """Arch's condition (mail 01M9PFJ0Y9): two CHAT_INVISIBLE rows citing this issue. A
    POINTER row would tell "what can you do?" that chat reaches a conversation delete."""
    from services.intent_service.chat_pointers import CHAT_INVISIBLE, CHAT_POINTERS

    for action in NAMES:
        row = CHAT_POINTERS[f"capability:{action}"]
        assert isinstance(row, CHAT_INVISIBLE), action
        assert row.issue == 2650, action


def test_the_near_miss_is_not_a_decline_key_and_delete_todo_stays_wired():
    """ "delete my todo about the conversation with the vendor" is a to-do delete. Its
    action has no entry in the copy map, so no curated decline can answer it, and the
    rail still holds delete_todo."""
    assert "delete_todo" not in uw.UNWIRED_WRITE_DECLINES
    assert "delete_todo" in get_action_workflows()
    assert "delete_todo" in set(wired_chat_actions())


# ── the dispatch itself: the same branch, the same marks, new words ──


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
            intent, workflow=None, session_id="s-2650", user_id="u-2650"
        )
    floor.assert_not_called()
    return result


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "action, said",
    [
        ("delete_conversation", "delete this conversation"),
        ("delete_conversation", "please remove the conversation called Budget"),
        ("delete_chat", "delete this chat"),
    ],
)
async def test_the_dispatch_answers_with_the_sentence_and_the_generic_declines_marks(
    intent_service, action, said
):
    result = await _dispatch(intent_service, action, said)
    assert result.message == SENTENCE
    # The marks are the 1333 decline's own, compared with an action that has no copy.
    generic = await _dispatch(intent_service, "archive_repository", "archive my repo please")
    assert generic.message != SENTENCE
    for mark in ("unhandled", "unwired_action"):
        assert result.intent_data[mark] is True and generic.intent_data[mark] is True, mark
    assert set(result.intent_data) == set(generic.intent_data)
    assert result.intent_data["action"] == action
    assert (result.success, result.workflow_id, result.requires_clarification, result.error) == (
        generic.success,
        generic.workflow_id,
        generic.requires_clarification,
        generic.error,
    )
    assert result.success is True and result.workflow_id is None
