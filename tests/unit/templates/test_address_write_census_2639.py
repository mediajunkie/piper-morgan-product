"""Issue 2639: every place a page sets a link or an address, counted per file.

The HTML census (issue 2636, ``test_html_sink_census_2636.py``) covers places that write HTML
from a string. Escaping is the check there. It is not the check for an address: an escaped
``javascript:`` address is still a script address. So the address writes get their own read
(Arch, 2026-12-12), in the same shape: keyed by file, an exact count, a reason per file.

Counted: ``href``, ``src``, ``action`` and ``formaction`` set from a ``${…}`` or ``{{ … }}``
value in markup; ``.href``, ``.src``, ``.action`` and ``.formAction`` assigned in script;
``location = …``, ``location.assign(…)``, ``location.replace(…)``; ``window.open(…)``; and
``setAttribute`` of one of those four names. Every counted line was read on 2026-12-14.

The one rule: an address that is not a fixed path goes through ``PiperAddress``
(``web/static/js/safe-address.js``): ``http`` for an address on another site, ``path`` for a
path on this one. A refused address reads as no address.

What this does not prove: that each write is safe. It proves none arrived unread. The runtime
proof of the check is ``tests/frontend/unit/safe-address-2639.test.js``.

Not covered: a fixed ``href="…"`` written in markup (no value reaches it), and
``web/debug-markdown.html``, served only by the development-only debug route.
"""

from __future__ import annotations

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]

ROOTS = ("templates", "web/static/js", "web/static/admin", "web/assets", "web/templates")

_NAMES = r"(?:href|src|action|formaction)"
_WRITE = re.compile(
    _NAMES + r"\s*=\s*[\"']?\$\{"  # markup built in script, from a value
    r"|" + _NAMES + r"\s*=\s*[\"']?\{\{"  # server-side markup, from a value
    r"|\.(?:href|src|action|formAction)\s*=(?!=)"
    r"|\blocation\s*=(?!=)"
    r"|location\.(?:assign|replace)\("
    r"|window\.open\("
    r"|\.setAttribute\(\s*[\"']" + _NAMES + r"[\"']"
)

# file -> (address writes, what reaches them; read 2026-12-14)
WRITES: dict[str, tuple[int, str]] = {
    "templates/components/breadcrumbs.html": (
        1,
        "each page's own breadcrumb list, written in that page's template",
    ),
    "templates/components/command_palette.html": (19, "fixed paths in the file's command list"),
    "templates/components/document_window.html": (1, "a fixed API path with the file's id in it"),
    "templates/components/empty-state.html": (
        2,
        "the including template sets both addresses; today each is a fixed path or unset",
    ),
    "templates/components/history_sidebar.html": (
        2,
        "a work item's stored address, through PiperAddress.http; one fixed path",
    ),
    "templates/components/signed_out_modal.html": (
        1,
        "the page's own sign-in address: a fixed path with this page's path encoded as next",
    ),
    "templates/documents.html": (1, "a fixed API path with the document's id in it"),
    "templates/files.html": (
        2,
        "an object address the page made from a downloaded blob; a fixed API path with an id",
    ),
    "templates/integrations.html": (
        7,
        "five card links through configureHref (PiperAddress.httpOrPath, else the card's own "
        "settings path); one fixed constant; the connect address through PiperAddress.http",
    ),
    "templates/learning-dashboard.html": (1, "an object address the page made from its own blob"),
    "templates/reset_password.html": (1, "a fixed path (the sign-in page)"),
    "templates/settings_calendar.html": (
        2,
        "server-sent addresses, each through PiperAddress.http",
    ),
    "templates/settings_github.html": (
        4,
        "three server-sent addresses, each through PiperAddress.http; the token-hint link is "
        "a constant the route passes to the template",
    ),
    "templates/settings_projects.html": (1, "a fixed path with the project's escaped id in it"),
    "templates/settings_slack.html": (2, "server-sent addresses, each through PiperAddress.http"),
    "templates/work_items.html": (
        1,
        "an http(s) test on the line above, then escaped (issue 2632)",
    ),
    "web/assets/bot-message-renderer.js": (
        3,
        "two in the markdown link renderer, whose output goes through the sanitizer "
        "(chat-render-xss-1732.test.js drops a script address); the issue link is tested "
        "for http(s) and escaped (issue 2636)",
    ),
    "web/static/js/auth.js": (1, "safeNextUrl: a path on this site only, else the home page"),
    "web/static/js/chat.js": (
        3,
        "a fixed asset path; a fixed sign-in path with the return target encoded, twice",
    ),
    "web/static/js/nav.js": (3, "fixed paths; one with the conversation id encoded"),
    "web/static/js/page-transitions.js": (
        3,
        "one function, reached with a link's own address after a same-origin test, or a "
        "form's own action attribute",
    ),
    "web/static/js/permission-intents.js": (
        3,
        "a word from the typed message, through PiperAddress.path, else the home page",
    ),
    "web/static/js/session-timeout.js": (1, "the file's own fixed sign-out path"),
    "web/static/js/setup.js": (2, "server-sent addresses, each through PiperAddress.http"),
}


