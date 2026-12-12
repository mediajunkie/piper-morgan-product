#!/usr/bin/env python3
"""Refuse a guard change that names no custody read (item 10, step 4(a)).

Concept: docs/internal/operations/guard-install-route-setup-2026-12-11.md (step 4)

Every non-merge commit in RANGE that touches scripts/git-hooks/ or a path in
scripts/git-hooks/guard-files.txt must carry a trailer

    Custody-Read: <mail id>

where the mail id has the shape of a mail4 id: 26 characters of Crockford base32
(0-9, A-Z without I, L, O, U), not elided. CI checks the shape only. The mail repo is
private, and HOST ruled out giving CI a token for it (01M9M48D9D). The seat-side commit
hook does the existence lookup.

Usage:  scripts/check_custody_trailer.py BASE..HEAD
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


def guard_paths(text):
    out = set()
    for line in text.splitlines():
        line = line.strip()
        if line and not line.startswith("#"):
            out.add(line)
    return out


def is_guard(path, listed):
    return path.startswith(HOOKS_DIR) or path in listed


def git(*args):
    return subprocess.run(
        ["git", *args], cwd=ROOT, capture_output=True, text=True, check=True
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
    if len(argv) != 2 or ".." not in argv[1]:
        print(__doc__.split("Usage:")[1].split("Exit:")[0].strip(), file=sys.stderr)
        return 3
    try:
        listed = guard_paths(LIST.read_text())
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
