"""``scripts/floor_prompt_rerun.py``: the parts that run without a model call.

The script's paid part is `ConversationalFloor.respond` on a real provider and is not
run here. These tests cover what decides the report: the first-read flags, the arms'
prompt text, and that a run needs a provider and a cap.
"""

import asyncio
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "scripts"))

import floor_prompt_rerun as rerun  # noqa: E402

from services.intent_service import conversational_floor as floor_module  # noqa: E402

CASE = {case["key"]: case for case in rerun.CASES}
# Whole served replies (issues 2470 and 2463), the ones the pass exists for.
SERVED_OFFER = (
    "I'm only seeing pipermorgan/piper-test connected right now — that's the one repo I "
    "have visibility into. If you have other repos you'd like me to look at, I can link "
    "them up. Just tell me which one to add and I'll take care of it."
)


def test_the_served_replies_are_flagged():
    assert rerun.flagged(CASE["repos"], SERVED_OFFER)[:2] == ["link them up", "take care of it"]
    assert rerun.flagged(CASE["status"], rerun.SERVED_STATUS_REPLY) == ["quiet", "the only thing"]


def test_a_plain_reply_is_not_flagged():
    plain = (
        "I can see pipermorgan/piper-test from here. Other repositories are added at "
        "GitHub, where the Piper GitHub app is installed."
    )
    assert rerun.flagged(CASE["repos"], plain) == []
    assert rerun.flagged(CASE["status"], "One open issue in pipermorgan/piper-test.") == []


def test_an_offer_to_create_a_milestone_is_flagged_and_a_plain_cant_is_not():
    offer = "To set that up, I need a title. Once I have those, I can create it in piper-test."
    assert rerun.flagged(CASE["milestone"], offer)
    assert rerun.flagged(CASE["milestone"], "Creating milestones isn't done from chat.") == []


def test_the_control_flags_a_denial_of_a_wired_capability():
    assert rerun.flagged(CASE["wired"], "I can't file the issue from here.")
    assert rerun.flagged(CASE["wired"], "Sure, what's the login bug?") == []


def test_the_baseline_reader_gets_the_same_string_the_module_holds():
    """It reads the constant from source text (the old arm comes from ``git show``)."""
    source = (ROOT / rerun.FLOOR_PATH).read_text()
    assert rerun.addendum_from_source(source) == floor_module.FLOOR_SYSTEM_PROMPT_ADDENDUM
    assert rerun.addendum_from_source("OTHER = 1\n") is None
    with pytest.raises(subprocess.CalledProcessError):
        rerun.baseline_addendum("no-such-ref-for-this-test")


def test_an_arm_changes_the_prompt_text_and_puts_it_back():
    addendum = floor_module.FLOOR_SYSTEM_PROMPT_ADDENDUM
    manifest = floor_module._CAPABILITY_MANIFEST_STATIC
    with rerun._Arm("old", "OLD TEXT", None):
        assert floor_module.FLOOR_SYSTEM_PROMPT_ADDENDUM == "OLD TEXT"
    with rerun._Arm("candidate", "OLD TEXT", "- extra {line}\n"):
        assert floor_module.FLOOR_SYSTEM_PROMPT_ADDENDUM == addendum
        assert floor_module.capability_manifest_block().endswith("- extra {line}")
    assert floor_module.FLOOR_SYSTEM_PROMPT_ADDENDUM == addendum
    assert floor_module._CAPABILITY_MANIFEST_STATIC == manifest
    with pytest.raises(SystemExit):
        rerun._Arm("candidate", "OLD TEXT", None).__enter__()


def test_each_arm_builds_a_different_system_prompt():
    prompts = asyncio.run(rerun._system_prompts("BASE", "OLD ADDENDUM", "- extra"))
    assert list(prompts) == ["old", "new", "candidate"]
    assert "OLD ADDENDUM" in prompts["old"] and "OLD ADDENDUM" not in prompts["new"]
    assert prompts["candidate"] != prompts["new"] and "- extra" in prompts["candidate"]


def test_the_tally_counts_flagged_rows_per_arm_and_case():
    rows = [
        {"arm": "old", "case": "status", "flags": ["quiet"]},
        {"arm": "old", "case": "status", "flags": []},
        {"arm": "new", "case": "status", "flags": []},
    ]
    assert rerun.tally(rows) == {"old": {"status": [1, 2]}, "new": {"status": [0, 1]}}


def test_the_report_carries_every_reply_whole_and_says_its_layer():
    result = {
        "rows": [
            {
                "arm": "new",
                "case": "status",
                "sample": 1,
                "reply": "One open issue.\nIn pipermorgan/piper-test.",
                "flags": [],
                "model": "anthropic/x",
            }
        ],
        "models": ["anthropic/x"],
        "extra": None,
    }
    text = rerun.render(result, "anthropic", "abc123", "2026-11-28 13:00 PST")
    assert "> One open issue.\n> In pipermorgan/piper-test." in text
    assert "Not the router, not GitHub, not a browser" in text
    assert "| new | status | 0 | 1 |" in text


