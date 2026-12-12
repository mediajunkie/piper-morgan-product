"""Issue 2632: stored text written into a page's template string goes through ``escapeHtml``.

The Lists, Projects and Work items pages build their cards as a JavaScript template string and set
it with ``innerHTML``. A list's name, description and owner went in raw, so markup in a name was
parsed as markup (the 1578, 1581 and 1741 class, on pages that sweep missed).

Two layers here, both on source text:

- the three pages hold no interpolation of a text-like field without an escape on its line, and the
  Share buttons pass the name as a ``data-`` attribute, never inside the inline handler;
- a shrink-only count per file across ``templates/`` and ``web/static/js``, so a new one fails.

The count is a line heuristic, not a parser: a ``${x.name}`` style interpolation whose line holds
no escape call. Some counted lines are not stored user text (an integration's built-in name, an
``Error``'s message). Each remaining file's lines were read on 2026-12-11 and carry a one-line reason
beside their ceiling. What the ceilings guarantee is that the number only goes down.

The runtime half (hostile records rendered in jsdom) is
``tests/frontend/unit/page-text-escaping-2632.test.js``.
"""

from __future__ import annotations

import re
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]

_FIELD = (
    "name|title|description|text|owner_username|username|content|filename|display_name|label"
    "|summary|body|message|assignee|priority|status|type|user_email|lifecycle_state|external_url"
)
_INTERPOLATION = re.compile(r"\$\{\s*\(?[A-Za-z_][\w.]*\.(?:%s)\b[^}]*\}" % _FIELD)
_ESCAPED = re.compile(
    r"escapeHtml|escapeHTML|escapeAttr|encodeURIComponent|textContent|\besc\(|_esc\(|sanitize"
)

FIXED_PAGES = (
    "templates/lists.html",
    "templates/projects.html",
    "templates/work_items.html",
    "templates/standup.html",
)

# An HTTP status number in an error message is not stored text.
_NOT_TEXT = re.compile(r"\$\{\s*(?:response|resp|res)\.status\s*\}")

# Measured 2026-12-11 after the fix. Shrink-only: lower a number in the commit that escapes a
# site; never raise one. A file not listed must be at 0.
CEILINGS: dict[str, int] = {
    "templates/components/channel_continuity.html": 1,  # a channel's built-in name, in a returned string
    "templates/components/project_config_panel.html": 6,  # built-in integration and field definitions; two go to a toast
    "templates/files.html": 3,  # the name of the file the person just chose, in a toast body
    "templates/integrations.html": 25,  # built-in integration ids and display names (stored error text: issue 2402)
    "templates/learning-dashboard.html": 3,  # an Error's message
    "templates/project_detail.html": 1,  # document.title, which is text
    "templates/settings_invites.html": 1,  # a server status word, in a class name
    "templates/settings_slack.html": 1,  # an Error's message
    "web/static/js/chat.js": 1,  # a workflow's message handed to the chat renderer, which sanitizes
    "web/static/js/form-validation.js": 1,  # a form field's own name, set with setAttribute
    "web/static/js/permission-intents.js": 6,  # share commands, off while SHARING_ENABLED is false; chat-rendered
    "web/static/js/preferences.js": 1,  # an Error's message
    "web/static/js/setup.js": 1,  # a server message set as text
}


def _count() -> Counter:
    counts: Counter = Counter()
    for base in ("templates", "web/static/js"):
        for path in sorted((ROOT / base).rglob("*")):
            if path.suffix not in (".html", ".js") or not path.is_file():
                continue
            for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
                if _INTERPOLATION.search(_NOT_TEXT.sub("", line)) and not _ESCAPED.search(line):
                    counts[path.relative_to(ROOT).as_posix()] += 1
    return counts


def test_the_three_pages_hold_no_unescaped_text_field():
    counts = _count()
    assert {p: counts[p] for p in FIXED_PAGES} == {p: 0 for p in FIXED_PAGES}


def test_the_heuristic_sees_a_raw_interpolation_and_passes_an_escaped_one():
    """So zero means zero: the pattern matches the shapes this issue removed."""
    raw = [
        "                  ${list.name}",
        "Owned by: ${project.owner_username || project.owner_id}",
        "<strong>${share.user_email || share.user_id}</strong>",
        "<span>${item.status || 'open'}</span>",
        "`work-item-status-${(item.status || 'open').replace(' ', '_')}`",
    ]
    for line in raw:
        assert _INTERPOLATION.search(line), line
    assert not _ESCAPED.search(raw[0])
    assert _ESCAPED.search("${escapeHtml(list.name)}")
    assert not _INTERPOLATION.search("${list.id}")


def test_no_stored_text_sits_in_an_inline_handler():
    """HTML escaping cannot protect a JS string inside ``onclick`` (escape.js says why)."""
    for page, attr in (("lists", "data-list-name"), ("projects", "data-project-name")):
        text = (ROOT / "templates" / f"{page}.html").read_text(encoding="utf-8")
        assert f'{attr}="${{escapeAttr(' in text
        handlers = re.findall(r'onclick="[^"]*"', text)
        assert handlers, page
        for handler in handlers:
            assert not re.search(r"\.(?:name|title|description|owner_username)\b", handler), handler


def test_only_an_http_address_becomes_a_work_item_link():
    text = (ROOT / "templates" / "work_items.html").read_text(encoding="utf-8")
    assert "/^https?:\\/\\//i.test(String(item.external_url))" in text
    assert 'href="${item.external_url}"' not in text
    assert 'href="${escapeAttr(safeUrl)}"' in text


def test_no_file_exceeds_its_ceiling():
    over = {f: (n, CEILINGS.get(f, 0)) for f, n in _count().items() if n > CEILINGS.get(f, 0)}
    assert not over, (
        f"a text-like field is written into a template string with no escape on its line "
        f"(count, ceiling): {over}. Wrap it in escapeHtml (or escapeAttr inside an attribute)."
    )


def test_the_ceilings_stay_tight():
    counts = _count()
    slack = {f: (counts.get(f, 0), c) for f, c in CEILINGS.items() if counts.get(f, 0) != c}
    assert not slack, f"lower these ceilings to the measured count in this commit: {slack}"
