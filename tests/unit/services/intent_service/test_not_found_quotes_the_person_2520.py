"""Issue 2520: a delete's not-found line quotes what the person typed.

Served on beta 19c3184628 (Web, 2026-12-04): `delete the todo "handle the vendor call"`
answered `I couldn't find a todo called "handle vendor call", so nothing was changed.`
The router was not involved. Code drops stopwords to build its search key and the line
quoted the key. A refusal that misquotes the person is an honesty defect (Arch, PPM).
"""

import pytest

from services.intent_service.destructive_confirm import (
    _named_delete_target,
    _named_delete_words_as_typed,
    _without_own_list_phrase,
    named_line_no_match,
)


@pytest.mark.parametrize(
    "message, typed",
    [
        ('delete the todo "handle the vendor call"', "handle the vendor call"),
        ("delete the todo handle the vendor call", "handle the vendor call"),
        ("please delete the todo call the florist for me", "call the florist"),
        ("delete my hydrate reminder", "hydrate"),
        ("delete the reminder to hydrate", "hydrate"),
        ('remove "Q4 plan: the offsite" from my todos', "Q4 plan: the offsite"),
        ("delete the todo “call the florist”", "call the florist"),
    ],
)
def test_the_words_are_the_persons_own(message, typed):
    assert _named_delete_words_as_typed(_without_own_list_phrase(message)) == typed


def test_the_served_sentence_whole():
    message = 'delete the todo "handle the vendor call"'
    key = _named_delete_target(_without_own_list_phrase(message))
    assert key == "handle vendor call"  # the search key, with "the" removed: unchanged
    said = _named_delete_words_as_typed(_without_own_list_phrase(message))
    assert named_line_no_match(said) == (
        'I couldn\'t find a to-do called "handle the vendor call", so nothing was changed. '
        'Say "show my to-dos" to see them.'
    )


def test_nothing_named_gives_nothing_to_quote():
    assert _named_delete_words_as_typed("delete my reminders") == ""


def test_the_gate_quotes_the_typed_words_not_the_key():
    import inspect

    from services.intent_service import destructive_confirm as dc

    src = inspect.getsource(dc.build_todo_delete_confirmation)
    assert "named_line_no_match(said or named_target or" in src
    assert "_named_delete_words_as_typed(_without_own_list_phrase(message))" in src
