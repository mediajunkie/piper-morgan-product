"""2623: the privacy settings page's Export bullet names the pages by the labels a person sees.

LAYER: a real ``template.render()`` of privacy-settings.html through the shell, plus a text sweep
of templates/. The rail says "Documents" and "Learning" (templates/components/nav_rail.html); the
bullet used to send people to "the Files page" and "the learning dashboard", which the rail never
shows.
"""

from __future__ import annotations

import re

from jinja2 import Environment, FileSystemLoader

_USER = {"username": "t", "user_id": "u1", "is_admin": False}


def _render() -> str:
    env = Environment(loader=FileSystemLoader("templates"), autoescape=True)
    return env.get_template("privacy-settings.html").render(trust_stage=1, user=_USER)


def _export_bullet(html: str) -> str:
    m = re.search(r"<li><strong>Export\.</strong>(.*?)</li>", html, flags=re.S)
    assert m, "the Export bullet is missing"
    return m.group(1)


def test_export_bullet_names_documents_and_learning():
    bullet = _export_bullet(_render())
    assert '<a href="/files">Documents page</a>' in bullet
    assert '<a href="/learning">Learning page</a>' in bullet


def test_no_template_sends_people_to_a_files_page_or_learning_dashboard():
    from pathlib import Path

    hits = [
        str(p)
        for p in Path("templates").rglob("*.html")
        if re.search(r"files page|learning dashboard", p.read_text(), flags=re.I)
    ]
    assert not hits, hits
