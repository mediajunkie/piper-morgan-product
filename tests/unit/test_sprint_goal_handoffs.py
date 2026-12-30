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


def test_before_opening_lists_pending_but_reads_unread(tmp_path, capsys):
    rc, out = run(page(tmp_path, handoffs(NO_MAIL)), "2027-01-06", capsys)
    assert rc == 3
    assert "pending: no task mail, not acked" in out
    assert "opens in 2 day(s)" in out
    assert "the running sprint is unread" in out


def test_day_two_names_missing_mail_and_ack(tmp_path, capsys):
    rc, out = run(page(tmp_path, handoffs(DONE, NO_MAIL, NO_ACK)), "2027-01-09", capsys)
    assert rc == 1
    assert "goal 2 issue 2591 seat web: MISSING: no task mail, not acked" in out
    assert "goal 3 issue 2917 seat exec: MISSING: not acked" in out
    assert "1 missing a mail, 2 missing an ack" in out


@pytest.mark.parametrize(
    "today,check",
    [("2027-01-11", 4), ("2027-01-12", 4), ("2027-01-16", 9), ("2027-01-17", 9)],
)
def test_exec_checks_due_for_two_days(tmp_path, capsys, today, check):
    rc, out = run(page(tmp_path, handoffs(DONE)), today, capsys)
    assert rc == 1
    assert f"DUE: Exec's day-{check} goal check" in out
    assert f"exec check due: day {check}" in out


@pytest.mark.parametrize("today", ["2027-01-10", "2027-01-13", "2027-01-15", "2027-01-18"])
def test_exec_checks_not_due_outside_their_windows(tmp_path, capsys, today):
    rc, out = run(page(tmp_path, handoffs(DONE)), today, capsys)
    assert rc == 0
    assert "DUE" not in out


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


def test_running_sprint_wins_over_next_sprints_draft(tmp_path, capsys):
    """Arch's pin (01MB43JX9R): sprint N opened 5 days ago with an ack missing; N+1's draft opens in 9."""
    page(tmp_path, handoffs(DONE, NO_ACK), name="production-sprint-6-draft-2027-01-05.md")
    page(
        tmp_path,
        handoffs(NO_MAIL, opens="OPENS: 2027-01-22"),
        name="production-sprint-7-draft-2027-01-12.md",
    )
    rc, out = run(tmp_path, "2027-01-13", capsys)
    assert rc == 1
    assert "production-sprint-6-draft-2027-01-05.md" in out
    assert "goal 3 issue 2917 seat exec: MISSING: not acked" in out
    assert "sprint 7" not in out


def test_next_sprint_takes_over_on_its_opening_day(tmp_path, capsys):
    page(tmp_path, handoffs(DONE), name="production-sprint-6-draft-2027-01-05.md")
    page(
        tmp_path,
        handoffs(DONE, opens="OPENS: 2027-01-22"),
        name="production-sprint-7-draft-2027-01-12.md",
    )
    rc, out = run(tmp_path, "2027-01-22", capsys)
    assert rc == 0
    assert "sprint 7, day 1 of 14" in out


def test_no_page_opened_falls_back_to_highest_n_unread(tmp_path, capsys):
    page(tmp_path, "# Sprint 5, no lines\n", name="production-sprint-5-draft-2026-12-07.md")
    page(tmp_path, "# Sprint 6, no lines yet\n", name="production-sprint-6-draft-2027-01-05.md")
    rc, out = run(tmp_path, "2026-12-30", capsys)
    assert rc == 3
    assert "sprint 6 page production-sprint-6-draft-2027-01-05.md has no '## Goal handoffs'" in out


def test_close_read_and_non_numbered_pages_are_skipped(tmp_path, capsys):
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
