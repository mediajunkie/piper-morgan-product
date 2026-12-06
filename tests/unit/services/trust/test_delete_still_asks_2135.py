"""Issue 2135, ADR-086 decision 8 (HOST, mail 01M94EJHJ5): with every capability
granted, a delete, an erase and an unlink still ask.

The page's promise ("Piper will still always ask before deleting or cancelling your
to-dos and reminders, or unlinking a repository.") stands only while this file passes,
and it names exactly the actions this file holds (``DELETE_PROMISE_COVERS``). A grant only narrows: it never weakens a destructive confirm.

WHAT "EVERYTHING GRANTED" MEANS HERE: the declared working mode is execute (that is
``act_without_asking``), every ``has_grant`` reads True, the message is an imperative,
and the router's framing hint says execute. That is the most permissive state an
account can reach.

LAYER: the registered chat actions (``register_default_workflows``), the consent
decision (``decide_consent``, pure) and its async entry (``evaluate_consent``) with
the working-mode read replaced to say execute. No model, no database.
DENOMINATOR: every registered action marked DESTRUCTIVE (each must need a confirm);
every registered action whose name carries one of thirteen removal words (each must be
DESTRUCTIVE, or be on a named allowance with its reason; a removal word inside a longer
word must be a READ); the 2 x 4 cells of the decision for a destructive act in execute mode;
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

# The words a removal goes by (HOST, mail 01M94Q7YPY: widened from delete, remove,
# unlink, erase and cancel). A chat action whose name carries one of them is DESTRUCTIVE,
# or it is on ``ALLOWED`` below with its reason. Nothing passes silently (Arch, mail
# 01M94Q9T6B: the reasons are pinned text).
REMOVAL_WORDS = {
    "delete",
    "remove",
    "unlink",
    "erase",
    "cancel",
    "clear",
    "reset",
    "forget",
    "purge",
    "wipe",
    "disconnect",
    "archive",
    "revoke",
}

_STORES_A_WORD = (
    "stores what the person means by a word ('when I say clear, delete'); it removes "
    "nothing. The delete itself goes through delete_todo and its confirm"
)
_FORGETS_A_WORD = (
    "forgets a stored word-meaning preference, so Piper asks again next time; the "
    "person's todos and reminders are untouched"
)
# name -> why it carries a removal word and is not DESTRUCTIVE.
ALLOWED = {
    "archive_project": (
        "reversible (a flag, undone by restore_project); it gets its own always-confirm "
        "per Arch's 2303 conditions when it goes live, not the DESTRUCTIVE class"
    ),
    "clear_todos": (
        "a resolver: it works out whether 'clear' means done or delete and re-enters as "
        "complete_todo or delete_todo; it changes nothing itself, and a delete goes "
        "through delete_todo's own confirm"
    ),
    "set_clear_preference_ask": _STORES_A_WORD,
    "set_clear_preference_delete": _STORES_A_WORD,
    "set_clear_preference_done": _STORES_A_WORD,
    "set_handle_preference_delete": _STORES_A_WORD,
    "set_reset_preference_delete": _STORES_A_WORD,
    "set_reset_preference_done": _STORES_A_WORD,
    "set_take_care_of_preference_delete": _STORES_A_WORD,
    "forget_clear_preference": _FORGETS_A_WORD,
    "forget_handle_preference": _FORGETS_A_WORD,
    "forget_reset_preference": _FORGETS_A_WORD,
    "forget_take_care_of_preference": _FORGETS_A_WORD,
}
ALLOWED_EFFECT = {"clear_todos": EffectClass.READ}  # every other allowed entry is a WRITE


def _removal_named(entries):
    return sorted(n for n in entries if set(n.split("_")) & REMOVAL_WORDS)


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


def test_every_action_named_as_a_removal_is_destructive_or_allowed_with_a_reason(entries):
    named = _removal_named(entries)
    assert len(named) >= 20
    not_destructive = {n for n in named if entries[n].effect != EffectClass.DESTRUCTIVE}
    assert not_destructive == set(ALLOWED)
    for name, reason in ALLOWED.items():
        assert len(reason) > 40, name  # a reason, not a placeholder
        assert entries[name].effect == ALLOWED_EFFECT.get(name, EffectClass.WRITE), name
    # The destructive ones are exactly the set the page's promise names, so a relabel
    # or a tenth removal-named action fails here until the sentence is reviewed.
    assert {
        n for n in named if entries[n].effect == EffectClass.DESTRUCTIVE
    } == grant_words.DELETE_PROMISE_COVERS
    assert len(grant_words.DELETE_PROMISE_COVERS) == 9


def test_a_removal_word_inside_a_longer_word_is_only_ever_a_read(entries):
    """'list_archived_projects' is not an archive. Anything that merely contains a
    removal word must be a READ, so the split-by-underscore rule above hides nothing."""
    inside = sorted(
        n
        for n in entries
        if any(w in n for w in REMOVAL_WORDS) and not (set(n.split("_")) & REMOVAL_WORDS)
    )
    assert inside  # there are some today (the archived-projects reads)
    for name in inside:
        assert entries[name].effect == EffectClass.READ, name


def test_the_archive_reason_is_archs_ruling_and_the_class_was_not_forced():
    """Arch, mail 01M94Q9T6B: archive is a reversible WRITE with its own always-confirm
    when live. Forcing it into DESTRUCTIVE would change its confirm wording and class."""
    assert "reversible" in ALLOWED["archive_project"]
    assert "2303" in ALLOWED["archive_project"]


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
    # No chat action erases, purges, wipes, disconnects or revokes anything.
    from services.intent_service.workflow_dispatcher import get_action_workflows

    for word in ("erase", "purge", "wipe", "disconnect", "revoke"):
        assert [n for n in get_action_workflows() if word in n] == [], word


def test_the_page_promises_exactly_what_this_file_holds(entries):
    """CXO's words (mail 01M94R3WC7). The sentence names to-dos, reminders and a
    repository link, and never 'anything': forgetting a word's meaning and archiving a
    project are on the allowance above and do not ask."""
    promise = (
        "Piper will still always ask before deleting or cancelling your to-dos and "
        "reminders, or unlinking a repository."
    )
    assert grant_words.DELETE_PROMISE == promise
    assert grant_words.PAGE_INTRO.endswith(promise)
    row = grant_words.row_for(grants.Grant(grants.ACT_WITHOUT_ASKING, True))
    assert row.line.endswith(
        "It will still always ask before deleting or cancelling your to-dos and reminders, "
        "or unlinking a repository."
    )
    for text in (grant_words.PAGE_INTRO, row.line):
        assert "anything" not in text.split("Piper will still")[-1].split("It will still")[-1]
        assert "deleting anything" not in text
    # Every action the promise stands for is a registered destructive action that asks.
    for name in grant_words.DELETE_PROMISE_COVERS:
        assert entries[name].effect == EffectClass.DESTRUCTIVE and entries[name].needs_confirm
    # The items are to-dos and reminders by another name, not a third thing.
    for alias in ("delete_item", "delete_items"):
        assert entries[alias] is entries["delete_todo"], alias
    # Nothing on the allowance is something the sentence promises.
    assert not (set(ALLOWED) & grant_words.DELETE_PROMISE_COVERS)
    # The words module names this file as the sentence's condition.
    words = (ROOT / "services" / "trust" / "grant_words.py").read_text(encoding="utf-8")
    assert "tests/unit/services/trust/test_delete_still_asks_2135.py" in words