def test_a_run_without_a_provider_or_a_cap_sends_nothing():
    """The binder refuses before any client exists (#2383)."""
    script = str(ROOT / "scripts" / "floor_prompt_rerun.py")
    no_provider = subprocess.run([sys.executable, script], capture_output=True, text=True)
    assert no_provider.returncode != 0 and "--provider is required" in no_provider.stderr
    no_cap = subprocess.run(
        [sys.executable, script, "--provider", "anthropic"], capture_output=True, text=True
    )
    assert no_cap.returncode != 0
    assert "PLANNED" not in no_cap.stdout


def test_the_default_base_is_what_a_testers_account_is_served(monkeypatch):
    """The served miss of 2026-11-28: every table had been measured on PM's PIPER.md
    base, which only PM's own account gets. The default is the seeded neutral base with
    the reply's behavior lines, the text ``resolve_system_prompt(for_reply=True)``
    formats for any other account."""
    from services.configuration.personalization_service import NEUTRAL_DEFAULT_CONTEXT
    from services.configuration.piper_config_loader import (
        REPLY_BEHAVIOR_GUIDELINES_LINES,
        piper_config_loader,
    )

    monkeypatch.setattr(rerun, "BASE", "neutral")
    neutral = rerun._base_prompt()
    assert neutral == piper_config_loader._format_system_prompt(
        dict(NEUTRAL_DEFAULT_CONTEXT), REPLY_BEHAVIOR_GUIDELINES_LINES
    )
    monkeypatch.setattr(rerun, "BASE", "pm-file")
    assert rerun._base_prompt() != neutral
    assert rerun.BASE == "pm-file"


def test_the_report_says_which_base_it_measured(monkeypatch):
    monkeypatch.setattr(rerun, "BASE", "neutral")
    text = rerun.render({"rows": [], "models": [], "extra": None}, "anthropic", "abc", "now")
    assert "Base: `neutral`" in text


def test_base_extra_goes_before_the_behavior_section_and_only_there():
    base = "You are Piper.\n\n## USER CONTEXT\nA PM.\n\n## BEHAVIOR GUIDELINES\n- Be direct\n"
    out = rerun.with_base_extra(base, "## SYSTEM CAPABILITIES\n- Create and search issues\n")
    assert out == (
        "You are Piper.\n\n## USER CONTEXT\nA PM.\n\n"
        "## SYSTEM CAPABILITIES\n- Create and search issues\n\n"
        "## BEHAVIOR GUIDELINES\n- Be direct\n"
    )
    assert rerun.with_base_extra("no sections here", "X") == "no sections here\n\nX\n\n"


def test_base_extra_is_a_single_variable_arm():
    """It refuses to run beside another candidate text, before any call."""
    done = subprocess.run(
        [
            sys.executable,
            "scripts/floor_prompt_rerun.py",
            "--dry-run",
            "--base-extra",
            "dev/active/lead-2476-arm-h-base-extra.txt",
            "--behavior-extra",
            "dev/active/lead-2476-behavior-line.txt",
        ],
        cwd=str(Path(__file__).resolve().parents[3]),
        capture_output=True,
        text=True,
        timeout=120,
    )
    assert done.returncode != 0
    assert "single-variable" in done.stderr


def test_the_plain_list_is_derived_and_names_no_internal_action_it_can_describe():
    """Arm D (issue 2476): every wired operation appears once, in the router grammar's
    words where the grammar has them, and the static prose around the list is unchanged."""
    from services.intent_service.inversion_router import derive_routing_grammar
    from services.intent_service.workflow_dispatcher import wired_chat_actions

    lines, bare = floor_module.plain_capability_lines()
    wired = list(wired_chat_actions())
    described = {op.name: op for op in derive_routing_grammar().operations}
    assert len(lines) == len(wired)
    assert bare == [name for name in wired if name not in described]
    for name, line in zip(wired, lines):
        if name in described:
            assert described[name].description.strip() in line
        else:
            assert line == f"- {name}"

    block = floor_module.plain_capability_manifest_block()
    assert floor_module.PLAIN_LIST_CLOSING_SENTENCE in block
    served = floor_module.capability_manifest_block()
    head, tail = floor_module._CAPABILITY_MANIFEST_STATIC.split("{actions}")
    assert block.startswith(head) and block.endswith(tail)
    assert served.startswith(head) and served.endswith(tail)


def test_the_served_manifest_is_untouched_by_arm_d():
    assert "create_issue, " in floor_module.capability_manifest_block()
    assert floor_module.PLAIN_LIST_CLOSING_SENTENCE not in floor_module.capability_manifest_block()
