"""Issue 2526: LINK_REPO and UNLINK_REPO join the mirror of beta's live set.

On beta `unlink <owner/repo> from <project>` got the not-recognized line: the router named
``unlink_repo`` but the op was not live, and the legacy classifier named
``unlink_repository``, registered nowhere. Link worked only through the legacy door. Arch's
ruling (2026-12-05, mail 01M93CNMVQ): flip both, two op tokens, the mirror commit first, then
xian's by-name word.

What must stay true for the flip to be safe, pinned here from the entries' own
declarations and the consent decision (the behaviour was measured locally on both
providers the same day: ``dev/2026/12/05/2526-link-unlink-local/``):

- unlink is DESTRUCTIVE, so it confirms in every framing and mode: no unlink without a yes;
- link is a private WRITE: an explicit imperative proceeds (1510), anything else asks;
- each op is on the write allowlist under its own name, so the flip is by op token and
  never by category.

LAYER: the mirror constant, the registered entries, ``decide_consent``. No turn is run here.
"""

import sys
from pathlib import Path

import pytest

from services.intent_service import workflow_dispatcher
from services.intent_service.collaboration_gate import WorkingMode
from services.intent_service.consent_gate import decide_consent
from services.intent_service.workflow_dispatcher import get_action_workflows
from services.intent_service.workflow_entries import register_default_workflows
from services.shared_types import EffectClass, Outwardness

sys.path.insert(0, str(Path(__file__).resolve().parents[4] / "scripts"))
import inversion_phase3_deletion_gate as gate  # noqa: E402


@pytest.fixture(scope="module")
def entries():
    register_default_workflows()
    return get_action_workflows()


def test_both_tokens_are_in_the_mirror_and_the_category_is_not():
    assert "LINK_REPO" in gate.CURRENT_LIVE_CATEGORIES
    assert "UNLINK_REPO" in gate.CURRENT_LIVE_CATEGORIES
    assert "PORTFOLIO" not in gate.CURRENT_LIVE_CATEGORIES
    assert "MANAGE_REPOS" not in gate.CURRENT_LIVE_CATEGORIES


@pytest.mark.parametrize("op", ["link_repo", "unlink_repo"])
def test_each_op_is_allowlisted_under_its_own_name(entries, op):
    entry = entries[op]
    assert entry.flip_write_allowlist_key == op
    assert op in workflow_dispatcher.FLIP_WRITE_ALLOWLIST
    assert workflow_dispatcher.flip_write_allowed(entry)
    assert entry.outwardness == Outwardness.PRIVATE


def test_unlink_confirms_in_every_framing_and_mode(entries):
    entry = entries["unlink_repo"]
    assert entry.effect == EffectClass.DESTRUCTIVE
    assert entry.needs_confirm is True
    for framing in ("compose", "execute", "ambiguous", "question"):
        for mode in WorkingMode:
            decision = decide_consent(entry.effect, framing, mode, entry.outwardness)
            assert decision.name == "CONFIRM", (framing, mode, decision)


def test_link_proceeds_on_an_imperative_and_asks_otherwise(entries):
    entry = entries["link_repo"]
    assert entry.effect == EffectClass.WRITE
    assert entry.needs_confirm is False
    assert entry.write_ask is not None  # the held ask that names the repo and the project
    collaborate = WorkingMode.COLLABORATE
    assert decide_consent(entry.effect, "execute", collaborate, entry.outwardness).name == "PROCEED"
    for framing in ("compose", "ambiguous", "question"):
        decision = decide_consent(entry.effect, framing, collaborate, entry.outwardness)
        assert decision.name != "PROCEED", (framing, decision)
