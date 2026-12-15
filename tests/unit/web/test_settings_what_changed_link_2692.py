"""Issue 2692: the Settings footer carries one link to the site's "What changed" page.

CXO's ruling (2026-12-15): the link sits on the footer line that holds the version, is
worded "What changed", and opens in the same tab. Layer: the Settings page rendered
through the app (TestClient), then the anchor read out of the returned HTML.
"""

from __future__ import annotations

import re
import uuid
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from services.auth.container import AuthContainer
from web.app import app

REPO = Path(__file__).resolve().parents[3]
ADDRESS = "https://pipermorgan.ai/what-changed/"


@pytest.fixture(scope="module")
def html():
    if getattr(app.state, "templates", None) is None:
        from fastapi.templating import Jinja2Templates

        app.state.templates = Jinja2Templates(directory=str(REPO / "templates"))
    client = TestClient(app, follow_redirects=False)
    token = AuthContainer.get_jwt_service().generate_access_token(
        user_id=uuid.uuid4(), user_email="u2692@example.com", scopes=["user"]
    )
    client.cookies.set("auth_token", token)
    try:
        r = client.get("/settings")
    finally:
        client.cookies.clear()
    assert r.status_code == 200, r.text[:300]
    return r.text


def _footer(html: str) -> str:
    i = html.index('<div class="settings-footer">')
    return html[i : html.index("</div>\n  </div>", i)]


def test_the_footer_line_has_the_link_after_the_version(html):
    footer = _footer(html)
    anchors = re.findall(r"<a\b[^>]*>.*?</a>", footer, flags=re.S)
    assert len(anchors) == 1, anchors
    assert footer.index('id="version-number"') < footer.index(anchors[0])
    assert re.sub(r"<[^>]+>", "", anchors[0]).strip() == "What changed"
    assert f'href="{ADDRESS}"' in anchors[0]


def test_the_link_opens_in_the_same_tab(html):
    anchor = re.search(r"<a\b[^>]*what-changed[^>]*>", _footer(html)).group(0)
    assert "target=" not in anchor


def test_it_is_the_only_link_to_the_page_and_nothing_announces_it(html):
    # CXO: findable, not pushed. One link, in the footer; no banner, badge or alert.
    assert html.count(ADDRESS) == 1
    assert html.count("What changed") == 1
