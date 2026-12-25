"""generate-delta.py: new memos by commit time from one mailbox_root.py read (issue 2600 step 5).

It listed memos by file mtime, which a checkout or merge resets: a fresh worktree read 1913 "new"
memos for one role on 12-24. Now one --added read over mailboxes/ serves every role asked, a delta
file names its source, and a failed read is written "not measured", never an empty list.
"""

from __future__ import annotations

import datetime as dt
import os
import shutil
import subprocess
import sys
import time
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[3]
NOW = int(time.time())


def _g(*args, cwd=None, when=None):
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    env.update(
        GIT_AUTHOR_NAME="t",
        GIT_AUTHOR_EMAIL="t@t",
        GIT_COMMITTER_NAME="t",
        GIT_COMMITTER_EMAIL="t@t",
    )
    if when is not None:
        env.update(GIT_AUTHOR_DATE=f"@{when} +0000", GIT_COMMITTER_DATE=f"@{when} +0000")
    return subprocess.run(
        ["git", *args], cwd=cwd, capture_output=True, text=True, env=env, check=True
    ).stdout.strip()


def put(work: Path, rel: str, when: int):
    f = work / rel
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(rel + "\n")
    _g("add", "-A", "mailboxes", cwd=work)
    _g("commit", "-qm", "m", cwd=work, when=when)


@pytest.fixture
def repo(tmp_path):
    origin = tmp_path / "pub.git"
    _g("init", "--bare", "-q", "-b", "main", str(origin))
    work = tmp_path / "pub"
    _g("clone", "-q", str(origin), str(work))
    (work / "scripts").mkdir()
    for s in ("generate-delta.py", "mailbox_root.py"):
        shutil.copy2(ROOT / "scripts" / s, work / "scripts" / s)
    (work / ".gitignore").write_text("dev/active/\n")
    _g("add", "scripts", ".gitignore", cwd=work)
    _g("commit", "-qm", "scripts", cwd=work, when=NOW - 3 * 86400)
    put(work, "mailboxes/cio/inbox/old.md", NOW - 2 * 86400)
    put(work, "mailboxes/cio/inbox/new.md", NOW - 3600)
    put(work, "mailboxes/lead/inbox/l.md", NOW - 3600)
    put(work, "mailboxes/cio/inbox/filed.md", NOW - 3000)
    (work / "mailboxes/cio/read").mkdir(parents=True, exist_ok=True)
    _g("mv", "mailboxes/cio/inbox/filed.md", "mailboxes/cio/read/filed.md", cwd=work)
    _g("commit", "-qm", "file it", cwd=work, when=NOW - 2000)
    _g("push", "-q", "origin", "HEAD:main", cwd=work)
    (work / "mailboxes/cio/inbox/old.md").touch()  # a fresh mtime must not make it new
    return work


def cutoff() -> str:
    return (dt.datetime.now() - dt.timedelta(days=1)).strftime("%Y-%m-%dT%H:%M:%S")


def run(work: Path, *args, extra=None):
    env = {k: v for k, v in os.environ.items() if not k.startswith(("GIT_", "PIPER_MAIL"))}
    env["PIPER_MAIL_FETCH_TRIES"] = "1"
    env.update(extra or {})
    return subprocess.run(
        [sys.executable, "scripts/generate-delta.py", *args],
        cwd=work,
        capture_output=True,
        text=True,
        env=env,
    )


def delta(work: Path, role: str) -> str:
    return (work / "dev/active" / f"delta-{role}-{dt.date.today().isoformat()}.md").read_text()


def test_roles_one_read_lists_by_commit_time(repo):
    r = run(repo, "--roles", "cio lead", "--cutoff", cutoff())
    assert r.returncode == 0, r.stderr
    assert r.stdout.split() == ["cio", "lead"]
    cio = delta(repo, "cio")
    assert "## New memos (2)" in cio
    assert "- inbox: `new.md`" in cio
    assert "- read: `filed.md`" in cio
    assert "inbox: `filed.md`" not in cio  # added and filed in the window: once, under read/
    assert "old.md" not in cio  # committed before the cutoff, however fresh its mtime
    assert "*Source: commit time on origin/main (in-repo mail, read at " in cio
    assert "- inbox: `l.md`" in delta(repo, "lead")


def test_one_fetch_for_all_roles(repo, tmp_path):
    real = shutil.which("git")
    bindir = tmp_path / "bin"
    bindir.mkdir()
    log = tmp_path / "calls"
    (bindir / "git").write_text(
        f'#!/bin/sh\nfor a in "$@"; do [ "$a" = fetch ] && echo fetch >> "{log}"; done\nexec "{real}" "$@"\n'
    )
    (bindir / "git").chmod(0o755)
    r = run(
        repo,
        "--roles",
        "cio lead host",
        "--cutoff",
        cutoff(),
        extra={"PATH": f"{bindir}:{os.environ['PATH']}"},
    )
    assert r.returncode == 0, r.stderr
    assert log.read_text().count("fetch") == 1


def test_failed_read_is_not_measured_never_empty(repo):
    _g("remote", "set-url", "origin", str(repo.parent / "gone.git"), cwd=repo)
    r = run(repo, "--role", "cio", "--cutoff", cutoff())
    assert r.returncode == 0, r.stderr
    assert "new memos not measured" in r.stdout
    cio = delta(repo, "cio")
    assert "## New memos (not measured)" in cio
    assert "NOT a clear inbox" in cio
    assert "(none)" not in cio.split("## New memos")[1].split("## Omnibus")[0]


def test_single_role_signal_counts_memos(repo):
    r = run(repo, "--role", "cio", "--cutoff", cutoff())
    assert r.returncode == 0, r.stderr
    assert ", 2 new memos," in r.stdout


@pytest.mark.parametrize(
    "bad", ["cio opus-log.md", "  ", "cio a/b", "../x", "cio -rf", "xian (ceo)", "x.md"]
)
def test_bad_roles_refused(repo, bad):
    assert run(repo, "--roles", bad).returncode == 1


def test_each_role_keeps_its_own_cutoff(repo):
    """One read from the oldest cutoff; each role's list is cut at its own (lead's log is newer)."""
    t = dt.datetime.now() - dt.timedelta(minutes=30)
    log = repo / "dev" / t.strftime("%Y/%m/%d") / f"{t.strftime('%Y-%m-%d-%H%M')}-lead-code-log.md"
    log.parent.mkdir(parents=True, exist_ok=True)
    log.write_text("log\n")
    r = run(repo, "--roles", "cio lead")
    assert r.returncode == 0, r.stderr
    assert "- inbox: `new.md`" in delta(repo, "cio")  # cio: no log, the 24h fallback
    assert "## New memos (0)" in delta(repo, "lead")  # l.md landed before lead's log


def test_an_old_cutoff_is_clamped_not_unmeasured(repo):
    """Arch 01MANSD096: a cutoff past the 92-day read window is held to 14 days and says so."""
    old = (dt.datetime.now() - dt.timedelta(days=200)).strftime("%Y-%m-%dT%H:%M:%S")
    r = run(repo, "--roles", "cio lead", "--cutoff", old)
    assert r.returncode == 0, r.stderr
    assert r.stdout.split() == ["cio", "lead"]
    for role in ("cio", "lead"):
        text = delta(repo, role)
        assert "window clamped to 14 days; last session " in text
        assert "not measured" not in text
    assert "## New memos (3)" in delta(repo, "cio")  # old.md is 2 days old: inside 14 days
