"""scripts/mailbox_root.py --ls/--show: the read API (issue 2600 step 5; HOST 01MANBMQC6)."""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

import pytest

SCRIPT = Path(__file__).resolve().parents[3] / "scripts" / "mailbox_root.py"
IDENT = {
    "GIT_AUTHOR_NAME": "t",
    "GIT_AUTHOR_EMAIL": "t@t",
    "GIT_COMMITTER_NAME": "t",
    "GIT_COMMITTER_EMAIL": "t@t",
}


def _g(*args, cwd=None):
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    env.update(IDENT)
    return subprocess.run(
        ["git", *args], cwd=cwd, capture_output=True, text=True, env=env, check=True
    ).stdout.strip()


def _commit_memo(clone: Path, rel: str, text: str) -> None:
    f = clone / rel
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(text)
    _g("add", rel, cwd=clone)
    _g("commit", "-qm", "memo", cwd=clone)
    _g("push", "-q", "origin", "HEAD:main", cwd=clone)


@pytest.fixture
def mail(tmp_path):
    origin = tmp_path / "mail.git"
    _g("init", "--bare", "-q", "-b", "main", str(origin))
    seed = tmp_path / "seed"
    _g("clone", "-q", str(origin), str(seed))
    _commit_memo(seed, "mailboxes/cio/inbox/a.md", "memo a\n")
    clone = tmp_path / "mailclone"
    _g("clone", "-q", str(origin), str(clone))
    return {"origin": origin, "seed": seed, "clone": clone, "tmp": tmp_path}


def run(*args, env_extra=None, cwd=None):
    env = {k: v for k, v in os.environ.items() if not k.startswith(("GIT_", "PIPER_MAILBOX"))}
    env.update(env_extra or {})
    return subprocess.run(
        [sys.executable, str(SCRIPT), *args], capture_output=True, text=True, env=env, cwd=cwd
    )


def clone_env(mail):
    return {"PIPER_MAILBOX_REPO": str(mail["clone"])}


def test_clone_ls_reads_origin_after_fetch(mail):
    _commit_memo(mail["seed"], "mailboxes/cio/inbox/b.md", "memo b\n")  # another seat's send
    r = run("--ls", "mailboxes/cio/inbox", env_extra=clone_env(mail))
    assert r.returncode == 0, r.stderr
    assert r.stdout.split() == ["a.md", "b.md"]


def test_clone_ls_ignores_the_clone_working_tree(mail):
    stray = mail["clone"] / "mailboxes" / "cio" / "inbox" / "stray.md"
    stray.write_text("not committed\n")
    r = run("--ls", "mailboxes/cio/inbox", env_extra=clone_env(mail))
    assert "stray.md" not in r.stdout.split()


def test_clone_reads_leave_head_and_tree_alone(mail):
    head = _g("rev-parse", "HEAD", cwd=mail["clone"])
    _commit_memo(mail["seed"], "mailboxes/cio/inbox/c.md", "memo c\n")
    run("--ls", "mailboxes/cio/inbox", env_extra=clone_env(mail))
    run("--show", "mailboxes/cio/inbox/c.md", env_extra=clone_env(mail))
    assert _g("rev-parse", "HEAD", cwd=mail["clone"]) == head
    assert _g("status", "--porcelain", cwd=mail["clone"]) == ""
    assert not (mail["clone"] / "mailboxes" / "cio" / "inbox" / "c.md").exists()


def test_clone_show_prints_origin_blob(mail):
    r = run("--show", "mailboxes/cio/inbox/a.md", env_extra=clone_env(mail))
    assert r.returncode == 0
    assert r.stdout == "memo a\n"


def test_failed_fetch_is_not_measured_never_empty(mail):
    _g("remote", "set-url", "origin", str(mail["tmp"] / "gone.git"), cwd=mail["clone"])
    r = run("--ls", "mailboxes/cio/inbox", env_extra=clone_env(mail))
    assert r.returncode == 4
    assert "mail not measured" in r.stderr
    assert r.stdout == ""


def test_missing_path_is_exit_5(mail):
    assert run("--ls", "mailboxes/nobody/inbox", env_extra=clone_env(mail)).returncode == 5
    assert run("--show", "mailboxes/cio/inbox/zz.md", env_extra=clone_env(mail)).returncode == 5


@pytest.mark.parametrize(
    "bad", ["../x", "/etc/passwd", "mailboxes/../x", "other/x", "mailboxes/./cio", "mailboxes//cio"]
)
def test_paths_outside_mailboxes_refused(mail, bad):
    for verb in ("--ls", "--show"):
        r = run(verb, bad, env_extra=clone_env(mail))
        assert r.returncode == 2
        assert r.stdout == ""


