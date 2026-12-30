#!/usr/bin/env python3
# Concept: .claude/skills/duty-cycle-tick/SKILL.md (Step 1l, the sprint goal-handoff check)
"""sprint-goal-handoffs.py: has every goal of the current sprint been handed to a seat that acked it?

The 12-30 mini-retro (Exec, dev/2026/12/30/mini-retro-goal-handoffs-2026-12-30.md): three sprint 5
goals sat unstarted because the seat with the first step was named, never asked. xian approved the
fix (a task mail per goal at sprint opening, acked before the goal counts as open) and asked what
makes the habit stick (Exec 01MB42ESYR). This check runs at PPM's and Exec's START and reads the
goal lines PPM writes on the current sprint page (format: docs/internal/planning/sprint-opening-steps.md,
"The goal lines"):

    ## Goal handoffs
    OPENS: 2027-01-08
    GOAL: 1 | issue: 2810 | seat: lead | mail: 01MB... | acked: 2027-01-08

Pages are docs/internal/planning/production-sprint-<N>-*.md, leaving out any `-close-read-` file.
The current page is the one whose OPENS is latest but not after today (Arch 01MB43JX9R: the next
sprint's draft exists for half of each sprint, so the highest N would hide the running one). If no
page has opened yet, the highest N is read, and its paths to UNREAD apply. A page that opens later
is listed as pending, but the running sprint is then unread (exit 3), not clear. Days count from
OPENS (day 1). Sprints run 14 days.

  - day 1 (the opening day): `mail: none` and `acked: no` are pending, not missing;
  - day 2 on: each goal line with `mail: none` or `acked: no` is MISSING;
  - days 4-5 and 9-10: Exec's day-4 or day-9 goal check is shown as DUE (two days, so one quiet
    START can't lose it; Exec 01MB43P7MV).

A page it can't find or read, no `## Goal handoffs` heading, no OPENS line, no goal lines, or a line
under the heading that starts `GOAL:` but doesn't parse: all are UNREAD (exit 3), never a pass.

Read-only, one local file, no network. Exit 0 = nothing missing and nothing due, 1 = something
listed (a missing mail or ack, a check due, or a page past its 14 days), 3 = unread.

Usage: python3 scripts/sprint-goal-handoffs.py [--root DIR] [--today YYYY-MM-DD]
"""

import argparse
import datetime as dt
import re
import sys
from pathlib import Path

PLANNING = Path("docs/internal/planning")
PAGE_RE = re.compile(r"^production-sprint-(\d+)-.*\.md$")
HEADING = "## Goal handoffs"
OPENS_RE = re.compile(r"^OPENS:\s*(\d{4}-\d{2}-\d{2})\s*$")
GOAL_RE = re.compile(
    r"^GOAL:\s*(?P<n>\d+)\s*\|\s*issue:\s*(?P<issue>\d+)\s*\|\s*seat:\s*(?P<seat>[a-z]+)\s*"
    r"\|\s*mail:\s*(?P<mail>none|[0-9A-Z]{26})\s*\|\s*acked:\s*(?P<acked>no|\d{4}-\d{2}-\d{2})\s*$"
)
SPRINT_DAYS = 14
EXEC_CHECK_WINDOWS = {4: (4, 5), 9: (9, 10)}


def pacific_today():
    try:
        from zoneinfo import ZoneInfo

        return dt.datetime.now(ZoneInfo("America/Los_Angeles")).date()
    except Exception:
        return None


def sprint_pages(root):
    folder = root / PLANNING
    if not folder.is_dir():
        return []
    pages = []
    for p in folder.iterdir():
        m = PAGE_RE.match(p.name)
        if m and "-close-read-" not in p.name:
            pages.append((int(m.group(1)), p))
    return sorted(pages, key=lambda np: (np[0], np[1].name))


def opened_page(pages, today):
    """The page with the latest OPENS on or before today, or (None, None)."""
    best = None
    for n, p in pages:
        try:
            opens, _, _, found = parse_section(p.read_text(encoding="utf-8"))
        except (OSError, UnicodeDecodeError):
            continue
        if found and opens is not None and opens <= today:
            if best is None or (opens, n) > (best[0], best[1]):
                best = (opens, n, p)
    return (best[1], best[2]) if best else (None, None)


