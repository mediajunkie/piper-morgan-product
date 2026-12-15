"""push-main.sh --landed: record a squash landing, and only a true one (2685).

HOST 01M9W55RFD, Arch 01M9W5MCCQ. Real git against a throwaway bare origin; nothing outside the
temp folder is touched. Pinned:
- a squash of the branch, run from claude/<role>-cycle, lands with
  `Landed-Branch: <name> <tip> role=<role>` on the pushed commit;
- refused, with nothing pushed: not on a cycle branch; no such branch on origin; HEAD only part of
  the branch's change; HEAD a merge commit; a staged index (the amend
  would commit it); a claude/<role>-cycle branch (HOST 01M9W6NK78); a value that isn't a branch name; an unknown argument;
- end to end: the branch-sweep dry run then lists that branch for deletion.
"""

import os
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[3]
PUSH = ROOT / "scripts" / "push-main.sh"
SWEEP = ROOT / "scripts" / "branch-sweep.sh"
OLD = "2026-10-01T12:00:00"


class Repo:
    def __init__(self, tmp):
        self.tmp = tmp
        env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
        env.update(
            GIT_CONFIG_GLOBAL="/dev/null",
            GIT_CONFIG_NOSYSTEM="1",
            GIT_AUTHOR_NAME="t",
            GIT_AUTHOR_EMAIL="t@example.invalid",
            GIT_COMMITTER_NAME="t",
            GIT_COMMITTER_EMAIL="t@example.invalid",
            GIT_AUTHOR_DATE=OLD,
            GIT_COMMITTER_DATE=OLD,
            PATH=f"{tmp / 'bin'}:{env['PATH']}",
        )
        self.env = env
        (tmp / "bin").mkdir()
        gh = tmp / "bin" / "gh"
        gh.write_text('#!/bin/sh\ncase "$1" in\n  api) echo main ;;\n  pr) true ;;\nesac\n')
        gh.chmod(0o755)
        self.work = tmp / "work"
        self.git("init", "-q", "--bare", "-b", "main", str(tmp / "origin.git"), cwd=tmp)
        self.git("init", "-q", "-b", "main", str(self.work), cwd=tmp)
        self.git("config", "core.hooksPath", "/dev/null")
        self.git("remote", "add", "origin", str(tmp / "origin.git"))
        self.write("base.txt")
        self.git("commit", "-q", "-m", "base")
        self.git("push", "-q", "origin", "main")
        self.git("checkout", "-q", "-b", "claude/cio-cycle")

    def git(self, *args, cwd=None, check=True):
        r = subprocess.run(
            ["git", *args], cwd=cwd or self.work, env=self.env, capture_output=True, text=True
        )
        if check:
            assert r.returncode == 0, r.stderr
        return r.stdout.strip()

    def write(self, name):
        (self.work / name).write_text(name + "\n")
        self.git("add", name)

    def branch(self, name, files):
        self.git("checkout", "-q", "-b", name, "origin/main")
        for f in files:
            self.write(f)
            self.git("commit", "-q", "-m", f"add {f}")
        self.git("push", "-q", "origin", name)
        tip = self.git("rev-parse", "HEAD")
        self.git("checkout", "-q", "claude/cio-cycle")
        return tip

    def squash_on_cycle(self, files):
        for f in files:
            self.write(f)
        self.git("commit", "-q", "-m", "squash " + " ".join(files))

    def origin_main(self):
        return self.git("ls-remote", str(self.tmp / "origin.git"), "refs/heads/main").split()[0]

    def push(self, *args):
        return subprocess.run(
            ["bash", str(PUSH), *args], cwd=self.work, env=self.env, capture_output=True, text=True
        )


@pytest.fixture
def repo(tmp_path):
    return Repo(tmp_path)


def test_a_true_squash_lands_with_the_record(repo):
    tip = repo.branch("cio/feature", ["f1.txt", "f2.txt"])
    repo.squash_on_cycle(["f1.txt", "f2.txt"])
    r = repo.push("--landed", "cio/feature")
    assert r.returncode == 0, r.stderr
    landed = repo.origin_main()
    body = repo.git("log", "-1", "--format=%B", landed)
    assert f"Landed-Branch: cio/feature {tip} role=cio" in body.splitlines()


@pytest.mark.parametrize(
    "setup, args, says",
    [
        ("off_cycle", ["--landed", "cio/feature"], "claude/<role>-cycle"),
        ("squash", ["--landed", "cio/nonesuch"], "no branch cio/nonesuch on origin"),
        ("partial", ["--landed", "cio/feature"], "is not exactly"),
        ("merge", ["--landed", "cio/feature"], "not a single-parent commit"),
        ("squash", ["--landed", "bad..name"], "not a branch name"),
        ("squash", ["--bogus"], "unknown argument"),
        ("staged", ["--landed", "cio/feature"], "the index has staged changes"),
        ("squash", ["--landed", "claude/lead-cycle"], "not landable"),
    ],
)
def test_refusals_push_nothing(repo, setup, args, says):
    repo.branch("cio/feature", ["f1.txt", "f2.txt"])
    before = repo.origin_main()
    if setup == "off_cycle":
        repo.git("checkout", "-q", "-b", "cio/elsewhere")
        repo.squash_on_cycle(["f1.txt", "f2.txt"])
    elif setup == "squash":
        repo.squash_on_cycle(["f1.txt", "f2.txt"])
    elif setup == "partial":
        repo.squash_on_cycle(["f1.txt"])
    elif setup == "merge":
        repo.git("merge", "-q", "--no-ff", "-m", "merge", "origin/cio/feature")
    elif setup == "staged":
        repo.squash_on_cycle(["f1.txt", "f2.txt"])
        repo.write("stray.txt")
    r = repo.push(*args)
    assert r.returncode == 2, r.stdout + r.stderr
    assert says in r.stderr
    assert repo.origin_main() == before


def test_end_to_end_the_sweep_then_clears_the_branch(repo):
    repo.branch("cio/feature", ["f1.txt", "f2.txt"])
    repo.branch("cio/other", ["o1.txt", "o2.txt"])  # not landed: must stay
    repo.squash_on_cycle(["f1.txt", "f2.txt"])
    assert repo.push("--landed", "cio/feature").returncode == 0
    r = subprocess.run(
        ["bash", str(SWEEP), "--dry-run"],
        cwd=repo.work,
        env=repo.env,
        capture_output=True,
        text=True,
    )
    assert r.returncode == 0, r.stderr
    deletes = [
        line
        for line in r.stdout.split("### Would delete", 1)[1].split("###", 1)[0].splitlines()
        if line.startswith("- ")
    ]
    assert len(deletes) == 1 and "`cio/feature`" in deletes[0] and "landed by squash" in deletes[0]
    assert "`cio/other`" in r.stdout.split("### Work not on main", 1)[1]
