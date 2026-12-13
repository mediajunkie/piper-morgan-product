"""Issue 2655 (CXO 2026-12-12, mail 01M9PFH5AA): one spelling, "to-do", with the hyphen,
everywhere a person reads it. This reverses #2219's "todo, no hyphen", which was fixed
while the product had no public word; the Terms and the pages now say "to-do".

Two things are pinned here:

1. The display spelling (``noun_word``, ``noun_plural``, ``kind_words``) says "to-do", and
   the noun and kind VALUES, which are keys, are not respelled.
2. A reply may only quote a phrase that is taken. The handler's own number pattern
   (``_extract_todo_id``) reads "to-do 1" as well as "todo 1" (Arch, mail 01M9PGZ78N: one
   token, ``todo`` to ``to-?do``, in the first pattern only), and does not read "to do 3".
"""

import pytest

from services.intent_service.reminder_copy import (
    conversation_noun,
    delete_confirm_question,
    kind_words,
    noun_plural,
    noun_word,
    one_item_deleted_line,
)
from services.intent_service.todo_handlers import TodoIntentHandlers


def test_the_display_noun_has_the_hyphen():
    assert noun_word("todo") == "to-do"
    assert noun_plural("todo") == "to-dos"
    assert noun_word("reminder") == "reminder"
    assert noun_plural("reminder") == "reminders"


def test_the_noun_value_is_a_key_and_is_not_respelled():
    assert conversation_noun("delete the first two to-dos", None) == "todo"
    assert conversation_noun("delete the first two todos", None) == "todo"
    assert conversation_noun(None, "active todos") == "todo"
    assert conversation_noun(None, "due reminders") == "reminder"


@pytest.mark.parametrize(
    "kind, shown",
    [
        ("active todos", "active to-dos"),
        ("todos", "to-dos"),
        ("todo", "to-do"),
        ("due reminders", "due reminders"),
        ("reminders", "reminders"),
        ("", ""),
        (None, ""),
    ],
)
def test_a_list_kind_is_shown_with_the_hyphen(kind, shown):
    assert kind_words(kind) == shown


def test_the_confirm_and_the_result_use_the_spelling():
    assert delete_confirm_question("buy milk") == 'Delete the to-do "buy milk"? (yes/no)'
    assert one_item_deleted_line("buy milk") == 'Deleted the to-do "buy milk".'


@pytest.fixture
def handlers():
    return TodoIntentHandlers.__new__(TodoIntentHandlers)


@pytest.mark.parametrize(
    "message, number",
    [
        # the spelling Piper's replies now quote
        ("complete to-do 1", "1"),
        ("mark to-do 1 as complete", "1"),
        ("delete to-do 1", "1"),
        ("delete to-do #2", "2"),
        ("Complete To-Do 4", "4"),
        # the old spelling still reads
        ("complete todo 1", "1"),
        ("delete todo 1", "1"),
        ("delete todo #12", "12"),
    ],
)
def test_the_number_pattern_reads_both_spellings(handlers, message, number):
    assert handlers._extract_todo_id(message) == number


@pytest.mark.parametrize("message", ["to do 3", "I need to do 3 things", "things to do 2 days"])
def test_the_number_pattern_does_not_read_to_do_with_a_space(handlers, message):
    assert handlers._extract_todo_id(message) is None


def test_the_delete_cap_reply_uses_the_spelling_and_quotes_a_taken_phrase():
    """The cap reply is built from the noun KEY; a person reads the display word. The
    by-name example was measured at the router in both spellings (6 of 6 each)."""
    from services.intent_service.delete_cap import capped_delete_reply
    from services.intent_service.reminder_copy import delete_no_list_lead

    reply = capped_delete_reply(["a", "b"], "todo")
    assert reply.startswith("I can delete one to-do at a time for now. You asked about these:\n")
    assert reply.endswith('Ask me to delete one by name, like "delete to-do call mom".')
    assert "todo" not in reply
    assert capped_delete_reply(["a", "b"]).startswith("I can delete one reminder at a time")
    assert delete_no_list_lead(2, "todo") == "I can delete one to-do at a time for now."
    assert delete_no_list_lead(2, "reminder") == "I can delete one reminder at a time for now."
    assert delete_no_list_lead(1, "todo") == ""
