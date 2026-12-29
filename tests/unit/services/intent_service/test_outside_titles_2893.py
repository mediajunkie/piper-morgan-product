"""Issue 2893: a GitHub or calendar title quoted in a reply reads as typed.

Concept: docs/internal/architecture/current/intent-routing-stack.md (section "A person's
own text is escaped where a reply is written")

These titles are someone else's text, written into a reply in quotation marks. Each
builder writes them through ``reminder_copy.markdown_literal`` where the reply is
written. The shared fixture ``tests/frontend/fixtures/title-forms-2893.json`` holds
what the builders write; the page-side test
(``tests/frontend/unit/listed-reply-render-2885.test.js``) renders it and expects the
title as typed. The floor's context block is the other reader of these titles: it is
text for the model, so it is NOT escaped, and a pin here says so.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from services.integrations.slack.mrkdwn import markdown_to_mrkdwn
from services.intent_service.canonical_handlers import next_meeting_note
from services.intent_service.drafted_issue import duplicate_issue_question
from services.intent_service.issue_list_header import compose_scope
from services.intent_service.reminder_copy import markdown_literal, plain_text

pytestmark = pytest.mark.unit

ROOT = Path(__file__).resolve().parents[4]
FIXTURE = ROOT / "tests" / "frontend" / "fixtures" / "title-forms-2893.json"

TITLES = ["Fix *urgent* login", "see [docs](http://x.test)", "a_b_c rename", "#1 priority"]


def _built(case):
    kind, title = case["kind"], case["title"]
    if kind == "duplicate issue":
        return duplicate_issue_question(title, "o/r", 7)
    if kind == "meeting in minutes":
        return next_meeting_note(title, 25)
    if kind == "meeting coming up":
        return next_meeting_note(title, None)
    if kind == "milestone scope":
        return "You have 3 open issues" + compose_scope(
            named_repo="o/r", assignee_scoped=False, milestone=title
        )
    raise AssertionError(kind)


def _cases():
    return json.loads(FIXTURE.read_text(encoding="utf-8"))["cases"]


def test_the_render_fixture_is_what_the_builders_write_today():
    cases = _cases()
    assert {c["kind"] for c in cases} == {
        "duplicate issue",
        "meeting in minutes",
        "meeting coming up",
        "milestone scope",
    }
    for case in cases:
        assert _built(case) == case["text"], case["name"]
        assert case["title"] in case["shown"]


@pytest.mark.parametrize("title", TITLES)
def test_each_builder_writes_the_title_escaped_and_a_plain_reader_gets_it_as_typed(title):
    for built in (
        duplicate_issue_question(title, "o/r", 7),
        next_meeting_note(title, 25),
        next_meeting_note(title, None),
    ):
        assert f'"{markdown_literal(title)}"' in built
        assert f'"{title}"' in plain_text(built)


@pytest.mark.parametrize("title", TITLES)
def test_slack_reads_the_title_as_typed(title):
    """The Slack converter takes the escapes off (issue 2886). Paired ``*`` or ``_``
    still format on Slack: the known, accepted limit; the characters are all there."""
    sent = markdown_to_mrkdwn(duplicate_issue_question(title, "o/r", 7))
    assert "\\" not in sent
    assert title in sent


def test_a_plain_title_is_written_as_before():
    assert duplicate_issue_question("Fix login", "o/r", 7) == (
        'There\'s already an issue called "Fix login" in o/r (#7). '
        "Do you want a second one? (yes/no)"
    )
    assert next_meeting_note("Standup", 25) == '**Note**: You have "Standup" in 25 minutes.\n'
    assert next_meeting_note("Standup", None) == '**Note**: You have "Standup" coming up.\n'


def test_the_floors_context_block_gets_titles_as_typed():
    """The same titles reach the model through the floor's context block. That is a
    prompt, not a reply a page renders, so no backslash is written there."""
    import ast

    source = (ROOT / "services/intent_service/conversational_floor.py").read_text(encoding="utf-8")
    tree = ast.parse(source)
    block = next(
        node
        for node in ast.walk(tree)
        if isinstance(node, ast.FunctionDef) and node.name == "_format_domain_context"
    )
    assert "markdown_literal" not in ast.unparse(block)
