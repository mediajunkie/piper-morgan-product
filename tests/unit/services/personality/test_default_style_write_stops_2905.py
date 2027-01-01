"""Issue 2905 (reshaped 12-30 after 2904's NO-GO): the "detailed" default write stops.

Arch's condition (01MB511R82M08XZDZT01NXE8M3): before the write stops, pin that an
account with no stored style gets the same Tone line a "detailed" account gets. The
offer and slot-filling wording at 0.6 and 0.7 is pinned by 2906's tests
(``test_formality_soft_invocation.py``, ``test_formality_slot_filling.py``).

LAYER: the profile's own mapping (``PersonalityProfile._create_from_preferences``) and
the floor's own Tone line (``FloorContext.format_warmth_guidance``), with no database
and no model. NOT COVERED: a served reply.
"""

import ast
from pathlib import Path

import pytest

from services.intent_service.conversational_floor import FloorContext
from services.personality.personality_profile import PersonalityProfile

ROOT = Path(__file__).resolve().parents[4]
BALANCED_LINE = "\nTone: The user prefers a balanced, collegial style. Be warm but professional."


def _tone_line(preferences: dict) -> str:
    profile = PersonalityProfile._create_from_preferences("u-2905", preferences)
    return FloorContext(
        user_message="hi", session_id="s-2905", formality_baseline=profile.warmth_level
    ).format_warmth_guidance()


def test_unset_and_detailed_read_as_the_values_the_ruling_names():
    unset = PersonalityProfile._create_from_preferences("u", {})
    detailed = PersonalityProfile._create_from_preferences("u", {"communication_style": "detailed"})
    assert (unset.warmth_level, detailed.warmth_level) == (0.6, 0.7)


def test_an_unset_account_gets_the_tone_line_a_detailed_account_gets():
    assert _tone_line({}) == _tone_line({"communication_style": "detailed"}) == BALANCED_LINE


def test_the_control_a_concise_account_gets_a_different_line():
    """So the equality above is not a line that never varies."""
    assert _tone_line({"communication_style": "concise"}) != BALANCED_LINE


@pytest.mark.parametrize("other_keys", [{}, {"work_style": "flexible"}, {"upm": {"x": 1}}])
def test_other_stored_keys_do_not_move_an_unset_account_off_the_line(other_keys):
    assert _tone_line(dict(other_keys)) == BALANCED_LINE


def test_the_projects_handler_no_longer_writes_a_communication_style():
    """The write lived in ``handlers/projects.py``; nothing there assigns the key now."""
    tree = ast.parse((ROOT / "services/intent_service/handlers/projects.py").read_text())
    assigned = [
        node
        for node in ast.walk(tree)
        if isinstance(node, (ast.Assign, ast.AugAssign, ast.AnnAssign))
        for target in (node.targets if isinstance(node, ast.Assign) else [node.target])
        if isinstance(target, ast.Subscript)
        and isinstance(target.slice, ast.Constant)
        and target.slice.value == "communication_style"
    ]
    assert assigned == []


def test_the_control_the_ast_check_sees_such_a_write():
    tree = ast.parse('prefs["communication_style"] = "detailed"\n')
    found = [
        t
        for n in ast.walk(tree)
        if isinstance(n, ast.Assign)
        for t in n.targets
        if isinstance(t, ast.Subscript)
        and isinstance(t.slice, ast.Constant)
        and t.slice.value == "communication_style"
    ]
    assert len(found) == 1
