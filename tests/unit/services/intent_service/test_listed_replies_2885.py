"""Issue 2885: a reply that lists titles writes a list the chat page renders as one.

Concept: one function owns the form of a listed reply, so a list a person reads looks like a list.

The chat page renders a reply as Markdown. A single newline inside a paragraph is not
a line break there, and a bullet glyph is not a list marker, so the replies that wrote
one bullet-glyph line per title reached the screen as one run-on paragraph (Web's
served read of issue 2880's row r: one ``<p>``, no ``<br>``, no ``<li>``). CXO ruled
the outcome (each item on its own line, a following question as its own paragraph);
Arch ruled the seam: ``reminder_copy.listed`` writes the list, the builders call it,
and a person's title is escaped so the page shows it as typed.

Layer: the helper called directly, and a syntax-tree walk over ``services/``. What the
page makes of the helper's text is pinned in ``tests/frontend/unit/listed-reply-render-2885.test.js``
through the page's own renderer; both read the same fixture file, and this file pins
that the fixture is what the helper writes today.
"""

import ast
import json
from pathlib import Path

import pytest

from services.intent_service.reminder_copy import (
    SENTENCE_MAX_TITLES,
    listed,
    markdown_literal,
)

ROOT = Path(__file__).resolve().parents[4]
FIXTURE = ROOT / "tests" / "frontend" / "fixtures" / "listed-replies-2885.json"
HELPER_FILE = "services/intent_service/reminder_copy.py"
BULLET = "\u2022 "

SIX = [f"scratch {name} 2885" for name in ("alpha", "bravo", "charlie", "delta", "echo", "foxtrot")]


def test_the_form_is_lead_blank_line_one_dash_per_item_blank_line_then_each_closing_paragraph():
    text = listed("You want to clear 6 to-dos:", SIX, ["Leaving the other 2 as is.", "Which?"])
    blocks = text.split("\n\n")
    assert blocks[0] == "You want to clear 6 to-dos:"
    assert blocks[1].split("\n") == [f"- {title}" for title in SIX]
    assert blocks[2:] == ["Leaving the other 2 as is.", "Which?"]


def test_every_item_is_written_and_nothing_is_cut():
    many = [f"row {i}" for i in range(1, 41)]
    text = listed("Lead:", many)
    assert [line[2:] for line in text.split("\n") if line.startswith("- ")] == many
    assert "more" not in text


def test_a_suffix_follows_its_title_unescaped():
    text = listed("Lead:", ["buy milk", "call home"], suffixes=[" (3 items)", ""])
    assert text == "Lead:\n\n- buy milk (3 items)\n- call home"


def test_suffixes_of_another_length_raise_instead_of_cutting_the_list():
    """Arch's review (mail 01MAYZMTJDD2H6ZJ3CSKK539EP): a plain ``zip`` stops at the
    shorter list, so the reply would silently name fewer rows than it binds."""
    with pytest.raises(ValueError):
        listed("x", ["a", "b"], suffixes=[" (1)"])
    with pytest.raises(ValueError):
        listed("x", ["a"], suffixes=[" (1)", " (2)"])


def test_no_items_leaves_the_lead_and_the_closing_paragraphs():
    assert listed("Nothing was changed.", [], ["Left it as is."]) == (
        "Nothing was changed.\n\nLeft it as is."
    )
    assert listed("Only this.", []) == "Only this."


def test_no_bullet_glyph_is_written():
    assert BULLET.strip() not in listed("Lead:", SIX, ["Which?"])


@pytest.mark.parametrize(
    "typed, written",
    [
        ("#1 priority", "\\#1 priority"),
        ("- groceries", "\\- groceries"),
        ("+ one more", "\\+ one more"),
        ("> quoted", "\\> quoted"),
        ("1. first thing", "1\\. first thing"),
        ("2) second thing", "2\\) second thing"),
        ("ship *now*", "ship \\*now\\*"),
        ("the _real_ plan", "the \\_real\\_ plan"),
        ("run `make`", "run \\`make\\`"),
        ("see [docs](http://x.test)", "see \\[docs\\](http://x.test)"),
        ("a <b>bold</b> idea", "a \\<b\\>bold\\</b\\> idea"),
        ("R&D sync", "R\\&D sync"),
        ("back\\slash", "back\\\\slash"),
        ("two\nlines", "two lines"),
        ("plain title", "plain title"),
        ("2885 review", "2885 review"),
    ],
)
def test_a_title_is_escaped_so_markdown_reads_it_as_text(typed, written):
    assert markdown_literal(typed) == written


