"""Issue 2636: every place a page writes HTML from a string, counted per file.

A value scan reads one line at a time, so it misses a value built on one line and written on
another. This check starts from the other side (Arch, 2026-12-12): the sinks. Every
``innerHTML``, ``outerHTML``, ``insertAdjacentHTML`` and ``document.write`` in the page templates
and page scripts (and any string run as script: ``setAttribute('on…')``, a string given to
``setTimeout`` or ``setInterval``, ``new Function``, ``eval``; none exist today) was read on 2026-12-12 and classified by what reaches it:

- fixed markup only;
- escaped where the string is built (``escapeHtml``, ``escapeAttr``, ``escapeText``, a local
  equivalent);
- a sanitizing renderer (``renderBotMessage``, ``sanitizeRendered``);
- built-in words (an enum, a registry key, a number, a date the page formats).

The count per file is exact. A new sink in a file, or a sink in a file not listed, fails here
until someone reads what reaches it and updates the count and the reason. A removed sink lowers
the count in the same change.

What this does not prove: that each sink is safe. It proves none arrived unread. The runtime
proofs are the jsdom suites (``tests/frontend/unit``).

Not covered: ``web/debug-markdown.html``, served only by the development-only debug route.
"""

from __future__ import annotations

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]

ROOTS = ("templates", "web/static/js", "web/static/admin", "web/assets", "web/templates")

_SINK = re.compile(
    r"\.(?:innerHTML|outerHTML)\s*\+?=(?!=)"
    r"|\.insertAdjacentHTML\s*\("
    r"|document\.write(?:ln)?\s*\("
    # HOST, 2026-12-12: these run a string as script, so they count as sinks too.
    r"|\.setAttribute\(\s*['\"]on"
    r"|\bset(?:Timeout|Interval)\(\s*['\"`]"
    r"|\bnew\s+Function\s*\("
    r"|\beval\s*\("
)

# file -> (sink writes, what reaches them; read 2026-12-12)
SINKS: dict[str, tuple[int, str]] = {
    "templates/components/channel_continuity.html": (4, "fixed markup; clears"),
    "templates/components/command_palette.html": (2, "the file's own fixed command list"),
    "templates/components/document_window.html": (2, "fixed markup"),
    "templates/components/history_sidebar.html": (3, "fixed markup and two fixed lines"),
    "templates/components/project_config_panel.html": (
        12,
        "escaped at the build site; built-in type and field definitions",
    ),
    "templates/documents.html": (2, "fixed markup"),
    "templates/files.html": (
        4,
        "escaped at the build site; the preview body is escaped by its two callers "
        "(test_the_files_preview_callers_escape_what_they_pass)",
    ),
    "templates/home.html": (5, "the greeting is escaped; the rest clear a container"),
    "templates/insights.html": (1, "fixed markup"),
    "templates/integrations.html": (
        3,
        "each card goes through escapedCard first; the error line is escaped",
    ),
    "templates/learning-dashboard.html": (4, "an enum's words and numbers; fixed markup"),
    "templates/lists.html": (6, "escaped at the build site (issue 2632's jsdom suite)"),
    "templates/project_detail.html": (8, "escaped at the build site"),
    "templates/projects.html": (2, "escaped at the build site (issue 2632's jsdom suite)"),
    "templates/settings_calendar.html": (12, "escaped at the build site; fixed markup"),
    "templates/settings_connected_apps.html": (4, "escaped at the build site"),
    "templates/settings_github.html": (
        11,
        "escaped at the build site; one restores markup the page saved from itself",
    ),
    "templates/settings_invites.html": (2, "fixed markup"),
    "templates/settings_llm_keys.html": (3, "escaped at the build site"),
    "templates/settings_notion.html": (7, "escaped at the build site; fixed markup"),
    "templates/settings_projects.html": (3, "escaped at the build site; numbers"),
    "templates/settings_slack.html": (12, "escaped at the build site; fixed markup"),
    "templates/standup.html": (5, "escaped in renderItems (issue 2632's jsdom suite)"),
    "templates/todos.html": (3, "escaped in renderTodoRow (issue 1578's jsdom suite)"),
    "templates/transparency.html": (10, "escaped at the build site; fixed markup"),
    "templates/work_items.html": (2, "escaped at the build site (issue 2632's jsdom suite)"),
    "web/assets/bot-message-renderer.js": (
        9,
        "the sanitizing renderer itself; suggestions and the issue card are escaped",
    ),
    "web/static/admin/compose.js": (2, "the admin's own text with & and < escaped, inside code"),
    "web/static/js/chat.js": (14, "renderBotMessage or sanitizeRendered; fixed markup"),
    "web/static/js/dialog.js": (
        2,
        "config.content, which each of 13 callers builds escaped "
        "(test_every_dialog_caller_builds_its_content_escaped); a fixed close mark",
    ),
    "web/static/js/loading.js": (2, "escaped at the build site"),
    "web/static/js/nav.js": (2, "clears"),
    "web/static/js/preferences.js": (1, "an enum's words, a number and a server-made id"),
    "web/static/js/session-timeout.js": (1, "a fixed line"),
    "web/static/js/setup.js": (5, "escapeText at the build site; fixed markup"),
}


