"""Issue 2894: a confirm's summary is stored raw and escaped where it is echoed.

Arch's ruling (mail 01MAZVHE2BKC88P8RG1CVPN78T): a summary ("delete the to-do "x"")
is kept as plain words in the pending state, because the router reads it as plain
text. Each line that writes it into a reply (the decline sentence, the close and
reopen question, the "Heads up" line) escapes the whole phrase with
``markdown_literal``. Two pins hold that up:

- every echo of a summary goes through ``markdown_literal`` (the echo pin);
- code's own words in a summary hold no ``_``, ``*``, ``[`` or backtick (CXO, mail
  01MAZVDMDX36A8VH1H2H0G6GDD), so escaping the whole phrase changes only the
  person's text.

The census (``scripts/check_unescaped_quoted_values.py``) lists the summary builders
under ``STORED_SUMMARY``; a third pin says each of those sites does build a summary,
so the reason cannot cover a reply line.
"""

from __future__ import annotations

import ast
import sys
from pathlib import Path
from typing import Iterator, List, Tuple

import pytest

from services.domain.models import Intent
from services.intent_service import consent_gate
from services.intent_service.destructive_confirm import build_confirmation_offer
from services.intent_service.reminder_copy import (
    delete_summary_phrase,
    markdown_literal,
    plain_text,
)
from services.intent_service.write_confirm_words import ConfirmWords
from services.shared_types import IntentCategory

pytestmark = pytest.mark.unit

REPO_ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(REPO_ROOT / "scripts"))
import check_unescaped_quoted_values as census  # noqa: E402

#: The words that come straight before an echoed summary in a reply.
ECHO_LEADS = ("I won't ", "I'm about to ")

#: Files whose f-strings write a stored summary into a reply. In these, every value
#: that names ``summary`` is an echo.
ECHO_FILES = (
    "services/intent_service/consent_gate.py",
    "services/intent_service/destructive_confirm.py",
)

FORBIDDEN_IN_CODE_WORDS = "_*[`"


def _python_files() -> Iterator[Tuple[str, ast.AST]]:
    for root in census.ROOTS:
        for path in sorted((REPO_ROOT / root).rglob("*.py")):
            if "__pycache__" in path.parts:
                continue
            yield (
                path.relative_to(REPO_ROOT).as_posix(),
                ast.parse(path.read_text(encoding="utf-8")),
            )


def _names_summary(node: ast.AST) -> bool:
    return any(isinstance(n, ast.Name) and n.id == "summary" for n in ast.walk(node))


def _echoes() -> List[Tuple[str, int, str]]:
    """(path, line, expression) for each value written after an echo lead anywhere,
    and each value naming ``summary`` in the echo files."""
    found = set()
    for rel, tree in _python_files():
        for node in ast.walk(tree):
            if not isinstance(node, ast.JoinedStr):
                continue
            for i, part in enumerate(node.values):
                if not isinstance(part, ast.FormattedValue):
                    continue
                before = node.values[i - 1] if i else None
                lead = str(before.value) if isinstance(before, ast.Constant) else ""
                after_lead = lead.endswith(ECHO_LEADS)
                in_echo_file = rel in ECHO_FILES and _names_summary(part.value)
                if after_lead or in_echo_file:
                    found.add((rel, node.lineno, ast.unparse(part.value)))
    return sorted(found)


def test_every_echo_of_a_summary_goes_through_markdown_literal():
    echoes = _echoes()
    raw = [row for row in echoes if not row[2].startswith("markdown_literal(")]
    assert raw == [], f"a stored summary is written into a reply without the escape: {raw}"


def test_the_echo_pin_sees_the_known_echoes():
    """Control: the walk finds the three decline sentences, the close and reopen
    question and the "Heads up" line, so an empty result above is not a blind walk."""
    echoes = _echoes()
    by_file = {rel: [e for r, _l, e in echoes if r == rel] for rel in ECHO_FILES}
    assert len(by_file["services/intent_service/consent_gate.py"]) == 2
    assert len(by_file["services/intent_service/destructive_confirm.py"]) == 3
    assert all(rel in ECHO_FILES for rel, _line, _expr in echoes), echoes


def _summary_values(tree: ast.AST) -> Iterator[ast.AST]:
    """Each expression that becomes a summary: a ``summary=`` keyword, an assignment
    or ``+=`` to a name ``summary``, and what ``delete_summary_phrase`` returns."""
    for node in ast.walk(tree):
        if isinstance(node, ast.keyword) and node.arg == "summary":
            yield node.value
        elif isinstance(node, ast.Assign) and any(
            isinstance(t, ast.Name) and t.id == "summary" for t in node.targets
        ):
            yield node.value
        elif (
            isinstance(node, ast.AugAssign)
            and isinstance(node.target, ast.Name)
            and node.target.id == "summary"
        ):
            yield node.value
        elif isinstance(node, ast.FunctionDef) and node.name == "delete_summary_phrase":
            for inner in ast.walk(node):
                if isinstance(inner, ast.Return) and inner.value is not None:
                    yield inner.value


