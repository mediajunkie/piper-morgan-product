"""2942: the Learning page's 24-hour card is labelled for what it counts.

LAYER: a real ``template.render()`` of learning-dashboard.html. The card counts patterns whose
``created_at`` falls in the last 24 hours, so "Recent (24h)" read as "used recently" and a page
with eleven patterns in daily use showed 0. CXO's word: "New patterns (24h)". The element id and
the filter are unchanged. CXO reads the served page.
"""

from __future__ import annotations

from jinja2 import Environment, FileSystemLoader


def _render() -> str:
    env = Environment(loader=FileSystemLoader("templates"))
    return env.get_template("learning-dashboard.html").render(request=None, user={"username": "t"})


def test_card_says_new_patterns_and_not_recent():
    html = _render()
    assert html.count('<div class="metric-label">New patterns (24h)</div>') == 1
    assert "Recent (24h)" not in html


def test_card_keeps_its_element_and_its_created_at_filter():
    html = _render()
    assert html.count('id="recentPatterns"') == 1
    assert "created_at" in html
