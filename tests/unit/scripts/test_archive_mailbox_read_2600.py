"""scripts/archive-mailbox-read.py: quarterly archive built from origin/main, no working tree.

Issue 2600 step 5 class (b). Every test runs against a temporary bare "origin" and a clone of it,
never the real repo or real mail. Each of HOST's eight conditions is pinned by a test named
below it in the module.
"""

from __future__ import annotations

import importlib.util
import os
import subprocess
import sys
from pathlib import Path

import pytest

SCRIPT = Path(__file__).resolve().parents[3] / "scripts" / "archive-mailbox-read.py"
ENV_GIT = {
    "GIT_AUTHOR_NAME": "t",
    "GIT_AUTHOR_EMAIL": "t@t",
    "GIT_COMMITTER_NAME": "t",
    "GIT_COMMITTER_EMAIL": "t@t",
}
TODAY = "2026-12-26"
LONG = "2026-07-01-" + "x" * 140 + ".md"

READ = {
    "fm-q3.md": "---\ndate: 2026-07-01\nfrom: lead\n---\nbody\n",
    "2026-08-02-name-q3.md": "no front matter\n",
    "2026-01-05-q1.md": "q1\n",
    "2026-12-01-fm-wins.md": "---\ndate: 2026-05-01\n---\nq2 by front matter\n",
    "2026-12-20-current.md": "current quarter\n",
    "nodate.md": "undated\n",
    "MANIFEST.md": "| manifest |\n",
    "2025-01-01-not-md.txt": "not a memo\n",
    "2026-02-01-dup.md": "live copy\n",
    "archive/2026-Q1/2026-02-01-dup.md": "archived copy\n",
    "archive/2026-Q1/2026-03-01-old.md": "already archived\n",
    LONG: "too long once archived\n",
}
MOVED = {
    "fm-q3.md": "2026-Q3",
    "2026-08-02-name-q3.md": "2026-Q3",
    "2026-01-05-q1.md": "2026-Q1",
    "2026-12-01-fm-wins.md": "2026-Q2",
}
KEPT = ["2026-12-20-current.md", "nodate.md", "MANIFEST.md", "2025-01-01-not-md.txt"]
KEPT += ["2026-02-01-dup.md", LONG]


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
    for name, text in READ.items():
        p = seed / "mailboxes" / "cio" / "read" / name
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text)
    (seed / "mailboxes" / "cio" / "inbox").mkdir(parents=True)
    (seed / "mailboxes" / "cio" / "inbox" / "2026-01-01-unread.md").write_text("unread\n")
    (seed / "mailboxes" / "exec" / "read").mkdir(parents=True)
    (seed / "mailboxes" / "exec" / "read" / "2026-07-01-e.md").write_text("exec memo\n")
    (seed / "README.md").write_text("readme\n")
    _g("add", ".", cwd=seed)
    _g("commit", "-qm", "seed", cwd=seed)
    _g("push", "-q", "origin", "HEAD:main", cwd=seed)
    clone = tmp_path / "mailclone"
    _g("clone", "-q", str(origin), str(clone))
    wt = tmp_path / "wt"  # the caller's own checkout: its branch names the role
    _g("init", "-q", "-b", "claude/cio-cycle", str(wt))
    return {"origin": origin, "clone": clone, "seed": seed, "wt": wt, "tmp": tmp_path}


def run(mail, *args, extra_env=None, cwd=None):
    env = {k: v for k, v in os.environ.items() if not k.startswith(("GIT_", "PIPER_MAIL"))}
    env.update(ENV_GIT)
    env["PIPER_MAILBOX_REPO"] = str(mail["clone"])
    env.update(extra_env or {})
    return subprocess.run(
        [sys.executable, str(SCRIPT), "--today", TODAY, *args],
        capture_output=True,
        text=True,
        env=env,
        cwd=cwd or mail["wt"],
    )


def on_origin(mail, path):
    r = subprocess.run(
        ["git", "--git-dir", str(mail["origin"]), "cat-file", "-e", f"main:{path}"],
        capture_output=True,
    )
    return r.returncode == 0


def tip(mail):
    return _g("--git-dir", str(mail["origin"]), "rev-parse", "main")


def changes(mail, a, b):
    out = _g("--git-dir", str(mail["origin"]), "diff-tree", "-r", "--no-renames", "--raw", a, b)
    rows = []
    for line in out.splitlines():
        meta, path = line.split("\t", 1)
        _, _, _, new, status = meta.split()
        old = meta.split()[2]
        rows.append((status, path, old, new))
    return rows


