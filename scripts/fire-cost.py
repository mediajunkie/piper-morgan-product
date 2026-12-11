#!/usr/bin/env python3
"""fire-cost.py: what each seat's duty-cycle fires cost in tokens, quiet fires apart (2607).

The usage meter is per account, so it can't say which seat spent what. Each seat's Claude Code
transcripts can: every API response records its token usage. This reads, per seat, the JSONL files in
~/.claude-pm/projects/-Users-xian-Development-piper-morgan-worktrees-<seat>/, splits them into turns
(one prompt typed into the session, plus every response until the next one), and sums each turn's
usage once per API request.

**What it reads, and doesn't.** Only these fields: each record's type, timestamp, isSidechain and
requestId; the usage numbers on responses; whether a prompt starts with "DUTY CYCLE TICK" or
"[MAIL WAKE"; and whether a Bash command in the turn runs `mail4.py send` (yes/no), and the paths it
passes to `git add` (tested against `dev/`, never printed). It prints counts and token sums only, never text from a transcript.

**Turn kinds:** fire (a DUTY CYCLE TICK prompt), wake (a MAIL WAKE prompt), other (anything else
typed in, xian's included). **Quiet fire:** a fire whose turn sent no mail and staged nothing outside
`dev/`, so its only writes were its own log and state files.

**Cost** is input-equivalent tokens at API list-price ratios: input 1, cache write 1.25 (5-minute) or
2 (1-hour), cache read 0.1, output 5. The meter's own weighting isn't published, so these are ratios
for comparing turns, not a share of the meter.

A turn starts at a typed prompt (promptSource "typed"); skill text and task notifications stay
in the turn they land in. Limits: a turn ends at the next typed prompt, so work done after a fire but before the next prompt
counts to that fire. Subagents write their own files and are counted only where they share the
seat's directory. Compaction summaries count to the turn they land in.

Usage: scripts/fire-cost.py [--days 7] [--seats cio,lead]

Concept: docs/internal/operations/quiet-fire-cost-2026-12.md
"""

import argparse
import json
import re
import statistics
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

BASE = Path.home() / ".claude-pm" / "projects"
PREFIX = "-Users-xian-Development-piper-morgan-worktrees-"
SEATS = ("arch", "cio", "comms", "cxo", "docs", "exec", "host", "lead", "pa", "ppm", "web")
ADD = re.compile(r"\bgit\s+add\s+([^\n;&|]+)")
SEND = re.compile(r"mail4\.py\s+send\b|mail-send(-external)?\.sh\b")


def weighted(u):
    cc = u.get("cache_creation") or {}
    w1h = cc.get("ephemeral_1h_input_tokens", 0) or 0
    w5m = cc.get("ephemeral_5m_input_tokens", 0) or 0
    if not cc:
        w5m = u.get("cache_creation_input_tokens", 0) or 0
    return (
        (u.get("input_tokens", 0) or 0)
        + 1.25 * w5m
        + 2 * w1h
        + 0.1 * (u.get("cache_read_input_tokens", 0) or 0)
        + 5 * (u.get("output_tokens", 0) or 0)
    )


def prompt_text(msg):
    """The typed prompt's text, or None if this user record is a tool result."""
    c = msg.get("content")
    if isinstance(c, str):
        return c
    if isinstance(c, list):
        if any(isinstance(b, dict) and b.get("type") == "tool_result" for b in c):
            return None
        texts = [b.get("text", "") for b in c if isinstance(b, dict) and b.get("type") == "text"]
        return "\n".join(texts) if texts else None
    return None


def kind_of(text):
    t = text.lstrip()
    if t.startswith("DUTY CYCLE TICK"):
        return "fire"
    if t.startswith("[MAIL WAKE"):
        return "wake"
    return "other"


