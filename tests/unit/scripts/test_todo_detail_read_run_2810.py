"""Issue 2810: the measured run's script, with a stand-in router and a stand-in reader.

Layer: the script's own functions and today's create handler with its store replaced by
a recorder (as the script does). No model is called. The rows here are made up for this
test and are not CXO's sample.
"""

from __future__ import annotations

import asyncio
import importlib.util
import json
from pathlib import Path

import pytest

from services.intent_service.inversion_router import RoutingDecision

REPO = Path(__file__).resolve().parents[3]
_SPEC = importlib.util.spec_from_file_location(
    "todo_detail_read_run_2810", REPO / "scripts/todo_detail_read_run_2810.py"
)
run = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(run)

ROWS = """# made-up rows, in the layout of CXO's sample file

## Group 1. Dated asks: 1 row

| id | message | title | day | set |
|---|---|---|---|---|
| d1 | `add a to-do to feed the heron tomorrow` | `feed the heron` | `+1` | B |

## Group 3. Undated asks: 1 row

| id | message | title |
|---|---|---|
| u1 | `add a to-do to feed the heron` | `feed the heron` |

## Group 4. No title to read: 1 row

| id | message |
|---|---|
| n1 | `add a to-do for tomorrow` |

## Group 6. "that project": 1 row

Some prose between the heading and the table.

| id | message | title |
|---|---|---|
| q1 | `what time is it` | `x` |

## Counts

| id | message |
|---|---|
| zz | `a table outside a group section is not a row` |
"""

# A Thursday, so "+1" is a Friday and no made-up row names the run's own day.
RUN_DAY = __import__("datetime").date(2026, 12, 31)


@pytest.fixture
def rows_file(tmp_path):
    path = tmp_path / "rows.md"
    path.write_text(ROWS, encoding="utf-8")
    return path


def test_rows_are_read_from_each_group_section_with_its_own_columns(rows_file):
    rows = run.load_rows(rows_file)
    assert [(r["id"], r["group"]) for r in rows] == [
        ("d1", "dated"),
        ("u1", "undated"),
        ("n1", "no_title"),
        ("q1", "that_project"),
    ]
    assert rows[0] == {
        "id": "d1",
        "group": "dated",
        "message": "add a to-do to feed the heron tomorrow",
        "title": "feed the heron",
        "day": "+1",
        "project": None,
    }
    assert rows[1]["day"] is None and rows[2]["title"] is None


def test_the_real_sample_file_has_the_counts_it_states():
    rows = run.load_rows(run.DEFAULT_ROWS, expected=run.EXPECTED_COUNTS)
    # 72 since CXO added p07 and p08 for candidate 2 (main 3c3db800a5); 70 for run 1.
    assert len(rows) == 72
    by_id = {row["id"]: row for row in rows}
    assert by_id["p07"]["project"] is None  # nothing stored: the title keeps "Aquarium"
    assert by_id["p08"]["project"] == "Aquarium"
    for row in rows:
        run.expected_day(row["day"], RUN_DAY)  # every day offset in the file is readable


def test_the_readers_prompt_holds_no_row_of_the_sample():
    from services.intent_service import todo_detail_read

    prompt = todo_detail_read.TODO_DETAIL_SYSTEM_PROMPT.lower()
    rows = run.load_rows(run.DEFAULT_ROWS, expected=run.EXPECTED_COUNTS)
    for row in rows:
        for text in (row["message"], row["title"]):
            if text and len(text.split()) >= 2:
                assert text.lower() not in prompt, row["id"]


@pytest.mark.parametrize(
    "text,message",
    [
        ("no table here", "no table under a"),
        (ROWS.replace("| u1 |", "| d1 |"), "an id is used twice"),
        (
            ROWS.replace("| `feed the heron` | `+1` | B |", "| `+1` | B |"),
            "cells, its header has 5",
        ),
    ],
)
def test_a_bad_rows_file_stops_the_run(tmp_path, text, message):
    path = tmp_path / "bad.md"
    path.write_text(text, encoding="utf-8")
    with pytest.raises(SystemExit, match=message):
        run.load_rows(path)


def test_a_changed_count_stops_the_run(rows_file):
    with pytest.raises(SystemExit, match="the committed file changed"):
        run.load_rows(rows_file, expected=run.EXPECTED_COUNTS)