def push_hook(mail, body):
    hook = mail["origin"] / "hooks" / "pre-receive"
    hook.write_text("#!/bin/sh\n" + body)
    hook.chmod(0o755)


# ── dry run and the normal path ─────────────────────────────────────────────────────────────────


def test_dry_run_pushes_nothing_and_reports_counts(mail):
    before = tip(mail)
    r = run(mail)
    assert r.returncode == 0, r.stderr
    assert tip(mail) == before
    assert "DRY-RUN" in r.stdout
    assert "4 file(s) eligible" in r.stdout
    assert "2026-Q3: 2 file(s)" in r.stdout
    assert "left in place: 1 file(s) in 2026-Q4 or later" in r.stdout
    assert "left in place: 1 file(s) with no extractable date" in r.stdout
    assert "left in place: 1 file(s) whose archived path would exceed" in r.stdout
    assert "left in place: 1 file(s) whose archive copy already exists" in r.stdout


def test_execute_archives_completed_quarters_and_keeps_the_rest(mail):
    r = run(mail, "--execute")
    assert r.returncode == 0, r.stderr
    assert "archived 4" in r.stdout
    for name, q in MOVED.items():
        assert on_origin(mail, f"mailboxes/cio/read/archive/{q}/{name}"), name
        assert not on_origin(mail, f"mailboxes/cio/read/{name}"), name
    for name in KEPT:
        assert on_origin(mail, f"mailboxes/cio/read/{name}"), name
    shown = _g(
        "--git-dir", str(mail["origin"]), "show", "main:mailboxes/cio/read/archive/2026-Q3/fm-q3.md"
    )
    assert shown == READ["fm-q3.md"].strip()
    dup = "main:mailboxes/cio/read/archive/2026-Q1/2026-02-01-dup.md"
    assert _g("--git-dir", str(mail["origin"]), "show", dup) == "archived copy"


def test_second_execute_has_nothing_to_move(mail):
    assert run(mail, "--execute").returncode == 0
    before = tip(mail)
    r = run(mail, "--execute")
    assert r.returncode == 0, r.stderr
    assert "nothing to move" in r.stdout
    assert tip(mail) == before


def test_clone_and_caller_working_trees_untouched(mail):
    head = _g("rev-parse", "HEAD", cwd=mail["clone"])
    assert run(mail, "--execute").returncode == 0
    assert _g("status", "--porcelain", cwd=mail["clone"]) == ""
    assert _g("rev-parse", "HEAD", cwd=mail["clone"]) == head
    assert (mail["clone"] / "mailboxes" / "cio" / "read" / "fm-q3.md").exists()
    assert not (mail["clone"] / "mailboxes" / "cio" / "read" / "archive" / "2026-Q3").exists()
    assert list(mail["wt"].iterdir()) == [mail["wt"] / ".git"]


def test_builds_on_origin_tip_not_a_stale_clone(mail):
    (mail["seed"] / "mailboxes" / "cio" / "read" / "2026-04-01-late.md").write_text("late\n")
    _g("add", ".", cwd=mail["seed"])
    _g("commit", "-qm", "late", cwd=mail["seed"])
    _g("push", "-q", "origin", "HEAD:main", cwd=mail["seed"])
    r = run(mail, "--execute")
    assert r.returncode == 0, r.stderr
    assert on_origin(mail, "mailboxes/cio/read/archive/2026-Q2/2026-04-01-late.md")


# ── condition 1: fast-forward only; a rejection re-fetches and rebuilds; never a force ─────────


