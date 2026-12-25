"""scan-inbox.py reads a mailboxes/ folder through mailbox_root.py (issue 2600 step 5).

One listing, then each memo at the same commit: one fetch in clone mode. A failed read exits 4
with "mail not measured", never an empty scan. Any other folder is read from disk, as before.
"""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[3]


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


@pytest.fixture
def repo(tmp_path):
    origin = tmp_path / "pub.git"
    _g("init", "--bare", "-q", "-b", "main", str(origin))
    work = tmp_path / "pub"
    _g("clone", "-q", str(origin), str(work))
    (work / "scripts").mkdir()
    for s in ("scan-inbox.py", "mailbox_root.py"):
        shutil.copy2(ROOT / "scripts" / s, work / "scripts" / s)
    box = work / "mailboxes" / "cio" / "inbox"
    box.mkdir(parents=True)
    (box / "a.md").write_text("---\nfrom: host\nto: cio\nsubject: yaml one\n---\n")
    (box / "b.md").write_text("# Header one\n\n**From**: arch · **To**: cio\n")
    (box / "MANIFEST.md").write_text("| a |\n")
    (box / "old").mkdir()
    (box / "old" / "c.md").write_text("---\nfrom: x\n---\n")
    _g("add", "-A", cwd=work)
    _g("commit", "-qm", "m", cwd=work)
    _g("push", "-q", "origin", "HEAD:main", cwd=work)
    (box / ".hidden.md").write_text("---\nfrom: nobody\n---\n")  # untracked dotfile
    return work


def run(work, *args, extra=None):
    env = {k: v for k, v in os.environ.items() if not k.startswith(("GIT_", "PIPER_MAIL"))}
    env["PIPER_MAIL_FETCH_TRIES"] = "1"
    env.update(extra or {})
    return subprocess.run(
        [sys.executable, "scripts/scan-inbox.py", *args],
        cwd=work,
        capture_output=True,
        text=True,
        env=env,
    )


def test_in_repo_scan(repo):
    r = run(repo, "mailboxes/cio/inbox")
    assert r.returncode == 0, r.stderr
    assert "from:host" in r.stdout and "from:arch" in r.stdout
    assert "2 memos · unparsed: 0" in r.stdout  # not MANIFEST, the dotfile or old/c.md


def test_clone_scan_is_one_fetch(repo, tmp_path):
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
        "mailboxes/cio/inbox",
        extra={"PIPER_MAILBOX_REPO": str(mail), "PATH": f"{bindir}:{os.environ['PATH']}"},
    )
    assert r.returncode == 0, r.stderr
    assert "2 memos · unparsed: 0" in r.stdout
    assert sum(1 for c in log.read_text().splitlines() if f"-C {mail} fetch" in c) == 1


def test_failed_read_exits_4(repo):
    r = run(repo, "mailboxes/cio/inbox", extra={"PIPER_MAILBOX_REPO": str(repo.parent / "gone")})
    assert r.returncode == 4
    assert "scan-inbox: mail not measured (" in r.stderr
    assert "memos" not in r.stdout


def test_missing_folder_exits_4(repo):
    r = run(repo, "mailboxes/nobody/inbox")
    assert r.returncode == 4
    assert "mail not measured" in r.stderr


def test_other_folder_read_from_disk(repo, tmp_path):
    d = tmp_path / "elsewhere"
    d.mkdir()
    (d / "x.md").write_text("---\nfrom: pard\n---\n")
    r = run(repo, str(d))
    assert r.returncode == 0, r.stderr
    assert "from:pard" in r.stdout and "1 memos" in r.stdout