def parse_section(text):
    """Return (opens, goals, bad_lines, found_heading)."""
    lines = text.splitlines()
    try:
        start = next(i for i, l in enumerate(lines) if l.strip() == HEADING)
    except StopIteration:
        return None, [], [], False
    opens, goals, bad = None, [], []
    in_fence = False
    for raw in lines[start + 1 :]:
        line = raw.strip()
        if line.startswith("```"):
            in_fence = not in_fence
            continue
        if in_fence:
            continue
        if line.startswith("## "):
            break
        if line.startswith("OPENS:"):
            m = OPENS_RE.match(line)
            if m and opens is None:
                try:
                    opens = dt.date.fromisoformat(m.group(1))
                    continue
                except ValueError:
                    pass
            bad.append(line)
            continue
        if line.startswith("GOAL:"):
            m = GOAL_RE.match(line)
            if m:
                goals.append(m.groupdict())
            else:
                bad.append(line)
    return opens, goals, bad, True


def unread(why):
    print(f"UNREAD: {why}")
    print("sprint-goal-handoffs: UNREAD (not a pass): " + why)
    return 3


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--root", default=".", help="repo root (a test uses a fixture folder)")
    ap.add_argument("--today", help="YYYY-MM-DD; default: today in Pacific time")
    a = ap.parse_args(argv)

    today = dt.date.fromisoformat(a.today) if a.today else pacific_today()
    if today is None:
        return unread("could not read today's Pacific date")

    pages = sprint_pages(Path(a.root))
    if not pages:
        return unread(f"no production-sprint-<N>-*.md page under {PLANNING}")
    n, page = opened_page(pages, today)
    if page is None:
        n, page = pages[-1]
    try:
        text = page.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as e:
        return unread(f"{page.name} could not be read ({e.__class__.__name__})")

    opens, goals, bad, found = parse_section(text)
    if not found:
        return unread(f"sprint {n} page {page.name} has no '{HEADING}' heading")
    if bad:
        for line in bad:
            print(f"NOT PARSED: {line}")
        return unread(f"sprint {n}: {len(bad)} line(s) under '{HEADING}' did not parse")
    if opens is None:
        return unread(f"sprint {n} page {page.name} has no 'OPENS: YYYY-MM-DD' line")
    if not goals:
        return unread(f"sprint {n} page {page.name} has no GOAL lines")

    day = (today - opens).days + 1
    print(
        f"page: {page.as_posix()} (sprint {n}, opens {opens.isoformat()}, today {today.isoformat()})"
    )

    missing_mail = missing_ack = 0
    flag = day >= 2
    for g in goals:
        problems = []
        if g["mail"] == "none":
            problems.append("no task mail")
            missing_mail += flag
        if g["acked"] == "no":
            problems.append("not acked")
            missing_ack += flag
        if not problems:
            state = "ok"
        elif flag:
            state = "MISSING: " + ", ".join(problems)
        else:
            state = "pending: " + ", ".join(problems)
        print(f"  goal {g['n']} issue {g['issue']} seat {g['seat']}: {state}")

    due = [d for d, window in EXEC_CHECK_WINDOWS.items() if day in window]
    for d in due:
        print(f"DUE: Exec's day-{d} goal check (every goal: last activity, next seat, its row)")

    if day < 1:
        when = f"opens in {1 - day} day(s)"
    elif day > SPRINT_DAYS:
        when = f"day {day}, past the {SPRINT_DAYS}-day sprint (next page not written yet?)"
    else:
        when = f"day {day} of {SPRINT_DAYS}"
    print(
        f"sprint-goal-handoffs: sprint {n}, {when}: {len(goals)} goal line(s), "
        f"{missing_mail} missing a mail, {missing_ack} missing an ack; "
        f"exec check due: {', '.join(f'day {d}' for d in due) or 'none'}"
    )
    if day < 1:
        return unread(
            f"sprint {n} opens in {1 - day} day(s), and no page with an OPENS line has opened yet, "
            "so the running sprint is unread"
        )
    return 1 if (missing_mail or missing_ack or due or day > SPRINT_DAYS) else 0


if __name__ == "__main__":
    sys.exit(main())
