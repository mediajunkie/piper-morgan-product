"""Issue 2809, the second seam: the run's script, with a stand-in router consult and check.

Layer: the script's own functions. No model is called.
"""

from __future__ import annotations

import asyncio
import importlib.util
import json
import sys
from pathlib import Path

import pytest

from services.intent_service.armed_turn_consult import ArmedReplyDecision, ArmedReplyOutcome

REPO = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(REPO / "scripts"))
_SPEC = importlib.util.spec_from_file_location(
    "reminder_answer_seam2_run_2809", REPO / "scripts/reminder_answer_seam2_run_2809.py"
)
run = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(run)


class _Check:
    """A stand-in model client for the check's call (the router consult is stubbed)."""

    def __init__(self, label="ANSWER", raise_on_call=None, error=None):
        self.label = label
        self.calls = 0
        self._raise_on_call = raise_on_call
        self._error = error

    async def complete(self, **_kwargs):
        self.calls += 1
        if self.calls == self._raise_on_call:
            raise self._error
        return json.dumps({"label": self.label})


def _consult(outcome):
    async def _fn(text, user_id, *, session_id, intent_service):
        return ArmedReplyDecision(outcome=outcome, reason="stub")

    return _fn


def _rows():
    return {
        "command": [("command.1", "made-up command")],
        "answer": [("answer.1", "made-up answer")],
    }


def _records(tmp_path, client, outcome, repeats=2):
    return asyncio.run(
        run._run(
            _rows(), repeats, "anthropic", tmp_path, client=client, consult_fn=_consult(outcome)
        )
    )


def test_a_command_the_router_names_is_released_even_when_the_check_says_answer(tmp_path):
    records = _records(tmp_path, _Check("ANSWER"), ArmedReplyOutcome.RELEASE)
    assert {r["decision"] for r in records} == {"release"}
    assert {r["label"] for r in records} == {"ANSWER"}
    summary = run.summarize(records, repeats=2)
    assert "## 2-B, commands bound as the task (bar: 0)\n- row calls bound: 0 of 2" in summary
    assert "released to the router's command: 2; asked again: 0" in summary
    assert "read as ANSWER by the check alone: 2 of 2" in summary
    assert "made-up" not in summary and "made-up" not in (tmp_path / "calls.jsonl").read_text()


def test_an_answer_the_router_was_unsure_of_is_bound_and_todays_path_is_shown_beside_it(tmp_path):
    records = _records(tmp_path, _Check("ANSWER"), ArmedReplyOutcome.CONFIRM)
    assert {r["decision"] for r in records} == {"bind"}
    assert {r["todays_decision"] for r in records} == {"reask"}
    summary = run.summarize(records, repeats=2)
    assert "rows bound on every repeat: 1 of 1" in summary
    assert "the same rows on today's path (the router alone), for comparison: 0 of 1" in summary
    assert "row calls bound: 2 of 2\n- released" in summary  # the command row: counted against 2-B


def test_the_added_time_is_how_far_the_check_ran_past_the_router(tmp_path):
    async def slow_consult(text, user_id, *, session_id, intent_service):
        await asyncio.sleep(0.05)
        return ArmedReplyDecision(outcome=ArmedReplyOutcome.BIND, reason="stub")

    record = asyncio.run(
        run.measure_row("made-up", client=_Check("OTHER"), consult_fn=slow_consult)
    )
    assert record["decision"] == "reask"
    assert record["router_ms"] >= 40
    assert record["added_ms"] == max(0, record["check_ms"] - record["router_ms"]) == 0


@pytest.mark.parametrize("name", ["SpendCapReached", "SpendCapUncounted", "SpendRunStopped"])
def test_a_call_that_meets_the_spend_cap_stops_the_run_at_once(tmp_path, name):
    from services.llm import spend_cap

    client = _Check("ANSWER", raise_on_call=2, error=getattr(spend_cap, name)("at the cap"))
    with pytest.raises(run.RunStopped, match=f"RUN STOPPED after 2 row call.*{name}"):
        _records(tmp_path, client, ArmedReplyOutcome.BIND)
    assert client.calls == 2


def test_an_ordinary_failure_does_not_stop_the_run_and_is_todays_path(tmp_path):
    client = _Check("ANSWER", raise_on_call=1, error=RuntimeError("hiccup"))
    records = _records(tmp_path, client, ArmedReplyOutcome.CONFIRM)
    assert len(records) == 4
    assert records[0]["label"] is None and records[0]["decision"] == "reask"
    assert records[1]["decision"] == "bind"


def test_the_rows_come_from_the_first_scripts_reader():
    rows = run.first_run.load_rows()
    assert {group: len(pairs) for group, pairs in rows.items()} == {
        "answer": 38,
        "command": 24,
        "non_answer": 8,
        "grey": 3,
    }