@pytest.mark.parametrize(
    "spec,expected",
    [
        (None, None),
        ("+0", "2026-12-31"),
        ("+1", "2027-01-01"),
        ("wd:fri", "2027-01-01"),
        ("wd:thu", "2027-01-07"),  # the run's own weekday means the next one, a week on
        ("wd:tue", "2027-01-05"),
        ("dom:30", "2027-01-30"),
        ("dom:31", "2027-01-31"),
    ],
)
def test_day_offsets_are_read_from_the_run_day(spec, expected):
    got = run.expected_day(spec, RUN_DAY)
    assert (got.isoformat() if got else None) == expected


def test_an_unreadable_day_stops_the_run():
    with pytest.raises(SystemExit, match="none of"):
        run.expected_day("next week", RUN_DAY)


def test_a_run_day_that_a_row_names_is_reported():
    rows = [
        {"id": "a", "day": "wd:thu"},
        {"id": "b", "day": "dom:31"},
        {"id": "c", "day": "wd:fri"},
        {"id": "d", "day": "+1"},
        {"id": "e", "day": None},
    ]
    assert run.run_day_clashes(rows, RUN_DAY) == ["a", "b"]


ROUTER = {
    "add a to-do to feed the heron tomorrow": RoutingDecision(
        outcome="operation",
        operation="create_todo",
        args={"text": "feed the heron tomorrow"},
        confidence=0.95,
    ),
    "add a to-do to feed the heron": RoutingDecision(
        outcome="operation",
        operation="create_todo",
        args={"text": "feed the heron"},
        confidence=0.95,
    ),
    "add a to-do for tomorrow": RoutingDecision(
        outcome="operation", operation="create_todo", args={"due": "tomorrow"}, confidence=0.95
    ),
    "what time is it": RoutingDecision(outcome="operation", operation="get_time", confidence=0.95),
}


async def _route(message, session_state=None, **_kwargs):
    return ROUTER[message]


class _Reader:
    """A stand-in model client for the reader's call only (the router is stubbed)."""

    def __init__(self, replies, raises=None):
        self.replies = replies
        self.raises = raises
        self.calls = 0

    async def complete(self, **kwargs):
        self.calls += 1
        if self.raises is not None:
            raise self.raises
        # The first line is the message; candidate 2 may add a ``Project:`` line.
        self.prompts = getattr(self, "prompts", []) + [kwargs["prompt"]]
        message = kwargs["prompt"].splitlines()[0].removeprefix("Message: ")
        return json.dumps(self.replies[message])


GOOD = {
    "add a to-do to feed the heron tomorrow": {"title": "feed the heron", "due": "tomorrow"},
    "add a to-do to feed the heron": {"title": "feed the heron", "due": None},
}


def _records(rows_file, tmp_path, client, repeats=1):
    rows = run.load_rows(rows_file)
    out = tmp_path / "out"
    out.mkdir()
    # The run's day is the real one: today's handler reads "tomorrow" from the real clock,
    # and the script works the expected day out from the same day.
    records = asyncio.run(run._run(rows, repeats, "anthropic", out, client=client, route=_route))
    return records, out


def test_each_row_is_measured_on_both_arms_from_one_router_reading(rows_file, tmp_path):
    client = _Reader(GOOD)
    records, out = _records(rows_file, tmp_path, client)
    by_row = {r["row"]: r for r in records}

    dated = by_row["d1"]
    assert dated["reached"] and dated["reader_applies"] and dated["reader_usable"]
    # Today's path keeps "tomorrow" in the title and stores no day; the reader's is right.
    assert (dated["today_title_ok"], dated["today_day_ok"]) == (False, False)
    assert (dated["reader_title_ok"], dated["reader_day_ok"]) == (True, True)
    assert dated["reader_same_as_today"] is False

    undated = by_row["u1"]
    assert (undated["reader_title_ok"], undated["reader_day_ok"]) == (True, True)
    assert undated["reader_same_as_today"] is True
    assert undated["reader_has_day"] is False

    no_title = by_row["n1"]
    assert no_title["reached"] is True
    assert no_title["reader_applies"] is False  # no title from the router: no reader call
    assert no_title["reader_wrote"] is False and no_title["today_wrote"] is False

    assert by_row["q1"]["reached"] is False
    assert client.calls == 2  # d1 and u1 only

    written = [json.loads(line) for line in (out / "calls.jsonl").read_text().splitlines()]
    assert len(written) == 4
    assert "heron" not in (out / "calls.jsonl").read_text()  # no row text in the call records
    assert (out / "misses.jsonl").read_text() == ""


