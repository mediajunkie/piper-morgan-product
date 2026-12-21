#!/usr/bin/env python3
"""no-verify-count.py: code commits that reached main without the pre-push hook (2603, requirement 1).

The pre-push hook can't see a push that skips it, so this measures from the other side. Since 2603 the
hook writes `outcome=push-seen range=<base>..<tip>` to the common-dir log
($(git rev-parse --git-common-dir)/piper-prepush-smoke.log) for every push to main that touches code or
gate paths, before any check can refuse it. A non-merge commit on origin/main that touches those paths
and falls in no recorded range reached main without the hook on this host: a `git push --no-verify`, a
push from another machine, or a commit GitHub made (a web edit, an Actions bot).

Counted from the first push-seen line on: commits older than that can't be judged, and are listed as
"before the record". The UNSEEN count is AT MOST the true count of bypasses in one case: a range is
recorded before another gate refuses the push, so commits refused once and then pushed with
--no-verify read as seen (HOST). The report also counts the red-main stop's overrides, with their
reasons, and its unmeasured reads, for HOST to read each Monday. The paths are the hook's own gates_re, read from scripts/git-hooks/pre-push so the
two can't drift.

Usage: scripts/no-verify-count.py [--days 7] [--hook PATH]   (run after `git fetch origin main`)
Exit 0 always (a measure, not a gate); 3 if the log or the hook's pattern can't be read.

Concept: docs/internal/operations/canonical-ops-recipes.md (section 5, pushing to main)
"""

import argparse
import re
import subprocess
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path


def git(*args, check=True):
    return subprocess.run(["git", *args], capture_output=True, text=True, check=check).stdout


def gates_re(hook):
    text = Path(hook).read_text()
    m = re.search(r"^gates_re='([^']+)'", text, re.M)
    return re.compile(m.group(1)) if m else None


def ranges(logfile):
    out = []
    for line in Path(logfile).read_text(errors="replace").splitlines():
        if "outcome=push-seen" not in line:
            continue
        m = re.search(r"\bts=(\S+).*\brange=([0-9a-f]{40})\.\.([0-9a-f]{40})", line)
        if m:
            out.append((m.group(1), m.group(2), m.group(3)))
    return out


def stop_lines(logfile, since):
    """The red-main stop's override and unmeasured records inside the window."""
    overrides, unmeasured = [], 0
    for line in Path(logfile).read_text(errors="replace").splitlines():
        m = re.match(r"ts=(\S+) ", line)
        if not m:
            continue
        try:
            when = datetime.strptime(m.group(1), "%Y-%m-%dT%H:%M:%S%z")
        except ValueError:
            continue
        if when < since:
            continue
        if "outcome=red-main-override" in line:
            r = re.search(r'reason="([^"]*)"', line)
            u = re.search(r'" units=(\S+)', line)  # after the reason, so a reason can't forge it
            overrides.append(
                (m.group(1)[:16], r.group(1) if r else "", u.group(1) if u else "not logged")
            )
        elif "outcome=red-main-unmeasured" in line:
            unmeasured += 1
    return overrides, unmeasured


def is_ancestor(a, b):
    return (
        subprocess.run(["git", "merge-base", "--is-ancestor", a, b], capture_output=True).returncode
        == 0
    )


def in_range(sha, base, tip):
    zero = "0" * 40
    if not is_ancestor(sha, tip):
        return False
    return base == zero or not is_ancestor(sha, base)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--days", type=float, default=7)
    ap.add_argument("--hook", help="the pre-push hook to read gates_re from (default: this tree's)")
    args = ap.parse_args(argv)
    top = git("rev-parse", "--show-toplevel").strip()
    common = git("rev-parse", "--git-common-dir").strip()
    pat = gates_re(args.hook or Path(top) / "scripts" / "git-hooks" / "pre-push")
    logfile = Path(common) / "piper-prepush-smoke.log"
    if pat is None or not logfile.exists():
        print("no-verify-count: NOT MEASURED (no gates_re in the hook, or no hook log)")
        return 3
    seen = ranges(logfile)
    since = datetime.now(timezone.utc) - timedelta(days=args.days)
    first = min(
        (datetime.fromisoformat(ts.replace("Z", "+00:00")) for ts, _, _ in seen), default=None
    )
    log = git(
        "log", "origin/main", "--no-merges", f"--since={since.isoformat()}", "--format=%H\t%cI\t%cn"
    )
    # Every commit some recorded push carried: one rev-list per range (12-21: asking merge-base twice per
    # commit per range took over 20 minutes on 290 ranges). Same membership as in_range: in base..tip, or
    # reachable from tip when the base is all zeros.
    zero = "0" * 40
    carried = set()
    for _, b, t in seen:
        spec = [t] if b == zero else [f"{b}..{t}"]
        r = subprocess.run(["git", "rev-list", *spec], capture_output=True, text=True)
        if r.returncode == 0:
            carried.update(r.stdout.split())
        else:  # an object this clone lacks: fall back to the per-commit test for this range
            carried.add(("range", b, t))
    slow = [x for x in carried if isinstance(x, tuple)]
    code, unseen, before = 0, [], 0
    for line in log.splitlines():
        sha, when, who = line.split("\t", 2)
        files = git("diff-tree", "--no-commit-id", "--name-only", "-r", sha).split()
        if not any(pat.search(f) for f in files):
            continue
        if first is None or datetime.fromisoformat(when) < first:
            before += 1
            continue
        code += 1
        if sha not in carried and not any(in_range(sha, b, t) for _, b, t in slow):
            unseen.append((sha[:10], when[:16], who))
    start = first.isoformat()[:16] if first else "never"
    print(
        f"no-verify-count: last {args.days:g} days; record since {start}; "
        f"{code} code commits on main judged, {len(unseen)} with no push-seen range; "
        f"{before} before the record (not judged)"
    )
    for sha, when, who in unseen:
        print(f"  UNSEEN {sha} {when} committer={who}")
    overrides, unmeasured = stop_lines(logfile, since)
    print(
        f"red-main stop: {len(overrides)} overrides, {unmeasured} unmeasured reads "
        "(the status couldn't be read, so the stop didn't run)"
    )
    for when, reason, units in overrides:
        print(f"  OVERRIDE {when} units={units} reason={reason}")
    passengers = sum(1 for _, _, u in overrides if u.isdigit() and int(u) > 1)
    print(f"red-main stop: {passengers} overrides with units above 1 (a passenger riding the fix)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
