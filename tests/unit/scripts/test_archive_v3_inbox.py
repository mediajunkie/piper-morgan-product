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


def snapshot(av):
    box = av.ROOT / "mailboxes" / "exec"
    return sorted(
        (str(p.relative_to(box)), p.read_bytes()) for p in box.rglob("*") if p.is_file()
    ), (box / "archive-unread").exists()


def test_a_clash_on_the_third_target_moves_nothing(av, capsys):
    """Arch 01M9TZ2D5M, required 1."""
    for d in ("2026-10-01", "2026-10-02", "2026-10-03"):
        memo(av, f"lead-fyi-{d}.md")
    av.main(["--before", "2026-12-01"])
    dest = av.ROOT / "mailboxes" / "exec" / "archive-unread"
    dest.mkdir()
    (dest / "lead-fyi-2026-10-03.md").write_text("already here")
    before = snapshot(av)
    assert av.main(["--before", "2026-12-01", "--yes"]) == 1
    assert "1 target(s) already exist" in capsys.readouterr().err
    assert snapshot(av) == before and av.sent == []


@pytest.mark.parametrize("ledger_existed", [False, True])
def test_a_failed_send_undoes_everything_and_allows_a_retry(
    av, monkeypatch, capsys, ledger_existed
):
    """Arch 01M9TZ2D5M, required 2: inbox, ledger bytes and folder as before; --yes again works."""
    memo(av, "lead-fyi-2026-10-05.md")
    memo(av, "ask-exec-2026-11-02.md", "from: lead\nto: exec\nsubject: a thing")
    if ledger_existed:
        dest = av.ROOT / "mailboxes" / "exec" / "archive-unread"
        dest.mkdir()
        (dest / "LEDGER.md").write_text(
            "# archive-unread ledger: exec\n\n## Run 2026-12-10 at 09:00 PST\n"
        )
    before = snapshot(av)
    av.main(["--before", "2026-12-01"])
    monkeypatch.setattr(av, "send", lambda paths, subject: 1)
    assert av.main(["--before", "2026-12-01", "--yes"]) == 1
    assert "every move is undone" in capsys.readouterr().err
    assert snapshot(av) == before
    monkeypatch.setattr(av, "send", lambda paths, subject: av.sent.append(paths) or 0)
    assert av.main(["--before", "2026-12-01", "--yes"]) == 0
    assert "lead-fyi-2026-10-05.md" in archived(av)


def test_the_ledger_counts_kept_back_by_reason(av):
    """HOST 01M9TZ3K70: say how many were kept for each reason."""
    memo(av, "lead-fyi-2026-10-05.md")
    memo(av, "ask-exec-2026-11-02.md", "from: lead\nto: exec\nsubject: please look")
    av.main(["--before", "2026-12-01"])
    av.main(["--before", "2026-12-01", "--yes"])
    ledger = (av.ROOT / "mailboxes/exec/archive-unread/LEDGER.md").read_text()
    assert "- kept back by reason: may ask something of this seat: 1" in ledger


@pytest.mark.parametrize(
    "subject",
    [
        "GO on web-pat-test once the guard is set",
        "run the three post-flip rows",
        "confirm 2069 served",
        "review this",
        "check the deploy",
        "send the counts",
    ],
)
def test_plain_word_instructions_to_the_seat_are_kept(av, subject):
    """HOST 01M9V1APPT: these moved in Web's run."""
    memo(av, "lead-to-exec-2026-10-07.md", f"from: lead\nto: exec\nsubject: {subject}")
    _, moves, kept, _ = av.plan("exec", "2026-12-01", [])
    assert [p.name for p, _ in kept] == ["lead-to-exec-2026-10-07.md"] and moves == []


def test_the_same_verbs_addressed_elsewhere_still_move(av):
    memo(av, "lead-to-arch-2026-10-07.md", "from: lead\nto: arch\ncc: exec\nsubject: run the rows")
    _, moves, kept, _ = av.plan("exec", "2026-12-01", [])
    assert [p.name for p, _ in moves] == ["lead-to-arch-2026-10-07.md"] and kept == []


def test_the_run_says_to_leave_git_alone_while_it_sends(av, capsys):
    """Lead 01M9V4FAD8: a git fetch during the send's reconcile hit index.lock."""
    memo(av, "lead-fyi-2026-10-05.md")
    av.main(["--before", "2026-12-01"])
    capsys.readouterr()
    av.main(["--before", "2026-12-01", "--yes"])
    assert "Run no git command in this worktree until this exits" in capsys.readouterr().out
