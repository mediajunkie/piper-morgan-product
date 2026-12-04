#!/usr/bin/env python3
# Concept: .claude/skills/duty-cycle-tick/SKILL.md (Step 1k, the START owner-label check)
"""owner-label-check.py: open issues whose next step is this seat's, but which its standing list lacks.

The 2457 retro (CIO, 2026-12-04; finding 01M9114F3B to Exec): an issue was placed with no owner a
script could read, and a deferral of it lived only in one day's log. It sat six days. Since 12-04,
PPM labels each issue with the seat that owns its next step (`owner:<seat>`), and the seat that hands
the next step on moves the label. This check runs at every seat's START (duty-cycle-tick Step 1j):

  - each open issue labelled `owner:<role>` whose number is not in dev/active/<role>-standing-items.md
    (the seat adds a row, or says in its fire entry why not);
  - for PPM only: open issues in the Production milestone with no `owner:` label (PPM's backfill list).
    PPM's own list is its standing items plus the Production plan and sprint files
    (docs/internal/planning/production-sprint-*.md), since unscheduled backlog is owner:ppm.

Read-only: GitHub reads and one local file. Exit 0 = nothing missing, 1 = something listed,
3 = not measured (a gh error, or a read that may have been truncated).

Usage: python3 scripts/owner-label-check.py --role lead [--limit 1000]
"""

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

REPO = "mediajunkie/piper-morgan-product"
MILESTONE = "Production"


def gh_issues(args, limit):
    cmd = [
        "gh",
        "issue",
        "list",
        "-R",
        REPO,
        "--state",
        "open",
        "--limit",
        str(limit),
        "--json",
        "number,title,labels",
    ] + args
    try:
        out = subprocess.run(cmd, capture_output=True, text=True, check=True).stdout
    except subprocess.CalledProcessError as e:
        print(f"owner-label-check: gh failed ({e.stderr.strip()[:200]}); NOT MEASURED")
        sys.exit(3)
    rows = json.loads(out)
    if len(rows) >= limit:
        print(
            f"owner-label-check: {len(rows)} rows hit the limit {limit}; may be truncated; NOT MEASURED"
        )
        sys.exit(3)
    return rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--role", required=True)
    ap.add_argument("--limit", type=int, default=1000)
    a = ap.parse_args()

    standing = Path(f"dev/active/{a.role}-standing-items.md")
    if not standing.exists():
        print(f"owner-label-check: {standing} not found; NOT MEASURED")
        sys.exit(3)
    sources = [standing]
    if a.role == "ppm":
        # PPM's list is the plan (PPM 01M91CXWF4, 2026-12-04): unscheduled backlog is owner:ppm,
        # and its next step, scheduling, is recorded in the Production plan and the sprint files,
        # not in ppm-standing-items.md.
        sources += sorted(Path("docs/internal/planning").glob("production-sprint-*.md"))
    have = set()
    for src in sources:
        have |= set(re.findall(r"(?<![\d.])(\d{3,5})(?![\d.])", src.read_text()))

    mine = gh_issues(["--label", f"owner:{a.role}"], a.limit)
    missing = [r for r in mine if str(r["number"]) not in have]
    found = False
    print(
        f"owner-label-check ({a.role}): {len(mine)} open issue(s) labelled owner:{a.role}; "
        f"{len(missing)} not in {', '.join(str(x) for x in sources) if a.role != 'ppm' else str(standing) + ' or the Production plan files'}."
    )
    for r in sorted(missing, key=lambda r: r["number"]):
        found = True
        print(f"  MISSING {r['number']}  {r['title'][:90]}")

    if a.role == "ppm":
        prod = gh_issues(["--milestone", MILESTONE], a.limit)
        unowned = [r for r in prod if not any(l["name"].startswith("owner:") for l in r["labels"])]
        print(
            f"owner-label-check (ppm): {len(prod)} open in {MILESTONE}; {len(unowned)} with no owner: label."
        )
        if unowned:
            found = True
            nums = " ".join(str(r["number"]) for r in sorted(unowned, key=lambda r: r["number"]))
            print(f"  UNOWNED {nums}")

    sys.exit(1 if found else 0)


if __name__ == "__main__":
    main()
