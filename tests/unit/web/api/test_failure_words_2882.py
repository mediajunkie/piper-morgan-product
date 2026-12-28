"""Issue 2882: what a person reads when a turn fails names nothing they cannot see,
and promises nothing the code does not do.

Concept: a failure reply says only what is true once the turn has ended.

CXO's rulings (mails 01MAYK1ZSG0BS98PWK3SCJ870A and 01MAYN3FA9B7XB7CQ857XMGK82). The
chat route's last catch had a line that told a hosted person to check Docker, two
that named a file system and a configuration, and a default that differed from the
humanizer's. The humanizer's table had seven sentences in six entries that promised a
retry, a wait or a notice after the reply; every catch that uses the table builds the
reply and returns (Lead's trace, issue comment 8155476789). And where the failed step
was a write, "try again" can do the thing twice, so those six contexts say to check.

Layer: the route's chooser and the table, called directly. No model, no server.
"""

import ast
from pathlib import Path

import pytest

from services.ui_messages.user_friendly_errors import (
    CHECK_BEFORE_RETRY_LINE,
    UNKNOWN_FAILURE_LINE,
    WRITE_CONTEXTS,
    user_friendly_errors,
)
from web.api.routes.intent import LOST_CONNECTION_LINE, _extract_degradation_message

ROOT = Path(__file__).resolve().parents[4]


def test_the_two_lines_are_cxos_words():
    assert LOST_CONNECTION_LINE == (
        "I lost a connection I need, so I couldn't finish that. Try again in a moment. "
        "If you asked me to change something, check it first so you don't repeat it."
    )
    assert UNKNOWN_FAILURE_LINE == "Something unexpected happened. Please try again in a moment."
    assert CHECK_BEFORE_RETRY_LINE == "Check whether it went through before you try again."


@pytest.mark.parametrize(
    "error_text",
    [
        "could not connect to database: connection refused",
        "connection reset by peer",
        "statement timeout",
    ],
)
def test_a_lost_connection_gets_the_connection_line(error_text):
    assert _extract_degradation_message(Exception(error_text)) == LOST_CONNECTION_LINE


@pytest.mark.parametrize(
    "error_text",
    [
        "No such file or directory: 'x'",
        "bad path given",
        "profile lookup failed",  # "file" inside "profile" used to pick the file-system line
        "config value missing",
        "'NoneType' object has no attribute 'strip'",
        "Request timed out.",  # holds neither "timeout" nor a provider word
    ],
)
def test_everything_else_gets_the_one_line(error_text):
    assert _extract_degradation_message(Exception(error_text)) == UNKNOWN_FAILURE_LINE


def test_the_route_and_the_table_share_one_generic_line():
    """A classification failure used to get one of two generic lines by cause."""
    entry = user_friendly_errors.make_user_friendly(Exception("nothing any pattern reads"))
    from_table = f"{entry['message']} {entry['recovery']}"
    from_route = _extract_degradation_message(Exception("nothing any pattern reads"))
    assert from_table == from_route == UNKNOWN_FAILURE_LINE


@pytest.mark.parametrize("line", [LOST_CONNECTION_LINE, UNKNOWN_FAILURE_LINE])
def test_neither_line_names_what_a_person_cannot_see_or_says_nothing_changed(line):
    low = line.lower()
    for word in ("docker", "container", "file system", "configuration", "setup", "database"):
        assert word not in low, word
    for claim in ("nothing has been changed", "nothing was changed", "haven't changed"):
        assert claim not in low, claim


def test_no_table_line_promises_an_act_after_the_reply():
    """No entry says "I'll" or "Let me", or that anyone has been notified. The catches
    that use the table return the reply; nothing retries, waits or notifies."""
    patterns = user_friendly_errors.error_patterns
    assert len(patterns) >= 23, len(patterns)
    found = []
    for pattern, entry in patterns.items():
        for field in ("message", "recovery"):
            text = entry.get(field) or ""
            low = text.lower()
            if "i'll" in low or "let me" in low or "been notified" in low:
                found.append((pattern, field, text))
    assert found == []


@pytest.mark.parametrize(
    "error_text, said",
    [
        ("relation 'todos' does not exist", "Try again in a moment."),
        ("connection to server refused", "Try again in a moment."),
        ("GitHub API rate limit exceeded", "Try again in a moment."),
        ("HTTP 429 from upstream", "Try again in a moment."),
        ("HTTP 500 Internal Server Error", "Try again in a moment."),
        ("the read timed out", "Try a simpler request, or try again in a moment."),
    ],
)
def test_the_six_entries_say_what_to_do_instead(error_text, said):
    entry = user_friendly_errors.make_user_friendly(Exception(error_text))
    assert said in f"{entry['message']} {entry['recovery']}"


# --- the six write contexts (CXO, mail 01MAYN3FA9B7XB7CQ857XMGK82) ---------------------

#: Every other context a handler passes today. A new one must be added here or to
#: WRITE_CONTEXTS, so somebody decides whether a blind retry of it is safe.
READ_CONTEXTS = frozenset(
    {
        "analyzing commits",
        "analyzing data",
        "analyzing productivity",
        "analyzing that document",
        "checking for stale pull requests",
        "checking recurring meetings",
        "fetching what was shipped this week",
        "finding items that need attention",
        "generating that report",
        "looking at recent changes",
        "looking up meeting times",
        "pulling up your week's calendar",
        "reviewing that issue",
    }
)


def _contexts_handlers_pass():
    """Each ``context=`` argument of a ``_make_error_result(...)`` call under services,
    as (file, line, literal or None)."""
    found = []
    for path in sorted((ROOT / "services").rglob("*.py")):
        source = path.read_text()
        if "_make_error_result(" not in source:
            continue
        for node in ast.walk(ast.parse(source)):
            if (
                isinstance(node, ast.Call)
                and isinstance(node.func, ast.Attribute)
                and node.func.attr == "_make_error_result"
            ):
                value = next((kw.value for kw in node.keywords if kw.arg == "context"), None)
                literal = value.value if isinstance(value, ast.Constant) else None
                found.append((str(path.relative_to(ROOT)), node.lineno, literal))
    return found


def test_every_handler_context_is_classed_as_a_write_or_a_read():
    calls = _contexts_handlers_pass()
    assert len(calls) >= 19, len(calls)
    unclassed = [c for c in calls if c[2] not in WRITE_CONTEXTS | READ_CONTEXTS]
    assert unclassed == [], unclassed
    passed = {c[2] for c in calls}
    assert WRITE_CONTEXTS <= passed, sorted(WRITE_CONTEXTS - passed)
    assert not (WRITE_CONTEXTS & READ_CONTEXTS)


@pytest.mark.parametrize("context", sorted(WRITE_CONTEXTS))
@pytest.mark.parametrize(
    "error_text",
    [
        "HTTP 500 Internal Server Error",
        "GitHub API rate limit exceeded",
        "connection to server refused",
        "the read timed out",
        "nothing any pattern reads",
    ],
)
def test_a_failed_write_says_to_check_and_never_to_just_try_again(context, error_text):
    reply = user_friendly_errors.get_conversational_error(Exception(error_text), context=context)
    assert CHECK_BEFORE_RETRY_LINE in reply, reply
    assert "try again in a moment" not in reply.lower(), reply
    assert f"while {context}" in reply


def test_a_failed_read_keeps_the_retry_sentence():
    reply = user_friendly_errors.get_conversational_error(
        Exception("HTTP 500 Internal Server Error"), context="reviewing that issue"
    )
    assert "Try again in a moment." in reply
    assert CHECK_BEFORE_RETRY_LINE not in reply
