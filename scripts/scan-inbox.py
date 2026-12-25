#!/usr/bin/env python3
"""Format-agnostic mailbox triage scan.

WHY THIS EXISTS: a `grep '^from:'` scan reads YAML frontmatter only, and ~19% of
cohort memos (65 of 337 measured in comms/read, 2026-08-07) use a header style
instead — `**From**: HOST · **To**: ...` under an H1. Those show BLANK in a
frontmatter scan. HOST (18) and CXO (9) are the heaviest header-style senders,
so the blind spot is concentrated in two of the most active correspondents.
Comms nearly skipped a HOST memo addressed directly to them because of it.

A folder under mailboxes/ is read through scripts/mailbox_root.py (2600 step 5), so it works in
either mailbox mode: one listing, then each memo at the same commit (PIPER_MAIL_AT), one fetch in
clone mode. A failed read prints "mail not measured" and exits 4, never an empty scan. Any other
folder is read from disk, as before.
"""

import contextlib
import glob
import importlib.util
import io
import os
import re
import sys
from pathlib import Path


def parse(path):
    return parse_text(open(path, encoding="utf-8", errors="replace").read())


def parse_text(txt):
    frm = sub = to = ""
    m = re.match(r"^---\n(.*?)\n---\n", txt, re.DOTALL)
    if m:  # YAML frontmatter
        fm = m.group(1)
        g = lambda k: (re.search(rf'^{k}:\s*"?(.*?)"?\s*$', fm, re.M) or [None, ""])[1]
        frm, to, sub = g("from"), g("to"), g("subject")
    if not frm:  # header style
        # BOTH bold-colon placements: `**From**: X` AND `**From:** X` (Pard/Janus use the latter),
        # plus a bare `From: X` line. 314 of 1,517 header-style memos used the inside-colon form
        # and were invisible to the first version of this parser (found by CIO 2026-08-10).
        # re.I added same day (PA): a fourth variant, ALL-CAPS `FROM:`/`TO:` inside a `---...---`
        # block that isn't valid YAML (early-era memos, pre-frontmatter convention) — matches the
        # outer frontmatter regex but yields empty via g('from')'s lowercase-only key, then falls
        # through here where the bare-line alternative was case-sensitive and missed it too.
        # 24 of 179 cohort-wide unparsed files, measured, had exactly this shape.
        h = re.search(
            r"\*\*From\*\*:\s*([^·\n]+)|\*\*From:\*\*\s*([^·\n]+)|^From:\s*([^·\n]+)",
            txt,
            re.M | re.I,
        )
        t = re.search(
            r"\*\*To\*\*:\s*([^·\n]+)|\*\*To:\*\*\s*([^·\n]+)|^To:\s*([^·\n]+)", txt, re.M | re.I
        )
        frm = next((g for g in h.groups() if g), "").strip() if h else ""
        to = next((g for g in t.groups() if g), "").strip() if t else ""
    if not frm:  # fifth variant: bold inline arrow, no From:/To:
        # `**Pard → HOST, arch, CIO** (19:40):` — Pard's consistent convention, no From:/To: field
        # at all (found by HOST 2026-08-10, re-verifying PA's fourth-variant fix on a corpus PA
        # hadn't checked). 18 of 155 cohort-wide unparsed files matched this shape, measured.
        # ⚠️ ANCHORED to the first ~300 chars, not searched whole-document: an unanchored version
        # matched "**M2f closed** ... **M2g tail**"-style bold arrows deep in roadmap/workstream
        # BODIES and mis-assigned a "sender" from unrelated prose — 68 false-positive flips against
        # a control-tested 18. The convention is always the document's OPENING line; enforce that.
        a = re.search(r"\*\*([^*→\n]+?)\s*→\s*([^*\n]+?)\*\*", txt[:300])
        if a:
            frm = a.group(1).strip()
            to = a.group(2).strip()
    if not sub:  # fall back to the H1
        h1 = re.search(r"^#\s+(.*)$", txt, re.M)
        sub = h1.group(1).strip() if h1 else ""
    return frm, to, sub


def mail_memos(d):
    """[(name, text)] for the memos directly in d (a path under mailboxes/), at one commit."""
    spec = importlib.util.spec_from_file_location(
        "mailbox_root", Path(__file__).with_name("mailbox_root.py")
    )
    mr = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mr)
    err = io.StringIO()
    with contextlib.redirect_stderr(err):
        names = [
            n
            for n in mr.tree(d)
            if "/" not in n and n.endswith(".md") and n != "MANIFEST.md" and not n.startswith(".")
        ]
    m = re.search(r"read at ([0-9a-f]{40})", err.getvalue())
    if m:
        os.environ["PIPER_MAIL_AT"] = m.group(1)
    with contextlib.redirect_stderr(io.StringIO()):
        return [(n, mr.show(f"{d}/{n}").decode("utf-8", "replace")) for n in sorted(names)], mr


d = (sys.argv[1] if len(sys.argv) > 1 else "mailboxes/comms/inbox").rstrip("/")
if d == "mailboxes" or d.startswith("mailboxes/"):
    try:
        memos, _ = mail_memos(d)
    except Exception as e:  # MailNotMeasured, NoSuchMailPath, MailboxRootError, a bad path
        print(f"scan-inbox: mail not measured ({e})", file=sys.stderr)
        sys.exit(4)
else:
    memos = [
        (os.path.basename(f), open(f, encoding="utf-8", errors="replace").read())
        for f in sorted(glob.glob(os.path.join(d, "*.md")))
        if os.path.basename(f) != "MANIFEST.md"
    ]
files = [n for n, _ in memos]
blank = 0
for i, (f, txt) in enumerate(memos, 1):
    frm, to, sub = parse_text(txt)
    # ⚠️ WAS `not frm and not sub` — an AND. The H1 fallback always supplies a subject, so a memo
    # with NO sender still counted as parsed and the summary said `unparsed: 0`. That is the same
    # over-permissive-threshold error as a `>=2 copies` check: it reports clean by measuring the
    # thing that is never missing. Sender is the load-bearing field; if it is empty, say so.
    if not frm:
        blank += 1
    flag = (
        "⚠ "
        if re.match(r"(URGENT|CORRECTION|RULING|FALSIFIED|WITHDRAWN)", os.path.basename(f))
        else "  "
    )
    print(f"{flag}[{i}] from:{frm[:14]:14} to:{to[:34]:34}")
    print(f"      {sub[:104]}")
print(f"\n  {len(files)} memos · unparsed: {blank}")
