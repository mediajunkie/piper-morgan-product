"""ship-kickoff.sh and cohort-status.sh read v3 mail through mailbox_root.py (issue 2600 step 5).

ship-kickoff's review count joins the public origin/main with mailbox_root.py --tree, and a failed
mail read is named in its status line, never read as no reviews. The script runs under set -e, so a
failed read must not end it (the first build did: exit 3, no output). cohort-status takes the role
folders and inbox counts from one --tree read, and a failed read prints "not measured".
"""

from __future__ import annotations

import os
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[3]
SAT = "2026-10-17"  # Ship #065's Saturday: kickoff due, reviews being filed


def _g(*args, cwd=None):
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    env.update(
        GIT_AUTHOR_NAME="t",
        GIT_AUTHOR_EMAIL="t@t",
        GIT_COMMITTER_NAME="t",
        GIT_COMMITTER_EMAIL="t@t",
    )
    return subprocess.run(
        ["git", *args], cwd=cwd, capture_output=True, text=True, env=env, check=True
    ).stdout.strip()


def put(work: Path, rel: str, text: str = "x\n"):
    f = work / rel
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(text)
    _g("add", rel, cwd=work)


@pytest.fixture
def repo(tmp_path):
    origin = tmp_path / "pub.git"
    _g("init", "--bare", "-q", "-b", "main", str(origin))
    work = tmp_path / "pub"
    _g("clone", "-q", str(origin), str(work))
    for s in ("ship-kickoff.sh", "cohort-status.sh", "mailbox_root.py"):
        (work / "scripts").mkdir(exist_ok=True)
        shutil.copy2(ROOT / "scripts" / s, work / "scripts" / s)
        _g("add", f"scripts/{s}", cwd=work)
    put(work, "docs/internal/planning/comms/editorial-calendar.csv", "title,status,pubDate\n")
    put(work, "mailboxes/exec/sent/2026-10-16-exec-ship-065-workstream-review.md")
    put(work, "mailboxes/exec/read/workstream-065-cio-2026-10-17.md")
    put(work, "mailboxes/xian (ceo)/inbox/old.md")
    put(work, "mailboxes/lead/inbox/a.md")
    put(work, "mailboxes/lead/inbox/b.md")
    put(work, "mailboxes/lead/inbox/.hidden")
    put(work, "mailboxes/lead/inbox/MANIFEST.md", "| a | a.md |\n")
    put(work, "dev/active/duty-cycle-registry.tsv", "role\tcron\nlead\t1 * * * *\n")
    _g("commit", "-qm", "fixture", cwd=work)
    _g("push", "-q", "origin", "HEAD:main", cwd=work)
    return work


def run(work: Path, *cmd, extra: dict | None = None):
    env = {k: v for k, v in os.environ.items() if not k.startswith(("GIT_", "PIPER_MAIL"))}
    env["PIPER_MAIL4_REPO"] = str(work.parent / "no-v4")
    env.update(extra or {})
    return subprocess.run(["bash", *cmd], cwd=work, capture_output=True, text=True, env=env)


def test_ship_status_counts_a_v3_review(repo):
    r = run(repo, "scripts/ship-kickoff.sh", "--dry-run", "--date", SAT)
    assert r.returncode == 0, r.stderr
    assert "kickoff already sent" in r.stdout
    assert "ship-status #065: reviews 1/9" in r.stdout
    assert "not measured" not in r.stdout + r.stderr


def test_ship_status_names_a_failed_mail_read(repo):
    r = run(
        repo,
        "scripts/ship-kickoff.sh",
        "--dry-run",
        "--date",
        SAT,
        extra={"PIPER_MAILBOX_REPO": str(repo.parent / "gone")},
    )
    assert r.returncode == 0, r.stderr
    assert "exec's v3 sent mail not measured (mailbox_root.py exit 3)" in r.stderr
    assert "v3 mail not measured: mailboxes/exec/inbox (exit 3)" in r.stdout
    # the public origin/main still holds the v3 files before the cutover
    assert "reviews 1/9" in r.stdout


def test_cohort_status_counts_inbox_from_the_tree(repo):
    r = run(repo, "scripts/cohort-status.sh")
    assert r.returncode == 0, r.stderr
    line = next(ln for ln in r.stdout.splitlines() if ln.strip().startswith("lead "))
    assert line.rstrip().endswith("2/1")  # a.md and b.md; not MANIFEST.md or the dotfile
    assert "mailboxes(2)" in r.stdout  # exec and lead; "xian (ceo)" isn't split into "xian"


def test_cohort_status_failed_read_is_not_measured(repo):
    r = run(
        repo, "scripts/cohort-status.sh", extra={"PIPER_MAILBOX_REPO": str(repo.parent / "gone")}
    )
    assert r.returncode == 0, r.stderr
    assert "mail not measured (mailbox_root.py exit 3)" in r.stdout
    assert "mailboxes(not measured)" in r.stdout
    line = next(ln for ln in r.stdout.splitlines() if ln.strip().startswith("lead "))
    assert line.rstrip().endswith("not measured")


def test_cohort_status_one_fetch_in_clone_mode(repo, tmp_path):
    """Arch 01MANSD096: the --tree read's sha pins the MANIFEST --show reads: one mail fetch a run
    (cohort-status's own fetch of the public repo is not counted)."""
    mail = tmp_path / "mailclone"
    _g("clone", "-q", str(repo.parent / "pub.git"), str(mail))
    real = shutil.which("git")
    bindir = tmp_path / "bin"
    bindir.mkdir()
    log = tmp_path / "calls"
    (bindir / "git").write_text(f'#!/bin/sh\necho "$*" >> "{log}"\nexec "{real}" "$@"\n')
    (bindir / "git").chmod(0o755)
    r = run(
        repo,
        "scripts/cohort-status.sh",
        extra={"PIPER_MAILBOX_REPO": str(mail), "PATH": f"{bindir}:{os.environ['PATH']}"},
    )
    assert r.returncode == 0, r.stderr
    line = next(ln for ln in r.stdout.splitlines() if ln.strip().startswith("lead "))
    assert line.rstrip().endswith("2/1")
    calls = log.read_text().splitlines()
    assert sum(1 for c in calls if f"-C {mail} fetch" in c) == 1
