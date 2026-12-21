"""Issue 2476 (Arch's ruling 2026-12-01, mail 01M8TAV54E; CXO's framing and phrase source,
mail 01M8TADS4B): the capability manifest says what is NOT done from chat.

The list said what Piper can do; nothing said what it can't. Measured on three account
shapes, the floor kept saying milestones become possible once GitHub is connected (2 of
10, 3 of 10, 9 of 10 across three wordings of the connection line; once served) and
offered to link issues to one. The fact is now in the manifest, DERIVED from the curated
decline strings in ``unwired_writes.UNWIRED_WRITE_DECLINES``: one source, no second list.

Layer: the derivation and the manifest text as assembled. Not a model call.
"""

import pytest

from services.intent_service import conversational_floor as cf
from services.intent_service import unwired_writes as uw
from services.intent_service.conversational_floor import (
    NOT_FROM_CHAT_FRAMING,
    PLAIN_LIST_CLOSING_SENTENCE,
    capability_manifest_block,
    not_from_chat_block,
)
from services.intent_service.workflow_dispatcher import wired_chat_actions
from services.intent_service.workflow_entries import register_default_workflows


@pytest.fixture(autouse=True)
def _fresh_manifest():
    register_default_workflows()
    capability_manifest_block.cache_clear()
    yield
    capability_manifest_block.cache_clear()


def test_every_curated_decline_fits_the_pattern():
    """The loud failure: a decline that does not open "I can't … from chat" would be
    left out of the floor's list at runtime. Fix the decline's wording, not this pin."""
    missing = [
        a for a, text in uw.UNWIRED_WRITE_DECLINES.items() if not uw.unwired_write_phrase(text)
    ]
    assert missing == [], f'declines that do not open "I can\'t … from chat": {missing}'


def test_the_phrases_today():
    assert uw.unwired_write_phrases() == [
        "create milestones",
        "cut releases",
        "create labels",
        "create branches",
        "open pull requests",
        "update status",
        "add a repository",
    ]


def test_every_key_renders_once_in_order():
    block = not_from_chat_block()
    phrases = uw.unwired_write_phrases()
    # Issue 2650: the two conversation-delete keys have words but stay out of this
    # GitHub-framed line (``DECLINES_NOT_IN_FLOOR_LINE``); every other key is in it.
    # Issue 2547: the spending-limit key joins them (its place is Settings).
    assert uw.DECLINES_NOT_IN_FLOOR_LINE == frozenset(
        {"delete_conversation", "delete_chat", "change_spending_limit"}
    )
    assert len(phrases) == len(uw.UNWIRED_WRITE_DECLINES) - len(uw.DECLINES_NOT_IN_FLOOR_LINE)
    at = [block.index(p) for p in phrases]
    assert at == sorted(at)
    for p in phrases:
        assert block.count(p) == 1, p
    assert block == NOT_FROM_CHAT_FRAMING.format(
        phrases="create milestones, cut releases, create labels, create branches, "
        "open pull requests, update status, and add a repository"
    )


def test_a_new_decline_renders_with_no_code_change(monkeypatch):
    grown = dict(uw.UNWIRED_WRITE_DECLINES)
    grown["create_wiki_page"] = "I can't write wiki pages from chat. Do it in GitHub."
    monkeypatch.setattr(uw, "UNWIRED_WRITE_DECLINES", grown)
    capability_manifest_block.cache_clear()
    assert "add a repository, and write wiki pages." in capability_manifest_block()


def test_a_decline_that_does_not_fit_is_left_out_and_never_raises(monkeypatch):
    odd = dict(uw.UNWIRED_WRITE_DECLINES)
    odd["create_label"] = "Labels are made in GitHub."
    odd["create_branch"] = "I can't from chat."
    monkeypatch.setattr(uw, "UNWIRED_WRITE_DECLINES", odd)
    capability_manifest_block.cache_clear()
    block = capability_manifest_block()
    assert "create labels" not in block and "create branches" not in block
    assert "create milestones, cut releases, open pull requests" in block


def test_it_sits_after_the_capability_lines_and_before_the_closing_sentence():
    block = capability_manifest_block()
    line = not_from_chat_block()
    assert block.count(line) == 1
    assert f"\n  {line}\n  {PLAIN_LIST_CLOSING_SENTENCE}" in block
    from services.intent_service.capability_plain_lines import plain_capability_lines

    lines, _bare = plain_capability_lines()
    assert block.index(lines[-1]) < block.index(line)


def test_nothing_curated_means_no_block_and_the_manifest_as_it_was(monkeypatch):
    with_block = capability_manifest_block()
    monkeypatch.setattr(uw, "UNWIRED_WRITE_DECLINES", {})
    capability_manifest_block.cache_clear()
    without = capability_manifest_block()
    assert not_from_chat_block() == ""
    assert "not done from chat" not in without
    line = NOT_FROM_CHAT_FRAMING.format(
        phrases="create milestones, cut releases, create labels, create branches, "
        "open pull requests, update status, and add a repository"
    )
    assert with_block.replace(f"{line}\n  ", "") == without


def test_the_framing_names_no_wired_action():
    """#1517: the derived list is the only carrier of capability names."""
    for token in wired_chat_actions():
        assert token not in NOT_FROM_CHAT_FRAMING, token
    low = NOT_FROM_CHAT_FRAMING.lower()
    for word in ("milestone", "issue", "label", "release", "branch", "pull request"):
        assert word not in low, word


def test_the_static_prose_is_untouched():
    static = capability_manifest_block.__wrapped_static__
    assert "not done from chat" not in static


@pytest.mark.parametrize("n,joined", [(1, "a"), (2, "a and b"), (3, "a, b, and c")])
def test_the_join(n, joined):
    assert cf._join_phrases(["a", "b", "c"][:n]) == joined
