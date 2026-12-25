"""memo-volume.py v3: totals and days from mailbox_root.py --added (issue 2600 step 5, option (b)).

No memo text is read, so seats and words are v4-only from 12-24; a failed mail read prints
"v3: NOT MEASURED" and exits 3, never a table of zero.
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
PT = dt.timezone(dt.timedelta(hours=-8))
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


def put(work: Path, rels: list[str], when: int):
    for rel in rels:
        f = work / rel
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text("---\nfrom: cxo\n---\nsome words here\n")
    _g("add", "-A", "mailboxes", cwd=work)
    _g("commit", "-qm", "m", cwd=work, when=when)


@pytest.fixture
def repo(tmp_path):
    origin = tmp_path / "pub.git"
    _g("init", "--bare", "-q", "-b", "main", str(origin))
    work = tmp_path / "pub"
    _g("clone", "-q", str(origin), str(work))
    (work / "scripts").mkdir()
    for s in ("memo-volume.py", "mailbox_root.py"):
        shutil.copy2(ROOT / "scripts" / s, work / "scripts" / s)
    # A v4 stub that measures nothing, so the exit code is v3's own.
    (work / "scripts" / "mail4.py").write_text(
        "def fetch_tip():\n    return None\n\n\ndef all_messages(tip):\n    return []\n"
    )
    _g("add", "scripts", cwd=work)
    _g("commit", "-qm", "scripts", cwd=work, when=NOW - 10 * 86400)
    # In time order, as commits land (git log --since stops at the first commit older than it).
    put(work, ["mailboxes/arch/inbox/old.md"], NOW - 9 * 86400)  # before the window
    # one memo to two roles (a cc copy shares the name): counted once
    put(work, ["mailboxes/arch/inbox/m1.md", "mailboxes/host/inbox/m1.md"], NOW - 3 * 86400)
    put(work, ["mailboxes/arch/inbox/m2.md", "mailboxes/arch/inbox/MANIFEST.md"], NOW - 2 * 86400)
    put(work, ["mailboxes/arch/read/r.md"], NOW - 2 * 86400 + 60)  # filing is not a new memo
    _g("push", "-q", "origin", "HEAD:main", cwd=work)
    return work


def run(work: Path, extra=None):
    env = {k: v for k, v in os.environ.items() if not k.startswith(("GIT_", "PIPER_MAIL"))}
    env["PIPER_MAIL_FETCH_TRIES"] = "1"
    env.update(extra or {})
    since = (dt.date.today() - dt.timedelta(days=7)).isoformat()
    until = (dt.date.today() + dt.timedelta(days=1)).isoformat()
    return subprocess.run(
        [sys.executable, "scripts/memo-volume.py", since, until],
        cwd=work,
        capture_output=True,
        text=True,
        env=env,
    )


def test_v3_totals_and_days_without_reading_memo_text(repo):
    r = run(repo)
    head = next(ln for ln in r.stdout.splitlines() if ln.startswith("v3 ("))
    assert head.startswith("v3 (mailboxes/): 2 memos over 8 days")
    assert "seats and words v4-only from 2026-12-24" in head
    row = next(ln for ln in r.stdout.splitlines() if ln.strip().startswith("all "))
    assert row.split()[:2] == ["all", "2"]
    assert "v4 only" in row
    assert "cxo" not in r.stdout.split("v4 (")[0]  # the from: line is never read
    assert r.returncode == 0, r.stdout


def test_v3_failed_read_is_not_measured_and_exits_3(repo):
    _g("remote", "set-url", "origin", str(repo.parent / "gone.git"), cwd=repo)
    r = run(repo)
    assert "v3: NOT MEASURED (" in r.stdout
    assert "v3 (mailboxes/):" not in r.stdout
    assert r.returncode == 3