def test_inherited_git_dir_does_not_choose_the_repo(mail, tmp_path):
    other = tmp_path / "other"
    _g("init", "-q", str(other))
    env = clone_env(mail) | {"GIT_DIR": str(other / ".git"), "GIT_WORK_TREE": str(other)}
    r = run("--show", "mailboxes/cio/inbox/a.md", env_extra=env)
    assert r.returncode == 0, r.stderr
    assert r.stdout == "memo a\n"


def test_in_repo_reads_the_worktree(mail):
    wt = mail["seed"]
    (wt / "mailboxes" / "cio" / "inbox" / "local.md").write_text("local\n")
    env = {"PIPER_MAILBOX_MODE": "in-repo"}
    r = run("--ls", "mailboxes/cio/inbox", env_extra=env, cwd=wt)
    assert r.returncode == 0, r.stderr
    assert r.stdout.split() == ["a.md", "local.md"]
    r = run("--show", "mailboxes/cio/inbox/local.md", env_extra=env, cwd=wt)
    assert r.stdout == "local\n"


def test_in_repo_inherited_git_dir_ignored(mail, tmp_path):
    other = tmp_path / "other2"
    _g("init", "-q", str(other))
    env = {"PIPER_MAILBOX_MODE": "in-repo", "GIT_DIR": str(other / ".git")}
    r = run("--ls", "mailboxes/cio/inbox", env_extra=env, cwd=mail["seed"])
    assert r.returncode == 0, r.stderr
    assert "a.md" in r.stdout.split()


def test_clone_read_names_the_sha(mail):
    r = run("--ls", "mailboxes/cio/inbox", env_extra=clone_env(mail))
    sha = _g("--git-dir", str(mail["origin"]), "rev-parse", "main")
    assert f"read at {sha}" in r.stderr


def test_same_output_in_both_modes(mail):
    """One fixture through both modes (Arch, 01MANBR4XD): the cutover must not change the format."""
    _commit_memo(mail["seed"], "mailboxes/cio/inbox/.gitkeep", "")
    _commit_memo(mail["seed"], "mailboxes/cio/read/old.md", "old\n")
    _commit_memo(mail["seed"], "mailboxes/cio/inbox/b c.md", "spaced name\n")
    _commit_memo(mail["seed"], "mailboxes/cio/inbox/été — x.md", "non-ascii\n")
    in_repo = {"PIPER_MAILBOX_MODE": "in-repo"}
    for args in (
        ("--ls", "mailboxes/cio/inbox"),
        ("--ls", "mailboxes/cio"),
        ("--ls", "mailboxes"),
        ("--show", "mailboxes/cio/inbox/a.md"),
        ("--show", "mailboxes/cio/inbox/b c.md"),
        ("--tree", "mailboxes/cio"),
        ("--tree", "mailboxes/cio", "-z"),
        ("--tree", "mailboxes"),
        ("--counts",),
    ):
        a = run(*args, env_extra=in_repo, cwd=mail["seed"])
        b = run(*args, env_extra=clone_env(mail))
        assert (a.returncode, a.stdout) == (b.returncode, b.stdout), args


def test_counts_skip_dotfiles_manifest_and_subfolders(mail):
    _commit_memo(mail["seed"], "mailboxes/cio/inbox/.gitkeep", "")
    _commit_memo(mail["seed"], "mailboxes/cio/inbox/MANIFEST.md", "m\n")
    _commit_memo(mail["seed"], "mailboxes/cio/inbox/sub/deep.md", "d\n")
    _commit_memo(mail["seed"], "mailboxes/lead/inbox/x.md", "x\n")
    _commit_memo(mail["seed"], "mailboxes/web/read/y.md", "y\n")
    r = run("--counts", env_extra=clone_env(mail))
    assert r.returncode == 0, r.stderr
    assert r.stdout.splitlines() == ["cio\t1", "lead\t1"]


def test_counts_role_with_a_space(mail):
    _commit_memo(mail["seed"], "mailboxes/xian (ceo)/inbox/z.md", "z\n")
    r = run("--counts", env_extra=clone_env(mail))
    assert "xian (ceo)\t1" in r.stdout.splitlines()


def test_counts_failed_fetch_is_not_measured(mail):
    _g("remote", "set-url", "origin", str(mail["tmp"] / "gone.git"), cwd=mail["clone"])
    r = run("--counts", env_extra=clone_env(mail))
    assert r.returncode == 4
    assert r.stdout == ""


def test_hung_fetch_times_out_as_not_measured(mail, tmp_path):
    """A remote that never answers: each try gives up after PIPER_MAIL_FETCH_TIMEOUT (HOST 2)."""
    hang = tmp_path / "hang.sh"
    hang.write_text("#!/bin/sh\nsleep 30\n")
    hang.chmod(0o755)
    _g("config", "core.sshCommand", str(hang), cwd=mail["clone"])
    _g("remote", "set-url", "origin", "ssh://example.invalid/x.git", cwd=mail["clone"])
    env = clone_env(mail) | {"PIPER_MAIL_FETCH_TIMEOUT": "1"}
    r = run("--counts", env_extra=env)
    assert r.returncode == 4
    assert "no answer in 1s" in r.stderr


