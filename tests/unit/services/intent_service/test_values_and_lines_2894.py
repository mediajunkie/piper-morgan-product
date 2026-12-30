"""Issue 2894: values shown in the update-issue question, a comment shown line by line,
and label and assignee names read as typed.

Concept: docs/internal/architecture/current/intent-routing-stack.md (section "A person's
own text is escaped where a reply is written")

CXO's ruling on the comment confirm (mail 01MB17XEQWH6DY7NCVYEBBP0XE): the person is
confirming the text that will be posted, so a comment of several lines is not shown
flat. Each line is escaped and the line breaks are kept.
"""

from __future__ import annotations

import inspect

import pytest

from services.intent_service import repo_clarification
from services.intent_service.handlers import github_issues
from services.intent_service.reminder_copy import (
    markdown_literal,
    markdown_literal_lines,
    plain_text,
)
from services.intent_service.write_confirm_words import _shown_value, update_issue_values_question

pytestmark = pytest.mark.unit

COMMENT = "Looks *good* to me.\n\n- one_thing_ left\n3. and `this`\n# not a heading"


def test_the_line_form_escapes_each_line_and_keeps_the_breaks():
    shown = markdown_literal_lines(COMMENT)
    assert shown.count("\n") == COMMENT.count("\n")
    assert shown.split("\n") == [
        "Looks \\*good\\* to me.",
        "",
        "\\- one\\_thing\\_ left",
        "3\\. and \\`this\\`",
        "\\# not a heading",
    ]
    assert plain_text(shown) == COMMENT


def test_one_line_reads_the_same_in_both_forms():
    assert markdown_literal_lines("ship *now*") == markdown_literal("ship *now*")
    assert markdown_literal_lines("plain words") == "plain words"


def test_the_comment_question_shows_the_comment_with_its_lines():
    question = repo_clarification.COMMENT_AFTER_REPOSITORY_QUESTION.format(
        number=7,
        repository="o/r",
        text=markdown_literal_lines(repo_clarification.shown_comment_text(COMMENT)),
    )
    assert COMMENT not in question
    assert plain_text(question) == f'Post this comment on issue #7 in o/r? "{COMMENT}" (yes/no)'
    assert question.count("\n") == COMMENT.count("\n")


def test_the_comment_question_is_filled_through_the_line_form():
    """The builder's one fill, read from source: the text goes through the line form."""
    source = inspect.getsource(repo_clarification)
    assert "text=markdown_literal_lines(shown_comment_text(text))" in source


def test_a_long_comment_still_says_how_much_more_there_is():
    long = "word " * 200
    shown = repo_clarification.shown_comment_text(long)
    assert shown.endswith("more characters")
    assert markdown_literal_lines(shown).endswith("more characters")


def test_update_issue_values_are_quoted_as_typed():
    assert _shown_value("title", "Fix *login* a_b") == '"Fix \\*login\\* a\\_b"'
    assert _shown_value("labels", ["good_first_issue", "ui"]) == '"good\\_first\\_issue", "ui"'
    assert _shown_value("state", "closed") == "closed"
    question = update_issue_values_question(7, "o/r", {"title": "Fix *login*"})
    assert plain_text(question) == 'Change the title of issue #7 in o/r to "Fix *login*"? (yes/no)'
    assert "Fix *login*" not in question


def test_a_plain_value_is_written_as_before():
    assert update_issue_values_question(7, "o/r", {"title": "Fix login"}) == (
        'Change the title of issue #7 in o/r to "Fix login"? (yes/no)'
    )


def test_label_and_assignee_names_are_escaped_where_they_are_joined():
    """Three joins in the GitHub handlers write names that come from GitHub. None of
    the three census walks sees a joined list, so the lines are pinned from source."""
    source = inspect.getsource(github_issues)
    assert "', '.join(markdown_literal(n) for n in label_names)" in source
    assert "', '.join(markdown_literal(n) for n in assignee_names)" in source
    assert 'markdown_literal(label.get("name", "")) for label in issue.get("labels", [])' in source
