#!/usr/bin/env python3
"""List candidates for CIO's CITATIONS.md review: ADR and pattern files added in the last N days.
Each is a prompt for CIO to ask "is an outside source or idea behind this, and is it credited
in docs/references/CITATIONS.md?". A candidate is never a verdict: the credit call is CIO's.
Dependencies are not listed: requirements.txt is a pinned lock and its churn is noise.
Usage: python3 scripts/citation-candidates.py [--days 7]   exit 3 = not measured
Concept: docs/internal/operations/staggered-audit-calendar-2026.md"""

import argparse
import subprocess
import sys

ap = argparse.ArgumentParser()
ap.add_argument("--days", type=int, default=7)
a = ap.parse_args()


def git(*args):
    return subprocess.run(["git", *args], capture_output=True, text=True, check=True).stdout


try:
    n_cit = len(open("docs/references/CITATIONS.md", encoding="utf-8").read().splitlines())
except OSError as e:
    print(f"citation-candidates: NOT MEASURED, cannot read CITATIONS.md ({e})")
    sys.exit(3)

found = []
try:
    for d in ("docs/internal/architecture/adrs", "docs/internal/architecture/patterns"):
        out = git(
            "log",
            f"--since={a.days} days ago",
            "--diff-filter=A",
            "--name-only",
            "--format=",
            "--",
            d,
        )
        for ln in out.splitlines():
            if ln.endswith(".md") and "README" not in ln and "index" not in ln:
                found.append(ln)
except (OSError, subprocess.CalledProcessError) as e:
    print(f"citation-candidates: NOT MEASURED, git log failed ({e})")
    sys.exit(3)
found = sorted(set(found))
print(
    f"CITATIONS.md read ({n_cit} lines). ADR and pattern files added in the last {a.days} days: {len(found)}"
)
for f in found:
    print(f"  candidate: {f}")
print(
    "For CIO: is an outside source or idea behind any of these, and is it credited in CITATIONS.md?"
)