def test_counts_include_a_non_ascii_name(mail):
    _commit_memo(mail["seed"], "mailboxes/arch/inbox/été — x.md", "x\n")
    r = run("--counts", env_extra=clone_env(mail))
    assert "arch\t1" in r.stdout.splitlines()


def test_unresolvable_ref_after_good_fetch_is_not_measured(mail):
    """Fetch succeeds but origin/main can't be read: not measured, never "no such path"."""
    _g("config", "--unset-all", "remote.origin.fetch", cwd=mail["clone"])
    _g("update-ref", "-d", "refs/remotes/origin/main", cwd=mail["clone"])
    for args in (
        ("--ls", "mailboxes/cio/inbox"),
        ("--show", "mailboxes/cio/inbox/a.md"),
        ("--counts",),
    ):
        r = run(*args, env_extra=clone_env(mail))
        assert r.returncode == 4, (args, r.stderr)
        assert "mail not measured" in r.stderr
        assert r.stdout == ""


def test_tree_lists_files_recursively_relative_to_path(mail):
    _commit_memo(mail["seed"], "mailboxes/cio/read/old.md", "old\n")
    _commit_memo(mail["seed"], "mailboxes/cio/inbox/sub/deep.md", "d\n")
    _commit_memo(mail["seed"], "mailboxes/lead/inbox/x.md", "x\n")
    r = run("--tree", "mailboxes/cio", env_extra=clone_env(mail))
    assert r.returncode == 0, r.stderr
    assert r.stdout.splitlines() == ["inbox/a.md", "inbox/sub/deep.md", "read/old.md"]


def test_tree_one_fetch_for_the_whole_walk(mail):
    _commit_memo(mail["seed"], "mailboxes/cio/read/old.md", "old\n")
    r = run("--tree", "mailboxes", env_extra=clone_env(mail))
    assert r.returncode == 0, r.stderr
    assert r.stderr.count("read at ") == 1


def test_tree_z_is_nul_terminated(mail):
    _commit_memo(mail["seed"], "mailboxes/cio/inbox/été — x.md", "n\n")
    r = run("--tree", "mailboxes/cio/inbox", "-z", env_extra=clone_env(mail))
    assert r.returncode == 0, r.stderr
    assert r.stdout.split("\0") == ["a.md", "été — x.md", ""]


def test_tree_missing_path_is_exit_5_and_bad_path_exit_2(mail):
    assert run("--tree", "mailboxes/nobody", env_extra=clone_env(mail)).returncode == 5
    assert run("--tree", "mailboxes/../x", env_extra=clone_env(mail)).returncode == 2


def test_tree_failed_fetch_is_not_measured(mail):
    _g("remote", "set-url", "origin", str(mail["tmp"] / "gone.git"), cwd=mail["clone"])
    r = run("--tree", "mailboxes", env_extra=clone_env(mail))
    assert r.returncode == 4
    assert r.stdout == ""


def _counting_remote(mail, tmp_path):
    """A remote whose transport logs each try and then hangs."""
    log = tmp_path / "tries.log"
    hang = tmp_path / "hang.sh"
    hang.write_text(f"#!/bin/sh\necho try >> {log}\nsleep 30\n")
    hang.chmod(0o755)
    _g("config", "core.sshCommand", str(hang), cwd=mail["clone"])
    _g("remote", "set-url", "origin", "ssh://example.invalid/x.git", cwd=mail["clone"])
    return log


@pytest.mark.parametrize("tries,expected", [("1", 1), ("2", 2), ("0", 1), ("x", 3)])
def test_fetch_tries_from_the_environment(mail, tmp_path, tries, expected):
    """PIPER_MAIL_FETCH_TRIES (HOST 01MANDEEY3, Arch 01MANE1P1B): a hook sets 1. At least one try;
    a value that isn't a number means the default, 3."""
    log = _counting_remote(mail, tmp_path)
    env = clone_env(mail) | {"PIPER_MAIL_FETCH_TIMEOUT": "1", "PIPER_MAIL_FETCH_TRIES": tries}
    r = run("--counts", env_extra=env)
    assert r.returncode == 4
    assert log.read_text().count("try") == expected


def test_in_repo_tree_skips_symlinks(mail, tmp_path):
    """HOST 01MANJ4PKQ: in-repo --tree names only regular files in the tree, as clone mode can."""
    outside = tmp_path / "outside.md"
    outside.write_text("not mail\n")
    link = mail["seed"] / "mailboxes" / "cio" / "inbox" / "link.md"
    link.symlink_to(outside)
    r = run(
        "--tree", "mailboxes/cio", env_extra={"PIPER_MAILBOX_MODE": "in-repo"}, cwd=mail["seed"]
    )
    assert r.returncode == 0, r.stderr
    assert r.stdout.splitlines() == ["inbox/a.md"]
