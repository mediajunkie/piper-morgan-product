"""2944: the Learning page says plainly that nothing counts whether a pattern worked.

No handled chat turn records an outcome (Lead's trace on the issue), and the page has no
control to rate a pattern. CXO's words (2027-01-01): the two cards read "Not counted"
where they read "No ratings yet", and one line under the four cards says what is true.
The labels, the element ids and the 24-hour filter are unchanged.

LAYER: a real ``template.render()`` of learning-dashboard.html. The values the page's
script writes into the two cards are pinned in Node by
``test_learning_page_rate_and_export_2602_2620.py``. Web reads the served page; CXO judges.
"""

from __future__ import annotations

import re

from jinja2 import Environment, FileSystemLoader

LINE = "Piper doesn't count whether a pattern worked, and nothing on this page lets you rate one."


def _render() -> str:
    env = Environment(loader=FileSystemLoader("templates"))
    return env.get_template("learning-dashboard.html").render(request=None, user={"username": "t"})


def test_the_line_is_on_the_page_once_in_cxos_words():
    html = _render()
    assert html.count(LINE) == 1
    assert html.count('id="metricsNotCountedNote"') == 1


def test_the_line_sits_in_the_metrics_card_under_the_four_cards():
    html = _render()
    card_start = html.index("Learning Metrics")
    next_card = html.index("Pattern Distribution Card")
    card = html[card_start:next_card]
    assert LINE in card
    assert card.index('id="recentPatterns"') < card.index(LINE)
    assert len(re.findall(r'<div class="metric">', card)) == 4


def test_the_cards_say_not_counted_and_no_longer_no_ratings_yet():
    html = _render()
    assert html.count("'Not counted'") == 2
    assert "No ratings yet" not in html


def test_the_page_script_does_not_read_the_outcome_counts():
    """Arch's condition: the two values are a literal, not a fallback for zero counts."""
    html = _render()
    assert "success_count" not in html and "failure_count" not in html
    assert "getElementById('successRate').textContent = 'Not counted';" in html
    assert "getElementById('avgConfidence').textContent = 'Not counted';" in html


def test_labels_ids_and_the_filter_are_unchanged():
    html = _render()
    for label in ("Total Patterns", "Success Rate", "Avg Confidence", "New patterns (24h)"):
        assert html.count(f'<div class="metric-label">{label}</div>') == 1
    for element in ("totalPatterns", "successRate", "avgConfidence", "recentPatterns"):
        assert html.count(f'id="{element}"') == 1
    assert "created > oneDayAgo" in html
