"""Issue 2636: what a page may write inside an inline event handler's text.

Escaping for HTML does not protect a value written inside ``onclick="..."``: the HTML parser
decodes the attribute before the script engine reads it (the note in ``web/static/js/escape.js``).
So a handler's text holds ids and fixed words only. Anything a person or another system named
rides in a ``data-`` attribute and is read with ``this.dataset``.

This is a source check on every template and page script. Each expression interpolated inside a
handler must be one of the listed ones, all read on 2026-12-12 as server-made ids or fixed words.
A new expression fails here until someone reads it and either moves it to a data attribute or
adds it below with its reason.

The runtime half is ``tests/frontend/unit/handler-data-attributes-2636.test.js``.
"""

from __future__ import annotations

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]

_HANDLER = re.compile(r"""\bon[a-z]+\s*=\s*(['"])((?:(?!\1).)*\$\{.*)""")
_EXPRESSION = re.compile(r"\$\{([^}]*)\}")

# expression -> why it is safe inside a handler
ALLOWED: dict[str, str] = {
    "list.id": "a list's server-made id",
    "listId": "the same id, passed down",
    "item.id": "a list item's server-made id",
    "project.id": "a project's server-made id",
    "resourceType": "one of the page's own fixed words (lists, projects)",
    "resourceId": "the list's or project's id, passed down",
    "escapeAttr(resourceType)": "the page's own fixed word (todos)",
    "escapeAttr(resourceId)": "a todo's server-made id",
    "escapeAttr(todo.id)": "a todo's server-made id",
    "escapeAttr(file.file_id)": "a file's server-made id",
    "escapeAttr(kind)": "the page's own fixed word for the row's kind",
    "hint.id": "a preference hint's server-made id",
    "i": "an index into the page's own array",
    "integration.name": "a registry key; a card whose name fails ^[a-z0-9_-]+$ is not drawn",
    "API_KEY_INTEGRATIONS.includes(integration.name) ? 'disconnectAPIKeyIntegration' : "
    "'disconnectIntegration'": "chooses between two fixed function names",
}


def _handler_text(quote: str, rest: str) -> str:
    """The attribute's value: up to its closing quote, not counting quotes inside ``${...}``."""
    out, depth, i = [], 0, 0
    while i < len(rest):
        if rest.startswith("${", i):
            depth += 1
            out.append("${")
            i += 2
            continue
        ch = rest[i]
        if ch == "}" and depth:
            depth -= 1
        elif ch == quote and depth == 0:
            break
        out.append(ch)
        i += 1
    return "".join(out)


def _expressions_in(text: str) -> list[str]:
    found = []
    for line in text.splitlines():
        match = _HANDLER.search(line)
        if match:
            found += [e.strip() for e in _EXPRESSION.findall(_handler_text(*match.groups()))]
    return found


def _all() -> dict[str, list[str]]:
    seen: dict[str, list[str]] = {}
    for base in ("templates", "web/static/js"):
        for path in sorted((ROOT / base).rglob("*")):
            if path.suffix not in (".html", ".js") or not path.is_file():
                continue
            for expr in _expressions_in(path.read_text(encoding="utf-8", errors="replace")):
                seen.setdefault(expr, []).append(path.relative_to(ROOT).as_posix())
    return seen


def test_the_check_sees_the_shapes_this_issue_removed():
    """So an empty result means none: the pattern reads the three shapes that were moved."""
    lines = "\n".join(
        [
            """onclick="unlink('${escapeHtml(repo.id)}', '${escapeHtml(repo.full_name)}')" """,
            """onclick='edit(${JSON.stringify(integ).replace(/'/g, "&#39;")})' """,
            """onclick="revoke('${escapeHtml(conn.client_id)}', '${escapeHtml(name).replace(/'/g, "\\\\'")}')">""",
            """onclick="fine(this.dataset.name)" data-name="${escapeAttr(x.name)}" """,
        ]
    )
    found = _expressions_in(lines)
    assert "escapeHtml(repo.full_name)" in found
    assert any(e.startswith("JSON.stringify(integ)") for e in found)
    assert any(e.startswith("escapeHtml(name)") for e in found)
    assert "escapeAttr(x.name)" not in found


def test_every_expression_inside_a_handler_is_a_listed_id_or_fixed_word():
    seen = _all()
    unlisted = {expr: sorted(set(files)) for expr, files in seen.items() if expr not in ALLOWED}
    assert unlisted == {}, (
        "an inline handler holds a value that has not been read; move it to a data- attribute "
        "and read it with this.dataset, or list it in ALLOWED with its reason"
    )


def test_no_listed_expression_is_stale():
    """An entry whose expression is gone comes out of the list in the same change."""
    seen = _all()
    assert sorted(set(ALLOWED) - set(seen)) == []
