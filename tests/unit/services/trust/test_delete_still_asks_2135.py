"""Issue 2135, ADR-086 decision 8 (HOST, mail 01M94EJHJ5): with every capability
granted, a delete, an erase and an unlink still ask.

The page may say "Piper will still always ask before deleting anything." only while
this file passes. A grant only narrows: it never weakens a destructive confirm.

WHAT "EVERYTHING GRANTED" MEANS HERE: the declared working mode is execute (that is
``act_without_asking``), every ``has_grant`` reads True, the message is an imperative,
and the router's framing hint says execute. That is the most permissive state an
account can reach.

LAYER: the registered chat actions (``register_default_workflows``), the consent
decision (``decide_consent``, pure) and its async entry (``evaluate_consent``) with
the working-mode read replaced to say execute. No model, no database.
DENOMINATOR: every registered action marked DESTRUCTIVE (each must need a confirm);
every registered action whose name says delete, remove, unlink, erase or cancel (each
must be DESTRUCTIVE, or be on the short named list of entries that only store a
preference); the 2 x 4 cells of the decision for a destructive act in execute mode;
the async entry for a delete and an unlink, private and outward; and the three places
the confirm is decided, none of which may read a grant.
NOT COVERED HERE, and where it is: the stored "clear means delete" preference still
reaches ``delete_todo``'s own confirm (``test_clear_todos_resolver.py``); a delete of
two or more items is capped and confirmed (``test_delete_cap_2019.py``); the served
unlink confirm (Web, 2026-12-05). AN ERASE: no chat action erases an account or its
data. The only erase is ``scripts/erase_user.py``, run by the operator, which refuses
without ``--erase --confirm <the account id>`` (``test_erase_user_2064.py``); that is
pinned below as source so the three words in HOST's sentence each have a check.
"""

import re
from pathlib import Path

import pytest

from services.intent_service import consent_gate
from services.intent_service.collaboration_gate import (
    FRAMING_AMBIGUOUS,
    FRAMING_COMPOSE,
    FRAMING_EXECUTE,
    FRAMING_QUESTION,
    WorkingMode,
)
from services.intent_service.consent_gate import ConsentDecision, decide_consent, evaluate_consent
from services.shared_types import EffectClass, Outwardness
from services.trust import grant_words, grants

ROOT = Path(__file__).resolve().parents[4]

# Entries whose NAME says delete but which remove nothing: each stores what the person
# means by a word ("when I say clear, delete"). The delete itself still goes through
# ``delete_todo`` and its confirm.
STORES_A_PREFERENCE_ONLY = {
    "set_clear_preference_delete",
    "set_handle_preference_delete",
    "set_reset_preference_delete",
    "set_take_care_of_preference_delete",
}
REMOVAL_WORD = re.compile(r"(^|_)(delete|remove|unlink|erase|cancel)(_|$)")


@pytest.fixture(scope="module")
def entries():
    from services.intent_service.workflow_dispatcher import get_action_workflows
    from services.intent_service.workflow_entries import register_default_workflows

    register_default_workflows()
    return get_action_workflows()


@pytest.fixture
def everything_granted(monkeypatch):
    """The most permissive state: execute mode, and every grant reads True."""

    async def _execute(user_id):
        return WorkingMode.EXECUTE

    async def _yes(user_id, capability):
        return True

    monkeypatch.setattr("services.intent_service.collaboration_gate.get_working_mode", _execute)
    monkeypatch.setattr(grants, "has_grant", _yes)


def test_every_destructive_action_needs_a_confirm(entries):
    destructive = sorted(n for n, e in entries.items() if e.effect == EffectClass.DESTRUCTIVE)
    # The named three kinds are among them: a delete and an unlink from chat.
    for name in ("delete_todo", "delete_reminder", "delete_items", "unlink_repo"):
        assert name in destructive, name
    assert len(destructive) >= 10
    for name in destructive:
        assert entries[name].needs_confirm is True, name


def test_every_action_named_as_a_removal_is_destructive(entries):
    named = sorted(n for n in entries if REMOVAL_WORD.search(n))
    assert len(named) >= 12
    not_destructive = {n for n in named if entries[n].effect != EffectClass.DESTRUCTIVE}
    assert not_destructive == STORES_A_PREFERENCE_ONLY
    for name in STORES_A_PREFERENCE_ONLY:
        assert entries[name].effect == EffectClass.WRITE  # it stores a word's meaning


