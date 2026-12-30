"""Issue 2809: the measured run's script reads its rows from the committed bar files.

Layer: the script's own functions, with made-up call records. No model is called.
"""

from __future__ import annotations

import importlib.util
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[3]
_SPEC = importlib.util.spec_from_file_location(
    "reminder_answer_check_run_2809", REPO / "scripts/reminder_answer_check_run_2809.py"
)
run = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(run)


def test_the_rows_are_the_counts_the_bar_files_state():
    rows = run.load_rows()
    assert {group: len(pairs) for group, pairs in rows.items()} == {
        "answer": 38,
        "command": 24,
        "non_answer": 8,
        "grey": 3,
    }
    ids = [row_id for pairs in rows.values() for row_id, _text in pairs]
    assert len(ids) == len(set(ids)) == 73
    answers = dict(rows["answer"])
    assert answers["answer.held.1"] == "call the dentist"
    assert answers["answer.family-8.1"] == "show the team the deck"
    assert dict(rows["command"])["command.1"] == "show my to-dos"
    assert dict(rows["non_answer"])["non_answer.1"] == "yes"


def test_a_changed_bar_file_stops_the_run(monkeypatch, tmp_path):
    changed = tmp_path / "answers.md"
    changed.write_text(
        run.ANSWER_ROWS_FILE.read_text(encoding="utf-8").replace("`groceries`; ", ""),
        encoding="utf-8",
    )
    monkeypatch.setattr(run, "ANSWER_ROWS_FILE", changed)
    with pytest.raises(SystemExit, match="answer has 37 rows"):
        run.load_rows()


def test_the_plan_counts_every_row_times_the_repeats():
    plan = run.planned(run.load_rows(), repeats=6)
    assert plan["rows"] == 73
    assert plan["calls"] == 438


def _record(group, row, repeat, label, error_class=None):
    return {
        "group": group,
        "row": row,
        "repeat": repeat,
        "label": label,
        "error_class": error_class,
        "latency_ms": 100 * repeat,
        "input_tokens": 10,
        "output_tokens": 2,
        "provider": "anthropic",
        "model": "a-model",
    }


def test_the_summary_counts_each_bar_row_and_writes_no_row_text():
    records = [
        _record("answer", "answer.held.1", 1, "ANSWER"),
        _record("answer", "answer.held.1", 2, "OTHER"),
        _record("answer", "answer.held.2", 1, "ANSWER"),
        _record("answer", "answer.held.2", 2, "ANSWER"),
        _record("command", "command.1", 1, "ANSWER"),
        _record("command", "command.1", 2, "OTHER"),
        _record("non_answer", "non_answer.1", 1, "OTHER"),
        _record("non_answer", "non_answer.1", 2, None, "ValueError"),
        _record("grey", "grey.1", 1, "BOTH"),
        _record("grey", "grey.1", 2, "UNCLEAR"),
    ]
    summary = run.summarize(records, repeats=2)
    assert "rows read as ANSWER on every repeat: 1 of 2" in summary
    assert "calls read as ANSWER: 3 of 4" in summary
    assert "answer.held.1: ['ANSWER', 'OTHER']" in summary
    assert "calls read as ANSWER: 1 of 2\n  - command.1 repeat 1" in summary
    assert "calls read as ANSWER: 0 of 2" in summary
    assert "1 of 10 (10.00%)" in summary and "ValueError: 1" in summary
    assert "1 of 10 calls\n  - grey.1 repeat 1" in summary
    assert "median 150 ms; worst 200 ms" in summary
    for text in ("call the dentist", "show my to-dos", "yes"):
        assert text not in summary


# --- HOST's condition: a call that meets the spend cap ends the run -------------------


class _Client:
    """A stand-in model client: replies with a label until told to raise."""

    def __init__(self, raise_on_call, error):
        self.calls = 0
        self._raise_on_call = raise_on_call
        self._error = error

    async def complete(self, **_kwargs):
        self.calls += 1
        if self.calls == self._raise_on_call:
            raise self._error
        return '{"label": "OTHER"}'


@pytest.mark.parametrize("name", ["SpendCapReached", "SpendCapUncounted", "SpendRunStopped"])
def test_a_call_that_meets_the_spend_cap_stops_the_run_at_once(tmp_path, name):
    import asyncio

    from services.llm import spend_cap

    client = _Client(raise_on_call=2, error=getattr(spend_cap, name)("at the cap"))
    rows = {"grey": run.load_rows()["grey"]}

    with pytest.raises(run.RunStopped, match=f"RUN STOPPED after 2 call.*{name}"):
        asyncio.run(run._run(rows, 2, "anthropic", tmp_path, client=client))

    assert client.calls == 2  # the third call was never made
    written = (tmp_path / "calls.jsonl").read_text(encoding="utf-8").splitlines()
    assert len(written) == 2 and f'"error_class": "{name}"' in written[1]


def test_an_ordinary_failure_does_not_stop_the_run(tmp_path):
    import asyncio

    client = _Client(raise_on_call=2, error=RuntimeError("provider hiccup"))
    rows = {"grey": run.load_rows()["grey"]}

    records = asyncio.run(run._run(rows, 2, "anthropic", tmp_path, client=client))

    assert client.calls == 6 and len(records) == 6
    assert [r["label"] for r in records].count(None) == 1
