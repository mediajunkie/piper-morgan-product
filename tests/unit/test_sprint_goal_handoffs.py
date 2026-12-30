"""Tests for scripts/sprint-goal-handoffs.py (Exec 01MB42ESYR; format: sprint-opening-steps.md)."""

import importlib.util
from pathlib import Path

import pytest

SCRIPT = Path(__file__).resolve().parents[2] / "scripts" / "sprint-goal-handoffs.py"
spec = importlib.util.spec_from_file_location("sprint_goal_handoffs", SCRIPT)
sgh = importlib.util.module_from_spec(spec)
spec.loader.exec_module(sgh)

MAIL = "01MB42ESYRJHFS8F4Z6X682R8D"


def page(tmp_path, body, name="production-sprint-6-draft-2027-01-05.md"):
    d = tmp_path / "docs/internal/planning"
    d.mkdir(parents=True, exist_ok=True)
    (d / name).write_text(body, encoding="utf-8")
    return tmp_path


def handoffs(*goal_lines, opens="OPENS: 2027-01-08"):
    lines = ["# Sprint 6", "", "## Goal handoffs", opens, *goal_lines, "", "## Goals", "text"]
    return "\n".join(lines) + "\n"


def run(root, today, capsys):
    rc = sgh.main(["--root", str(root), "--today", today])
    return rc, capsys.readouterr().out


DONE = f"GOAL: 1 | issue: 2810 | seat: lead | mail: {MAIL} | acked: 2027-01-08"
NO_MAIL = "GOAL: 2 | issue: 2591 | seat: web | mail: none | acked: no"
NO_ACK = f"GOAL: 3 | issue: 2917 | seat: exec | mail: {MAIL} | acked: no"


def test_all_handed_and_acked_is_clear(tmp_path, capsys):
    rc, out = run(page(tmp_path, handoffs(DONE)), "2027-01-10", capsys)
    assert rc == 0
    assert "day 3 of 14: 1 goal line(s), 0 missing a mail, 0 missing an ack" in out


def test_opening_day_is_pending_not_missing(tmp_path, capsys):
    rc, out = run(page(tmp_path, handoffs(DONE, NO_MAIL, NO_ACK)), "2027-01-08", capsys)
    assert rc == 0
    assert "pending: no task mail, not acked" in out
    assert "MISSING" not in out


def test_before_opening_is_pending(tmp_path, capsys):
    rc, out = run(page(tmp_path, handoffs(NO_MAIL)), "2027-01-06", capsys)
    assert rc == 0
    assert "opens in 2 day(s)" in out


def test_day_two_names_missing_mail_and_ack(tmp_path, capsys):
    rc, out = run(page(tmp_path, handoffs(DONE, NO_MAIL, NO_ACK)), "2027-01-09", capsys)
    assert rc == 1
    assert "goal 2 issue 2591 seat web: MISSING: no task mail, not acked" in out
    assert "goal 3 issue 2917 seat exec: MISSING: not acked" in out
    assert "1 missing a mail, 2 missing an ack" in out


@pytest.mark.parametrize("today,day", [("2027-01-11", 4), ("2027-01-16", 9)])
def test_exec_checks_due_on_day_4_and_9(tmp_path, capsys, today, day):
    rc, out = run(page(tmp_path, handoffs(DONE)), today, capsys)
    assert rc == 1
    assert f"DUE: Exec's day-{day} goal check" in out
    assert f"exec check due: day {day}" in out


def test_past_fourteen_days_is_listed(tmp_path, capsys):
    rc, out = run(page(tmp_path, handoffs(DONE)), "2027-01-22", capsys)
    assert rc == 1
    assert "past the 14-day sprint" in out


def test_no_heading_is_unread_not_clear(tmp_path, capsys):
    rc, out = run(page(tmp_path, "# Sprint 5\n\nGoals only.\n"), "2027-01-09", capsys)
    assert rc == 3
    assert "UNREAD (not a pass)" in out


def test_no_opens_line_is_unread(tmp_path, capsys):
    rc, out = run(page(tmp_path, handoffs(DONE, opens="")), "2027-01-09", capsys)
    assert rc == 3
    assert "no 'OPENS: YYYY-MM-DD' line" in out


def test_no_goal_lines_is_unread(tmp_path, capsys):
    rc, out = run(page(tmp_path, handoffs()), "2027-01-09", capsys)
    assert rc == 3
    assert "no GOAL lines" in out


@pytest.mark.parametrize(
    "bad",
    [
        "GOAL: 1 | issue: 2810 | seat: lead | mail: 01MB | acked: no",  # short mail id
        "GOAL: 1 | issue: 2810 | seat: lead | mail: none | acked: yes",  # not a date
        "GOAL: 1 | seat: lead | issue: 2810 | mail: none | acked: no",  # fields out of order
        "GOAL: 1 | issue: #2810 | seat: lead | mail: none | acked: no",  # a hash
    ],
)
def test_malformed_goal_line_is_unread(tmp_path, capsys, bad):
    rc, out = run(page(tmp_path, handoffs(DONE, bad)), "2027-01-09", capsys)
    assert rc == 3
    assert f"NOT PARSED: {bad}" in out


def test_no_page_is_unread(tmp_path, capsys):
    (tmp_path / "docs/internal/planning").mkdir(parents=True)
    rc, out = run(tmp_path, "2027-01-09", capsys)
    assert rc == 3


def test_highest_sprint_wins_and_close_read_is_skipped(tmp_path, capsys):
    page(tmp_path, "# Sprint 5, no lines\n", name="production-sprint-5-draft-2026-12-07.md")
    page(tmp_path, handoffs(DONE), name="production-sprint-6-draft-2027-01-05.md")
    page(tmp_path, "# close read\n", name="production-sprint-6-close-read-2027-01-21.md")
    page(tmp_path, "# options\n", name="production-sprint-length-options-2026-11-06.md")
    rc, out = run(tmp_path, "2027-01-10", capsys)
    assert rc == 0
    assert "production-sprint-6-draft-2027-01-05.md" in out


def test_example_inside_a_code_fence_is_ignored(tmp_path, capsys):
    body = handoffs(DONE).replace(
        "## Goal handoffs\n", "## Goal handoffs\n```\nGOAL: <n> | issue: <number>\n```\n"
    )
    rc, out = run(page(tmp_path, body), "2027-01-10", capsys)
    assert rc == 0
