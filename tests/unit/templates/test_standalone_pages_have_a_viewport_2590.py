"""Issue 2590: every standalone page sets the mobile viewport.

Pages that extend the app shell get ``<meta name="viewport">`` from it. A page that writes
its own ``<html>`` (sign-in, password reset, setup) does not, and without the tag a phone
lays the page out at desktop width: xian's sign-in page loaded blank on his phone until he
scrolled down and right (2026-12-09).
"""

from __future__ import annotations

import re
from pathlib import Path

import pytest

TEMPLATES = Path(__file__).resolve().parents[3] / "templates"
VIEWPORT = re.compile(
    r'<meta\s+name="viewport"\s+content="width=device-width,\s*initial-scale=1(\.0)?"\s*/?>'
)


def _standalone_pages() -> list[Path]:
    return sorted(
        p for p in TEMPLATES.rglob("*.html") if re.search(r"<html\b", p.read_text("utf-8"), re.I)
    )


def test_there_are_standalone_pages_to_check():
    names = {p.name for p in _standalone_pages()}
    assert {"login.html", "reset_password.html", "setup.html", "app_shell.html"} <= names


@pytest.mark.parametrize("page", _standalone_pages(), ids=lambda p: str(p.relative_to(TEMPLATES)))
def test_every_standalone_page_sets_the_mobile_viewport(page):
    head = page.read_text("utf-8").split("</head>", 1)[0]
    assert VIEWPORT.search(head), f"{page.name} writes its own <html> but sets no mobile viewport"
