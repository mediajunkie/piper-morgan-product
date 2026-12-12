#!/usr/bin/env python3
"""fire-read-size-cap.py: a shrink-only byte ceiling on the files every duty-cycle fire reads (2606).

Every seat reads these at every fire, so each byte is paid about thirty times a day across the fleet.
The outside review (12-08) named their size; xian agreed to a ceiling on 12-10 (via Exec 01M9GGYQ0X).

Exit 0: each capped file is at or under its ceiling and within SLACK of it.
Exit 1: a file is over its ceiling (it grew), or more than SLACK under it (it shrank, so the ceiling
        comes down to the new size in the same commit; the number only goes down).
Exit 3: a capped file is missing (renamed or deleted; update CEILINGS in the same commit).

The per-seat state files (dev/active/*-carry-forward.md, *-standing-items.md) are also read at every
fire. They're listed with --report, advisory only, never failing: each seat rewrites its own at most
fires, and a gate there would stop a seat's log push. Shrinking them is each seat's job.

Raising a ceiling is a visible edit to CEILINGS below, and the raise goes to HOST and Arch by mail,
not by a commit message alone. Don't raise one to let a commit through; cut the file instead.
Never meet a ceiling by cutting a hard rule: CLAUDE.md's hard rules and the skill's custody and
send-guard steps are why these files are read at every fire. Room comes from history, repeated
rationale and steps that belong to one seat (HOST's condition, 01M9K5G34Y; Arch's pass, 01M9K5XMK6).

Concept: docs/internal/operations/context-floor-reduction-plan-2026-09-21.md (section "2606")
"""

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

# path -> ceiling in bytes. Set 2026-12-11 at the files' sizes that day (wc -c).
# 2026-12-11, 2606 part two: the skill cut to the procedure, 84681 -> 22455 (HOST and Arch read it).
CEILINGS = {
    ".claude/skills/duty-cycle-tick/SKILL.md": 22455,
    "CLAUDE.md": 16230,
}
# A file may sit this far under its ceiling before the ceiling must come down, so a small cut
# doesn't need a second edit, while a real trim can't leave the old ceiling as headroom.
SLACK = 1024


def check(root=ROOT, ceilings=None, slack=SLACK):
    """Return (rc, lines)."""
    ceilings = CEILINGS if ceilings is None else ceilings
    rc, out = 0, []
    for rel, cap in ceilings.items():
        p = root / rel
        if not p.is_file():
            out.append(f"MISSING  {rel}: capped at {cap} bytes but not found; update CEILINGS")
            rc = max(rc, 3)
            continue
        size = p.stat().st_size
        if size > cap:
            out.append(
                f"OVER     {rel}: {size} bytes, ceiling {cap} (+{size - cap}). "
                "Cut the file; don't raise the ceiling."
            )
            rc = max(rc, 1)
        elif cap - size > slack:
            out.append(
                f"LOWER    {rel}: {size} bytes, ceiling {cap} ({cap - size} under, slack {slack}). "
                f"Set its ceiling to {size} in scripts/fire-read-size-cap.py in this commit."
            )
            rc = max(rc, 1)
        else:
            out.append(f"ok       {rel}: {size} of {cap} bytes")
    total = sum((root / r).stat().st_size for r in ceilings if (root / r).is_file())
    out.append(
        f"fire-read-size-cap: {len(ceilings)} capped files, {total} bytes in all; "
        f"{sum(1 for line in out if not line.startswith('ok'))} need action"
    )
    return rc, out


def report(root=ROOT):
    """Per-seat state files every fire reads: sizes, largest first. Advisory."""
    files = sorted(
        list((root / "dev/active").glob("*-carry-forward.md"))
        + list((root / "dev/active").glob("*-standing-items.md")),
        key=lambda p: -p.stat().st_size,
    )
    lines = [f"{p.stat().st_size:>8}  {p.relative_to(root)}" for p in files]
    lines.append(
        f"state files: {len(files)}, {sum(p.stat().st_size for p in files)} bytes in all "
        "(advisory; not capped)"
    )
    return lines


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--report", action="store_true", help="also list the per-seat state files")
    args = ap.parse_args(argv)
    rc, lines = check()
    print("\n".join(lines))
    if args.report:
        print("\n".join(report()))
    return rc


if __name__ == "__main__":
    sys.exit(main())
