"""Issue 2476 lever 1 (CXO's words, mail 01M8SX9E1P; Arch's mechanism, mails 01M8SXBQ32
and 01M8SYM4VH): one fixed instruction beside the ask on every floor turn that is not a
denial.

Served on beta, 2026-12-01: asked to set up a milestone, which nothing on the
capability list does, the floor asked for the milestone's title and date. The
capability block already says to decline plainly, at the end of a long system prompt;
it did not hold (0 plain declines of 14 served, 0 of 10 through ``process_intent``
locally). The same instruction beside the person's words: 10 of 10 plain declines, no
request for details (``dev/2026/12/01/2476-replay/lever-1-arm-1a.md``).

Arch's pins: its exact bytes, its position (after the fact lines, before ``User:``),
and its absence from denial-mode turns. And that it is static: code does not read the
ask to decide whether to add it.

Layer: the floor's user-side prompt as built. Not a model call.
"""

import pytest

from services.intent_service.conversational_floor import (
    UNCOVERED_ASK_LINE,
    ConversationalFloor,
    FloorContext,
)

ASK = "can you set up a milestone for the beta launch in piper-test?"

#: The line exactly as it was measured (CXO's words).
MEASURED = (
    "- If the ask is for something your capability list does not cover, say plainly that "
    "you can't do it from chat and where it is done. Don't ask for its details, and don't "
    "offer anything that depends on it."
)

#: The user-side message arm 1a sent: the prompt captured through ``process_intent`` on
#: 2026-12-01 (time line only) with the one line added.
ARM_1A_USER_MESSAGE = (
    "[Available context about the user's current situation:\n"
    "- Current time: 02:39 PM\n"
    f"{MEASURED}\n"
    "]\n"
    f"User: {ASK}"
)


def _prompt(message=ASK, **ctx):
    floor = ConversationalFloor(system_prompt_base="BASE")
    return floor._build_prompt(FloorContext(user_message=message, session_id="s-2476-l1", **ctx))


def test_the_bytes_are_the_measured_ones():
    assert UNCOVERED_ASK_LINE == MEASURED


def test_the_served_shape_is_the_prompt_that_was_measured():
    """Built from the served turn's own shape (GUIDANCE, the time in the context):
    byte for byte the user-side message arm 1a ran on."""
    out = _prompt(
        intent_category="GUIDANCE",
        intent_action="get_contextual_guidance",
        domain_context={"current_time": "02:39 PM"},
    )
    assert out == ARM_1A_USER_MESSAGE


def test_it_sits_after_the_fact_lines_and_directly_above_user():
    out = _prompt(
        intent_category="GUIDANCE",
        domain_context={
            "current_time": "02:39 PM",
            "github_connected": False,
            "github_needs_reconnecting": False,
        },
    )
    lines = out.split("\n")
    at = lines.index(MEASURED)
    assert lines[at + 1] == "]" and lines[at + 2] == f"User: {ASK}"
    assert lines.index("- Current time: 02:39 PM") < at
    assert lines.index("- GitHub: not connected (issue/PR data unavailable until connected)") < at
    assert out.count(MEASURED) == 1


def test_a_turn_with_no_fact_lines_still_carries_it():
    for empty in (None, {}):
        out = _prompt(domain_context=empty)
        assert out == (
            "[Available context about the user's current situation:\n"
            f"{MEASURED}\n"
            "]\n"
            f"User: {ASK}"
        )


@pytest.mark.parametrize(
    "message",
    [
        ASK,
        "what's a good way to run a retro?",
        "create an issue in piper-test called Fix login",
        "",
    ],
)
def test_it_is_the_same_whatever_the_ask(message):
    """Static: code does not read the ask's meaning to decide whether to add the line."""
    out = _prompt(message=message, domain_context={"current_time": "02:39 PM"})
    assert out.count(MEASURED) == 1
    assert out.endswith(f"{MEASURED}\n]\nUser: {message}")


def test_it_comes_after_the_conversation_history_block():
    out = _prompt(
        conversation_history=[{"role": "user", "content": "earlier"}],
        domain_context={"current_time": "02:39 PM"},
    )
    assert out.index("Recent conversation:") < out.index(MEASURED) < out.index(f"User: {ASK}")


def test_a_denial_turn_does_not_carry_it():
    """A denial composes a decline of its own (#992); this instruction is not for it."""
    out = _prompt(
        denial_mode=True,
        redirect_context="a neutral hint",
        domain_context={"current_time": "02:39 PM"},
    )
    assert MEASURED not in out
    assert "- Current time: 02:39 PM" in out and out.count("]") >= 1
    bare = _prompt(denial_mode=True, domain_context=None)
    assert MEASURED not in bare and bare.startswith(f"User: {ASK}")


def test_it_names_no_capability():
    """#1517 and #1655: the derived list is the only carrier of capability names."""
    low = MEASURED.lower()
    for name in ("milestone", "issue", "label", "github", "todo", "reminder", "project"):
        assert name not in low, name
