"""archive-v3-inbox.py: HOST's seven conditions (01M9TYBJHN), each pinned here (CIO 2026-12-14)."""

import datetime as dt
import importlib.util
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[3]
NOW = dt.datetime(2026, 12, 14, 11, 0, tzinfo=dt.timezone(dt.timedelta(hours=-8)))


@pytest.fixture
def av(tmp_path, monkeypatch):
    spec = importlib.util.spec_from_file_location("av", ROOT / "scripts" / "archive-v3-inbox.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    (tmp_path / "mailboxes" / "exec" / "inbox").mkdir(parents=True)
    (tmp_path / "gitdir").mkdir()
    monkeypatch.setattr(mod, "ROOT", tmp_path)
    monkeypatch.setattr(mod, "git_dir", lambda: tmp_path / "gitdir")
    monkeypatch.setattr(mod, "role_from_branch", lambda: "exec")
    monkeypatch.setattr(mod, "now", lambda: NOW)
    monkeypatch.setattr(mod, "regenerate_manifest", lambda role: None)
    mod.sent = []
    monkeypatch.setattr(mod, "send", lambda paths, subject: mod.sent.append((paths, subject)) or 0)
    return mod


def memo(av, name, front="from: lead\nto: arch\ncc: exec\nsubject: an update"):
    p = av.ROOT / "mailboxes" / "exec" / "inbox" / name
    p.write_text(f"---\n{front}\n---\n\nbody\n")
    return p


def inbox(av):
    return sorted(p.name for p in (av.ROOT / "mailboxes" / "exec" / "inbox").iterdir())


def archived(av):
    d = av.ROOT / "mailboxes" / "exec" / "archive-unread"
    return sorted(p.name for p in d.iterdir()) if d.exists() else []


def test_dry_run_changes_nothing_and_prints_counts(av, capsys):
    memo(av, "lead-fyi-2026-10-05.md")
    memo(av, "ask-exec-2026-11-02.md", "from: lead\nto: exec\nsubject: a thing")
    assert av.main(["--before", "2026-12-01"]) == 0
    out = capsys.readouterr().out
    assert "DRY RUN" in out and "would move 1; keep back 1" in out and "2026-10: 1" in out
    assert "kept: ask-exec-2026-11-02.md" in out
    assert len(inbox(av)) == 2 and archived(av) == [] and av.sent == []


def test_the_run_needs_a_matching_dry_run(av, capsys):
    memo(av, "lead-fyi-2026-10-05.md")
    assert av.main(["--before", "2026-12-01", "--yes"]) == 2
    assert "no matching dry run" in capsys.readouterr().err
    assert archived(av) == []


def test_the_run_moves_to_archive_unread_and_sends_both_sides(av):
    memo(av, "lead-fyi-2026-10-05.md")
    memo(av, "ask-exec-2026-11-02.md", "from: lead\nto: exec\nsubject: a thing")
    assert av.main(["--before", "2026-12-01"]) == 0
    assert av.main(["--before", "2026-12-01", "--yes"]) == 0
    assert archived(av) == ["LEDGER.md", "lead-fyi-2026-10-05.md"]
    assert inbox(av) == ["ask-exec-2026-11-02.md"]
    paths, subject = av.sent[0]
    assert "mailboxes/exec/inbox/lead-fyi-2026-10-05.md" in paths
    assert "mailboxes/exec/archive-unread/lead-fyi-2026-10-05.md" in paths
    assert "mailboxes/exec/archive-unread/LEDGER.md" in paths
    assert "mailboxes/exec/inbox/MANIFEST.md" in paths
    assert not any("/read/" in p for p in paths)
    assert "1 of 2" in subject and "1 kept back" in subject
    ledger = (av.ROOT / "mailboxes/exec/archive-unread/LEDGER.md").read_text()
    assert "## Run 2026-12-14" in ledger and "inbox before: 2; moved: 1; kept back: 1" in ledger
    assert "`ask-exec-2026-11-02.md`: may ask something of this seat" in ledger


@pytest.mark.parametrize(
    "name,front,why",
    [
        ("nodate.md", "from: lead\nto: arch", "undated name"),
        ("x-2026-10-01.md", "from: lead\nto: arch\nResponse-Requested: yes", "owed"),
        ("x-2026-10-02.md", "from: lead\nto: arch\nrequires_ack: true", "owed"),
        ("x-2026-10-03.md", "from: lead\nto: exec\ntype: task\nsubject: s", "of this seat"),
        ("decision-lead-to-exec-2026-10-04.md", "from: lead\nto: exec\nsubject: s", "of this seat"),
        ("x-2026-10-05.md", "from: lead\nsubject: please decide", "addressee unclear"),
        ("x-2026-10-06.md", "from: pard\nto: arch\nsubject: s", "sender kept"),
    ],
)
def test_kept_back(av, name, front, why):
    p = memo(av, name, front)
    what, reason = av.classify(p, "exec", ["pard"])
    assert what == "keep" and why in reason


def test_an_ask_to_another_seat_with_exec_on_cc_moves(av):
    p = memo(av, "x-2026-10-07.md", "from: lead\nto: arch\ncc: exec\nsubject: please read")
    assert av.classify(p, "exec", []) == ("move", "")


def test_a_path_over_the_cap_stays(av):
    p = memo(av, "y" * 150 + "-2026-10-08.md")
    what, reason = av.classify(p, "exec", [])
    assert what == "keep" and "over 180" in reason


def test_role_comes_from_the_branch(av, monkeypatch, capsys):
    assert av.main(["--before", "2026-12-01", "--role", "web"]) == 2
    assert "own pile only" in capsys.readouterr().err
    monkeypatch.setattr(av, "role_from_branch", lambda: None)
    assert av.main(["--before", "2026-12-01"]) == 2


def test_before_is_at_least_seven_days_back(av, capsys):
    assert av.main(["--before", "2026-12-08"]) == 2
    assert "latest allowed is 2026-12-07" in capsys.readouterr().err
    assert av.main(["--before", "2026-12-07"]) == 0


def test_one_run_per_pile_per_day(av, capsys):
    memo(av, "lead-fyi-2026-10-05.md")
    av.main(["--before", "2026-12-01"])
    assert av.main(["--before", "2026-12-01", "--yes"]) == 0
    memo(av, "lead-fyi-2026-10-06.md")
    assert av.main(["--before", "2026-12-01"]) == 2
    assert "one run per pile per day" in capsys.readouterr().err


def test_a_changed_plan_needs_a_new_dry_run(av):
    memo(av, "lead-fyi-2026-10-05.md")
    av.main(["--before", "2026-12-01"])
    memo(av, "lead-fyi-2026-10-06.md")
    assert av.main(["--before", "2026-12-01", "--yes"]) == 2
    assert archived(av) == []


def test_a_stale_dry_run_is_refused(av, monkeypatch):
    memo(av, "lead-fyi-2026-10-05.md")
    av.main(["--before", "2026-12-01"])
    monkeypatch.setattr(av, "now", lambda: NOW + dt.timedelta(hours=13))
    assert av.main(["--before", "2026-12-01", "--yes"]) == 2


def test_a_failed_send_says_the_moves_are_on_disk_only(av, monkeypatch, capsys):
    memo(av, "lead-fyi-2026-10-05.md")
    av.main(["--before", "2026-12-01"])
    monkeypatch.setattr(av, "send", lambda paths, subject: 1)
    assert av.main(["--before", "2026-12-01", "--yes"]) == 1
    assert "on disk only" in capsys.readouterr().err