def _count_in(text: str) -> int:
    """Sink writes in the text: every match, so two on one line count as two (Arch)."""
    return sum(1 for _ in _SINK.finditer(text))


def _counts() -> dict[str, int]:
    counts: dict[str, int] = {}
    for base in ROOTS:
        for path in sorted((ROOT / base).rglob("*")):
            if path.suffix not in (".html", ".js") or not path.is_file():
                continue
            n = _count_in(path.read_text(encoding="utf-8", errors="replace"))
            if n:
                counts[path.relative_to(ROOT).as_posix()] = n
    return counts


def test_the_pattern_sees_each_kind_of_sink_and_not_a_comparison():
    assert _count_in("el.innerHTML = x;") == 1
    assert _count_in("el.innerHTML += x;") == 1
    assert _count_in("el.outerHTML = x;") == 1
    assert _count_in("el.insertAdjacentHTML('beforeend', x);") == 1
    assert _count_in("document.write(x);") == 1
    assert _count_in("a.innerHTML = x; b.innerHTML = y;") == 2
    assert _count_in("el.setAttribute('onclick', x);") == 1
    assert _count_in('setTimeout("run()", 10);') == 1
    assert _count_in("const f = new Function(x);") == 1
    assert _count_in("eval(x);") == 1
    assert _count_in("setTimeout(() => run(), 10);") == 0
    assert _count_in("el.setAttribute('aria-label', x);") == 0
    assert _count_in("if (el.innerHTML === '') return;") == 0
    assert _count_in("const saved = el.innerHTML;") == 0
    assert _count_in("el.textContent = x;") == 0


def test_every_sink_is_in_a_file_that_was_read():
    counts = _counts()
    unread = {f: n for f, n in counts.items() if f not in SINKS}
    assert unread == {}, (
        "a file writes HTML from a string and is not in SINKS; read what reaches each sink, "
        "then add the file with its count and reason"
    )


def test_each_file_holds_exactly_the_sinks_that_were_read():
    counts = _counts()
    changed = {
        f: (counts.get(f, 0), n) for f, (n, _reason) in SINKS.items() if counts.get(f, 0) != n
    }
    assert changed == {}, (
        "(measured, recorded): a sink was added or removed; read what reaches the new one and "
        f"update the count and the reason in the same change: {changed}"
    )


def test_every_entry_says_what_reaches_the_sinks():
    assert all(reason.strip() for _n, reason in SINKS.values())


# HOST, 2026-12-12: two reasons above rest on what the CALLERS pass, so the callers are
# checked here and not only described.

_ESCAPED = re.compile(r"^\s*escape(?:Html|Attr)\(")

