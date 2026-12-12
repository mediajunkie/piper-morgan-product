"""Issue 2636: what a page may write inside an inline event handler's text.

Escaping for HTML does not protect a value written inside ``onclick="..."``: the HTML parser
decodes the attribute before the script engine reads it (the note in ``web/static/js/escape.js``).
So a handler's text holds ids and fixed words only. Anything a person or another system named
rides in a ``data-`` attribute and is read with ``this.dataset``.

This is a source check on every template and page script (the five folders in ``_all``). Each expression interpolated inside a
handler must be one of the listed ones, all read on 2026-12-12 as server-made ids or fixed words.
A new expression fails here until someone reads it and either moves it to a data attribute or
adds it below with its reason.

What the list rests on (HOST, 2026-12-12): the ids are safe because a create route issues them,
not because the page checks them. On 2026-12-12 no request model of a create route in
``web/api`` carried an id field, and the domain models make their own (``uuid4`` defaults, the
upload route's ``uuid4``, the analyzer's ``_next_hint_id``). ``escapeAttr`` around an entry is
for the attribute it sits in; it is not what makes the value safe inside the handler.

The list only shrinks (Arch, 2026-12-12). New code writes no interpolation inside a handler at
all, not even an id: ``data-`` plus ``this.dataset``.

The runtime half is ``tests/frontend/unit/handler-data-attributes-2636.test.js``.
"""

from __future__ import annotations

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]

_HANDLER_START = re.compile(r"""\bon[a-z]+\s*=\s*(['"])""")
_JINJA = re.compile(r"\{\{.*?\}\}", re.DOTALL)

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
    "safePatternId": "a learned pattern's database id (str(pattern.id)), in the chat renderer",
    "{{ hint.id }}": "the same id in the server-side partial, which no template includes today",
    "i": "an index into the page's own array",
    "integration.name": "a registry key; a card whose name fails ^[a-z0-9_-]+$ is not drawn",
    "API_KEY_INTEGRATIONS.includes(integration.name) ? 'disconnectAPIKeyIntegration' : "
    "'disconnectIntegration'": "chooses between two fixed function names",
}


def _handler_values(text: str) -> list[str]:
    """Each inline handler's whole value, wherever its closing quote is.

    The value runs from the opening quote to the matching quote, across lines; quotes inside a
    ``${...}`` do not close it. (Arch, 2026-12-12: a line-at-a-time read passes a handler whose
    interpolation wraps onto the next line.)
    """
    values = []
    for match in _HANDLER_START.finditer(text):
        quote, i, depth, out = match.group(1), match.end(), 0, []
        while i < len(text):
            if text.startswith("${", i):
                depth += 1
                out.append("${")
                i += 2
                continue
            ch = text[i]
            if depth and ch == "{":
                depth += 1
            elif depth and ch == "}":
                depth -= 1
            elif ch == quote and depth == 0:
                break
            out.append(ch)
            i += 1
        values.append("".join(out))
    return values


def _interpolations(value: str) -> list[str]:
    """The ``${...}`` expressions in a handler's value (nested braces kept whole), and any Jinja
    ``{{ ... }}``: autoescape is HTML escaping too, so it is the same class."""
    found, i = [], 0
    while i < len(value):
        if value.startswith("${", i):
            depth, j = 1, i + 2
            while j < len(value) and depth:
                depth += {"{": 1, "}": -1}.get(value[j], 0)
                j += 1
            found.append(" ".join(value[i + 2 : j - 1].split()))
            i = j
            continue
        i += 1
    found += [" ".join(m.split()) for m in _JINJA.findall(value)]
    return found


def _expressions_in(text: str) -> list[str]:
    return [expr for value in _handler_values(text) for expr in _interpolations(value)]


def _all() -> dict[str, list[str]]:
    seen: dict[str, list[str]] = {}
    for base in ("templates", "web/static/js", "web/static/admin", "web/assets", "web/templates"):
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


def test_the_check_reads_a_handler_that_wraps_onto_the_next_line():
    wrapped = """<button onclick="remove('${row.id}',
                 '${escapeHtml(row.name)}')">"""
    assert _expressions_in(wrapped) == ["row.id", "escapeHtml(row.name)"]


def test_the_check_reads_a_jinja_value_inside_a_handler():
    assert _expressions_in("""<a onclick="go('{{ item.name }}')">""") == ["{{ item.name }}"]
    assert _expressions_in("""<a onclick="go()" title="{{ item.name }}">""") == []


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
