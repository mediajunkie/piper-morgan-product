"""2608 after-read, 12-28: fire-cost.py's turn parser and weights over fixed Pacific windows.
Rebuilt at the 12-28 START (the 12-22 interim read's windowed script was not saved); the first
three windows repeat the interim read's so its CIO row checks this rebuild.
Run from the repo root: python3 <this file>."""

import importlib.util
import statistics
import sys
from datetime import datetime
from zoneinfo import ZoneInfo

spec = importlib.util.spec_from_file_location("fc", "scripts/fire-cost.py")
fc = importlib.util.module_from_spec(spec)
spec.loader.exec_module(fc)
PT = ZoneInfo("America/Los_Angeles")


def t(s):
    return datetime.fromisoformat(s).replace(tzinfo=PT)


NOW = datetime.now(PT)
WINDOWS = [
    ("12-11 before-read", t("2026-12-04T10:23"), t("2026-12-11T10:23")),
    ("week before restarts", t("2026-12-05T00:00"), t("2026-12-12T22:26")),
    ("trial to interim", t("2026-12-12T22:26"), t("2026-12-22T00:00")),
    ("since interim", t("2026-12-22T00:00"), NOW),
    ("whole trial", t("2026-12-12T22:26"), NOW),
]
SEATS = sys.argv[1:] or ["cio", "exec", "lead", "host"]
first = min(w[1] for w in WINDOWS)
for seat in SEATS:
    ts = fc.seat_turns(seat, first)
    print(f"== {seat} ({len(ts)} turns since {first:%m-%d %H:%M})")
    for name, a, b in WINDOWS:
        days = (b - a).total_seconds() / 86400
        inw = [x for x in ts if a <= x["when"] < b]
        wk = [x for x in inw if x["kind"] == "wake"]
        ctx = [x["ctx"] for x in wk if x["ctx"] is not None]
        med = lambda xs: f"{statistics.median(xs)/1000:.0f}k" if xs else "-"
        print(
            f"  {name:22} {days:4.1f}d  wakes/day {len(wk)/days:5.1f}  med cost/wake {med([x['cost'] for x in wk]):>6}"
            f"  med ctx at wake {med(ctx):>6}  wakes >400k {sum(c > 400_000 for c in ctx):3} of {len(wk):3}"
            f"  all tokens/day {sum(x['cost'] for x in inw)/days/1e6:5.2f}M"
        )

# --- part (b): CC-HELD lines in Pard's mail-wake.log, the interim read's method (a hold is
# "alone" when no WOKE line for the same seat falls within 10 minutes either side).
import re as _re
from datetime import timedelta

LOG = "/Users/xian/Development/mediajunkie/logs/mail-wake.log"
rows = []
for line in open(LOG, errors="replace"):
    p = line.rstrip("\n").split("\t")
    if len(p) >= 4 and p[1] in ("WOKE", "CC-HELD"):
        rows.append((datetime.fromisoformat(p[0]).replace(tzinfo=PT), p[1], p[2], p[3]))
for name, a, b in [
    ("trial to interim", t("2026-12-12T13:53"), t("2026-12-22T00:00")),
    ("since interim", t("2026-12-22T00:00"), NOW),
]:
    inw = [r for r in rows if a <= r[0] < b]
    woke = [r for r in inw if r[1] == "WOKE"]
    held = [r for r in inw if r[1] == "CC-HELD"]
    ids = sum(len(_re.findall(r"01[0-9A-HJKMNP-TV-Z]{24}", r[3])) for r in held)
    wk = {}
    for r in woke:
        wk.setdefault(r[2], []).append(r[0])
    alone = [
        h for h in held if not any(abs((w - h[0]).total_seconds()) <= 600 for w in wk.get(h[2], []))
    ]
    days = (b - a).total_seconds() / 86400
    cio_h = [h for h in held if h[2] == "cio"]
    cio_a = [h for h in alone if h[2] == "cio"]
    print(
        f"(b) {name:17} {days:4.1f}d  holds {len(held)} carrying {ids} ids; wakes through {len(woke)};"
        f" alone {len(alone)} = {len(alone)/days:.1f}/day, {100*len(alone)/max(1,len(woke)):.0f}% of wakes; cio {len(cio_a)} of {len(cio_h)}"
    )