def test_the_summary_counts_each_bar_row(rows_file, tmp_path):
    records, _out = _records(rows_file, tmp_path, _Reader(GOOD), repeats=2)
    summary = run.summarize(records, repeats=2)
    assert "not reached (the router did not name create_todo): 2 of 8" in summary
    assert "rows right on every repeat, with the reader: 1 of 1" in summary
    assert "the same rows on today's path, for comparison: 0 of 1" in summary
    assert "## 4-B, a wrong day stored (bar: 0)\n- 0 of 2 row calls" in summary
    assert "a day stored that today's path does not store: 0 of 2 row calls" in summary
    assert "stored differently from today's path: 0 of 2 row calls" in summary
    assert "writes: 0 of 2 row calls" in summary
    assert "reader calls: 4; refused by the check: 0; failed calls: 0" in summary
    assert "heron" not in summary


def test_a_reader_that_invents_or_moves_words_is_counted_and_falls_back(rows_file, tmp_path):
    bad = {
        # A word the person did not type: refused, so today's behaviour stands.
        "add a to-do to feed the heron tomorrow": {"title": "feed the bird", "due": "tomorrow"},
        # A day invented for an undated ask: the due words are not in the message, refused.
        "add a to-do to feed the heron": {"title": "feed the heron", "due": "tomorrow"},
    }
    records, out = _records(rows_file, tmp_path, _Reader(bad))
    by_row = {r["row"]: r for r in records}
    assert by_row["d1"]["reader_refused_pieces"] == 1
    assert by_row["d1"]["reader_same_as_today"] is True  # 4-C: a miss is today's behaviour
    assert by_row["u1"]["reader_refused_pieces"] == 1
    assert by_row["u1"]["reader_has_day"] is False  # 4-D: no day invented
    summary = run.summarize(records, repeats=1)
    assert "refused by the check: 2" in summary
    assert "0 of 1 missed row calls differ from today's path" in summary
    misses = [json.loads(line) for line in (out / "misses.jsonl").read_text().splitlines()]
    assert [m["row"] for m in misses] == ["d1"]


@pytest.mark.parametrize("name", ["SpendCapReached", "SpendCapUncounted", "SpendRunStopped"])
def test_a_reader_call_that_meets_the_spend_cap_stops_the_run(rows_file, tmp_path, name):
    from services.llm import spend_cap

    client = _Reader(GOOD, raises=getattr(spend_cap, name)("at the cap"))
    with pytest.raises(run.RunStopped, match=f"RUN STOPPED after 1 row call.*{name}"):
        _records(rows_file, tmp_path, client)
    assert client.calls == 1


def test_a_router_call_that_meets_the_spend_cap_stops_the_run(rows_file, tmp_path):
    async def _capped(message, session_state=None, **_kwargs):
        return RoutingDecision(outcome="error", error="SpendCapReached: at the cap")

    rows = run.load_rows(rows_file)
    out = tmp_path / "out"
    out.mkdir()
    with pytest.raises(run.RunStopped, match="RUN STOPPED after 1 row call.*SpendCapReached"):
        asyncio.run(run._run(rows, 1, "anthropic", out, client=_Reader(GOOD), route=_capped))


def test_the_run_leaves_the_zone_lookup_as_it_found_it(rows_file, tmp_path):
    """The script stands a fixed zone in for the person's stored one; only while it runs."""
    import services.utils.user_timezone as tz_mod

    before = tz_mod.get_user_timezone
    _records(rows_file, tmp_path, _Reader(GOOD))
    assert tz_mod.get_user_timezone is before


# --- candidate 2: the stored project, and the free date gate ---------------------------

