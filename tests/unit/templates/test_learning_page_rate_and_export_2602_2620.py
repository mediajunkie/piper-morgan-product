"""2602 and 2620: the Learning page's success rate and its export, run in the page's own script.

LAYER: the rendered template's inline script, run by Node against a minimal fake DOM and a
stubbed ``fetch``. Not a browser: layout, the toast component and the real download are not
exercised. Web's served click is the layer above this.

- 2602, then 2944: the rate and Avg Confidence both read "Not counted", whatever success or
  failure counts the patterns hold ("No ratings yet" for zero counts and the real figures
  otherwise, until 2944).
- 2620: a non-200 export answer shows CXO's line through showError and hands over no file and no
  success; a 200 answer downloads the file and says so.
"""

from __future__ import annotations

import json
import re
import shutil
import subprocess

import pytest
from jinja2 import Environment, FileSystemLoader

NODE = shutil.which("node")
pytestmark = pytest.mark.skipif(NODE is None, reason="needs node to run the page script")

EXPORT_FAILED = "I couldn't export your data. Try again in a moment."

HARNESS = r"""
const els = {};
function el(id) {
  if (!els[id]) {
    els[id] = { id, textContent: '', className: '', disabled: false, innerHTML: '', style: {},
      value: '', checked: false,
      classList: { _s: new Set(), add(c) { this._s.add(c); }, remove(c) { this._s.delete(c); },
                   contains(c) { return this._s.has(c); } },
      addEventListener() {}, appendChild() {}, querySelector() { return null; },
      querySelectorAll() { return []; }, setAttribute() {}, getAttribute() { return null; } };
  }
  return els[id];
}
const clicks = [];
global.document = {
  getElementById: el, addEventListener() {}, querySelector() { return null; },
  querySelectorAll() { return []; },
  createElement(tag) { const a = el('created-' + tag); a.click = () => clicks.push(a.download); return a; },
  body: { appendChild() {}, removeChild() {} },
};
global.window = { addEventListener() {}, location: { href: '' } };
global.localStorage = { getItem() { return null; }, setItem() {} };
global.Blob = class { constructor(parts) { this.parts = parts; } };
global.URL = { createObjectURL() { return 'blob:x'; }, revokeObjectURL() {} };
global.setTimeout = () => 0;
global.setInterval = () => 0;
global.confirm = () => false;
let nextResponse = null;
global.fetch = async () => nextResponse;
const SCRIPT = %SCRIPT%;
(0, eval)(SCRIPT);
async function run(scenario) {
  if (scenario.fn === 'exportData') {
    nextResponse = { ok: scenario.ok, status: scenario.status, json: async () => scenario.body };
    await exportData();
  } else {
    nextResponse = { ok: true, status: 200, json: async () => ({ patterns: scenario.patterns }) };
    await loadMetrics();
  }
  return {
    clicks: clicks.length,
    error: el('errorMessage').textContent,
    success: el('successMessage').textContent,
    rate: el('successRate').textContent,
    conf: el('avgConfidence').textContent,
  };
}
run(%SCENARIO%).then(r => console.log(JSON.stringify(r)), e => { console.error(e); process.exit(2); });
"""


def _page_script() -> str:
    env = Environment(loader=FileSystemLoader("templates"))
    html = env.get_template("learning-dashboard.html").render(request=None, user={"username": "t"})
    inline = re.findall(r"<script>(.*?)</script>", html, flags=re.S)
    script = next(s for s in inline if "async function exportData" in s)
    # The page's init waits for window load; the harness calls the functions itself.
    return script


def _run(scenario: dict) -> dict:
    src = HARNESS.replace("%SCRIPT%", json.dumps(_page_script())).replace(
        "%SCENARIO%", json.dumps(scenario)
    )
    out = subprocess.run([NODE, "-e", src], capture_output=True, text=True, timeout=30)
    assert out.returncode == 0, out.stderr[-2000:]
    return json.loads(out.stdout.strip().splitlines()[-1])


def _pattern(success: int, failure: int) -> dict:
    return {
        "success_count": success,
        "failure_count": failure,
        "confidence": 0.5,
        "created_at": "2026-12-01T00:00:00Z",
        "pattern_type": "query_pattern",
    }


def test_no_ratings_reads_not_counted_not_zero_percent():
    """2944 (CXO, 2027-01-01): the words were "No ratings yet" (2602). They suggested a
    person could rate a pattern; nothing lets them, so the cards read "Not counted"."""
    r = _run({"fn": "loadMetrics", "patterns": [_pattern(0, 0) for _ in range(10)]})
    assert r["rate"] == "Not counted"
    # Every unrated pattern holds its starting 0.50, so the average measures nothing either (CXO).
    assert r["conf"] == "Not counted"


@pytest.mark.parametrize(
    "patterns",
    [
        [_pattern(3, 1), _pattern(0, 0)],  # these two read "75%" and "0.50" until 2944
        [_pattern(0, 2)],  # this one read "0%"
        [_pattern(91, 0)],
    ],
)
def test_stored_counts_never_turn_the_words_into_a_figure(patterns):
    """2944 (Arch's ruling, mail 01MB9BDDQMGZA1X4YDJKZCJM59): "Not counted" is a fixed
    value, not a fallback for zero counts. No handled turn records an outcome today; if
    a later recorder starts to fill the counts, the page must not quietly show a rate a
    person never gave. Until 2944 this file asserted the real figures for these inputs
    ("75%", "0.50", "0%"); those two tests are replaced by this one."""
    r = _run({"fn": "loadMetrics", "patterns": patterns})
    assert r["rate"] == "Not counted"
    assert r["conf"] == "Not counted"


@pytest.mark.parametrize("status", [401, 404, 500, 503])
def test_a_failed_export_says_so_and_hands_over_no_file(status):
    r = _run({"fn": "exportData", "ok": False, "status": status, "body": {"detail": "nope"}})
    assert r["clicks"] == 0
    assert r["error"] == EXPORT_FAILED
    assert r["success"] == ""


def test_a_200_export_downloads_and_says_it_did():
    r = _run({"fn": "exportData", "ok": True, "status": 200, "body": {"patterns": []}})
    assert r["clicks"] == 1
    assert r["success"] == "Data exported successfully"
    assert r["error"] == ""
