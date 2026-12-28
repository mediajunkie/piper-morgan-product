"""Issue 2886: the Slack converter reads the escape a reply puts on a person's title.

Concept: a title a person typed reads as typed on every surface a reply reaches.

``reminder_copy.markdown_literal`` puts a backslash before each character the chat
page's Markdown would read. Slack has no backslash escape, so before this step a
title showed its backslashes there and some characters changed. The converter now
sets each escaped character aside and writes it back as typed.

One limit is known and pinned here as known: Slack's own formatting has no escape,
so a title wrapped in paired ``*``, ``_``, ``~`` or backticks still formats on Slack.
"""

from __future__ import annotations

import pytest

from services.integrations.slack import mrkdwn
from services.integrations.slack.mrkdwn import markdown_to_mrkdwn
from services.intent_service import reminder_copy
from services.intent_service.reminder_copy import listed, markdown_literal


def _sent(title: str) -> str:
    """The Slack text of a sentence that names ``title``, without the sentence."""
    out = markdown_to_mrkdwn(f'Delete the to-do "{markdown_literal(title)}"?')
    assert out.startswith('Delete the to-do "') and out.endswith('"?')
    return out[len('Delete the to-do "') : -2]


@pytest.mark.parametrize(
    "title",
    [
        "a_b c_d",
        "#1 priority",
        "1. first",
        "2) second",
        "- groceries",
        "+ plus",
        "= equals",
        "[x](https://example.com)",
        "back\\slash",
        "plain title",
    ],
)
def test_a_title_reads_as_typed_on_slack(title):
    assert _sent(title) == title


def test_no_backslash_reaches_slack_from_an_escaped_title():
    for title in ["*urgent*", "~gone~", "`code`", "a_b", "#1", "[x](y)", "R&D <now>"]:
        assert "\\" not in _sent(title), title


def test_the_three_characters_slack_reads_are_sent_as_its_entities():
    """Slack reads ``&``, ``<`` and ``>`` itself; the entity is how it shows them."""
    assert _sent("R&D <now>") == "R&amp;D &lt;now&gt;"


def test_a_link_shaped_title_is_not_rewritten_as_a_slack_link():
    assert "<y|x>" not in _sent("[x](y)")
    assert _sent("[x](y)") == "[x](y)"


def test_stars_in_a_title_are_not_turned_into_underscores():
    """Before the step ``*urgent*`` reached Slack as ``\\_urgent\\_``."""
    assert _sent("*urgent*") == "*urgent*"


@pytest.mark.parametrize("title", ["*urgent*", "_soon_", "~gone~", "`code`"])
def test_known_limit_paired_formatting_characters_are_sent_bare(title):
    """KNOWN LIMIT (PPM mail 01MAZG8FAPBJVW8Q5N66JSVJFB): the characters arrive as
    typed, and Slack then formats them, because Slack has no escape. The other way
    is an invisible character inside the person's own text, which was refused."""
    sent = _sent(title)
    assert sent == title
    assert "\u200b" not in sent and "\u2060" not in sent


def test_the_escape_does_not_reach_into_a_code_span():
    text = f'Delete "{markdown_literal("*x*")}"? Run `ls -la` or `a\\.b`.'
    out = markdown_to_mrkdwn(text)
    assert "`ls -la`" in out
    assert "`a\\.b`" in out


def test_an_escaped_backtick_does_not_open_a_code_span():
    out = markdown_to_mrkdwn(f'"{markdown_literal("`a` **b**")}" and **bold**')
    # The title's own stars stay stars; the reply's own bold is still converted.
    assert out == '"`a` **b**" and *bold*'


def test_the_list_form_reads_as_typed_too():
    out = markdown_to_mrkdwn(listed("Mark **these** done?", ["*urgent*", "a_b", "#1"]))
    assert out == "Mark *these* done?\n\n• *urgent*\n• a_b\n• #1"


def test_the_replys_own_formatting_is_still_converted():
    out = markdown_to_mrkdwn(f'**Done.** "{markdown_literal("a_b")}" is [here](https://x.test).')
    assert out == '*Done.* "a_b" is <https://x.test|here>.'


def test_the_converter_knows_every_character_the_escape_writes():
    """The two files must agree: a character ``markdown_literal`` escapes that the
    converter does not know would reach Slack with its backslash."""
    escaped_by_reply = (
        set(reminder_copy._MD_ANYWHERE) | set(reminder_copy._MD_AT_START) | {".", ")"}
    )
    for ch in sorted(escaped_by_reply):
        assert mrkdwn._ESCAPED.fullmatch(f"\\{ch}"), ch


def test_text_with_no_escape_is_unchanged_by_the_step():
    for text in ["plain", "50% off & more", "path\\to\\file", "x \\n y"]:
        assert markdown_to_mrkdwn(text) == text