# What a Dialog caller may put into ``content`` without an escape call, and why.
DIALOG_CONTENT_ALLOWED = {
    "repoOptions": "built just above from escapeHtml() calls",
    "configFieldsHtml": "built just above: values through escapeHtml(), keys from the page's own INTEGRATION_TYPES",
    "integration.is_active ? 'selected' : ''": "one of two fixed words",
    "!integration.is_active ? 'selected' : ''": "one of two fixed words",
    "resourceType": "a fixed word chosen by the page ('lists', 'projects')",
    "resourceId": "a server-made id (also on the inline-handler list)",
    "renderCurrentShares(currentShares, resourceType, resourceId)": "escapes each field itself (issue 2632)",
    "buildIntegrationFormHtml()": "the page's own INTEGRATION_TYPES words",
}
DIALOG_CONTENT_CALLERS = {
    "templates/components/project_config_panel.html": 4,
    "templates/files.html": 3,
    "templates/lists.html": 3,
    "templates/projects.html": 2,
    "templates/todos.html": 1,  # 2 until issue 2707 removed the to-do share dialog
}


def _call_arguments(text: str, start: int) -> str:
    """The text between a call's parentheses, which opens just before ``start``."""
    depth, i = 1, start
    while i < len(text) and depth:
        depth += {"(": 1, ")": -1}.get(text[i], 0)
        i += 1
    return text[start : i - 1]


def _template_literal(text: str) -> str | None:
    """The body of the template literal ``text`` starts with, or None if it is not one."""
    stripped = text.lstrip()
    if not stripped.startswith("`"):
        return None
    depth, i = 0, 1
    while i < len(stripped):
        two = stripped[i : i + 2]
        if two == "${":
            depth += 1
            i += 2
            continue
        if stripped[i] == "}" and depth:
            depth -= 1
        elif stripped[i] == "`" and not depth:
            return stripped[1:i]
        i += 1
    return stripped[1:]


def _interpolations(literal: str) -> list[str]:
    found, i = [], 0
    while (i := literal.find("${", i)) != -1:
        depth, j = 1, i + 2
        while j < len(literal) and depth:
            depth += {"{": 1, "}": -1}.get(literal[j], 0)
            j += 1
        found.append(literal[i + 2 : j - 1].strip())
        i = j
    return found


def _dialog_contents() -> dict[str, list[str]]:
    """file -> each ``content`` value a Dialog call passes (a literal's body, or the expression)."""
    out: dict[str, list[str]] = {}
    for root in ROOTS:
        for path in sorted((ROOT / root).rglob("*")):
            if path.suffix not in (".html", ".js") or path.name == "dialog.js":
                continue
            text = path.read_text(encoding="utf-8", errors="replace")
            for call in re.finditer(r"\bDialog\.\w+\s*\(", text):
                arguments = _call_arguments(text, call.end())
                content = re.search(r"\bcontent\s*:", arguments)
                if content:
                    out.setdefault(path.relative_to(ROOT).as_posix(), []).append(
                        arguments[content.end() :]
                    )
    return out


def test_every_dialog_caller_builds_its_content_escaped():
    contents = _dialog_contents()
    assert {f: len(v) for f, v in contents.items()} == DIALOG_CONTENT_CALLERS
    unread = []
    for file, values in contents.items():
        for value in values:
            literal = _template_literal(value)
            parts = (
                _interpolations(literal) if literal is not None else [value.split(",")[0].strip()]
            )
            unread += [
                f"{file}: {part}"
                for part in parts
                if not _ESCAPED.match(part) and part not in DIALOG_CONTENT_ALLOWED
            ]
    assert not unread, (
        "A Dialog's content goes to innerHTML. Escape these, or read what feeds them and "
        f"add them to DIALOG_CONTENT_ALLOWED with the reason: {unread}"
    )


def test_the_files_preview_callers_escape_what_they_pass():
    text = (ROOT / "templates/files.html").read_text(encoding="utf-8")
    calls = [
        _call_arguments(text, m.end())
        for m in re.finditer(r"(?<!function )\bshowPreviewModal\s*\(", text)
    ]
    assert len(calls) == 2
    for arguments in calls:
        body = arguments[arguments.index("`") :]
        for part in _interpolations(_template_literal(body) or ""):
            assert _ESCAPED.match(part) or part == "trunc", part
