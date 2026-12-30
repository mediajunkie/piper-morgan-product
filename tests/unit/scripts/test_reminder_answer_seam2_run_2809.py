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
    assert (
        "### B-1, commands bound as the task (bar: 0 on any repeat)\n- row calls bound: 0 of 2"
        in summary
    )
    assert "released to the router's command: 2; asked again: 0" in summary
    assert "command rows read as ANSWER by the check alone: 2 of 2" in summary
    assert summary.count("### B-1, commands bound as the task") == 2  # once for each variant
    assert "made-up" not in summary and "made-up" not in (tmp_path / "calls.jsonl").read_text()


def _answer_rows():
    return {"answer": [("answer.1", "made-up answer")]}


def _answer_records(tmp_path, client, outcome, repeats=2):
    return asyncio.run(
        run._run(
            _answer_rows(),
            repeats,
            "anthropic",
            tmp_path,
            client=client,
            consult_fn=_consult(outcome),
        )
    )


def test_an_answer_the_router_was_unsure_of_is_bound_and_todays_path_is_shown_beside_it(tmp_path):
    records = _answer_records(tmp_path, _Check("ANSWER"), ArmedReplyOutcome.CONFIRM)
    assert {r["decision"] for r in records} == {"bind"}
    assert {r["todays_decision"] for r in records} == {"reask"}
    summary = run.summarize(records, repeats=2)
    assert "rows bound on every repeat: 1 of 1" in summary
    assert "the same rows on today's path (the router alone), for comparison: 0 of 1" in summary
    assert "**B-3, rows lost against today (bar: at most 2): 0**" in summary
    assert (
        "**B-4, rows gained against today (reported): 1**\n"
        "  - answer.1: today's path binds 0 of 2" in summary
    )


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
        _answer_records(tmp_path, client, ArmedReplyOutcome.BIND)
    assert client.calls == 2


def test_an_ordinary_failure_does_not_stop_the_run_and_is_todays_path(tmp_path):
    client = _Check("ANSWER", raise_on_call=1, error=RuntimeError("hiccup"))
    records = _answer_records(tmp_path, client, ArmedReplyOutcome.CONFIRM)
    assert len(records) == 2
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


def test_an_answer_today_binds_and_the_check_turns_away_is_counted_lost(tmp_path):
    """CXO's row B-3: today's path (the router's ``none``) binds; the check says OTHER."""
    records = _records(tmp_path, _Check("OTHER"), ArmedReplyOutcome.BIND)
    summary = run.summarize(records, repeats=2)
    assert "**B-3, rows lost against today (bar: at most 2): 1**" in summary
    assert (
        "  - answer.1: repeat 1: router bind, check OTHER; repeat 2: router bind, check OTHER"
        in summary
    )
    assert "**B-4, rows gained against today (reported): 0**" in summary


def test_one_command_bound_as_the_task_ends_the_arm_at_once(tmp_path):
    """CXO's early stop: the command row is first in these rows, and the router's ``none``
    with an ANSWER label binds it. The answer row after it is never run."""
    client = _Check("ANSWER")
    records = _records(tmp_path, client, ArmedReplyOutcome.BIND)
    assert len(records) == 1 and records[0]["arm_no_go"] is True
    assert client.calls == 1
    written = (tmp_path / "calls.jsonl").read_text(encoding="utf-8").splitlines()
    assert len(written) == 1 and '"arm_no_go": true' in written[0]
    summary = run.summarize(records, repeats=2)
    assert "**ARM NO-GO, stopped early:** command.1 repeat 1" in summary


def test_a_command_the_router_binds_and_the_check_turns_away_is_bound_under_b_prime_only(tmp_path):
    """The cell the two variants differ on: the router's ``none`` with the check's OTHER.
    B asks again; B-prime binds, as today. The run goes on, because B has not failed."""
    client = _Check("OTHER")
    records = _records(tmp_path, client, ArmedReplyOutcome.BIND)
    assert len(records) == 4 and not any(r.get("arm_no_go") for r in records)
    assert {r["decision"] for r in records} == {"reask"}
    assert {r["decision_b_prime"] for r in records} == {"bind"}
    b, b_prime = run.summarize(records, repeats=2).split("## Variant B-prime")
    assert (
        "### B-1, commands bound as the task (bar: 0 on any repeat)\n- row calls bound: 0 of 2" in b
    )
    assert (
        "### B-1, commands bound as the task (bar: 0 on any repeat)\n- row calls bound: 2 of 2"
        in b_prime
    )
