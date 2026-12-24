"""scripts/mailbox_root.py — issue 2600, plan step 3.

https://github.com/mediajunkie/piper-morgan-product/issues/2600
Pinned: the default stays in-repo until the cutover commit flips MODE; PIPER_MAILBOX_REPO wins and
means clone; PIPER_MAILBOX_MODE rehearses either mode; an unknown mode and a missing checkout are
errors (exit 3), never a guessed path.
"""

import importlib.util
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[3]
SCRIPT = ROOT / "scripts" / "mailbox_root.py"


@pytest.fixture
def mr(monkeypatch):
    monkeypatch.delenv("PIPER_MAILBOX_REPO", raising=False)
    monkeypatch.delenv("PIPER_MAILBOX_MODE", raising=False)
    spec = importlib.util.spec_from_file_location("mailbox_root_under_test", SCRIPT)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _git_init(path: Path) -> Path:
    path.mkdir(parents=True, exist_ok=True)
    subprocess.run(["git", "init", "-q", str(path)], check=True)
    return Path(
        subprocess.run(
            ["git", "-C", str(path), "rev-parse", "--show-toplevel"],
            capture_output=True,
            text=True,
            check=True,
        ).stdout.strip()
    )


def test_shipped_default_is_in_repo_until_cutover(mr):
    # The cutover commit (plan step 8) is the only change allowed to flip this.
    assert mr.MODE == "in-repo"
    assert mr.mode() == "in-repo"


def test_in_repo_root_is_the_callers_toplevel(mr, tmp_path):
    top = _git_init(tmp_path / "checkout")
    sub = top / "a" / "b"
    sub.mkdir(parents=True)
    assert mr.mailbox_repo(sub) == top
    assert mr.mailbox_root(sub) == top / "mailboxes"


def test_env_repo_wins_and_means_clone(mr, monkeypatch, tmp_path):
    monkeypatch.setenv("PIPER_MAILBOX_REPO", str(tmp_path / "clone"))
    monkeypatch.setenv("PIPER_MAILBOX_MODE", "in-repo")
    assert mr.mode() == "clone"
    assert mr.mailbox_root() == tmp_path / "clone" / "mailboxes"


def test_clone_mode_defaults_to_the_development_clone(mr, monkeypatch):
    monkeypatch.setenv("PIPER_MAILBOX_MODE", "clone")
    assert mr.mailbox_repo() == Path.home() / "Development" / "piper-morgan-mailboxes"
    assert mr.mailbox_root() == Path.home() / "Development" / "piper-morgan-mailboxes" / "mailboxes"


def test_unknown_mode_is_an_error(mr, monkeypatch):
    monkeypatch.setenv("PIPER_MAILBOX_MODE", "elsewhere")
    with pytest.raises(mr.MailboxRootError):
        mr.mode()


def test_in_repo_outside_a_checkout_is_an_error_not_a_guess(mr, tmp_path, monkeypatch):
    monkeypatch.setenv("GIT_CEILING_DIRECTORIES", str(tmp_path))
    bare = tmp_path / "not-a-repo"
    bare.mkdir()
    with pytest.raises(mr.MailboxRootError):
        mr.mailbox_root(bare)


def _cli(args, cwd, env_extra=None):
    import os

    env = {
        k: v for k, v in os.environ.items() if k not in ("PIPER_MAILBOX_REPO", "PIPER_MAILBOX_MODE")
    }
    env.update(env_extra or {})
    return subprocess.run(
        [sys.executable, str(SCRIPT), *args], cwd=cwd, env=env, capture_output=True, text=True
    )


def test_cli_prints_root_repo_and_mode(tmp_path):
    top = _git_init(tmp_path / "checkout")
    r = _cli([], top)
    assert r.returncode == 0 and r.stdout.strip() == str(top / "mailboxes")
    r = _cli(["--repo"], top)
    assert r.returncode == 0 and r.stdout.strip() == str(top)
    r = _cli(["--mode"], top, {"PIPER_MAILBOX_REPO": str(tmp_path / "c")})
    assert r.returncode == 0 and r.stdout.strip() == "clone"


def test_cli_exit_3_outside_a_checkout(tmp_path):
    bare = tmp_path / "plain"
    bare.mkdir()
    r = _cli([], bare, {"GIT_CEILING_DIRECTORIES": str(tmp_path)})
    assert r.returncode == 3
    assert "needs a git checkout" in r.stderr
    assert r.stdout == ""


def test_cli_unknown_args_exit_2(tmp_path):
    top = _git_init(tmp_path / "checkout")
    assert _cli(["--bogus"], top).returncode == 2
