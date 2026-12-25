"""mailbox_root.py under PIPER_MAIL_AT: one fetch per reader run, one snapshot (Arch 01MANQXKYH).

The pinned sha is used without fetching; it must be a full sha already in the repo, else "mail
not measured" (exit 4) with nothing printed. In in-repo mode --show, --ls and --tree read the
pinned commit, not the worktree, so a reader's history read and file reads agree.
"""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

import pytest

SCRIPT = Path(__file__).resolve().parents[3] / "scripts" / "mailbox_root.py"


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


def commit(work: Path, rel: str, text: str) -> str:
    f = work / rel
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(text)
    _g("add", rel, cwd=work)
    _g("commit", "-qm", "m", cwd=work)
    _g("push", "-q", "origin", "HEAD:main", cwd=work)
    return _g("rev-parse", "HEAD", cwd=work)


@pytest.fixture
def mail(tmp_path):
    origin = tmp_path / "mail.git"
    _g("init", "--bare", "-q", "-b", "main", str(origin))
    seed = tmp_path / "seed"
    _g("clone", "-q", str(origin), str(seed))
    old = commit(seed, "mailboxes/cio/inbox/a.md", "v1\n")
    new = commit(seed, "mailboxes/cio/inbox/a.md", "v2\n")
    clone = tmp_path / "clone"
    _g("clone", "-q", str(origin), str(clone))
    return {"tmp": tmp_path, "seed": seed, "clone": clone, "old": old, "new": new}


def run(*args, env_extra=None, cwd=None):
    env = {k: v for k, v in os.environ.items() if not k.startswith(("GIT_", "PIPER_MAIL"))}
    env["PIPER_MAIL_FETCH_TRIES"] = "1"
    env.update(env_extra or {})
    return subprocess.run(
        [sys.executable, str(SCRIPT), *args], capture_output=True, env=env, cwd=cwd
    )


def test_pinned_reads_make_no_fetch(mail):
    clone = mail["clone"]
    _g("remote", "set-url", "origin", str(mail["tmp"] / "gone.git"), cwd=clone)
    env = {"PIPER_MAILBOX_REPO": str(clone)}
    assert run("--show", "mailboxes/cio/inbox/a.md", env_extra=env).returncode == 4
    pin = {**env, "PIPER_MAIL_AT": mail["new"]}
    for _ in range(3):
        r = run("--show", "mailboxes/cio/inbox/a.md", env_extra=pin)
        assert r.returncode == 0 and r.stdout == b"v2\n"
        assert f"read at {mail['new']}".encode() in r.stderr
    assert run("--tree", "mailboxes/cio", env_extra=pin).stdout == b"inbox/a.md\n"
    assert run("--ls", "mailboxes/cio/inbox", env_extra=pin).stdout == b"a.md\n"


def test_pin_reads_that_commit_not_a_newer_one(mail):
    env = {"PIPER_MAILBOX_REPO": str(mail["clone"]), "PIPER_MAIL_AT": mail["old"]}
    r = run("--show", "mailboxes/cio/inbox/a.md", env_extra=env)
    assert r.returncode == 0 and r.stdout == b"v1\n"


def test_in_repo_pin_reads_the_commit_not_the_worktree(mail):
    seed = mail["seed"]
    (seed / "mailboxes/cio/inbox/a.md").write_text("uncommitted\n")
    (seed / "mailboxes/cio/inbox/local.md").write_text("x\n")
    plain = run("--show", "mailboxes/cio/inbox/a.md", cwd=seed)
    assert plain.stdout == b"uncommitted\n"
    pin = {"PIPER_MAIL_AT": mail["new"]}
    assert run("--show", "mailboxes/cio/inbox/a.md", env_extra=pin, cwd=seed).stdout == b"v2\n"
    assert run("--ls", "mailboxes/cio/inbox", env_extra=pin, cwd=seed).stdout == b"a.md\n"
    assert run("--tree", "mailboxes/cio", env_extra=pin, cwd=seed).stdout == b"inbox/a.md\n"


@pytest.mark.parametrize("bad", ["HEAD", "main", "--all", "abc123", "0" * 39, "G" * 40])
def test_a_pin_that_isnt_a_full_sha_is_not_measured(mail, bad):
    env = {"PIPER_MAILBOX_REPO": str(mail["clone"]), "PIPER_MAIL_AT": bad}
    r = run("--show", "mailboxes/cio/inbox/a.md", env_extra=env)
    assert r.returncode == 4 and r.stdout == b""
    assert b"not a full 40-hex sha" in r.stderr


def test_a_pin_not_in_the_repo_is_not_measured(mail):
    env = {"PIPER_MAILBOX_REPO": str(mail["clone"]), "PIPER_MAIL_AT": "1" * 40}
    r = run("--ls", "mailboxes/cio/inbox", env_extra=env)
    assert r.returncode == 4 and r.stdout == b""
    assert b"is not a commit in the mail repo here" in r.stderr


def test_added_under_a_pin_makes_no_fetch(mail):
    seed = mail["seed"]
    _g("remote", "set-url", "origin", str(mail["tmp"] / "gone.git"), cwd=seed)
    import datetime

    since = (datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(days=1)).isoformat()
    assert run("--added", since, "mailboxes/cio", cwd=seed).returncode == 4
    r = run("--added", since, "mailboxes/cio", env_extra={"PIPER_MAIL_AT": mail["new"]}, cwd=seed)
    assert r.returncode == 0
    assert r.stdout.decode().rstrip().endswith("\tinbox/a.md")
