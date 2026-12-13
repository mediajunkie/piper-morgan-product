"""2672: a test run never inherits a caller's repository.

On 12-13 11:36 PT the pre-push hook ran unit tests with git's hook variables (GIT_DIR, ...) in
their environment, and three tests' own git calls set the shared repo's core.bare=true and
user=test. tests/conftest.py now drops every `git rev-parse --local-env-vars` variable at import.
This test replays the incident: one of those tests, run under GIT_DIR pointed at a throwaway
repo's worktree (the absolute form a hook gets), must leave that repo's config unchanged.
"""

import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
VICTIM = "tests/unit/scripts/test_pre_push_pass_key_paths.py"


def _git(cwd, *args):
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    env.update(GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1")
    return subprocess.run(
        ["git", *args], cwd=cwd, env=env, check=True, capture_output=True, text=True
    ).stdout.strip()


def _config(repo):
    return _git(repo, "config", "--file", str(repo / ".git" / "config"), "--list")


def test_a_caller_s_git_dir_never_reaches_a_test(tmp_path):
    main = tmp_path / "main"
    _git(tmp_path, "init", "-q", str(main))
    _git(
        main,
        "-c",
        "user.name=x",
        "-c",
        "user.email=x@x",
        "commit",
        "-q",
        "--allow-empty",
        "-m",
        "s",
    )
    _git(main, "worktree", "add", "-q", str(tmp_path / "wt"), "-b", "wt")
    git_dir = _git(tmp_path / "wt", "rev-parse", "--absolute-git-dir")
    before = _config(main)

    env = dict(os.environ, GIT_DIR=git_dir)
    r = subprocess.run(
        [sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", VICTIM],
        cwd=ROOT,
        env=env,
        capture_output=True,
        text=True,
    )
    assert r.returncode == 0, r.stdout[-2000:]
    after = _config(main)
    assert after == before
    assert "core.bare=true" not in after and "test@example.invalid" not in after