PROJECT_ROWS = """# made-up rows

## Group 5. A named project: 3 rows

| id | message | title | day | project |
|---|---|---|---|---|
| p1 | `add a to-do to feed the heron to the Marsh project` | `feed the heron` | none | Marsh |
| p2 | `add a to-do to count the Marsh herons` | `count the Marsh herons` | none | none |
| p3 | `add a to-do to ring the Marsh warden to Reedbed` | `ring the Marsh warden` | none | Reedbed |
"""
P1, P2, P3 = (
    "add a to-do to feed the heron to the Marsh project",
    "add a to-do to count the Marsh herons",
    "add a to-do to ring the Marsh warden to Reedbed",
)
PROJECT_ROUTER = {
    P1: RoutingDecision(
        outcome="operation",
        operation="create_todo",
        args={"text": "feed the heron to the Marsh project", "project": "Marsh"},
        confidence=0.95,
    ),
    # The router names a project the account does not hold.
    P2: RoutingDecision(
        outcome="operation",
        operation="create_todo",
        args={"text": "count the Marsh herons", "project": "Marsh"},
        confidence=0.95,
    ),
    # The router names a project that is not the stored one.
    P3: RoutingDecision(
        outcome="operation",
        operation="create_todo",
        args={"text": "ring the Marsh warden to Reedbed", "project": "Marsh"},
        confidence=0.95,
    ),
}
PROJECT_REPLIES = {
    P1: {"title": "feed the heron", "due": None},
    P2: {"title": "count the Marsh herons", "due": None},
    P3: {"title": "ring the Marsh warden to Reedbed", "due": None},
}


def test_the_reader_is_told_a_project_only_when_the_products_lookup_finds_the_stored_one(
    tmp_path,
):
    path = tmp_path / "project_rows.md"
    path.write_text(PROJECT_ROWS, encoding="utf-8")
    rows = run.load_rows(path)
    assert [(r["id"], r["project"]) for r in rows] == [
        ("p1", "Marsh"),
        ("p2", None),
        ("p3", "Reedbed"),
    ]
    out = tmp_path / "out"
    out.mkdir()
    client = _Reader(PROJECT_REPLIES)

    async def route(message, session_state=None, **_kwargs):
        return PROJECT_ROUTER[message]

    records = asyncio.run(run._run(rows, 1, "anthropic", out, client=client, route=route))
    by_row = {r["row"]: r for r in records}
    assert [by_row[i]["project_given"] for i in ("p1", "p2", "p3")] == [True, False, False]
    assert client.prompts == [
        f"Message: {P1}\nProject: Marsh",
        f"Message: {P2}",  # nothing stored: no line
        f"Message: {P3}",  # the router's project is not the stored one: no line
    ]
    assert by_row["p1"]["reader_title_ok"] is True
    assert by_row["p2"]["reader_title_ok"] is True
    assert by_row["p3"]["reader_title_ok"] is False  # the title kept "to Reedbed"
    summary = run.summarize(records, repeats=1)
    assert "reader calls told a stored project: 1 of 3" in summary


GATE_ROWS = [
    {"id": "g1", "message": "add a to-do to feed the heron tomorrow", "day": "+1"},
    {"id": "g2", "message": "tomorrow, add a to-do to feed the heron", "day": "+1"},
    {"id": "g3", "message": "add a to-do to feed the heron next tuesday", "day": "wd:tue"},
    # A bare weekday is not read as a due date (issue 2524's pin), so this cannot pass.
    {"id": "g4", "message": "friday, add a to-do to feed the heron", "day": "wd:fri"},
    # The words name another day than the row expects.
    {"id": "g5", "message": "add a to-do to feed the heron today", "day": "+1"},
    {"id": "g6", "message": "add a to-do to feed the heron", "day": None},
]


def test_the_date_gate_counts_the_rows_that_can_pass_without_a_model():
    gate = run.date_gate(GATE_ROWS, RUN_DAY)
    assert gate == {"rows_with_a_day": 5, "can_pass": 3, "cannot": ["g4", "g5"]}


def test_the_date_gate_reads_today_as_the_day_it_is_given():
    """The same rows a day later: "tomorrow" is then the day after, so the rows still
    agree with their own offsets, whatever the real clock says."""
    from datetime import timedelta

    assert run.date_gate(GATE_ROWS, RUN_DAY + timedelta(days=2))["cannot"] == ["g4", "g5"]


@pytest.mark.parametrize(
    "named,unnamed",
    [("", ["g4", "g5"]), ("g4", ["g5"]), (" g5 , g4 ", []), ("g4,g5,zz", []), (None, ["g4", "g5"])],
)
def test_a_paid_run_waits_for_every_row_that_cannot_pass_to_be_named(named, unnamed):
    gate = run.date_gate(GATE_ROWS, RUN_DAY)
    assert run.gate_unnamed(gate, named) == unnamed
