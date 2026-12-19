#!/usr/bin/env python3
"""Refuse a guard change that names no custody read (item 10, step 4(a)).

Concept: docs/internal/operations/guard-install-route-setup-2026-12-11.md (step 4)

Every non-merge commit in RANGE that touches a guard must carry a trailer. A guard is:
- anything under scripts/git-hooks/, or a path in scripts/git-hooks/guard-files.txt (the
  hooks and the guard scripts they load);
- the push gates and their data (Arch 01M9M4E6FF): the gate scripts lint.yml runs as
  `python scripts/X.py` (read from lint.yml at run time, the same list run-push-gates.sh
  reads), lint.yml itself, the fixed push-gate files in PUSH_GATES, and the baseline and
  ceiling files the gates read (BASELINE).

The commit needs

    Custody-Read: <mail id>

where the mail id has the shape of a mail4 id: 26 characters of Crockford base32
(0-9, A-Z without I, L, O, U), not elided. CI checks the shape only. The mail repo is
private, and HOST ruled out giving CI a token for it (01M9M48D9D). The seat-side commit
hook does the existence lookup.

Usage:  scripts/check_custody_trailer.py [--repo DIR] BASE..HEAD
        --repo DIR reads the commits from DIR's git repo; the guard lists still come from this
        script's own tree. The pre-push hook loads this script from the guard clone, which does
        not hold the pushed commits, so it passes the pushing tree (12-18, CIO).
Exit:   0 every guard commit carries a well-formed trailer (or none touched a guard)
        1 at least one guard commit lacks one (each is listed)
        3 could not measure (bad range, git error): never read as a pass

Cost:    one git log over the pushed range
Benefit: a guard change can't land on main without naming who read it
Review:  2027-01-11
Owner:   CIO (HOST reads changes)
"""

import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
HOOKS_DIR = "scripts/git-hooks/"
LIST = ROOT / "scripts/git-hooks/guard-files.txt"
ID = re.compile(r"^Custody-Read:\s*(01[0-9A-HJKMNP-TV-Z]{24})\s*$", re.M)
LINT = ".github/workflows/lint.yml"
# The three forms lint.yml runs a gate in (HOST 01M9M5NSNC): `python scripts/X.py`,
# `./scripts/X.sh`, and `python -m pytest tests/...py`.
GATE_LINE = re.compile(
    r"^[ \t]+(?:python (scripts/[A-Za-z0-9_./-]+\.py)"
    r"|\./(scripts/[A-Za-z0-9_./-]+\.sh)"
    r"|python -m pytest (tests/[A-Za-z0-9_./-]+\.py))",
    re.M,
)
PUSH_GATES = {
    LINT,
    "scripts/run-push-gates.sh",
    "scripts/run-push-arch-tests.sh",
    "scripts/check_mypy_gate.py",
    "scripts/bootstrap-mypy-gate-venv.sh",
    "tests/test_architecture_enforcement.py",
    "tests/test_completion_ratchets.py",
    "scripts/ratchet_ceilings.json",
    "scripts/check-concept-links-baseline.txt",
    # The checker's own files (HOST 01M9M5NSNC): the workflow runs the pushed copy, so a commit
    # that weakened any of these would otherwise pass itself.
    "scripts/check_custody_trailer.py",
    ".github/workflows/guard-custody.yml",
    "tests/unit/scripts/test_check_custody_trailer.py",
    "tests/unit/scripts/test_git_hooks_offline.py",
}
# Root-level gate baselines (.token-lint-baseline.txt and the like): a new entry is a weaker gate.
BASELINE = re.compile(r"^\.[a-z0-9-]+-baseline\.txt$")


def guard_paths(text):
    out = set()
    for line in text.splitlines():
        line = line.strip()
        if line and not line.startswith("#"):
            out.add(line)
    return out


def lint_gates(text):
    return {path for groups in GATE_LINE.findall(text) for path in groups if path}


def all_guards(list_text, lint_text):
    return guard_paths(list_text) | lint_gates(lint_text) | PUSH_GATES


def is_guard(path, listed):
    return path.startswith(HOOKS_DIR) or path in listed or bool(BASELINE.match(path))


GIT_CWD = ROOT  # where commits are read; main() sets it from --repo


def git(*args):
    return subprocess.run(
        ["git", *args], cwd=GIT_CWD, capture_output=True, text=True, check=True
    ).stdout


def offenders(commits, listed):
    """commits: iterable of (sha, message, [paths]). Returns [(sha, [guard paths])] lacking a trailer."""
    bad = []
    for sha, msg, paths in commits:
        touched = sorted(p for p in paths if is_guard(p, listed))
        if touched and not ID.search(msg):
            bad.append((sha, touched))
    return bad


def commits_in(rng):
    shas = git("rev-list", "--no-merges", rng).split()
    for sha in shas:
        msg = git("log", "-1", "--format=%B", sha)
        paths = git("diff-tree", "--no-commit-id", "--name-only", "-r", sha).split("\n")
        yield sha, msg, [p for p in paths if p]


def main(argv):
    global GIT_CWD
    argv = list(argv)
    if len(argv) == 4 and argv[1] == "--repo":
        GIT_CWD = Path(argv[2])
        argv = [argv[0], argv[3]]
    if len(argv) != 2 or ".." not in argv[1]:
        print(__doc__.split("Usage:")[1].split("Exit:")[0].strip(), file=sys.stderr)
        return 3
    try:
        listed = all_guards(LIST.read_text(), (ROOT / LINT).read_text())
        commits = list(commits_in(argv[1]))
    except (OSError, subprocess.CalledProcessError) as e:
        print(f"custody-trailer: could not measure: {e}", file=sys.stderr)
        return 3
    bad = offenders(commits, listed)
    guard_commits = sum(1 for _, _, p in commits if any(is_guard(x, listed) for x in p))
    print(
        f"custody-trailer: {len(commits)} commits in range, {guard_commits} touch a guard, "
        f"{len(bad)} without a Custody-Read trailer"
    )
    for sha, paths in bad:
        print(f"  MISSING {sha[:10]}: {', '.join(paths)}")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