def _files():
    for root in ROOTS:
        base = ROOT / root
        if not base.is_dir():
            continue
        for path in sorted(base.rglob("*")):
            if path.is_file() and path.suffix in (".html", ".js"):
                yield path.relative_to(ROOT).as_posix(), path.read_text("utf-8")


def _counts() -> dict[str, int]:
    return {rel: n for rel, text in _files() if (n := len(_WRITE.findall(text)))}


def test_every_address_write_is_in_a_file_that_was_read():
    counts = _counts()
    unread = sorted(set(counts) - set(WRITES))
    assert not unread, (
        "2639: a file sets a link or an address and is not in the census. Read what reaches "
        f"each write, then add the file with its count and reason: {unread}"
    )


def test_the_count_per_file_is_exact():
    counts = _counts()
    wrong = {
        rel: (counts.get(rel, 0), expected)
        for rel, (expected, _) in WRITES.items()
        if counts.get(rel, 0) != expected
    }
    assert not wrong, (
        "2639: address writes changed (found, listed). A new one is read before the count "
        f"rises; a removed one lowers the count in the same change: {wrong}"
    )


def test_the_census_is_not_empty_and_every_reason_says_something():
    assert sum(n for n, _ in WRITES.values()) == 67
    assert all(len(reason) > 12 for _, reason in WRITES.values())
    assert sum(_counts().values()) > 50, "the pattern stopped matching; the census measures nothing"


_FROM_A_REPLY = re.compile(
    r"(?:location(?:\.href)?|\.href|\.src)\s*=\s*(?:data|result|response|json|body|payload)\.\w+"
    r"|window\.open\(\s*(?:data|result|response|json|body|payload)\.\w+"
)


def test_no_field_of_a_server_reply_is_used_as_an_address_unchecked():
    """The shape the rule exists for: ``window.location.href = data.auth_url``."""
    hits = [f"{rel}: {m.group(0)}" for rel, text in _files() for m in _FROM_A_REPLY.finditer(text)]
    assert not hits, (
        "2639: a field of a server reply is used as an address without PiperAddress.http "
        f"or PiperAddress.path: {hits}"
    )


def test_every_page_that_calls_the_check_loads_it():
    """The app shell loads the check for every page that extends it; the setup page, which
    stands alone, loads it itself, before the script that calls it."""
    shell = (ROOT / "templates/layouts/app_shell.html").read_text("utf-8")
    assert "/static/js/safe-address.js" in shell
    assert shell.index("/static/js/escape.js") < shell.index("/static/js/safe-address.js")
    loaders = {
        "web/static/js/setup.js": ["templates/setup.html"],
        "web/static/js/permission-intents.js": ["templates/home.html"],
        "templates/components/history_sidebar.html": ["templates/home.html"],
    }
    users = [rel for rel, text in _files() if "PiperAddress." in text]
    assert len(users) >= 8, users
    for rel in users:
        if rel == "web/static/js/safe-address.js":
            continue
        for page in loaders.get(rel, [rel]):
            html = (ROOT / page).read_text("utf-8")
            if "layouts/app_shell.html" in html:
                continue
            assert "/static/js/safe-address.js" in html, f"{page} uses PiperAddress ({rel})"
    setup = (ROOT / "templates/setup.html").read_text("utf-8")
    assert setup.index("/static/js/safe-address.js") < setup.index("/static/js/setup.js")


def test_each_includer_of_a_shared_script_is_known():
    """``loaders`` above is by hand. If another page starts loading one of these, read it."""
    templates = {rel: text for rel, text in _files() if rel.startswith("templates/")}
    assert sorted(r for r, t in templates.items() if "/static/js/setup.js" in t) == [
        "templates/setup.html"
    ]
    assert sorted(r for r, t in templates.items() if "permission-intents.js" in t) == [
        "templates/home.html"
    ]
    assert sorted(r for r, t in templates.items() if "components/history_sidebar.html'" in t) == [
        "templates/home.html"
    ]
