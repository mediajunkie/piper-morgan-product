#!/usr/bin/env python3
"""xian_gate_markers.py: list the open xian gates in the plan files, by their fixed marker.

Concept: docs/internal/development/methodology-core/methodology-62-A-GATE-NEEDS-A-CARRIED-ASK.md
(12-29 methodology audit, R20; the marker form is PPM's, 01MB1HAR8B; Exec runs this at START).

An open gate is a plan row carrying `🔒 xian: <the ask>, asked <mail id>`. The row loses the marker
when xian answers. This reads the marker, never prose, because plan rows carry their history and a
phrase match can't tell an open gate from a closed one (the 12-29 backtest: 6 flags, 0 open).

For each marker it prints the ask and the mail id. It reports a FINDING when:
  - the marker has no `asked <id>` (PPM: a marker without one is itself a finding);
  - the id isn't in the mail store (the piper-morgan-mail clone's origin/main).

Exit 0: every marker is well formed and found (including when there are no markers). Exit 1: a
FINDING. Exit 3: a plan file or the mail store can't be read, so ids are NOT checked; never clear.

Known limits (Arch, 12-29; left until one happens): only the first marker on a line is read,
so a row holding two gates reports one; and only a backtick right before 🔒 marks a quoted
example, so a form quoted as `x 🔒 ...` reads as a gate.

Usage: xian_gate_markers.py [--plans FILE ...] [--store DIR]
"""

from __future__ import annotations

import argparse
import os
import re
import subprocess
import sys
from pathlib import Path

DEFAULT_PLANS = [
    "docs/internal/planning/production-sprint-proposal-2026-10-23.md",
    "docs/internal/planning/production-sprint-5-draft-2026-12-07.md",
]
MARKER = re.compile(r"🔒\s*xian:\s*(?P<rest>.*)")
ASKED = re.compile(r"\basked\s+(?P<id>01[0-9A-HJKMNP-TV-Z]{8,24})\b")
STORE = Path(os.environ.get("PIPER_MAIL4_REPO", str(Path.home() / "Development/piper-morgan-mail")))


def markers(text: str) -> list[tuple[int, str, str | None]]:
    """(line number, the ask, the asked id or None) for each marker in the text."""
    out = []
    for n, line in enumerate(text.splitlines(), 1):
        m = MARKER.search(line)
        if not m or line[: m.start()].endswith("`"):
            continue  # none, or a quoted example of the form (in backticks), not a gate
        rest = m.group("rest")
        a = ASKED.search(rest)
        ask = rest[: a.start()].rstrip(" ,;") if a else rest
        out.append((n, ask.strip()[:120], a.group("id") if a else None))
    return out


def store_ids(store: Path) -> set[str] | None:
    # Fetch first, so an ask sent moments ago isn't a false FINDING (Arch's nit, 01MB1J2851).
    # A failed fetch falls back to the clone's last-fetched origin/main.
    subprocess.run(
        ["git", "-C", str(store), "fetch", "-q", "origin", "main"], capture_output=True, check=False
    )
    r = subprocess.run(
        ["git", "-C", str(store), "ls-tree", "-r", "--name-only", "origin/main", "messages/"],
        capture_output=True,
        text=True,
        check=False,
    )
    if r.returncode != 0 or not r.stdout.strip():
        return None
    return {Path(p).stem for p in r.stdout.split() if p.endswith(".md")}


def known(mail_id: str, ids: set[str]) -> bool:
    return mail_id in ids if len(mail_id) == 26 else any(i.startswith(mail_id) for i in ids)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--plans", nargs="*", default=DEFAULT_PLANS)
    ap.add_argument("--store", default=str(STORE))
    a = ap.parse_args(argv)
    found: list[tuple[str, int, str, str | None]] = []
    for p in a.plans:
        path = Path(p)
        if not path.exists():
            print(f"xian-gate-markers: cannot read {p}: NOT MEASURED")
            return 3
        found += [(p, n, ask, i) for n, ask, i in markers(path.read_text(errors="ignore"))]
    ids = store_ids(Path(a.store)) if any(i for *_, i in found) else set()
    rc = 0
    for p, n, ask, i in found:
        if i is None:
            print(f"FINDING  {p}:{n}  no 'asked <mail id>': {ask}")
            rc = 1
        elif ids is None:
            print(f"open     {p}:{n}  asked {i} (mail store unreadable: id NOT checked): {ask}")
            rc = 3 if rc == 0 else rc
        elif not known(i, ids):
            print(f"FINDING  {p}:{n}  asked {i} is not in the mail store: {ask}")
            rc = 1
        else:
            print(f"open     {p}:{n}  asked {i}: {ask}")
    print(f"xian-gate-markers: {len(found)} open marker(s) in {len(a.plans)} plan file(s)")
    return rc


if __name__ == "__main__":
    sys.exit(main())
