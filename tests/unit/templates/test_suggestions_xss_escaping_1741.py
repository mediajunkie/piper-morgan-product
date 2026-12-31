"""The chat renderer's escaping helpers cover the five HTML metacharacters.

``web/assets/bot-message-renderer.js`` keeps ``_escapeHtml`` and ``_escapeAttr`` for the
one card it writes outside the sanitizer, the issue-created card (issue 2636).

This file was written for issue 1741 and also held six source pins on the
pattern-suggestions card's render path. That card, its handlers and the file's own
``handleDirectResponse`` were removed in issue 2912 (Arch's Rule 0: nothing a page loads
called them), so those six pins went with the code they pinned. What stays is the pin on
the helpers, which the issue card still uses. The card's jsdom suite
(``tests/frontend/unit/suggestions-xss-1741.test.js``) was removed for the same reason;
the issue card's own jsdom pins are in ``tests/frontend/unit/html-sinks-2636.test.js``.

LAYER: a source pin on the shipped JS file.
"""

import re
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[3]
RENDERER = REPO / "web" / "assets" / "bot-message-renderer.js"


@pytest.fixture(scope="module")
def src():
    return RENDERER.read_text(encoding="utf-8")


def _fn_body(src: str, name: str) -> str:
    """Extract a top-level `function name(...) {...}` body (4-space indent style,
    closes at the first column-0 brace)."""
    m = re.search(rf"function {re.escape(name)}\(.*?\n\}}", src, re.DOTALL)
    assert m, f"{name}() not found in {RENDERER}"
    return m.group(0)


# --- the helpers exist and cover the metacharacters ----------------------------


def test_escape_helpers_exist_and_cover_the_metacharacters(src):
    body = _fn_body(src, "_escapeHtml")
    for ch, entity in [
        ("&", "&amp;"),
        ("<", "&lt;"),
        (">", "&gt;"),
        ('"', "&quot;"),
        ("'", "&#39;"),
    ]:
        assert entity in body, f"_escapeHtml() does not escape {ch!r} -> {entity}"
    assert "function _escapeAttr" in src, "_escapeAttr() (attribute-context variant) went missing"
