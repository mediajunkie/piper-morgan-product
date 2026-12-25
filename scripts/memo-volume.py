#!/usr/bin/env python3
"""Memos per day and words per memo, by sending seat (R16's week of measurement, xian 2026-11-03).
Usage: memo-volume.py SINCE UNTIL     dates YYYY-MM-DD, Pacific, UNTIL exclusive
v3: every memo file added under mailboxes/<role>/inbox/ in the window, by commit time on origin/main
(scripts/mailbox_root.py --added: either mailbox mode, the cutover split inside it), counted once
per filename (cc copies share it): totals and days only. No memo text is read, so from 12-24
the per-seat split and the word count are v4-only (2600 step 5, option (b): Arch 01MANQXKYH,
HOST 01MANQVR9W). Before that, v3 words came from each body and the seat from its `from:` line.
v4: every non-canary message in the mail repo (mail4.py's REPO) whose sent_at is in the window.
Exit codes: 0 measured; 3 could not measure v3 or v4 (the other table still prints).
Concept: dev/2026/11/03/methodology-audit-2026-11-03.md
"""

import collections
import datetime as dt
import importlib.util
import statistics
import subprocess
import sys
from pathlib import Path
from zoneinfo import ZoneInfo

PT = ZoneInfo("America/Los_Angeles")


def seat(frm):
    return str(frm or "?").strip().split()[0].strip("\"'").lower()


def v3(since, until):
    """("all", day, None) per v3 memo: seats and words are v4-only (see the docstring)."""
    spec = importlib.util.spec_from_file_location(
        "mailbox_root", Path(__file__).with_name("mailbox_root.py")
    )
    mr = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mr)
    rows = mr.added("mailboxes", since.isoformat(), until.isoformat(), cwd=Path(__file__).parent)
    seen, out = set(), []
    for row in rows:
        when, _, rel = row.partition("\t")
        parts = rel.split("/")
        if len(parts) != 3 or parts[1] != "inbox" or not parts[2].endswith(".md"):
            continue
        if parts[2] == "MANIFEST.md" or parts[2] in seen:
            continue
        seen.add(parts[2])
        day = dt.datetime.fromisoformat(when.replace("Z", "+00:00")).astimezone(PT).date()
        # No seat: the sender is in the memo's text, which isn't read. A filename guess put CXO at
        # 42 of 115 in one week (12-24), so v3 reports totals and days only.
        out.append(("all", day, None))
    return out


def v4(since, until):
    spec = importlib.util.spec_from_file_location("mail4", Path(__file__).with_name("mail4.py"))
    m4 = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m4)
    out = []
    for m in m4.all_messages(m4.fetch_tip()):
        if m.get("type") == "canary" or not m.get("sent_at"):
            continue
        t = dt.datetime.fromisoformat(str(m["sent_at"])).astimezone(PT)
        if since <= t < until:
            out.append((seat(m.get("from")), t.date(), len(m["_body"].split())))
    return out


def report(name, rows, days, note=""):
    print(f"\n{name}: {len(rows)} memos over {days} days{note}")
    by = collections.defaultdict(list)
    for s, _, w in rows:
        by[s].append(w)
    print(f"  {'seat':<8}{'memos':>6}{'per day':>9}{'median words':>14}{'total words':>13}")
    for s, ws in sorted(by.items(), key=lambda kv: -len(kv[1])):
        if any(w is None for w in ws):
            print(f"  {s:<8}{len(ws):>6}{len(ws) / days:>9.1f}{'v4 only':>14}{'v4 only':>13}")
            continue
        print(
            f"  {s:<8}{len(ws):>6}{len(ws) / days:>9.1f}{statistics.median(ws):>14.0f}{sum(ws):>13}"
        )
    perday = collections.Counter(d for _, d, _ in rows)
    print("  by day: " + ", ".join(f"{d:%m-%d} {n}" for d, n in sorted(perday.items())))


def main():
    if len(sys.argv) != 3:
        print(__doc__)
        return 2
    since, until = (dt.datetime.fromisoformat(a).replace(tzinfo=PT) for a in sys.argv[1:])
    days = (until - since).days
    rc = 0
    try:
        report(
            "v3 (mailboxes/)",
            v3(since, until),
            days,
            "; seats and words v4-only from 2026-12-24 (no memo text read)",
        )
    except Exception as e:  # mailbox_root: MailNotMeasured, NoSuchMailPath, a window over 92 days
        print(f"\nv3: NOT MEASURED ({e})")
        rc = 3
    try:
        report("v4 (mail repo)", v4(since, until), days)
    except Exception as e:  # mail4 raises Unmeasured on a missing clone or a failed fetch
        print(f"\nv4: UNMEASURED ({e}); the v3 table above is partial")
        return 3
    return rc


if __name__ == "__main__":
    sys.exit(main())
