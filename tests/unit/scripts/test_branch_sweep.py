"""branch-sweep.sh: a branch landed by squash is deleted only on a matching landing record (2685).

Concept: docs/internal/operations/branch-sweep.md; HOST's five conditions, 01M9W55RFD.

Every run here is `--dry-run` against a throwaway origin in a temp folder, with a stand-in `gh`,
so no test deletes anything anywhere. Pinned:
- a squash-landed branch with a record whose tip, role and landing commit all hold: would delete;
- the tip moved after landing: kept, in its own list;
- the record's role does not own the branch's prefix: kept, refused;
- the landing commit is not on main: kept, refused;
- keep file and open pull request still skip a recorded branch;
- no records at all: the sweep behaves as before (cherry-clean deleted, squash-landed listed);
- the per-run ceiling holds extra deletions.
"""

import os
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[3]
SWEEP = ROOT / "scripts" / "branch-sweep.sh"
OLD = "2026-10-01T12:00:00"


def _env(tmp):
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
        FAKE_PR_HEADS=str(tmp / "pr-heads.txt"),
    )
    return env


class Repo:
    def __init__(self, tmp):
        self.tmp, self.env = tmp, _env(tmp)
        self.work = tmp / "work"
        bin_ = tmp / "bin"
        bin_.mkdir()
        gh = bin_ / "gh"
        gh.write_text(
            '#!/bin/sh\ncase "$1" in\n  api) echo main ;;\n'
            '  pr) cat "$FAKE_PR_HEADS" 2>/dev/null || true ;;\nesac\n'
        )
        gh.chmod(0o755)
        (tmp / "pr-heads.txt").write_text("")
        self.git("init", "-q", "--bare", "-b", "main", str(tmp / "origin.git"), cwd=tmp)
        self.git("init", "-q", "-b", "main", str(self.work), cwd=tmp)
        self.git("remote", "add", "origin", str(tmp / "origin.git"))
        self.commit("base.txt", "base\n", "base")
        self.base = self.sha("HEAD")
        self.git("push", "-q", "origin", "main")

    def git(self, *args, cwd=None):
        r = subprocess.run(
            ["git", "-c", "core.hooksPath=/dev/null", *args],
            cwd=cwd or self.work,
            env=self.env,
            capture_output=True,
            text=True,
        )
        assert r.returncode == 0, r.stderr
        return r.stdout.strip()

    def sha(self, ref):
        return self.git("rev-parse", ref)

    def commit(self, name, text, msg):
        (self.work / name).write_text(text)
        self.git("add", name)
        self.git("commit", "-q", "-m", msg)

    def branch(self, name, files):
        """A branch off main with one commit per file; pushed. Returns its tip."""
        self.git("checkout", "-q", "-b", name, "main")
        for f in files:
            self.commit(f, f + "\n", f"add {f}")
        self.git("push", "-q", "origin", name)
        tip = self.sha("HEAD")
        self.git("checkout", "-q", "main")
        return tip

    def squash(self, files, trailer=None, onto="main", line=None):
        """Land files on `onto` as one commit, optionally with a Landed-Branch trailer and/or a body line."""
        self.git("checkout", "-q", onto)
        for f in files:
            (self.work / f).write_text(f + "\n")
            self.git("add", f)
        msg = "squash " + " ".join(files) + (f"\n\n{line}" if line else "")
        msg += f"\n\nLanded-Branch: {trailer}" if trailer else ""
        self.git("commit", "-q", "-m", msg)
        self.git("push", "-q", "origin", onto)
        landing = self.sha("HEAD")
        self.git("checkout", "-q", "main")
        return landing

    def sweep(self, **extra):
        env = dict(self.env, **extra)
        r = subprocess.run(
            ["bash", str(SWEEP), "--dry-run"],
            cwd=self.work,
            env=env,
            capture_output=True,
            text=True,
        )
        assert r.returncode == 0, r.stderr
        return r.stdout


def section(report, heading):
    """The bullet lines under the first heading that starts with `heading`."""
    out, on = [], False
    for line in report.splitlines():
        if line.startswith("### "):
            on = line[4:].startswith(heading)
            continue
        if on and line.startswith("- "):
            out.append(line)
    return out


def names(lines):
    return {line.split("`")[1] for line in lines if "`" in line}


@pytest.fixture
def repo(tmp_path):
    return Repo(tmp_path)


# Branches whose record matters have two commits: a one-commit branch squashed unchanged is
# cherry-clean, and the old rule already deletes it whatever the record says.


def test_a_recorded_squash_landing_is_deleted_and_says_how(repo):
    tip = repo.branch("cio/sq", ["s1.txt", "s2.txt"])
    landing = repo.squash(["s1.txt", "s2.txt"], f"cio/sq {tip} role=cio")
    report = repo.sweep()
    gone = section(report, "Would delete")
    assert names(gone) == {"cio/sq"}
    assert f"landed by squash in `{landing[:10]}`" in gone[0]


