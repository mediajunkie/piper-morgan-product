"""Three guards from the memory-only rules review, section 3 (CIO 2026-12-29):
guard-issue-edit-body, guard-log-shrink, and guard-pm-checkout's any-worktree stash rule."""

import json
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
HOOKS = ROOT / ".claude" / "hooks"


def run(hook, command, cwd):
    event = {"tool_name": "Bash", "tool_input": {"command": command}, "cwd": str(cwd)}
    r = subprocess.run(
        ["bash", str(HOOKS / hook)], input=json.dumps(event), capture_output=True, text=True
    )
    return r.returncode, r.stderr


# --- guard-issue-edit-body -------------------------------------------------------------------


@pytest.fixture
def bodies(tmp_path):
    (tmp_path / "empty.md").write_text("")
    (tmp_path / "full.md").write_text("body\n")
    return tmp_path


@pytest.mark.parametrize(
    "cmd",
    [
        "gh issue edit 1 --body-file empty.md",
        "gh issue edit 1 -F missing.md",
        "gh -R a/b issue edit 1 --body-file=empty.md",
        "gh --repo a/b issue edit 1 -Fempty.md",
        "gh issue view 1 --json body > new.md && gh issue edit 1 --body-file new.md",
    ],
)
def test_edit_with_missing_or_empty_body_is_refused(bodies, cmd):
    rc, err = run("guard-issue-edit-body.sh", cmd, bodies)
    assert rc == 2 and "missing or empty" in err


@pytest.mark.parametrize(
    "cmd",
    [
        "gh issue edit 1 --body-file full.md",
        "gh issue edit 1 -F -",
        "gh issue edit 1 --add-label x",
        "gh issue comment 1 --body-file empty.md",
        "echo 'gh issue edit 1 --body-file empty.md'",
        "cat > n.md <<'EOF'\ngh issue edit 1 --body-file empty.md\nEOF",
        "gh issue edit 1 --body-file $S/missing.md",  # can't be judged before the shell runs (Arch)
        "gh issue edit 1 --body-file ${S}/missing.md",
        'gh issue edit 1 --body-file "$(mktemp)"',
        "gh issue edit 1 -F $(mktemp)",
        "gh issue edit 1 --body-file `mktemp`",
    ],
)
def test_other_calls_pass(bodies, cmd):
    assert run("guard-issue-edit-body.sh", cmd, bodies)[0] == 0


def test_edit_body_hook_never_reads_the_file():
    src = (HOOKS / "guard_issue_edit_body.py").read_text()
    for word in ("open(", "subprocess", "os.environ", "urllib", "socket", "read_text"):
        assert word not in src


# --- guard-log-shrink ------------------------------------------------------------------------

LOG = "dev/2026/12/29/2026-12-29-1007-x-code-log.md"


@pytest.fixture
def repo(tmp_path):
    def git(*a):
        subprocess.run(["git", "-C", str(tmp_path), *a], check=True, capture_output=True)

    git("init", "-q")
    (tmp_path / LOG).parent.mkdir(parents=True)
    (tmp_path / LOG).write_text("a\nb\nc\n")
    (tmp_path / "notes.md").write_text("n\n")
    git("add", ".")
    git("-c", "user.email=t@t", "-c", "user.name=t", "commit", "-qm", "init")

    def stage(log=None, notes=None):
        if log is not None:
            (tmp_path / LOG).write_text(log)
        if notes is not None:
            (tmp_path / "notes.md").write_text(notes)
        git("add", "-A")

    return tmp_path, stage


def test_a_shorter_staged_log_is_refused(repo):
    path, stage = repo
    stage(log="a\nb\n")
    rc, err = run("guard-log-shrink.sh", "git commit -m x", path)
    assert rc == 2 and LOG in err and "+0 -1" in err


def test_dash_C_is_followed(repo, tmp_path_factory):
    path, stage = repo
    stage(log="a\n")
    other = tmp_path_factory.mktemp("elsewhere")
    assert run("guard-log-shrink.sh", f"git -C {path} commit -m x", other)[0] == 2


@pytest.mark.parametrize(
    "log,notes,cmd",
    [
        ("a\nB\nc\n", None, "git commit -m x"),  # a corrected line: one out, one in
        ("a\nb\nc\nd\n", None, "git commit -m x"),  # append
        (None, "", "git commit -m x"),  # a file that isn't a session log shrinks
        ("a\n", None, 'LOG_SHRINK_OK="dedupe" git commit -m x'),  # the override
        ("a\n", None, "git status"),
        ("a\n", None, "echo 'git commit -m x'"),
    ],
)
def test_allowed(repo, log, notes, cmd):
    path, stage = repo
    stage(log=log, notes=notes)
    assert run("guard-log-shrink.sh", cmd, path)[0] == 0


def test_outside_a_repo_fails_open(tmp_path):
    assert run("guard-log-shrink.sh", "git commit -m x", tmp_path)[0] == 0


# --- guard-pm-checkout: the any-worktree stash rule ------------------------------------------


@pytest.mark.parametrize(
    "cmd",
    [
        "git stash -u",
        "git stash push --include-untracked",
        "git stash -a",
        "git -C /x stash push -u",
        "git stash --all",
    ],
)
def test_untagged_untracked_stash_is_refused_anywhere(tmp_path, cmd):
    rc, err = run("guard-pm-checkout.sh", cmd, tmp_path)
    assert rc == 2 and "stash rule, any worktree" in err


@pytest.mark.parametrize(
    "cmd",
    [
        "git stash push -u -m cio-x",
        "git stash push --message=cio-x -u",
        "git stash push -um cio-x",
        "git stash list",
        "git stash apply abc123",
        "git stash show",
    ],
)
def test_tagged_or_read_only_stash_passes(tmp_path, cmd):
    assert run("guard-pm-checkout.sh", cmd, tmp_path)[0] == 0
