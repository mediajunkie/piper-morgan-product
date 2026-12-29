"""Issue 2886: a title reads as typed in the sentence form and the numbered list.

Concept: a title a person typed reads as typed on every surface a reply reaches.

Issue 2885 escaped titles in the list helper. The sentence form (five or fewer
titles in quotation marks) and the numbered lists wrote them bare, so ``*urgent*``
rendered as emphasis and ``[x](y)`` as a link. Each now goes through the one
function, ``reminder_copy.markdown_literal``.

The page-side half is ``tests/frontend/unit/listed-reply-render-2885.test.js``, which
renders the fixture this file pins as the builders' own output.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from services.intent_service.delete_cap import capped_delete_reply
from services.intent_service.reminder_copy import markdown_literal, no_list_reply
from services.intent_service.todo_handlers import (
    _batch_confirm_question,
    _leaving_line,
    _title_phrase,
)

ROOT = Path(__file__).resolve().parents[4]
FIXTURE = ROOT / "tests" / "frontend" / "fixtures" / "title-forms-2886.json"

MARKED_UP = ["*urgent*", "[x](y)", "a_b", "#1 priority", "R&D <now>", "`code`", "~gone~"]


def _cases():
    return json.loads(FIXTURE.read_text(encoding="utf-8"))["cases"]


def test_the_render_fixture_is_what_the_builders_write_today():
    """The page-side test renders each case's ``text``. This pins that ``text`` is the
    builder's output for the case's own titles, so the two cannot drift apart."""
    cases = _cases()
    assert {c["form"] for c in cases} == {"sentence", "numbered"}
    for case in cases:
        if case["form"] == "sentence":
            built = _batch_confirm_question(case["titles"], case["left"])
        else:
            built = no_list_reply(case["titles"], "todo", case["tail"])
        assert built == case["text"], case["name"]


@pytest.mark.parametrize("title", MARKED_UP)
def test_the_sentence_form_writes_the_title_through_the_one_function(title):
    assert _title_phrase([title]) == f'"{markdown_literal(title)}"'
    assert f'"{markdown_literal(title)}"' in _batch_confirm_question([title, "plain"], [])
    assert f'"{title}"' not in _batch_confirm_question([title, "plain"], [])


@pytest.mark.parametrize("title", MARKED_UP)
def test_the_leaving_line_writes_the_title_through_the_one_function(title):
    assert _leaving_line([title]) == f'Leaving "{markdown_literal(title)}" as is.'


@pytest.mark.parametrize("title", MARKED_UP)
def test_the_numbered_list_writes_the_title_through_the_one_function(title):
    reply = no_list_reply([title, "plain"], "todo", "Which one?")
    assert f'1. "{markdown_literal(title)}"' in reply
    assert f'1. "{title}"' not in reply


@pytest.mark.parametrize("title", MARKED_UP)
def test_the_capped_delete_list_writes_the_title_through_the_one_function(title):
    reply = capped_delete_reply([title, "plain"], "todo")
    assert f'1. "{markdown_literal(title)}"' in reply


def test_a_plain_title_is_written_as_before():
    """Nothing changes for a title with no Markdown in it."""
    assert _title_phrase(["buy milk", "call Sam"]) == '"buy milk" and "call Sam"'
    assert '1. "buy milk"' in no_list_reply(["buy milk"], "todo", "Which one?")


def test_counts_and_notes_are_code_words_and_are_not_escaped():
    assert _title_phrase(["a_b", "a_b"]) == '"a\\_b" (2 items)'
    assert _title_phrase(["a_b"], {"a_b": "1 of 3"}) == '"a\\_b" (1 of 3)'


def test_the_clear_pick_list_writes_its_titles_through_the_escape():
    """CXO's row (mail 01MAZH5P2WGV6AKATV1PJK50BG): the pick list a clear that names
    nothing opens with ``I'm not sure which to-do you mean to clear. Here they are:``
    dropped asterisks. It is built by ``no_list_reply`` with that opening
    (``reminder_clear`` -> ``_no_list_ordinal_pick`` -> ``_no_list_ordinal_reply``), so
    it takes the same escape as every numbered list."""
    from services.intent_service.clear_todos import NO_TARGETS_OPENING
    from services.intent_service.reminder_copy import no_list_reply

    reply = no_list_reply(
        ["*urgent* call", "see [notes](https://x.test)"],
        "todo",
        "Which one?",
        opening=NO_TARGETS_OPENING,
    )
    assert reply.startswith(NO_TARGETS_OPENING)
    assert '1. "\\*urgent\\* call"' in reply
    assert '2. "see \\[notes\\](https://x.test)"' in reply