def _load(monkeypatch, mail):
    for k in list(os.environ):
        if k.startswith(("GIT_", "PIPER_MAIL")):
            monkeypatch.delenv(k, raising=False)
    for k, v in ENV_GIT.items():
        monkeypatch.setenv(k, v)
    monkeypatch.setenv("PIPER_MAILBOX_REPO", str(mail["clone"]))
    spec = importlib.util.spec_from_file_location("archive_mailbox_read_t", SCRIPT)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def test_rejected_push_refetches_rebuilds_and_never_forces(mail, monkeypatch, capsys):
    mod = _load(monkeypatch, mail)
    stale = _g("rev-parse", "origin/main", cwd=mail["clone"])
    # Another seat lands a commit after our clone last fetched.
    (mail["seed"] / "other.md").write_text("concurrent\n")
    _g("add", ".", cwd=mail["seed"])
    _g("commit", "-qm", "concurrent", cwd=mail["seed"])
    _g("push", "-q", "origin", "HEAD:main", cwd=mail["seed"])
    concurrent = tip(mail)
    real_fetch = mod.mf._fetch
    calls = []

    def fetch(repo):
        calls.append(1)
        return stale if len(calls) == 1 else real_fetch(repo)  # first build on the old tip

    monkeypatch.setattr(mod.mf, "_fetch", fetch)
    assert mod.archive("cio", TODAY, "2026-Q4", True) == 0
    err = capsys.readouterr().err
    assert "push rejected, rebuilding on the new tip (attempt 1)" in err
    assert len(calls) == 2
    new = tip(mail)
    assert _g("--git-dir", str(mail["origin"]), "rev-parse", f"{new}^") == concurrent
    assert on_origin(mail, "other.md")
    assert on_origin(mail, "mailboxes/cio/read/archive/2026-Q3/fm-q3.md")


# ── condition 2: loud failure, no fallback ─────────────────────────────────────────────────────


def test_push_always_rejected_exits_nonzero_nothing_moved(mail):
    push_hook(mail, "echo 'hook says no' >&2\nexit 1\n")
    before = tip(mail)
    r = run(mail, "--execute")
    assert r.returncode == 1
    assert "push rejected after 6 attempts; nothing was archived" in r.stderr
    assert tip(mail) == before
    assert _g("status", "--porcelain", cwd=mail["clone"]) == ""
    assert (mail["clone"] / "mailboxes" / "cio" / "read" / "fm-q3.md").exists()


def test_auth_failure_stops_at_once(mail):
    push_hook(mail, "echo 'remote: Authentication failed' >&2\nexit 1\n")
    r = run(mail, "--execute")
    assert r.returncode == 1
    assert "authentication" in r.stderr
    assert "attempt 2" not in r.stderr


def test_missing_clone_is_a_loud_error(mail, tmp_path):
    r = run(mail, "--execute", extra_env={"PIPER_MAILBOX_REPO": str(tmp_path / "none")})
    assert r.returncode == 1
    assert "⛔" in r.stderr


def test_fetch_failure_is_a_loud_error(mail, tmp_path):
    _g("remote", "set-url", "origin", str(tmp_path / "gone.git"), cwd=mail["clone"])
    r = run(mail, "--execute")
    assert r.returncode == 1
    assert "fetch" in r.stderr


# ── condition 3: SSH remote refused ────────────────────────────────────────────────────────────


@pytest.mark.parametrize("url", ["git@example.invalid:x/y.git", "ssh://git@example.invalid/x"])
def test_ssh_remote_refused(mail, url):
    _g("remote", "set-url", "origin", url, cwd=mail["clone"])
    r = run(mail)
    assert r.returncode == 1
    assert "SSH" in r.stderr


# ── condition 4: ROLE is a plain folder name ───────────────────────────────────────────────────


@pytest.mark.parametrize("role", ["../x", "cio/read", ".hidden", "xian (ceo)", "-x"])
def test_non_plain_roles_refused(mail, role):
    before = tip(mail)
    r = run(mail, f"--role={role}", "--other-role", "--execute")
    assert r.returncode == 1
    assert "plain role folder name" in r.stderr
    assert tip(mail) == before


def test_branch_role_that_is_not_plain_refused(mail, tmp_path):
    wt = tmp_path / "badwt"
    _g("init", "-q", "-b", "claude/a.b-cycle", str(wt))
    r = run(mail, "--execute", cwd=wt)
    assert r.returncode == 1
    assert "plain role folder name" in r.stderr


def test_role_without_read_folder_refused(mail):
    r = run(mail, "--role", "nosuch", "--other-role")
    assert r.returncode == 1
    assert "no mailboxes/nosuch/read" in r.stderr


# ── condition 5: own role by default; another role only with --other-role ──────────────────────


def test_default_role_comes_from_branch(mail):
    r = run(mail, "--execute")
    assert r.returncode == 0, r.stderr
    assert "role=cio" in r.stdout
    assert on_origin(mail, "mailboxes/exec/read/2026-07-01-e.md")


