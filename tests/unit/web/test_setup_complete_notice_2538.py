"""Issue 2538, row 3: a setup that finished without adding the saved key says so on the page.

The server has returned ``SETUP_COMPLETE_KEY_NOT_ADDED_LINE`` on a failed copy since the
issue's first landing, and ``setup.js`` went to step 4 without reading it (Arch,
2027-01-01). These pins hold the page side.

LAYER: a real ``template.render()`` of setup.html, and source text of the two scripts.
The script's behaviour in a DOM is pinned in jsdom by
``tests/frontend/unit/setup-complete-notice-2538.test.js``. Neither is a browser run
against a served page; Web reads that, and CXO judges it.
"""

from __future__ import annotations

import re
from pathlib import Path

from jinja2 import Environment, FileSystemLoader

from web.api.routes import setup as setup_routes

REPO_ROOT = Path(__file__).resolve().parents[3]
NOTICE_JS = REPO_ROOT / "web/static/js/setup-complete-notice.js"
SETUP_JS = REPO_ROOT / "web/static/js/setup.js"
FRONTEND_TEST = REPO_ROOT / "tests/frontend/unit/setup-complete-notice-2538.test.js"


def _render() -> str:
    env = Environment(loader=FileSystemLoader(str(REPO_ROOT / "templates")))
    return env.get_template("setup.html").render(asset_v="t")


def _panel(html: str, step: int) -> str:
    start = html.index(f'<div id="step-{step}"')
    nxt = html.find('<div id="step-', start + 1)
    return html[start : nxt if nxt != -1 else len(html)]


def test_step_4_holds_the_notice_empty_and_hidden():
    html = _render()
    assert html.count('id="setup-complete-notice"') == 1
    panel = _panel(html, 4)
    tag = re.search(r'<p id="setup-complete-notice"[^>]*>(.*?)</p>', panel, re.S)
    assert tag is not None, "the notice is not inside step 4"
    assert tag.group(1) == ""
    assert " hidden" in tag.group(0) and 'role="status"' in tag.group(0)
    # Where the person lands: before the project list and the form.
    assert panel.index('id="setup-complete-notice"') < panel.index('id="setup-projects-list"')


def test_neither_success_line_is_written_into_the_template():
    html = _render()
    assert setup_routes.SETUP_COMPLETE_LINE not in html
    assert setup_routes.SETUP_COMPLETE_KEY_NOT_ADDED_LINE not in html


def test_the_notice_script_is_served_once_before_setup_js():
    html = _render()
    assert html.count("/static/js/setup-complete-notice.js") == 1
    assert html.index("/static/js/setup-complete-notice.js") < html.index("/static/js/setup.js?")


def test_the_scripts_plain_line_is_the_servers_own():
    src = NOTICE_JS.read_text(encoding="utf-8")
    found = re.search(r'const SETUP_COMPLETE_LINE = "([^"]*)";', src)
    assert found is not None
    assert found.group(1) == setup_routes.SETUP_COMPLETE_LINE
    assert setup_routes.SETUP_COMPLETE_KEY_NOT_ADDED_LINE != setup_routes.SETUP_COMPLETE_LINE


def test_the_script_writes_text_and_never_markup():
    src = NOTICE_JS.read_text(encoding="utf-8")
    assert "el.textContent = line;" in src
    assert "innerHTML" not in src and "insertAdjacentHTML" not in src


def test_setup_js_hands_the_reply_line_to_the_notice_before_step_4():
    src = SETUP_JS.read_text(encoding="utf-8")
    assert src.count("showSetupCompleteNotice(data.message)") == 1
    start = src.index("async function completeSetup()")
    body = src[start : src.index("// Check initial setup status", start)]
    assert body.index("showSetupCompleteNotice(data.message)") < body.index("showStep(4)")


def test_the_jsdom_test_drives_the_servers_failed_copy_line():
    """The frontend test types the failed-copy line; it must be the constant's text."""
    src = FRONTEND_TEST.read_text(encoding="utf-8")
    joined = "".join(re.findall(r'"([^"]*)" \+\n\s*\'([^\']*)\'', src)[0])
    assert joined == setup_routes.SETUP_COMPLETE_KEY_NOT_ADDED_LINE
