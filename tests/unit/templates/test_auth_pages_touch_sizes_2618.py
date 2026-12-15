"""Issue 2618: on a phone, the sign-in, reset and setup pages' controls are big enough to touch.

CXO's mobile bar, rule 4 (``docs/internal/design/mobile-bar-cxo-2026-12-09.md``): fields and
buttons at least 44 px tall, a field's text at least 16 px so the phone does not zoom in on
focus. Web measured 34 px fields, a 32 px button and 16 px links on beta (mail 01M9H62P2K).

LAYER: stylesheet and template source. Nothing here lays a page out, so no test in this file
measures a pixel. The measured heights at 390 px come from a browser run (on the issue), and
the phone check is xian's.
"""

from __future__ import annotations

import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[3]
AUTH_CSS = ROOT / "web" / "static" / "css" / "auth.css"
PAGES = ["login.html", "reset_password.html", "setup.html"]


def _touch_block() -> str:
    css = AUTH_CSS.read_text("utf-8")
    start = css.index("@media (max-width: 768px), (pointer: coarse) {")
    return css[start:]


def _rule(block: str, selector: str) -> str:
    match = re.search(re.escape(selector) + r"\s*\{([^}]*)\}", block)
    assert match, selector
    return match.group(1)


def test_fields_are_44px_tall_with_16px_text():
    block = _touch_block()
    rule = _rule(block, '.auth-container input:not([type="hidden"]),\n    .auth-container select')
    assert "min-height: 44px;" in rule
    # Issue 2627: no !important. It was there only because setup.html set 14px on two
    # fields in a style attribute; they take a class now (pinned below).
    assert "font-size: 16px;" in rule
    assert "!important" not in rule
    assert "box-sizing: border-box;" in rule  # the 44 includes padding and border


def test_buttons_are_44px_tall():
    rule = _rule(_touch_block(), ".auth-container button,\n    .auth-container .auth-button")
    assert "min-height: 44px;" in rule


def test_links_under_the_form_have_a_44px_tap_area():
    rule = _rule(_touch_block(), ".auth-footer a")
    assert "min-height: 44px;" in rule
    assert "display: inline-flex;" in rule  # min-height does nothing on a plain inline link


def test_the_rules_reach_a_phone_and_any_touch_screen():
    """Width alone would miss a tablet held sideways; the pointer alone would miss a narrow
    window measured with a mouse, which is how the seat browser measures."""
    assert "@media (max-width: 768px), (pointer: coarse) {" in AUTH_CSS.read_text("utf-8")


@pytest.mark.parametrize("page", PAGES)
def test_each_page_loads_the_stylesheet_and_wraps_its_form_in_the_container(page):
    html = (ROOT / "templates" / page).read_text("utf-8")
    assert '<link rel="stylesheet" href="/static/css/auth.css' in html
    assert 'class="auth-container"' in html


@pytest.mark.parametrize("page", PAGES)
def test_no_page_rule_caps_a_control_below_the_touch_size(page):
    """A page's own ``<style>`` comes after the stylesheet. A fixed ``height`` or a
    ``max-height`` there would win over ``min-height`` in layout, so none may exist on a
    field or button. (``min-height: 100vh`` on the body is the only height these pages set.)"""
    html = (ROOT / "templates" / page).read_text("utf-8")
    styles = "".join(re.findall(r"<style>(.*?)</style>", html, re.S))
    heights = re.findall(r"(?<![-\w])(?:max-)?height:\s*[^;]+;", styles)
    assert heights == [], heights
    inline = re.findall(r'style="[^"]*(?<![-\w])(?:max-)?height:[^"]*"', html)
    assert inline == [], inline


def test_no_field_on_these_pages_sets_small_text_in_a_style_attribute_2627():
    """A style attribute outranks every selector, so the touch block's 16px cannot
    reach a field that sets a smaller size there (it took !important before). A field
    takes a size under 16px from a class, never from a style attribute. The provider
    select on the setup page sets 1rem in a style attribute, which is not smaller."""
    for page in PAGES:
        html = (ROOT / "templates" / page).read_text("utf-8")
        tags = re.findall(r"<(?:input|select|textarea)\b[^>]*>", html)
        assert tags, page
        for tag in tags:
            size = re.search(r'style="[^"]*font-size:\s*([^;"]+)', tag)
            if not size:
                continue
            value = size.group(1).strip()
            px = re.fullmatch(r"(\d+(?:\.\d+)?)px", value)
            rem = re.fullmatch(r"(\d+(?:\.\d+)?)rem", value)
            assert px or rem, (page, tag)  # a unit this test cannot compare: read it
            assert (float(px.group(1)) >= 16) if px else (float(rem.group(1)) >= 1), (page, tag)


def test_the_two_setup_project_fields_take_a_class_2627():
    html = (ROOT / "templates" / "setup.html").read_text("utf-8")
    for field in ("setup-project-name", "setup-github-repo"):
        tag = re.search(r'<input\b[^>]*id="' + field + r'"[^>]*>', html)
        assert tag, field
        assert 'class="setup-project-input"' in tag.group(0)
        assert "style=" not in tag.group(0)
    # its rule is less specific than the touch block's, so 16px wins on a phone
    assert ".slack-config-section .setup-project-input {" in html
