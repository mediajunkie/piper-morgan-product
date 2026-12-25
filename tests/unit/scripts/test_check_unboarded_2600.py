"""check-unboarded-pm-items.sh reads mail history through mailbox_root.py --added (issue 2600 step 5).

Surfaces 1 (a role's read/) and 2 (PM's retired inbox) used `git log --diff-filter=A` on the
caller's HEAD. They now ask mailbox_root.py, which fetches and reads origin/main in whichever repo
holds the mail, and a failed read prints "mail not measured", never a clean zero (HOST's rule).
"""

from __future__ import annotations

import os
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[3]
SCRIPTS = ("check-unboarded-pm-items.sh", "mailbox_root.py")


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


def memo(work: Path, rel: str, to: str, cc: str = "", push: bool = True):
    f = work / rel
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(f"---\nfrom: lead\nto: {to}\ncc: {cc}\n---\n\nbody\n")
    _g("add", rel, cwd=work)
    _g("commit", "-qm", "mail", cwd=work)
    if push:
        _g("push", "-q", "origin", "HEAD:main", cwd=work)


@pytest.fixture
def repo(tmp_path):
    origin = tmp_path / "pub.git"
    _g("init", "--bare", "-q", "-b", "main", str(origin))
    work = tmp_path / "pub"
    _g("clone", "-q", str(origin), str(work))
    (work / "scripts").mkdir()
    for s in SCRIPTS:
        shutil.copy2(ROOT / "scripts" / s, work / "scripts" / s)
    (work / ".gitignore").write_text("dev/state/\n")
    _g("add", "scripts", ".gitignore", cwd=work)
    _g("commit", "-qm", "scripts", cwd=work)
    _g("push", "-q", "origin", "HEAD:main", cwd=work)
    memo(work, "mailboxes/cio/read/a-to-pm.md", "xian")
    memo(work, "mailboxes/cio/read/b-cc-pm.md", "cio", cc="xian")
    return work


def day_ago() -> str:
    import datetime

    return (datetime.datetime.now() - datetime.timedelta(days=1)).strftime("%Y-%m-%dT%H:%M:%S")


def run(work: Path, *args, role: str = "cio", since: str | None = None, extra: dict | None = None):
    env = {k: v for k, v in os.environ.items() if not k.startswith(("GIT_", "PIPER_MAIL"))}
    if since is not None:
        env["BOARD_SINCE"] = since
    env.update(extra or {})
    return subprocess.run(
        ["bash", "scripts/check-unboarded-pm-items.sh", role, "--scope=role", *args],
        cwd=work,
        capture_output=True,
        text=True,
        env=env,
    )


def test_window_over_92_days_is_not_measured(repo):
    r = run(repo, since="2000-01-01T00:00:00")
    assert r.returncode == 0
    assert "mail not measured (mailbox_root.py --added exit 2)" in r.stdout
    assert "of not measured" not in r.stdout


def test_to_pm_counted_cc_not(repo):
    r = run(repo, since=day_ago())
    assert r.returncode == 0, r.stderr
    assert "a-to-pm.md" in r.stdout
    assert "b-cc-pm.md" not in r.stdout
    assert "→ 1 of 2 triaged memos name PM" in r.stdout


def test_reads_origin_main_not_an_unpushed_commit(repo):
    memo(repo, "mailboxes/cio/read/c-local.md", "xian", push=False)
    r = run(repo, since=day_ago())
    assert "c-local.md" not in r.stdout
    assert "→ 1 of 2 triaged memos name PM" in r.stdout


def test_missing_read_folder_is_empty_not_unmeasured(repo):
    r = run(repo, role="lead", since=day_ago())
    assert r.returncode == 0
    assert "→ 0 of 0 triaged memos" in r.stdout
    assert "not measured" not in r.stdout


def test_failed_fetch_is_not_measured_and_keeps_the_window(repo):
    _g("remote", "set-url", "origin", str(repo.parent / "gone.git"), cwd=repo)
    marker = repo / "dev" / "state" / "cio-last-pm-scan"
    r = run(repo, "--since-last-scan", "--record", extra={"PIPER_MAIL_FETCH_TRIES": "1"})
    assert r.returncode == 0
    assert "mail not measured (mailbox_root.py --added exit 4)" in r.stdout
    assert "none addressed to PM" not in r.stdout
    assert "NOT recording the scan time" in r.stdout
    assert not marker.exists()


def test_measured_scan_records_the_marker(repo):
    marker = repo / "dev" / "state" / "cio-last-pm-scan"
    r = run(repo, "--since-last-scan", "--record")
    assert r.returncode == 0
    assert "recorded scan time" in r.stdout
    assert marker.exists()


def test_one_fetch_per_scan(repo, tmp_path):
    """Arch 01MANQXKYH: the first read pins the sha; every later --added and --show uses it."""
    real = subprocess.run(["which", "git"], capture_output=True, text=True).stdout.strip()
    bindir = tmp_path / "bin"
    bindir.mkdir()
    log = tmp_path / "git-calls"
    wrapper = bindir / "git"
    wrapper.write_text(
        f'#!/bin/sh\nfor a in "$@"; do [ "$a" = fetch ] && echo fetch >> "{log}"; done\nexec "{real}" "$@"\n'
    )
    wrapper.chmod(0o755)
    r = run(
        repo,
        since=day_ago(),
        extra={"PATH": f"{bindir}:{os.environ['PATH']}"},
    )
    assert r.returncode == 0, r.stderr
    assert "→ 1 of 2 triaged memos name PM" in r.stdout
    assert log.read_text().count("fetch") == 1


def test_a_memo_on_origin_not_yet_merged_is_read_at_the_pinned_sha(repo, tmp_path):
    """In-repo, --show unpinned reads the worktree; pinned, it reads the commit --added listed."""
    other = tmp_path / "other"
    _g("clone", "-q", str(repo.parent / "pub.git"), str(other))
    memo(other, "mailboxes/cio/read/c-from-elsewhere.md", "xian")
    r = run(repo, since=day_ago())
    assert r.returncode == 0, r.stderr
    assert "c-from-elsewhere.md" in r.stdout
    assert "→ 2 of 3 triaged memos name PM" in r.stdout
