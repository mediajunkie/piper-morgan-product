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


# --archive-pre-v4 (HOST ruling 01MB98HMD2, 2027-01-01): archived, not read; a date cut in the tool.

OLD = "memo-x-to-cio-old-ask-2026-10-14.md"
OLD2 = "reply-y-to-cio-2026-11-23.md"
NEW = "memo-z-to-cio-fresh-2026-11-24.md"
RULING = "01MB98HMD2RWQHYDNFWV9Y7QCD"


@pytest.fixture
def oldmail(mail):
    seed = mail["tmp"] / "seed"
    _g("pull", "-q", "origin", "main", cwd=seed)
    inbox = seed / "mailboxes" / "cio" / "inbox"
    for n in (OLD, OLD2, NEW):
        (inbox / n).write_text(f"{n}\n")
    _g("add", "mailboxes", cwd=seed)
    _g("commit", "-qm", "old mail", cwd=seed)
    _g("push", "-q", "origin", "HEAD:main", cwd=seed)
    return mail


def test_archive_moves_to_archive_not_read(oldmail):
    r = run(oldmail, "cio", "--archive-pre-v4", RULING, OLD, OLD2)
    assert r.returncode == 0, r.stderr
    assert "archived 2, not read" in r.stdout
    for n in (OLD, OLD2):
        assert on_origin(oldmail, f"mailboxes/cio/archive-pre-v4/{n}")
        assert not on_origin(oldmail, f"mailboxes/cio/inbox/{n}")
        assert not on_origin(oldmail, f"mailboxes/cio/read/{n}")
    msg = _g("--git-dir", str(oldmail["origin"]), "log", "-1", "--format=%B", "main")
    assert "2 pre-v4 files archived, not read" in msg and RULING in msg


def test_archive_refuses_whole_batch_on_a_name_on_or_after_the_cut(oldmail):
    before = tip(oldmail)
    r = run(oldmail, "cio", "--archive-pre-v4", RULING, OLD, NEW)
    assert r.returncode == 1
    assert NEW in r.stderr
    assert tip(oldmail) == before
    assert on_origin(oldmail, f"mailboxes/cio/inbox/{OLD}")


def test_archive_refuses_a_name_without_a_date(oldmail):
    before = tip(oldmail)
    r = run(oldmail, "cio", "--archive-pre-v4", RULING, "a.md")
    assert r.returncode == 1
    assert tip(oldmail) == before


def test_archive_needs_a_ruling_id(oldmail):
    before = tip(oldmail)
    for args in (("--archive-pre-v4", OLD), ("--archive-pre-v4", "yes-please", OLD)):
        r = run(oldmail, "cio", *args)
        assert r.returncode == 2
    assert tip(oldmail) == before


def test_plain_filing_still_goes_to_read(oldmail):
    r = run(oldmail, "cio", NEW)
    assert r.returncode == 0, r.stderr
    assert on_origin(oldmail, f"mailboxes/cio/read/{NEW}")
    assert not on_origin(oldmail, f"mailboxes/cio/archive-pre-v4/{NEW}")


def test_archive_refuses_a_path_over_the_lint_limit(oldmail):
    # 01-01: archive-pre-v4 is 9 characters longer than inbox; 23 moved paths crossed 180 and main went red.
    from importlib import util

    spec = util.spec_from_file_location("lint", SCRIPT.parent / "mailbox_filename_lint.py")
    lint = util.module_from_spec(spec)
    spec.loader.exec_module(lint)
    prefix = "mailboxes/cio/archive-pre-v4/"
    long_name = (
        "m-"
        + "x" * (lint.MAX_PATH_LENGTH - len(prefix) - len("m--2026-10-14.md") + 1)
        + "-2026-10-14.md"
    )
    assert len(prefix + long_name) == lint.MAX_PATH_LENGTH + 1
    assert len("mailboxes/cio/inbox/" + long_name) <= lint.MAX_PATH_LENGTH
    seed = oldmail["tmp"] / "seed"
    _g("pull", "-q", "origin", "main", cwd=seed)
    (seed / "mailboxes" / "cio" / "inbox" / long_name).write_text("long\n")
    _g("add", "mailboxes", cwd=seed)
    _g("commit", "-qm", "long", cwd=seed)
    _g("push", "-q", "origin", "HEAD:main", cwd=seed)
    before = tip(oldmail)
    r = run(oldmail, "cio", "--archive-pre-v4", RULING, OLD, long_name)
    assert r.returncode == 1
    assert "over the filename lint" in r.stderr
    assert tip(oldmail) == before
    assert on_origin(oldmail, f"mailboxes/cio/inbox/{OLD}")
    r = run(oldmail, "cio", long_name)
    assert r.returncode == 0, r.stderr