def test_a_branch_moved_after_landing_is_kept_and_shown(repo):
    tip = repo.branch("cio/moved", ["m1.txt"])
    repo.squash(["m1.txt"], f"cio/moved {tip} role=cio")
    repo.git("checkout", "-q", "cio/moved")
    repo.commit("m2.txt", "m2\n", "more after landing")
    repo.git("push", "-q", "origin", "cio/moved")
    repo.git("checkout", "-q", "main")
    report = repo.sweep()
    assert names(section(report, "Landed by squash, then moved")) == {"cio/moved"}
    assert "cio/moved" not in names(section(report, "Would delete"))
    assert "cio/moved" not in names(section(report, "Work not on main"))


def test_a_record_from_another_role_is_refused(repo):
    tip = repo.branch("lead/theirs", ["l1.txt", "l2.txt"])
    repo.squash(["l1.txt", "l2.txt"], f"lead/theirs {tip} role=cio")
    report = repo.sweep()
    refused = section(report, "Landing record refused")
    assert names(refused) == {"lead/theirs"} and "role `cio`" in refused[0]
    assert "lead/theirs" not in names(section(report, "Would delete"))


def test_a_claude_role_prefix_is_owned(repo):
    tip = repo.branch("claude/cio-cycle-x", ["c1.txt", "c2.txt"])
    repo.squash(["c1.txt", "c2.txt"], f"claude/cio-cycle-x {tip} role=cio")
    assert names(section(repo.sweep(), "Would delete")) == {"claude/cio-cycle-x"}


def test_a_cycle_branch_is_never_deleted(repo):
    """HOST 01M9W6NK78: claude/<role>-cycle is a seat's own branch; skipped with a true record and
    when cherry-clean, though its tip is past the 14-day floor."""
    tip = repo.branch("claude/cio-cycle", ["y1.txt", "y2.txt"])
    repo.squash(["y1.txt", "y2.txt"], f"claude/cio-cycle {tip} role=cio")
    repo.branch("claude/lead-cycle", [])
    report = repo.sweep()
    assert names(section(report, "Would delete")) == set()
    assert "2 cycle branch" in report
    assert "cio-cycle" not in "".join(section(report, "Landing record refused"))


def test_a_landing_commit_not_on_main_is_refused(repo):
    tip = repo.branch("cio/side", ["d1.txt"])
    repo.git("checkout", "-q", "-b", "records", "main")
    repo.git("push", "-q", "origin", "records")
    repo.squash(["d1.txt"], f"cio/side {tip} role=cio", onto="records")
    report = repo.sweep(BRANCH_SWEEP_RECORDS_REF="origin/records")
    refused = section(report, "Landing record refused")
    assert "cio/side" in names(refused) and any("is not on main" in r for r in refused)
    assert "cio/side" not in names(section(report, "Would delete"))


def test_keep_file_and_open_pr_still_skip_a_recorded_branch(repo):
    tk = repo.branch("cio/kept", ["k1.txt"])
    tp = repo.branch("cio/inpr", ["p1.txt"])
    repo.squash(["k1.txt"], f"cio/kept {tk} role=cio")
    repo.squash(["p1.txt"], f"cio/inpr {tp} role=cio")
    (repo.work / ".github").mkdir()
    (repo.work / ".github" / "branch-keep.txt").write_text("cio/kept  # reason\n")
    (repo.tmp / "pr-heads.txt").write_text("cio/inpr\n")
    report = repo.sweep()
    assert names(section(report, "Would delete")) == set()
    assert "1 keep file, 1 open pull request" in report


def test_no_records_behaves_as_before(repo):
    tip = repo.branch("cio/sq", ["s1.txt", "s2.txt"])
    repo.squash(["s1.txt", "s2.txt"], f"cio/sq {tip} role=cio")
    repo.branch("cio/plain", ["q1.txt"])
    repo.git("cherry-pick", "cio/plain")
    repo.git("push", "-q", "origin", "main")
    report = repo.sweep(BRANCH_SWEEP_RECORDS_REF=repo.base)  # a ref with no trailers in its history
    assert names(section(report, "Would delete")) == {"cio/plain"}
    assert "cio/sq" in names(section(report, "Work not on main"))
    assert "Landing record refused" not in report and "then moved" not in report


