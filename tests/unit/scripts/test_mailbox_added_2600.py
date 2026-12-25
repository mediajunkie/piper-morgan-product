"""scripts/mailbox_root.py --added: the history read (issue 2600 step 5; HOST 01MANMFW8B, Arch 01MANMMR6S)."""

from __future__ import annotations

import os
import subprocess
import sys
import time
from pathlib import Path

import pytest

SCRIPT = Path(__file__).resolve().parents[3] / "scripts" / "mailbox_root.py"
DAY = 86400
# Every fixture commit is T0 + n days; T0 is 40 days ago, so a window ending now fits in 92 days.
T0 = (int(time.time()) // DAY - 40) * DAY


def iso(t: int) -> str:
    return subprocess.run(
        [
            sys.executable,
            "-c",
            f"import datetime;print(datetime.datetime.fromtimestamp({t},datetime.timezone.utc).isoformat())",
        ],
        capture_output=True,
        text=True,
        check=True,
    ).stdout.strip()


def utc(t: int) -> str:
    import datetime

    return datetime.datetime.fromtimestamp(t, datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _g(*args, cwd=None, when=None, who=("t", "t@t")):
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    env.update(
        GIT_AUTHOR_NAME=who[0],
        GIT_AUTHOR_EMAIL=who[1],
        GIT_COMMITTER_NAME=who[0],
        GIT_COMMITTER_EMAIL=who[1],
    )
    if when is not None:
        env.update(GIT_AUTHOR_DATE=f"@{when} +0000", GIT_COMMITTER_DATE=f"@{when} +0000")
    return subprocess.run(
        ["git", *args], cwd=cwd, capture_output=True, text=True, env=env, check=True
    ).stdout.strip()


def add(repo: Path, rel: str, when: int, msg: str = "memo", who=("t", "t@t"), push=True):
    f = repo / rel
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(rel + "\n")
    _g("add", rel, cwd=repo)
    _g("commit", "-qm", msg, cwd=repo, when=when, who=who)
    if push:
        _g("push", "-q", "origin", "HEAD:main", cwd=repo)
    return _g("rev-parse", "HEAD", cwd=repo)


def make_repo(tmp: Path, name: str):
    origin = tmp / f"{name}.git"
    _g("init", "--bare", "-q", "-b", "main", str(origin))
    work = tmp / f"{name}-work"
    _g("clone", "-q", str(origin), str(work))
    return origin, work


@pytest.fixture
def mail(tmp_path):
    origin, seed = make_repo(tmp_path, "mail")
    _g("commit", "-q", "--allow-empty", "-m", "root", cwd=seed, when=T0)
    _g("push", "-q", "origin", "HEAD:main", cwd=seed)
    root = _g("rev-parse", "HEAD", cwd=seed)
    add(seed, "mailboxes/cio/inbox/a.md", T0 + 1 * DAY)
    add(seed, "mailboxes/cio/inbox/b.md", T0 + 3 * DAY)
    add(seed, "mailboxes/lead/inbox/x.md", T0 + 4 * DAY)
    add(seed, "mailboxes/cio/inbox/c d.md", T0 + 5 * DAY)
    clone = tmp_path / "mailclone"
    _g("clone", "-q", str(origin), str(clone))
    return {"origin": origin, "seed": seed, "clone": clone, "tmp": tmp_path, "base": root}


def run(*args, env_extra=None, cwd=None):
    env = {k: v for k, v in os.environ.items() if not k.startswith(("GIT_", "PIPER_MAIL"))}
    env.update(env_extra or {})
    return subprocess.run(
        [sys.executable, str(SCRIPT), *args], capture_output=True, text=True, env=env, cwd=cwd
    )


def clone_env(mail, **extra):
    return {"PIPER_MAILBOX_REPO": str(mail["clone"]), "PIPER_MAIL_BASE": mail["base"], **extra}


def test_lists_additions_after_since_oldest_first_with_sha(mail):
    r = run("--added", iso(T0 + 2 * DAY), "mailboxes/cio/inbox", env_extra=clone_env(mail))
    assert r.returncode == 0, r.stderr
    assert r.stdout.splitlines() == [f"{utc(T0 + 3 * DAY)}\tb.md", f"{utc(T0 + 5 * DAY)}\tc d.md"]
    assert r.stderr.count("read at ") == 1


def test_until_closes_the_window(mail):
    r = run(
        "--added",
        iso(T0),
        "--until",
        iso(T0 + 3 * DAY),
        "mailboxes/cio/inbox",
        env_extra=clone_env(mail),
    )
    assert r.stdout.splitlines() == [f"{utc(T0 + 1 * DAY)}\ta.md", f"{utc(T0 + 3 * DAY)}\tb.md"]


def test_same_output_in_both_modes(mail):
    for args in (
        ("--added", iso(T0), "mailboxes/cio/inbox"),
        ("--added", iso(T0), "mailboxes"),
        ("--added", iso(T0), "mailboxes/cio/inbox", "-z"),
    ):
        a = run(*args, env_extra={"PIPER_MAILBOX_MODE": "in-repo"}, cwd=mail["seed"])
        b = run(*args, env_extra=clone_env(mail))
        assert (a.returncode, a.stdout) == (b.returncode, b.stdout), args
        assert a.returncode == 0, a.stderr


def test_z_is_nul_terminated(mail):
    add(mail["seed"], "mailboxes/cio/inbox/été — x.md", T0 + 6 * DAY)
    r = run(
        "--added", iso(T0 + 5 * DAY + 1), "mailboxes/cio/inbox", "-z", env_extra=clone_env(mail)
    )
    assert r.stdout.split("\0") == [f"{utc(T0 + 6 * DAY)}\tété — x.md", ""]


def test_filing_is_an_addition_under_read(mail):
    s = mail["seed"]
    (s / "mailboxes/cio/read").mkdir(parents=True)
    _g("mv", "mailboxes/cio/inbox/a.md", "mailboxes/cio/read/a.md", cwd=s)
    _g("commit", "-qm", "file", cwd=s, when=T0 + 7 * DAY)
    _g("push", "-q", "origin", "HEAD:main", cwd=s)
    r = run("--added", iso(T0 + 6 * DAY), "mailboxes/cio/read", env_extra=clone_env(mail))
    assert r.stdout.splitlines() == [f"{utc(T0 + 7 * DAY)}\ta.md"]


def test_memo_filed_on_a_merged_side_is_still_found(mail):
    """git log with a pathspec simplifies history: a merge whose inbox matches one parent drops the
    other side, so a memo added and filed there vanished from the listing (found on the real repo,
    12-24). --full-history keeps it."""
    s = mail["seed"]
    base = _g("rev-parse", "HEAD", cwd=s)
    _g("checkout", "-qb", "side", cwd=s)
    add(s, "mailboxes/cio/inbox/quick.md", T0 + 8 * DAY, push=False)
    (s / "mailboxes/cio/read").mkdir(parents=True, exist_ok=True)
    _g("mv", "mailboxes/cio/inbox/quick.md", "mailboxes/cio/read/quick.md", cwd=s)
    _g("commit", "-qm", "file", cwd=s, when=T0 + 8 * DAY + 60)
    _g("checkout", "-q", "main", cwd=s)
    assert _g("rev-parse", "HEAD", cwd=s) == base
    add(s, "docs/other.md", T0 + 8 * DAY + 120, push=False)
    _g("merge", "-q", "--no-ff", "-m", "merge", "side", cwd=s, when=T0 + 8 * DAY + 180)
    _g("push", "-q", "origin", "HEAD:main", cwd=s)
    r = run("--added", iso(T0 + 7 * DAY), "mailboxes/cio/inbox", env_extra=clone_env(mail))
    assert r.stdout.splitlines() == [f"{utc(T0 + 8 * DAY)}\tquick.md"]


def test_a_merge_is_not_counted_twice(mail):
    s = mail["seed"]
    _g("checkout", "-qb", "side2", cwd=s)
    add(s, "mailboxes/cio/inbox/m.md", T0 + 9 * DAY, push=False)
    _g("checkout", "-q", "main", cwd=s)
    add(s, "docs/o.md", T0 + 9 * DAY + 60, push=False)
    _g("merge", "-q", "--no-ff", "-m", "merge", "side2", cwd=s, when=T0 + 9 * DAY + 120)
    _g("push", "-q", "origin", "HEAD:main", cwd=s)
    r = run(
        "--added", iso(T0 + 8 * DAY + DAY // 2), "mailboxes/cio/inbox", env_extra=clone_env(mail)
    )
    assert r.stdout.splitlines() == [f"{utc(T0 + 9 * DAY)}\tm.md"]


def test_output_never_carries_commit_author_or_subject(mail):
    """HOST: a commit's time and paths only; the public repo's commits can name outside people."""
    add(
        mail["seed"],
        "mailboxes/cio/inbox/z.md",
        T0 + 10 * DAY,
        msg="SUBJECT-MARK-7731 body",
        who=("Zelda Outsider", "zelda@outside.example"),
    )
    for extra in ({}, {"PIPER_MAIL_ADDED_MAX": "1"}):
        r = run("--added", iso(T0), "mailboxes/cio/inbox", env_extra=clone_env(mail, **extra))
        for mark in ("SUBJECT-MARK-7731", "Zelda", "outside.example"):
            assert mark not in r.stdout and mark not in r.stderr


def test_failed_fetch_is_not_measured(mail):
    _g("remote", "set-url", "origin", str(mail["tmp"] / "gone.git"), cwd=mail["clone"])
    r = run("--added", iso(T0), "mailboxes/cio/inbox", env_extra=clone_env(mail))
    assert r.returncode == 4
    assert r.stdout == ""


def test_commit_cap_is_not_measured_never_short(mail):
    r = run(
        "--added",
        iso(T0),
        "mailboxes/cio/inbox",
        env_extra=clone_env(mail, PIPER_MAIL_ADDED_MAX="2"),
    )
    assert r.returncode == 4
    assert r.stdout == ""


def test_cap_variable_cannot_raise_the_cap(mail):
    r = run(
        "--added",
        iso(T0),
        "mailboxes/cio/inbox",
        env_extra=clone_env(mail, PIPER_MAIL_ADDED_MAX="999999"),
    )
    assert r.returncode == 0, r.stderr


@pytest.mark.parametrize(
    "args",
    [
        (
            "--added",
            "2026-01-01T00:00:00+00:00",
            "--until",
            "2026-06-01T00:00:00+00:00",
            "mailboxes",
        ),
        ("--added", "not-a-time", "mailboxes"),
        (
            "--added",
            "2026-02-01T00:00:00+00:00",
            "--until",
            "2026-01-01T00:00:00+00:00",
            "mailboxes",
        ),
        ("--added", "2026-01-01T00:00:00+00:00", "mailboxes/../x"),
        ("--added", "mailboxes"),
    ],
)
def test_bad_input_is_exit_2(mail, args):
    r = run(*args, env_extra=clone_env(mail))
    assert r.returncode == 2
    assert r.stdout == ""


def test_missing_path_is_exit_5(mail):
    r = run("--added", iso(T0), "mailboxes/nobody", env_extra=clone_env(mail))
    assert r.returncode == 5


def test_seed_and_catch_up_never_read_as_additions(tmp_path):
    """Arch: the mail repo starts with a bulk seed and a catch-up. Before the cutover the history
    comes from the public checkout; after it, from MAIL_BASE..sha."""
    _, pub = make_repo(tmp_path, "pub")
    add(pub, "mailboxes/cio/inbox/old1.md", T0 + 1 * DAY)
    add(pub, "mailboxes/cio/inbox/old2.md", T0 + 2 * DAY)
    _g("rm", "-rq", "mailboxes", cwd=pub)
    _g("commit", "-qm", "cutover", cwd=pub, when=T0 + 3 * DAY)
    _g("push", "-q", "origin", "HEAD:main", cwd=pub)
    cut = T0 + 3 * DAY
    origin, seed = make_repo(tmp_path, "mail")
    for i in range(40):
        f = seed / f"mailboxes/cio/read/archive{i}.md"
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(f"{i}\n")
    (seed / "mailboxes/cio/inbox").mkdir(parents=True)
    (seed / "mailboxes/cio/inbox/old2.md").write_text("old2\n")
    _g("add", "mailboxes", cwd=seed)
    _g("commit", "-qm", "seed", cwd=seed, when=cut + 60)
    _g("push", "-q", "origin", "HEAD:main", cwd=seed)
    base = add(seed, "mailboxes/cio/inbox/catchup.md", cut + 120)
    add(seed, "mailboxes/cio/inbox/new1.md", T0 + 4 * DAY)
    clone = tmp_path / "mailclone"
    _g("clone", "-q", str(origin), str(clone))
    env = {
        "PIPER_MAILBOX_REPO": str(clone),
        "PIPER_MAIL_CUTOVER_TIME": str(cut),
        "PIPER_MAIL_BASE": base,
    }
    r = run("--added", iso(T0), "mailboxes/cio/inbox", env_extra=env, cwd=pub)
    assert r.returncode == 0, r.stderr
    assert r.stdout.splitlines() == [
        f"{utc(T0 + 1 * DAY)}\told1.md",
        f"{utc(T0 + 2 * DAY)}\told2.md",
        f"{utc(T0 + 4 * DAY)}\tnew1.md",
    ]
    r = run("--added", iso(T0), "mailboxes/cio/read", env_extra=env, cwd=pub)
    assert r.returncode == 0, r.stderr
    assert r.stdout == ""


def test_committer_time_not_author_time(mail):
    """Arch: a rebased commit keeps its author time; "new since" means when it landed."""
    s = mail["seed"]
    f = s / "mailboxes/cio/inbox/late.md"
    f.write_text("late\n")
    _g("add", "mailboxes/cio/inbox/late.md", cwd=s)
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    env.update(
        GIT_AUTHOR_NAME="t",
        GIT_AUTHOR_EMAIL="t@t",
        GIT_COMMITTER_NAME="t",
        GIT_COMMITTER_EMAIL="t@t",
        GIT_AUTHOR_DATE=f"@{T0 + 1 * DAY} +0000",
        GIT_COMMITTER_DATE=f"@{T0 + 11 * DAY} +0000",
    )
    subprocess.run(["git", "commit", "-qm", "late"], cwd=s, env=env, check=True)
    _g("push", "-q", "origin", "HEAD:main", cwd=s)
    r = run("--added", iso(T0 + 10 * DAY), "mailboxes/cio/inbox", env_extra=clone_env(mail))
    assert r.stdout.splitlines() == [f"{utc(T0 + 11 * DAY)}\tlate.md"]


def test_clone_mode_without_a_cutover_base_refuses(mail):
    """Arch 01MANNHTT6: with no MAIL_BASE, clone history starts at the seed; never read it."""
    for extra in ({}, {"PIPER_MAIL_CUTOVER_TIME": str(T0)}):
        env = {"PIPER_MAILBOX_REPO": str(mail["clone"]), **extra}
        r = run("--added", iso(T0), "mailboxes/cio/inbox", env_extra=env)
        assert r.returncode == 4
        assert r.stdout == ""
        assert "MAIL_BASE" in r.stderr
