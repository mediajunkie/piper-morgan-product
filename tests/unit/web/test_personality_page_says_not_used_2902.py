"""Issue 2902: the Personality page says its settings are saved and not used yet.

The page opened with "Customize how Piper responds", and none of its four settings
changes a reply (issue 1735). CXO's words (mail 01MB27AEVQ, on the issue): one opening
line, one line under each of the four descriptions, and the warmth tooltip's three
sample sentences removed. Copy only: no control is removed and saving is unchanged.

LAYER: the real app through a TestClient with a real signed token, so the assertions
are on the HTML the route returns (the template rendered by the route, not a 200, and
not the template file's text). The one stub is the startup wiring for templates, built
the same way startup builds it. NOT COVERED: the page in a browser, where the script
runs; whether a setting changes a reply (none does, by the store's own docstring).
"""

import html
import re
import uuid
from pathlib import Path

import pytest
from fastapi.templating import Jinja2Templates
from fastapi.testclient import TestClient

from services.auth.container import AuthContainer
from web.app import app

PAGE = "/personality-preferences"
OPENING = "These settings are saved to your account. Piper does not use them in its replies yet."
NOT_USED = "Saved, but not used in replies yet."
WARMTH_SAMPLES = (
    "Task completed successfully.",
    "Perfect! Your task is complete and ready for the next step.",
    "Fantastic! Everything's done and looking great",
)


@pytest.fixture(scope="module")
def page_text():
    if getattr(app.state, "templates", None) is None:
        root = Path(__file__).resolve().parents[3]
        app.state.templates = Jinja2Templates(directory=str(root / "templates"))
    client = TestClient(app, follow_redirects=False)
    token = AuthContainer.get_jwt_service().generate_access_token(
        user_id=uuid.uuid4(), user_email="u2902@example.com", scopes=["user"]
    )
    client.cookies.set("auth_token", token)
    try:
        reply = client.get(PAGE)
    finally:
        client.cookies.delete("auth_token")
    assert reply.status_code == 200
    return reply.text


def _words(markup: str) -> str:
    """The markup with tags removed, entities decoded and whitespace joined."""
    return " ".join(html.unescape(re.sub(r"<[^>]+>", " ", markup)).split())


def _body_without_script(markup: str) -> str:
    body = markup.split("<body", 1)[1]
    return re.sub(r"<script\b.*?</script>", " ", body, flags=re.S)


def test_the_page_opens_by_saying_the_settings_are_not_used_yet(page_text):
    words = _words(_body_without_script(page_text))
    assert OPENING in words
    assert "Customize how Piper responds" not in words


def test_each_of_the_three_settings_says_it_is_not_used_yet(page_text):
    """Was four. Issue 2905 retired the confidence display control (xian's removal yes)."""
    body = _body_without_script(page_text)
    assert _words(body).count(NOT_USED) == 3
    # One under each description, and nowhere else.
    for block in re.findall(
        r'<div class="preference-description">(.*?)</div>\s*</div>', body, re.S
    ):
        assert _words(block).count(NOT_USED) == 1
    assert len(re.findall(r'<div class="preference-description">', body)) == 3


def test_the_warmth_title_no_longer_carries_sample_replies(page_text):
    body = _body_without_script(page_text)
    title = body.split("Warmth Level", 1)[1].split('<div class="preference-description">', 1)[0]
    for sample in WARMTH_SAMPLES:
        assert sample not in html.unescape(title)
    assert "help-tooltip" not in title


def test_the_live_preview_and_its_sample_replies_are_gone(page_text):
    """CXO (mail 01MB2JV8X57ZKCPZDPN3ZTJFJP): nine sample replies that move with a
    slider are a promise the product does not keep. Checked on the whole response,
    script included, since the script wrote them."""
    assert "Live Preview" not in page_text
    assert "preview" not in page_text.lower()
    for sample in WARMTH_SAMPLES + (
        "Great question! I've dug into this",
        "Analysis complete. Results available.",
        "Oops, hit a small bump",
        "Error encountered. Retrying with alternative method.",
    ):
        assert sample not in html.unescape(page_text)


def test_no_confidence_number_and_no_confidence_tooltip(page_text):
    """No confidence number may appear anywhere until issue 2907 reports."""
    body = _body_without_script(page_text)
    assert "87%" not in body and "% confident" not in body
    # Issue 2905: the control itself is retired, so no confidence wording is on the page.
    assert "Confidence Display Style" not in body
    assert "shows confidence" not in body


def test_the_two_remaining_tooltips_open_by_saying_not_used_yet(page_text):
    words = _words(_body_without_script(page_text))
    opening = "Not used in replies yet. This is what the choices are meant to do:"
    assert words.count(opening) == 2
    assert opening + " High: Every response includes suggested next steps." in words
    assert opening + " Detailed: Full technical explanations" in words
    body = _body_without_script(page_text)
    assert body.count('class="help-tooltip"') == 2


def test_only_the_confidence_control_was_removed_2905(page_text):
    """Was ``test_no_control_was_removed``. Issue 2905 retires the confidence display
    control; the other three and the form stay."""
    assert 'id="confidence-group"' not in page_text
    assert 'name="confidence"' not in page_text
    for control in (
        'id="warmth-slider"',
        'id="action-group"',
        'id="technical-group"',
        'id="preferences-form"',
    ):
        assert control in page_text
