"""Issue 2937: the replay script's own reading (reports, day specs, the comparison).

The replay makes no model call; these tests make none either and replay nothing through
the handler (that is the measurement itself, run against real trees).
"""

from __future__ import annotations

import importlib.util
from datetime import date
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[3]
_spec = importlib.util.spec_from_file_location(
    "due_slot_replay_2937", ROOT / "scripts" / "due_slot_replay_2937.py"
)
replay = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(replay)

REPORT = """# Router ×6 control — t

| phrase | routes (count) | confidence range |
|---|---|---|
| add a to-do to mend the glimmer by friday | `create_todo` ×2 | 0.95–0.95 |

## Samples

| phrase | # | route | conf | args | served | error |
|---|---|---|---|---|---|---|
| add a to-do to mend the glimmer by friday | 1 | `create_todo` | 0.95 | due=Friday; task=mend the glimmer | m |  |
| add a to-do to mend the glimmer by friday | 2 | `create_todo` | 0.95 | task=mend the glimmer by friday | m |  |
| remind me to mend the glimmer | 1 | `create_reminder` | 0.95 |  | m |  |
"""


def test_a_reports_sample_rows_are_read_with_their_arguments(tmp_path):
    path = tmp_path / "r.md"
    path.write_text(REPORT, encoding="utf-8")
    samples = replay.read_report(path)
    assert [(s["sample"], s["route"]) for s in samples] == [
        (1, "create_todo"),
        (2, "create_todo"),
        (1, "create_reminder"),
    ]
    assert samples[0]["args"] == {"due": "Friday", "task": "mend the glimmer"}
    assert samples[1]["args"] == {"task": "mend the glimmer by friday"}
    assert samples[2]["args"] == {}


def test_a_file_with_no_sample_rows_stops_the_run(tmp_path):
    path = tmp_path / "r.md"
    path.write_text("# nothing here\n", encoding="utf-8")
    with pytest.raises(SystemExit, match="no sample rows"):
        replay.read_report(path)


@pytest.mark.parametrize(
    "spec, expected",
    [
        (None, None),
        ("+0", date(2026, 12, 31)),
        ("+1", date(2027, 1, 1)),
        ("wd:fri", date(2027, 1, 1)),
        ("wd:thu", date(2027, 1, 7)),  # the sample's rule: the next one after the run day
        ("onafter:thu", date(2026, 12, 31)),  # CXO's ruling: said on that weekday, today
        ("onafter:fri", date(2027, 1, 1)),
        ("dom:30", date(2027, 1, 30)),
    ],
)
def test_day_specs_are_read_from_the_run_day(spec, expected):
    assert replay.expected_day(spec, date(2026, 12, 31)) == expected


def test_an_unreadable_day_spec_stops_the_run():
    with pytest.raises(SystemExit):
        replay.expected_day("someday", date(2026, 12, 31))


def test_the_sample_rows_this_issue_measures_are_found_by_their_sentence():
    rows = replay.sample_expectations(ROOT)
    assert len({row_id for row_id, _t, _d in rows.values()}) == 28
    assert rows["add a to-do to file the report by friday"] == ("d04", "file the report", "wd:fri")


def _arm(label, stored_by_sample):
    return {
        "label": label,
        "today": "2026-12-31",
        "results": [
            {
                "sentence": "add a to-do to file the report by friday",
                "sample": n,
                "route": "create_todo",
                "report": "r.md",
                "due_argument": "due=Friday",
                "stored": stored,
            }
            for n, stored in stored_by_sample.items()
        ],
    }


def test_the_comparison_counts_a_gained_row_a_wrong_day_and_a_lost_word():
    base = _arm(
        "main",
        {
            1: {"wrote": True, "title": "file the report Friday", "day": None},
            2: {"wrote": True, "title": "file the report Friday", "day": None},
        },
    )
    good = _arm(
        "candidate",
        {
            1: {"wrote": True, "title": "file the report", "day": "2027-01-01"},
            2: {"wrote": True, "title": "file the report", "day": "2027-01-01"},
        },
    )
    text = replay.compare(base, good, ROOT)
    assert "| d04 |" in text and "| 0 of 2 | 2 of 2 | 0 | 0 |" in text
    assert "Wrong days stored on `candidate`: 0 of 2 samples" in text
    assert "Gained: d04." in text

    bad = _arm(
        "candidate",
        {
            1: {"wrote": True, "title": "file", "day": "2027-01-02"},
            2: {"wrote": True, "title": "file the report", "day": "2027-01-01"},
        },
    )
    text = replay.compare(base, bad, ROOT)
    assert "| 0 of 2 | 1 of 2 | 1 | 1 |" in text
    assert "Wrong days stored on `candidate`: 1 of 2 samples" in text
    assert "left the title: 1" in text
