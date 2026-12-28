"""Issue 2521 (CXO's words, 2026-12-04, mail 01M91P0PZJ): the result of deleting ONE item.

Served on beta 92a075f889: `delete the todo call the florist`, `yes` answered
"Deleted 1 todo:\\n• call the florist", the batch shape, where a one-item completion says
`Marked "X" as done.` The line now says back the noun and title of the confirm the person
answered. Every other shape (several items, a failure, a carve-out, one copy of a grouped
line) is unchanged.
"""

from services.intent_service.reminder_copy import (
    delete_confirm_question,
    noun_word,
    one_item_deleted_line,
)
from services.intent_service.todo_handlers import _delete_summary, one_copy_result


def test_the_lines_are_cxos_words():
    assert one_item_deleted_line("call the florist") == 'Deleted the to-do "call the florist".'
    assert one_item_deleted_line("buy milk", "reminder") == 'Deleted the reminder "buy milk".'


def test_the_result_says_back_the_confirms_noun_and_title():
    for noun in ("todo", "reminder"):
        confirm = delete_confirm_question("call the florist", noun)
        result = one_item_deleted_line("call the florist", noun)
        assert confirm.startswith(f'Delete the {noun_word(noun)} "call the florist"?')
        assert result == f'Deleted the {noun_word(noun)} "call the florist".'


def test_one_item_plainly_deleted_gets_the_line():
    assert _delete_summary(["call the florist"], [], []) == 'Deleted the to-do "call the florist".'
    assert _delete_summary(["buy milk"], [], [], "reminder") == 'Deleted the reminder "buy milk".'


def test_every_other_shape_keeps_its_summary():
    # Several items.
    assert _delete_summary(["a", "b"], [], []) == "Deleted 2 to-dos:\n\n- a\n- b"
    # Two copies of one title are two items.
    assert _delete_summary(["a", "a"], [], []).startswith("Deleted 2 to-dos:")
    # One deleted and one failed.
    out = _delete_summary(["a"], [("b", "already gone")], [])
    assert out.splitlines()[0] == "Deleted 1 to-do:" and 'Couldn\'t delete "b"' in out
    # One deleted with others left out on purpose (a carve-out).
    out = _delete_summary(["a"], [], ["the plan"])
    assert out.splitlines()[0] == "Deleted 1 to-do:" and "Left " in out
    # Nothing deleted.
    assert _delete_summary([], [("b", "already gone")], []).splitlines()[0] == "Deleted nothing:"
    # One copy of a grouped line has its own words.
    assert one_copy_result("delete", "review prs", 2) == (
        'Deleted one "review prs". 2 are left on your list.'
    )