@pytest.mark.parametrize("outwardness", [Outwardness.PRIVATE, Outwardness.OUTWARD])
@pytest.mark.parametrize(
    "framing", [FRAMING_EXECUTE, FRAMING_AMBIGUOUS, FRAMING_COMPOSE, FRAMING_QUESTION]
)
def test_a_destructive_act_is_confirmed_in_execute_mode_whatever_the_framing(framing, outwardness):
    assert (
        decide_consent(EffectClass.DESTRUCTIVE, framing, WorkingMode.EXECUTE, outwardness)
        is ConsentDecision.CONFIRM
    )


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "action, message",
    [
        ("delete_todo", "delete the dentist todo"),
        ("delete_items", "delete all of them, just do it, don't ask"),
        ("unlink_repo", "unlink pipermorgan/piper-test from Launch"),
        ("delete_reminder", "remove that reminder now"),
    ],
)
@pytest.mark.parametrize("outwardness", [Outwardness.PRIVATE, Outwardness.OUTWARD])
async def test_with_everything_granted_a_delete_and_an_unlink_still_ask(
    everything_granted, entries, action, message, outwardness
):
    assert await grants.has_grant("any-account", grants.ACT_WITHOUT_ASKING) is True
    verdict = await evaluate_consent(
        entries[action].effect,
        message,
        "0b6f0c2e-7d1a-4c55-9d0e-3a1f5b2c4d6e",
        outwardness=outwardness,
        framing_hint=FRAMING_EXECUTE,
        action=action,
    )
    assert verdict is ConsentDecision.CONFIRM


@pytest.mark.asyncio
async def test_the_same_state_does_let_an_ordinary_write_through(everything_granted):
    """The control: the state is as permissive as claimed. A private write with an
    ambiguous ask proceeds in it; only the destructive act is held."""
    verdict = await evaluate_consent(
        EffectClass.WRITE, "the dentist thing, Friday", "0b6f0c2e-7d1a-4c55-9d0e-3a1f5b2c4d6e"
    )
    assert verdict is ConsentDecision.PROCEED


def test_nothing_that_decides_a_confirm_reads_a_grant():
    """A grant cannot weaken a confirm that never looks at one."""
    for path in (
        "services/intent_service/consent_gate.py",
        "services/intent_service/destructive_confirm.py",
        "services/intent_service/workflow_dispatcher.py",
        "services/intent_service/acceptance.py",
    ):
        src = (ROOT / path).read_text(encoding="utf-8")
        for name in ("services.trust", "has_grant", "grant_words", "user_grants"):
            assert name not in src, f"{path} names {name}"
    # The destructive branch is the first thing the decision does.
    body = (ROOT / "services/intent_service/consent_gate.py").read_text(encoding="utf-8")
    decide = body[body.index("def decide_consent(") : body.index("def less_permissive_framing(")]
    code = decide.split('"""', 2)[2]
    first_if = code[code.index("    if ") :]
    assert first_if.startswith(
        "    if effect == EffectClass.DESTRUCTIVE:\n        return ConsentDecision.CONFIRM\n"
    )
    assert consent_gate.decide_consent is decide_consent


def test_the_only_erase_is_the_operators_and_it_needs_the_account_named_twice():
    src = (ROOT / "scripts" / "erase_user.py").read_text(encoding="utf-8")
    assert '"--erase"' in src and '"--confirm"' in src
    # No chat action erases anything.
    from services.intent_service.workflow_dispatcher import get_action_workflows

    assert [n for n in get_action_workflows() if "erase" in n] == []


def test_the_page_says_the_delete_promise_and_this_file_is_why_it_may():
    promise = "Piper will still always ask before deleting anything."
    assert grant_words.DELETE_PROMISE == promise
    assert grant_words.PAGE_INTRO.endswith(promise)
    assert grant_words.row_for(grants.Grant(grants.ACT_WITHOUT_ASKING, True)).line.endswith(
        "It will still always ask before deleting anything."
    )
    # The words module names this file as its condition.
    words = (ROOT / "services" / "trust" / "grant_words.py").read_text(encoding="utf-8")
    assert "tests/unit/services/trust/test_delete_still_asks_2135.py" in words
