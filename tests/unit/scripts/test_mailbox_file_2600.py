"""scripts/mailbox_file.py: filing built from origin/main, no working tree (issue 2600 step 5)."""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

import pytest

SCRIPT = Path(__file__).resolve().parents[3] / "scripts" / "mailbox_file.py"
ENV_GIT = {
    "GIT_AUTHOR_NAME": "t",
    "GIT_AUTHOR_EMAIL": "t@t",
    "GIT_COMMITTER_NAME": "t",
    "GIT_COMMITTER_EMAIL": "t@t",
}


def _g(*args, cwd=None):
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    env.update(ENV_GIT)
    return subprocess.run(
        ["git", *args], cwd=cwd, capture_output=True, text=True, env=env, check=True
    ).stdout.strip()


@pytest.fixture
def mail(tmp_path):
    origin = tmp_path / "mail.git"
    _g("init", "--bare", "-q", "-b", "main", str(origin))
    seed = tmp_path / "seed"
    _g("clone", "-q", str(origin), str(seed))
    inbox = seed / "mailboxes" / "cio" / "inbox"
    inbox.mkdir(parents=True)
    (inbox / "a.md").write_text("memo a\n")
    (inbox / "b.md").write_text("memo b\n")
    read = seed / "mailboxes" / "cio" / "read"
    read.mkdir()
    (read / "b.md").write_text("other b\n")
    (inbox / "c.md").write_text("memo c\n")
    (read / "c.md").write_text("memo c\n")
    _g("add", "mailboxes", cwd=seed)
    _g("commit", "-qm", "seed", cwd=seed)
    _g("push", "-q", "origin", "HEAD:main", cwd=seed)
    clone = tmp_path / "mailclone"
    _g("clone", "-q", str(origin), str(clone))
    return {"origin": origin, "clone": clone, "tmp": tmp_path}


def run(mail, *args, extra_env=None):
    env = {k: v for k, v in os.environ.items() if not k.startswith(("GIT_", "PIPER_MAILBOX"))}
    env.update(ENV_GIT)
    env["PIPER_MAILBOX_REPO"] = str(mail["clone"])
    env.update(extra_env or {})
    return subprocess.run(
        [sys.executable, str(SCRIPT), *args],
        capture_output=True,
        text=True,
        env=env,
        cwd=mail["tmp"],
    )


def on_origin(mail, path):
    r = subprocess.run(
        ["git", "--git-dir", str(mail["origin"]), "cat-file", "-e", f"main:{path}"],
        capture_output=True,
    )
    return r.returncode == 0


def tip(mail):
    return _g("--git-dir", str(mail["origin"]), "rev-parse", "main")


def test_files_one_memo_from_origin(mail):
    r = run(mail, "cio", "a.md")
    assert r.returncode == 0, r.stderr
    assert on_origin(mail, "mailboxes/cio/read/a.md")
    assert not on_origin(mail, "mailboxes/cio/inbox/a.md")
    assert _g("--git-dir", str(mail["origin"]), "show", "main:mailboxes/cio/read/a.md") == "memo a"


def test_clone_working_tree_and_head_untouched(mail):
    head = _g("rev-parse", "HEAD", cwd=mail["clone"])
    run(mail, "cio", "a.md")
    assert _g("status", "--porcelain", cwd=mail["clone"]) == ""
    assert _g("rev-parse", "HEAD", cwd=mail["clone"]) == head
    assert (mail["clone"] / "mailboxes" / "cio" / "inbox" / "a.md").exists()


def test_missing_inbox_memo_refused_nothing_pushed(mail):
    before = tip(mail)
    r = run(mail, "cio", "a.md", "nope.md")
    assert r.returncode == 1
    assert "nope.md" in r.stderr
    assert tip(mail) == before


def test_read_copy_with_other_content_refused(mail):
    before = tip(mail)
    r = run(mail, "cio", "b.md")
    assert r.returncode == 1
    assert "other content" in r.stderr
    assert tip(mail) == before


def test_read_copy_with_same_content_drops_inbox_half(mail):
    r = run(mail, "cio", "c.md")
    assert r.returncode == 0, r.stderr
    assert on_origin(mail, "mailboxes/cio/read/c.md")
    assert not on_origin(mail, "mailboxes/cio/inbox/c.md")


def test_inherited_git_dir_does_not_choose_the_repo(mail, tmp_path):
    other = tmp_path / "other"
    _g("init", "-q", str(other))
    r = run(
        mail,
        "cio",
        "a.md",
        extra_env={
            "GIT_DIR": str(other / ".git"),
            "GIT_WORK_TREE": str(other),
            "GIT_INDEX_FILE": str(other / ".git" / "index"),
        },
    )
    assert r.returncode == 0, r.stderr
    assert on_origin(mail, "mailboxes/cio/read/a.md")
    assert not (other / ".git" / "index").exists()


def test_ssh_remote_refused(mail):
    _g("remote", "set-url", "origin", "git@example.invalid:x/y.git", cwd=mail["clone"])
    r = run(mail, "cio", "a.md")
    assert r.returncode == 1
    assert "SSH" in r.stderr


def test_missing_clone_refused(mail, tmp_path):
    r = run(mail, "cio", "a.md", extra_env={"PIPER_MAILBOX_REPO": str(tmp_path / "none")})
    assert r.returncode == 1


@pytest.mark.parametrize("bad", ["MANIFEST.md", "../x.md", "sub/x.md"])
def test_non_memo_names_refused(mail, bad):
    before = tip(mail)
    r = run(mail, "cio", bad)
    assert r.returncode == 1
    assert tip(mail) == before


@pytest.mark.parametrize("role", ["../x", "cio/inbox", ".hidden", "xian (ceo)"])
def test_non_plain_roles_refused(mail, role):
    before = tip(mail)
    r = run(mail, role, "a.md")
    assert r.returncode == 1
    assert "plain role folder name" in r.stderr
    assert tip(mail) == before


def test_unknown_role_refused(mail):
    before = tip(mail)
    r = run(mail, "nosuch", "a.md")
    assert r.returncode == 1
    assert "no mailboxes/nosuch/inbox" in r.stderr
    assert tip(mail) == before


def test_usage(mail):
    assert run(mail).returncode == 2
    assert run(mail, "cio").returncode == 2
