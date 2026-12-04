"""Issue 2512: a todo's title keeps a leading word the person typed after a colon.

Served on beta, Anthropic, three times on 2026-12-04: ``add a todo: zz handle the vendor
call`` stored ``handle the vendor call``. xian: a leading ``zz`` is a mark people use on
purpose to sort an item last. Arch's re-ruling (mail 01M91JY7F2), CXO's shape: the
router's own fields say whether it MOVED words (a ``due``, a priority, a project) or only
DROPPED them (``text`` alone). Only in the second case, and only after the person's own
colon, the words they typed are kept. A wording aimed at the router was screened under
rule 7 the same day and dropped: it fixed neither row and broke four others.
"""

import pytest

from services.domain.models import Intent
from services.intent_service.todo_handlers import TodoIntentHandlers
from services.shared_types import IntentCategory


def _stored(message, args):
    intent = Intent(
        category=IntentCategory.EXECUTION,
        action="create_todo",
        original_message=message,
        confidence=0.9,
        context={"original_message": message, "inversion_args": args},
    )
    return TodoIntentHandlers._router_todo_text(intent, message)


@pytest.mark.parametrize(
    "message, text",
    [
        # The four served titles, with the text the router passed for each on main (x6).
        ("add a todo: zz handle the vendor call", "handle the vendor call"),
        ("add a todo: zz call the florist", "call the florist"),
        ("add a todo: zz review the plan", "zz review the plan"),
        ("add a todo: zz book the room", "zz book the room"),
        # The probe's control: dropped 2 of 6.
        ("add a todo: zz buy milk", "buy milk"),
        ("add a todo: zz buy milk", "zz buy milk"),
    ],
)
def test_a_title_typed_after_a_colon_is_stored_whole(message, text):
    assert _stored(message, {"text": text}) == message.partition(":")[2].strip()


@pytest.mark.parametrize("mark", ["zz", "aa", "00", "_", "FY27", "re"])
def test_any_leading_word_is_kept_not_a_list_of_them(mark):
    assert _stored(f"add a todo: {mark} call mom", {"text": "call mom"}) == f"{mark} call mom"


def test_the_task_key_is_covered_too():
    assert _stored("add a task: zz book the venue", {"task": "book the venue"}) == (
        "zz book the venue"
    )


@pytest.mark.parametrize(
    "message, args, stored",
    [
        # The router moved the word into a field: its text stands (Arch's counter-case).
        ("add a todo: tomorrow call mom", {"text": "call mom", "due": "tomorrow"}, "call mom"),
        (
            "add a todo: URGENT pay the invoice",
            {"text": "pay the invoice", "priority": "urgent"},
            "pay the invoice",
        ),
        (
            "add a task to my Launch project: book the venue",
            {"text": "book the venue", "project": "Launch"},
            "book the venue",
        ),
        # Any other key at all, even one this code has never seen.
        ("add a todo: zz call mom", {"text": "call mom", "tag": "zz"}, "call mom"),
    ],
)
def test_any_other_field_means_the_guard_stands_down(message, args, stored):
    assert _stored(message, args) == stored


def test_an_empty_other_field_is_not_a_field():
    assert _stored("add a todo: zz call mom", {"text": "call mom", "due": ""}) == "zz call mom"


def test_a_list_of_todos_is_untouched():
    """``items`` is consumed elsewhere (issue 2094); this path sees no text at all."""
    args = {"items": ["draft brief", "book venue", "send invites"], "context": "launch"}
    message = "Add three todos for the launch: draft brief, book venue, send invites"
    assert _stored(message, args) == ""


@pytest.mark.parametrize(
    "message, text",
    [
        ("add a todo to web test one", "web test one"),  # no colon
        ("add todo zz buy oat milk", "buy oat milk"),  # no colon: not covered
        ("add a todo: zz call the florist.", "call the florist"),  # not the end of it
        ("add a todo: call the florist today", "call the florist"),  # words AFTER, not before
        ("add a todo: sub call mom", "call mom"),  # covered, see below
    ],
)
def test_without_the_persons_colon_or_a_clean_end_the_routers_text_stands(message, text):
    expected = "sub call mom" if message.endswith("sub call mom") else text
    assert _stored(message, {"text": text}) == expected


def test_the_routers_text_must_start_at_a_word():
    # "recall mom" ends with "call mom" as characters, not as words. The word-set guard
    # refuses it first (the person never said "call"), so nothing is stored from the arg.
    assert _stored("add a todo: recall mom", {"text": "call mom"}) == ""
    assert (
        TodoIntentHandlers._typed_after_colon(
            {"text": "call mom"}, "add a todo: recall mom", "call mom"
        )
        == "call mom"
    )


@pytest.mark.parametrize(
    "typed, text, stored",
    [
        # The router's own behaviour on main, six of six each (the politeness probe).
        ("um call mom", "call mom", "um call mom"),
        ("also call mom", "call mom", "also call mom"),
        ("can you add call mom", "call mom", "call mom"),
        # What the router kept whole is whole either way.
        ("please call mom", "please call mom", "please call mom"),
        # Two dropped tokens are the router's to read, even when they look like marks.
        ("FY27 Q4 plan the offsite", "plan the offsite", "plan the offsite"),
    ],
)
def test_only_one_dropped_word_is_restored(typed, text, stored):
    """CXO's choice on the probe: a sort mark is one token; "can you add" is a second
    command the router rightly left out. A count, not a list of words."""
    assert _stored(f"add a todo: {typed}", {"text": text}) == stored


def test_a_colon_where_nothing_was_dropped_ends_the_search():
    """Arch's catch (mail 01M91MY5EK): "the dropped words are the only difference" means
    a colon after which the typed words ARE the router's text stops the walk. The first
    version went on to the earlier colon and stored the command as part of the title."""
    assert _stored("note: add a todo: call mom", {"text": "call mom"}) == "call mom"
    assert _stored("add a todo: buy milk", {"text": "buy milk"}) == "buy milk"
    assert _stored("reminder for me: add a todo: Call Mom", {"text": "call mom"}) == "call mom"
    # A colon inside the title is walked past, and the search still stops where the
    # typed words equal the router's text.
    assert _stored("note: add a todo: re: send it", {"text": "re: send it"}) == "re: send it"


def test_with_several_colons_it_is_the_one_nearest_the_title():
    assert _stored("note: add a todo: zz call mom", {"text": "call mom"}) == "zz call mom"
    assert _stored("add a todo: zz re: send the contract", {"text": "re: send the contract"}) == (
        "zz re: send the contract"
    )
    assert _stored("add a todo: re: send the contract", {"text": "re: send the contract"}) == (
        "re: send the contract"
    )


def test_spacing_is_collapsed_and_case_is_the_persons():
    assert _stored("add a todo:   ZZ   Buy  Milk", {"text": "buy milk"}) == "ZZ Buy Milk"


def test_no_word_the_person_did_not_say_is_ever_stored():
    """The word-set guard runs first, unchanged."""
    assert _stored("add a todo: zz call mom", {"text": "call mom tomorrow"}) == ""


def test_the_step_is_recorded_beside_the_extraction_ratchet():
    from pathlib import Path

    arch = Path(__file__).resolve().parents[4] / "tests" / "test_architecture_enforcement.py"
    assert "TodoIntentHandlers._typed_after_colon" in arch.read_text(encoding="utf-8")