def test_the_ceiling_holds_extra_deletions(repo):
    t1 = repo.branch("cio/a", ["a1.txt", "a2.txt"])
    t2 = repo.branch("cio/b", ["b1.txt", "b2.txt"])
    repo.squash(["a1.txt", "a2.txt"], f"cio/a {t1} role=cio")
    repo.squash(["b1.txt", "b2.txt"], f"cio/b {t2} role=cio")
    report = repo.sweep(BRANCH_SWEEP_MAX_DELETE="1")
    assert len(section(report, "Would delete")) == 1
    assert len(section(report, "Held by the run's ceiling")) == 1
    assert names(section(report, "Would delete")) | names(
        section(report, "Held by the run's ceiling")
    ) == {"cio/a", "cio/b"}


def test_a_malformed_trailer_is_ignored(repo):
    repo.branch("cio/bad", ["x1.txt", "x2.txt"])
    repo.squash(["x1.txt", "x2.txt"], "cio/bad not-a-sha role=cio")
    report = repo.sweep()
    assert "cio/bad" not in names(section(report, "Would delete"))
    assert "cio/bad" in names(section(report, "Work not on main"))


def test_a_forged_trailer_naming_an_unlanded_branch_is_refused(repo):
    """Arch 01M9W5MCCQ: the record must be true. This commit names cio/real but holds other work."""
    tip = repo.branch("cio/real", ["r1.txt", "r2.txt"])
    repo.squash(["unrelated.txt"], f"cio/real {tip} role=cio")
    report = repo.sweep()
    refused = section(report, "Landing record refused")
    assert names(refused) == {"cio/real"} and "does not hold this branch's change" in refused[0]
    assert "cio/real" not in names(section(report, "Would delete"))


def test_a_partial_landing_is_refused(repo):
    """The landing holds only part of the branch: not a delete."""
    tip = repo.branch("cio/half", ["h1.txt", "h2.txt"])
    repo.squash(["h1.txt"], f"cio/half {tip} role=cio")
    report = repo.sweep()
    assert names(section(report, "Landing record refused")) == {"cio/half"}


# 12-30 (Exec 01MB57GJ5M, HOST 01MB57AP56): the squash commit's own "Squash of <branch> at <sha>" line
# is read as a record when there is no Landed-Branch trailer. The tree check stays the only proof.


def test_a_squash_of_line_lands_a_branch(repo):
    tip = repo.branch("cio/line", ["l1.txt", "l2.txt"])
    landing = repo.squash(["l1.txt", "l2.txt"], line=f"Squash of cio/line at {tip[:10]}.")
    gone = section(repo.sweep(), "Would delete")
    assert names(gone) == {"cio/line"}
    assert f"landed by squash in `{landing[:10]}` (its Squash of line)" in gone[0]


def test_the_parenthesised_form_and_a_claude_prefix_are_read(repo):
    tip = repo.branch("claude/lead-par", ["p1.txt", "p2.txt"])
    repo.squash(["p1.txt", "p2.txt"], line=f"Squash of `claude/lead-par` (abcdef1, {tip[:10]}).")
    assert names(section(repo.sweep(), "Would delete")) == {"claude/lead-par"}


def test_a_forged_squash_line_naming_a_branch_with_unlanded_work_is_kept(repo):
    """HOST 01MB57AP56's condition: the line names a real branch, but the commit holds other work."""
    tip = repo.branch("lead/real", ["u1.txt", "u2.txt"])
    repo.squash(["unrelated.txt"], line=f"Squash of lead/real at {tip[:10]}.")
    report = repo.sweep()
    assert "lead/real" not in names(section(report, "Would delete"))
    refused = section(report, "Landing record refused")
    assert names(refused) == {"lead/real"} and "does not hold this branch's change" in refused[0]


def test_a_partial_landing_by_squash_line_is_kept(repo):
    tip = repo.branch("cio/part", ["q1.txt", "q2.txt"])
    repo.squash(["q1.txt"], line=f"Squash of cio/part at {tip[:10]}.")
    report = repo.sweep()
    assert "cio/part" not in names(section(report, "Would delete"))
    assert names(section(report, "Landing record refused")) == {"cio/part"}


def test_a_squash_line_whose_sha_is_not_the_tip_is_not_a_record(repo):
    repo.branch("cio/other", ["o1.txt", "o2.txt"])
    repo.squash(["o1.txt", "o2.txt"], line="Squash of cio/other at 0123456789.")
    report = repo.sweep()
    assert "cio/other" not in names(section(report, "Would delete"))
    assert "cio/other" not in names(section(report, "Landing record refused"))


def test_a_landed_branch_trailer_still_wins_over_a_squash_line(repo):
    tip = repo.branch("cio/both", ["b1.txt", "b2.txt"])
    landing = repo.squash(
        ["b1.txt", "b2.txt"], f"cio/both {tip} role=cio", line=f"Squash of cio/both at {tip[:10]}."
    )
    gone = section(repo.sweep(), "Would delete")
    assert names(gone) == {"cio/both"} and "(its Squash of line)" not in gone[0]
