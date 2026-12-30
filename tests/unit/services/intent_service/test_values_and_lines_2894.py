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


def test_the_comment_added_reply_shows_the_comment_on_one_line_as_typed():
    """Web's served read on beta 2bcee90aa4: the reply after a posted comment showed
    "*stars* here" in italics, "- a_b_c item" as a bullet and "3. third line" as a
    numbered item. CXO's ruling: the echo is a one-line preview, escaped."""
    body = "*stars* here\n- a_b_c item\n3. third line"
    reply = github_issues.comment_added_message(2, body, "https://example.invalid/i/2")
    assert reply.split("\n") == [
        "Successfully added comment to issue #2",
        "Comment: \\*stars\\* here - a\\_b\\_c item 3. third line",
        "https://example.invalid/i/2",
    ]
    assert plain_text(reply.split("\n")[1]) == "Comment: *stars* here - a_b_c item 3. third line"


def test_the_cut_comes_before_the_escape_so_no_backslash_is_left_alone():
    body = "x" * 49 + "*" + "tail that is cut off"
    line = github_issues.comment_added_message(2, body).split("\n")[1]
    assert line == "Comment: " + "x" * 49 + "\\*..."
    assert plain_text(line) == "Comment: " + "x" * 49 + "*..."


def test_the_comment_added_reply_still_cuts_a_long_comment_at_fifty_characters():
    reply = github_issues.comment_added_message(7, "x" * 60)
    assert reply == "Successfully added comment to issue #7\nComment: " + "x" * 50 + "..."
    assert github_issues.comment_added_message(7, "this looks great") == (
        "Successfully added comment to issue #7\nComment: this looks great"
    )