def test_the_threshold_is_five():
    assert SENTENCE_MAX_TITLES == 5


def _fixture_cases():
    return json.loads(FIXTURE.read_text(encoding="utf-8"))["cases"]


def test_the_render_fixture_is_what_the_helper_writes_today():
    """The page-side test renders the fixture's ``text``. This pins that ``text`` is the
    helper's output for the fixture's own inputs, so the two cannot drift apart."""
    cases = _fixture_cases()
    assert len(cases) >= 2
    for case in cases:
        assert listed(case["lead"], case["items"], case["after"]) == case["text"], case["name"]


def hand_written_bullet_lines(source: str) -> list:
    """Line numbers of string literals (f-string parts included) in which some line
    starts with the bullet glyph and a space."""
    hits = []
    for node in ast.walk(ast.parse(source)):
        if isinstance(node, ast.Constant) and isinstance(node.value, str):
            if any(line.startswith(BULLET) for line in node.value.split("\n")):
                hits.append(node.lineno)
    return hits


_SLACK = "Slack text: Slack shows a plain newline as a line break and does not read Markdown lists"
_PARSER = "reads a marker at the start of a line someone else wrote; writes nothing"

#: The files that still hold a bullet-glyph line literal, with how many and why each is
#: not a listed chat reply. The walk fails on any other file, and on one of these if
#: its count moves either way. The last two were found by this walk; Arch traced them
#: and neither reaches the chat page (both are candidates on issue 2884).
STILL_BY_HAND = {
    "services/commands/adapters/slack_adapter.py": (6, _SLACK),
    "services/integrations/slack/notion_url_unfurler.py": (2, _SLACK),
    "services/integrations/slack/reminder_formatter.py": (3, _SLACK),
    "services/integrations/slack/webhook_router.py": (14, _SLACK),
    "services/integrations/mcp/skills/standup_workflow_skill.py": (1, _SLACK),
    "services/intent_service/floor_listed_records.py": (1, _PARSER),
    "services/standup/conversation_handler.py": (1, _PARSER),
    "services/personality/transformations.py": (
        1,
        "no reader outside its package (Arch, 12-28, mail 01MAYRPFTWV4NYTETB8XVRDQQS)",
    ),
    "services/security/provider_key_validator.py": (
        3,
        "no caller of get_format_help (Arch, 12-28, mail 01MAYRPFTWV4NYTETB8XVRDQQS)",
    ),
}


def test_no_reply_builder_writes_a_bullet_line_by_hand():
    """Arch's second pin: another cannot be added by hand. Every listed chat reply goes
    through ``listed``; the reply builders (``services/intent_service`` handlers, the
    to-do words in ``services/consciousness``) hold none. Indented bullet lines (the
    context block the model reads) do not start a line with the glyph and are not
    replies."""
    found = {}
    for path in sorted((ROOT / "services").rglob("*.py")):
        rel = path.relative_to(ROOT).as_posix()
        hits = hand_written_bullet_lines(path.read_text(encoding="utf-8"))
        if hits:
            found[rel] = len(hits)
    assert found == {name: count for name, (count, _why) in STILL_BY_HAND.items()}, found


@pytest.mark.parametrize(
    "source, expected",
    [
        ('x = f"\u2022 {t}"\n', 1),
        ('x = "Done:\\n\u2022 a\\n\u2022 b"\n', 1),
        ('x = "    \u2022 indented context line"\n', 0),
        ('x = "- a markdown item"\n', 0),
        ('x = "a \u2022 b inline"\n', 0),
        ("# \u2022 a comment\nx = 1\n", 0),
    ],
)
def test_the_walk_sees_what_it_should(source, expected):
    assert len(hand_written_bullet_lines(source)) == expected