def _stored_keys() -> List[str]:
    return [
        key for key, (_n, why) in census.NOT_A_PERSONS_TEXT.items() if why == census.STORED_SUMMARY
    ]


def test_each_stored_summary_entry_is_a_summary_builder():
    """A site allowed as a stored summary sits in an expression that becomes a
    summary. A reply line with the same expression in the same file would not."""
    keys = _stored_keys()
    assert len(keys) == 8
    for key in keys:
        rel, expression = key.split("::")
        tree = ast.parse((REPO_ROOT / rel).read_text(encoding="utf-8"))
        summary_lines = set()
        for value in _summary_values(tree):
            for inner in ast.walk(value):
                if isinstance(inner, ast.JoinedStr):
                    summary_lines.add(inner.lineno)
        sites = [
            line
            for line, expr in census.sites_in((REPO_ROOT / rel).read_text(encoding="utf-8"))
            if expr == expression
        ]
        assert sites, key
        outside = [line for line in sites if line not in summary_lines]
        assert outside == [], f"{key}: line {outside} is not a summary builder"


def test_codes_own_words_in_a_summary_hold_no_markdown():
    """CXO's rule: a summary is a plain sentence. Its fixed words hold none of the
    characters the escape puts a backslash before inside a line, so escaping the
    whole phrase at the echo changes the person's text and nothing else."""
    checked = 0
    bad = []
    for path in sorted((REPO_ROOT / "services" / "intent_service").rglob("*.py")):
        rel = path.relative_to(REPO_ROOT).as_posix()
        tree = ast.parse(path.read_text(encoding="utf-8"))
        for value in _summary_values(tree):
            parts: List[str] = []
            if isinstance(value, ast.Constant) and isinstance(value.value, str):
                parts = [value.value]
            elif isinstance(value, ast.JoinedStr):
                parts = [
                    str(p.value)
                    for p in value.values
                    if isinstance(p, ast.Constant) and isinstance(p.value, str)
                ]
            else:
                continue
            checked += 1
            for text in parts:
                if any(ch in text for ch in FORBIDDEN_IN_CODE_WORDS):
                    bad.append((rel, value.lineno, text))
    assert bad == [], bad
    assert checked >= 15, checked


TITLE = "*urgent* [x](http://a.example) a_b_c `code`"


def _intent(action: str, message: str, **context) -> Intent:
    ctx = {"original_message": message}
    ctx.update(context)
    return Intent(
        category=IntentCategory.QUERY,
        action=action,
        context=ctx,
        confidence=0.95,
        original_message=message,
    )


def test_the_decline_shows_the_title_as_typed_and_the_summary_stays_raw():
    words = ConfirmWords(
        question=f'Delete the to-do "{markdown_literal(TITLE)}"? (yes/no)',
        summary=delete_summary_phrase(TITLE, "todo"),
    )
    offer = consent_gate.build_consent_check_offer(
        _intent("delete_todo", "delete it"), words, teach=False
    ).offer
    assert offer["pending_action"]["summary"] == f'delete the to-do "{TITLE}"'
    decline = offer["decline_message"]
    assert markdown_literal(TITLE) in decline
    assert TITLE not in decline
    assert plain_text(decline) == (
        f'Okay — I won\'t delete the to-do "{TITLE}". Nothing has been changed.'
    )


def test_the_close_question_and_decline_escape_the_issue_title():
    offer = build_confirmation_offer(
        _intent("close_issue_query", "close issue #108", issue_title=TITLE)
    )
    assert offer is not None
    assert offer.offer["pending_action"]["summary"] == f"close issue #108 '{TITLE}'"
    assert TITLE not in offer.question
    assert plain_text(offer.question) == f"Close issue #108 '{TITLE}'? (yes/no)"
    decline = offer.offer["decline_message"]
    assert TITLE not in decline
    assert plain_text(decline) == (
        f"Okay — I won't close issue #108 '{TITLE}'. Nothing has been changed."
    )


def test_a_plain_title_reads_as_before():
    offer = build_confirmation_offer(
        _intent("close_issue_query", "close issue #108", issue_title="Fix the login page")
    )
    assert offer.question == "Close issue #108 'Fix the login page'? (yes/no)"
    assert offer.offer["decline_message"] == (
        "Okay — I won't close issue #108 'Fix the login page'. Nothing has been changed."
    )