def turns(path, since):
    cur, seen = None, set()
    with open(path, errors="replace") as fh:
        for line in fh:
            try:
                r = json.loads(line)
            except ValueError:
                continue
            if r.get("isSidechain"):
                continue
            ts = r.get("timestamp")
            typ = r.get("type")
            msg = r.get("message") or {}
            if typ == "user":
                # A turn starts only at a prompt typed into the session. Skill text (isMeta) and
                # task notifications (promptSource "system") belong to the turn already running.
                # Older files have no promptSource; there a leading "<" marks injected text.
                if r.get("isMeta") or r.get("promptSource", "typed") != "typed":
                    continue
                text = prompt_text(msg)
                if text is not None and not text.startswith("<"):
                    if cur:
                        yield cur
                    when = datetime.fromisoformat(ts.replace("Z", "+00:00")) if ts else None
                    cur = {
                        "kind": kind_of(text),
                        "when": when,
                        "cost": 0.0,
                        "outside": False,
                        "send": False,
                    }
                    seen = set()
                continue
            if typ != "assistant" or cur is None:
                continue
            rid = r.get("requestId")
            u = msg.get("usage")
            if u and rid not in seen:
                seen.add(rid)
                cur["cost"] += weighted(u)
            for b in msg.get("content") or []:
                if isinstance(b, dict) and b.get("type") == "tool_use" and b.get("name") == "Bash":
                    cmd = str((b.get("input") or {}).get("command", ""))
                    for args in ADD.findall(cmd):
                        paths = [a for a in args.split() if not a.startswith("-")]
                        if any(not a.strip("'\"").startswith("dev/") for a in paths):
                            cur["outside"] = True
                    cur["send"] = cur["send"] or bool(SEND.search(cmd))
    if cur:
        yield cur


def seat_turns(seat, since):
    d = BASE / f"{PREFIX}{seat}"
    out = []
    for p in sorted(d.glob("*.jsonl")):
        if datetime.fromtimestamp(p.stat().st_mtime, timezone.utc) < since:
            continue
        out.extend(t for t in turns(p, since) if t["when"] and t["when"] >= since)
    return out


def fmt(xs):
    if not xs:
        return "-"
    return f"{statistics.median(xs) / 1000:.0f}k"


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--days", type=float, default=7)
    ap.add_argument("--seats", default=",".join(SEATS))
    args = ap.parse_args(argv)
    seats = [s for s in args.seats.split(",") if s]
    bad = [s for s in seats if not s.isalnum()]
    if bad:
        ap.error(f"a seat name is letters and digits only: {bad}")
    since = datetime.now(timezone.utc) - timedelta(days=args.days)
    print(
        f"fire-cost: last {args.days:g} days; input-equivalent tokens (k), median per turn; "
        "quiet = fire with no mail sent and nothing staged outside dev/"
    )
    print(
        f"{'seat':<6} {'fires':>5} {'quiet':>5} {'q.med':>6} {'q.sum':>7} "
        f"{'w.med':>6} {'wakes':>5} {'wk.med':>6} {'wk.sum':>7} {'other':>5} {'all.sum':>8} "
        f"{'quiet%':>6} {'wake%':>6}"
    )
    tot_all = tot_q = tot_w = 0.0
    for seat in seats:
        ts = seat_turns(seat, since)
        fires = [t for t in ts if t["kind"] == "fire"]
        quiet = [t for t in fires if not t["send"] and not t["outside"]]
        working = [t for t in fires if t not in quiet]
        wakes = [t for t in ts if t["kind"] == "wake"]
        other = [t for t in ts if t["kind"] == "other"]
        s_all = sum(t["cost"] for t in ts)
        s_q = sum(t["cost"] for t in quiet)
        tot_all += s_all
        s_w = sum(t["cost"] for t in wakes)
        tot_q += s_q
        tot_w += s_w
        pct = f"{100 * s_q / s_all:.1f}" if s_all else "-"
        wpct = f"{100 * s_w / s_all:.1f}" if s_all else "-"
        print(
            f"{seat:<6} {len(fires):>5} {len(quiet):>5} {fmt([t['cost'] for t in quiet]):>6} "
            f"{s_q / 1e6:>6.2f}M {fmt([t['cost'] for t in working]):>6} {len(wakes):>5} "
            f"{fmt([t['cost'] for t in wakes]):>6} {s_w / 1e6:>6.2f}M {len(other):>5} "
            f"{s_all / 1e6:>7.2f}M {pct:>6} {wpct:>6}"
        )
    pct = f"{100 * tot_q / tot_all:.1f}%" if tot_all else "-"
    wpct = f"{100 * tot_w / tot_all:.1f}%" if tot_all else "-"
    print(
        f"all seats: {tot_all / 1e6:.2f}M input-equivalent; quiet fires {tot_q / 1e6:.2f}M ({pct}); "
        f"mail wakes {tot_w / 1e6:.2f}M ({wpct})"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
