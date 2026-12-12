#!/usr/bin/env python3
"""Bump Exec's attention rollup version line, stamping the time from the clock.

Concept: .claude/skills/cohort-attention-rollup/SKILL.md (the "Version stamp" section)

Why: Exec typed rebuilt times by hand on 12-12 (06:30, 06:33 while the clock
read 06:26). The stamp now only ever comes from the clock, in this command.
Usage: scripts/exec-rollup-bump.py [--new-day]   prints the new version.
--new-day also replaces the day label (e.g. "Fri 12-11" -> "Sat 12-12").
Refuses while any fly line on the page lacks the FLY_NO_UPDATE_CHECK=1 prefix.
"""

import os
import re
import subprocess
import sys

PATH = "dev/active/exec-attention-rollup-current.html"
env = dict(os.environ, TZ="America/Los_Angeles")
hhmm, day = (
    subprocess.check_output(["date", "+%H:%M|%a %m-%d"], env=env, text=True).strip().split("|")
)
s = open(PATH).read()
bare = re.findall(r"(?m)(?:^|<pre>)fly ", s)
if bare:
    sys.exit(
        f"exec-rollup-bump: {len(bare)} fly line(s) lack FLY_NO_UPDATE_CHECK=1; "
        "xian's shell doesn't set it, so fly self-upgrades and stops (Janus 12-12)"
    )
pat = r"v(\d+), rebuilt [0-9:]+ PST " + (
    r"\w{3} \d\d-\d\d" if "--new-day" in sys.argv else re.escape(day)
)
m = re.search(pat, s)
if not m:
    sys.exit(
        f"exec-rollup-bump: no version line for {day}; pass --new-day at the first rebuild of a day"
    )
v = int(m.group(1)) + 1
s = s[: m.start()] + f"v{v}, rebuilt {hhmm} PST {day}" + s[m.end() :]
open(PATH, "w").write(s)
print(f"v{v} {hhmm} {day}")