def test_other_role_without_flag_refused(mail):
    before = tip(mail)
    r = run(mail, "--role", "exec", "--execute")
    assert r.returncode == 1
    assert "--other-role" in r.stderr
    assert tip(mail) == before


def test_other_role_with_flag_archives_that_role_only(mail):
    r = run(mail, "--role", "exec", "--other-role", "--execute")
    assert r.returncode == 0, r.stderr
    assert on_origin(mail, "mailboxes/exec/read/archive/2026-Q3/2026-07-01-e.md")
    assert on_origin(mail, "mailboxes/cio/read/fm-q3.md")


def test_own_role_named_needs_no_flag(mail):
    assert run(mail, "--role", "cio").returncode == 0


def test_no_cycle_branch_and_no_role_refused(mail, tmp_path):
    wt = tmp_path / "plain"
    _g("init", "-q", "-b", "main", str(wt))
    r = run(mail, cwd=wt)
    assert r.returncode == 1
    assert "not on a claude/<role>-cycle branch" in r.stderr
    r = run(mail, "--role", "cio", cwd=wt)
    assert r.returncode == 1
    assert "--other-role" in r.stderr


def test_help_says_what_other_role_is_for():
    r = subprocess.run([sys.executable, str(SCRIPT), "--help"], capture_output=True, text=True)
    assert r.returncode == 0
    assert "--other-role" in r.stdout
    assert "Each role normally archives its own" in " ".join(r.stdout.split())


# ── condition 6: counts, not file names ────────────────────────────────────────────────────────


@pytest.mark.parametrize("execute", [False, True])
def test_output_names_no_memo(mail, execute):
    r = run(mail, *(["--execute"] if execute else []))
    assert r.returncode == 0, r.stderr
    for name in [*READ, "2026-01-01-unread.md"]:
        assert Path(name).name not in r.stdout + r.stderr, name


def test_commit_message_names_no_memo(mail):
    assert run(mail, "--execute").returncode == 0
    msg = _g("--git-dir", str(mail["origin"]), "log", "-1", "--format=%B", "main")
    assert "archive 4 read memos" in msg
    for name in READ:
        assert Path(name).name not in msg


# ── condition 7: inherited GIT_DIR, GIT_WORK_TREE, GIT_INDEX_FILE cleared ──────────────────────


def test_inherited_git_env_chooses_neither_repo_nor_role(mail, tmp_path):
    other = tmp_path / "other"
    _g("init", "-q", "-b", "claude/exec-cycle", str(other))
    r = run(
        mail,
        "--execute",
        extra_env={
            "GIT_DIR": str(other / ".git"),
            "GIT_WORK_TREE": str(other),
            "GIT_INDEX_FILE": str(other / ".git" / "index"),
        },
    )
    assert r.returncode == 0, r.stderr
    assert "role=cio" in r.stdout
    assert on_origin(mail, "mailboxes/cio/read/archive/2026-Q3/fm-q3.md")
    assert not (other / ".git" / "index").exists()


# ── condition 8: no delete except the source half of each move ─────────────────────────────────


def test_only_deletes_are_sources_of_moves(mail):
    before = tip(mail)
    assert run(mail, "--execute").returncode == 0
    rows = changes(mail, before, tip(mail))
    deleted = {p: old for s, p, old, _ in rows if s == "D"}
    added = {p: new for s, p, _, new in rows if s == "A"}
    assert {s for s, *_ in rows} == {"A", "D"}
    assert len(deleted) == len(added) == 4
    for src, blob in deleted.items():
        name = src.rsplit("/", 1)[1]
        dst = f"mailboxes/cio/read/archive/{MOVED[name]}/{name}"
        assert added[dst] == blob


# ── review follow-ups (HOST 01MASWWVY2, Arch 01MASWQ7MD, 12-26) ─────────────────────────────────


def test_current_quarter_override_refused_with_execute(mail):
    before = tip(mail)
    r = run(mail, "--current-quarter", "2099-Q1", "--execute")
    assert r.returncode == 1
    assert "--current-quarter is for tests and dry runs" in r.stderr
    assert tip(mail) == before


def test_current_quarter_override_still_works_for_a_dry_run(mail):
    before = tip(mail)
    r = run(mail, "--current-quarter", "2099-Q1")
    assert r.returncode == 0, r.stderr
    assert "current_quarter=2099-Q1" in r.stdout
    assert tip(mail) == before
