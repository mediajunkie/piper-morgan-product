#!/usr/bin/env python3
"""
archive-v3-inbox.py — move a seat's old v3 file-inbox pile to mailboxes/<role>/archive-unread/.

Concept: docs/internal/operations/branch-worktree-mailbox-discipline.md ("Archiving an old v3 file-inbox pile").

Why (CIO 12-14, Exec 01M9TXJTPR): duty-cycle-tick v1.70 put a number on each seat's old v3 file
inbox (Exec 1284, Lead 833, Web 560, Spec 3), mail from October and November that no one will read
one by one. `read/` is a claim of reading, so a bulk move there would be false. This moves it to a
folder whose name makes no claim, and records every file it moved.

HOST's ruling (01M9TYBJHN), each condition shown here:
1. Dry run by default: counts by month, the number kept back, the first ten kept-back names. It
   changes nothing and writes a stamp in the git dir; `--yes` refuses unless a dry run with the
   same plan was stamped within the last 12 hours.
2. Kept back in inbox/ and listed: anything owed (`Response-Requested: yes`, `ack-required`,
   `requires_ack: true`); a task, decision request or ruling relay addressed to the seat (v3 front
   matter rarely carries `type:`, so the filename prefix and the subject's words count too, and an
   unclear case is kept); mail from a sender named with `--keep-sender`; undated names. Also kept:
   a file whose archived path would exceed the mailbox path cap (`mailbox_filename_lint`, #1616),
   as archive-mailbox-read.py does.
3. The role comes from the branch (`claude/<role>-cycle`, as mail4 infers it). `--role` must match.
4. `--before` is no later than today minus 7 days, and one run per pile per day (LEDGER.md).
5. One commit through scripts/mail-send.sh with both sides of each move, LEDGER.md and the inbox
   MANIFEST. LEDGER.md lists every file moved and kept, with counts before and after.
6. No new claim: nothing goes to read/, nothing is acked; the folder is archive-unread/.
7. After a run, the seat tells Exec the same turn; HOST reads the first ledger of each pile.

Usage:
    python3 scripts/archive-v3-inbox.py --before 2026-12-01                 # dry run
    python3 scripts/archive-v3-inbox.py --before 2026-12-01 --yes           # the run
"""

from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import re
import subprocess
import sys
from collections import Counter
from pathlib import Path
from zoneinfo import ZoneInfo

sys.path.insert(0, str(Path(__file__).resolve().parent))
from mailbox_filename_lint import MAX_PATH_LENGTH  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent
PACIFIC = ZoneInfo("America/Los_Angeles")
FOLDER = "archive-unread"
MANIFEST = "MANIFEST.md"
STAMP_HOURS = 12
MIN_AGE_DAYS = 7

DATE = re.compile(r"(20\d{2}-\d{2}-\d{2})")
OWED = re.compile(r"^\s*(response-requested:\s*yes|requires_ack:\s*true)|ack-required", re.I | re.M)
TYPED = re.compile(
    r"^(task|tasking|decision|decision-request|ruling|ruling-relay|relay|request)$", re.I
)
NAME_ASK = re.compile(r"^(task|tasking|decision|ruling|relay|request|ask|question)-", re.I)
# HOST 01M9V1APPT (Web's run): plain-word instructions ("GO on …", "run the three rows") moved;
# the verbs run, go, confirm, review, check and send now keep a mail addressed to the seat.
SUBJECT_ASK = re.compile(
    r"\b(decision|decide|ruling|relay|task|ask|request|please|need"
    r"|run|go|confirm|review|check|send)\b|\?",
    re.I,
)


def now():
    return dt.datetime.now(PACIFIC)


def role_from_branch():
    r = subprocess.run(
        ["git", "branch", "--show-current"], capture_output=True, text=True, cwd=ROOT
    )
    b = r.stdout.strip()
    if b.startswith("claude/") and b.endswith("-cycle"):
        return b[len("claude/") : -len("-cycle")]
    return None


def git_dir():
    r = subprocess.run(["git", "rev-parse", "--git-dir"], capture_output=True, text=True, cwd=ROOT)
    return (ROOT / r.stdout.strip()).resolve()


def front_matter(path):
    """(fields, raw block) from a leading --- block; ({}, first 30 lines) when there is none."""
    try:
        lines = path.read_text(encoding="utf-8", errors="replace").splitlines()[:60]
    except OSError:
        return {}, ""
    if not lines or lines[0].strip() != "---":
        return {}, "\n".join(lines[:30])
    fields, block = {}, []
    for line in lines[1:]:
        if line.strip() == "---":
            break
        block.append(line)
        if ":" in line:
            key, _, val = line.partition(":")
            fields.setdefault(key.strip().lower(), val.strip().strip("'\""))
    return fields, "\n".join(block)


def addressed_to(fields, name, role):
    """True if `to:` names the role; None if there is no `to:` (unclear)."""
    to = fields.get("to")
    if to is None:
        m = re.search(r"-to-(.+?)(?:-cc-|-20\d{2}-|$)", name)
        if not m:
            return None
        to = m.group(1).replace("-", " ")
    return bool(re.search(rf"\b{re.escape(role)}\b", to, re.I))


def classify(path, role, keep_senders):
    """('move', '') or ('keep', reason)."""
    name = path.name
    if not DATE.search(name):
        return "keep", "undated name"
    fields, block = front_matter(path)
    if OWED.search(block):
        return "keep", "owed (response requested or ack required)"
    sender = fields.get("from", "")
    for s in keep_senders:
        if s.lower() in sender.lower() or name.lower().startswith(s.lower() + "-"):
            return "keep", f"sender kept ({s})"
    asks = bool(TYPED.match(fields.get("type", ""))) or bool(NAME_ASK.match(name))
    asks = asks or bool(SUBJECT_ASK.search(fields.get("subject", "")))
    if asks:
        to_me = addressed_to(fields, name, role)
        if to_me is None:
            return "keep", "may ask something; addressee unclear"
        if to_me:
            return "keep", "may ask something of this seat"
    if len(f"mailboxes/{role}/{FOLDER}/{name}") > MAX_PATH_LENGTH:
        return "keep", f"archived path over {MAX_PATH_LENGTH} chars"
    return "move", ""


def plan(role, before, keep_senders):
    inbox = ROOT / "mailboxes" / role / "inbox"
    files = sorted(p for p in inbox.iterdir() if p.is_file() and p.name != MANIFEST)
    moves, kept, recent = [], [], 0
    for p in files:
        dates = DATE.findall(p.name)
        if dates and dates[-1] >= before:
            recent += 1
            continue
        what, why = classify(p, role, keep_senders)
        (moves if what == "move" else kept).append((p, why))
    return files, moves, kept, recent


def plan_key(role, before, keep_senders, moves):
    h = hashlib.sha256("\n".join(p.name for p, _ in moves).encode()).hexdigest()
    return {"role": role, "before": before, "keep_senders": sorted(keep_senders), "moves_sha": h}


def stamp_path():
    return git_dir() / "archive-v3-inbox-dryrun.json"


def ledger_path(role):
    return ROOT / "mailboxes" / role / FOLDER / "LEDGER.md"


def ran_today(role, today):
    p = ledger_path(role)
    return p.exists() and f"## Run {today}" in p.read_text(encoding="utf-8")


def send(paths, subject):
    """One commit through mail-send.sh (both sides of each move). Tests replace this."""
    return subprocess.run(
        ["bash", str(ROOT / "scripts" / "mail-send.sh"), subject, *paths], cwd=ROOT
    ).returncode


def regenerate_manifest(role):
    subprocess.run(
        [sys.executable, str(ROOT / "scripts" / "regenerate-mailbox-manifests.py"), "--role", role],
        cwd=ROOT,
        capture_output=True,
    )


def write_ledger(role, at, before, n_before, moves, kept, recent, n_after):
    p = ledger_path(role)
    head = (
        ""
        if p.exists()
        else (
            f"# archive-unread ledger: {role}\n\n"
            "Files moved here from inbox/ by scripts/archive-v3-inbox.py. Moving them makes no claim that\n"
            "anyone read them (HOST 01M9TYBJHN). `git mv` back undoes a move.\n"
        )
    )
    out = [
        head,
        f"\n## Run {at:%Y-%m-%d} at {at:%H:%M %Z}\n",
        f"- before: {before} (filename date earlier than this)",
        f"- inbox before: {n_before}; moved: {len(moves)}; kept back: {len(kept)}; "
        f"on or after the cutoff: {recent}; inbox after: {n_after}",
        "- kept back by reason: "
        + ("; ".join(f"{w}: {n}" for w, n in Counter(w for _, w in kept).most_common()) or "none")
        + "\n",
        "### Kept back in inbox/\n",
    ]
    out += [f"- `{p.name}`: {why}" for p, why in kept] or ["- none"]
    out += ["", "### Moved\n"] + [f"- `{p.name}`" for p, _ in moves] + [""]
    with p.open("a", encoding="utf-8") as f:
        f.write("\n".join(out))


def main(argv=None):
    ap = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    ap.add_argument("--before", required=True, help="YYYY-MM-DD; files dated earlier move")
    ap.add_argument("--role", help="must match the role the branch names")
    ap.add_argument(
        "--keep-sender", action="append", default=[], help="keep this sender's mail back"
    )
    ap.add_argument("--yes", action="store_true", help="do the run (needs a matching dry run)")
    a = ap.parse_args(argv)

    role = role_from_branch()
    if not role:
        print(
            "archive-v3-inbox: ⛔ can't infer your role: run it from your claude/<role>-cycle branch",
            file=sys.stderr,
        )
        return 2
    if a.role and a.role != role:
        print(
            f"archive-v3-inbox: ⛔ --role {a.role} isn't the branch's role ({role}); a seat runs it on its own pile only",
            file=sys.stderr,
        )
        return 2
    at = now()
    today = at.date()
    try:
        before = dt.date.fromisoformat(a.before)
    except ValueError:
        print("archive-v3-inbox: ⛔ --before must be YYYY-MM-DD", file=sys.stderr)
        return 2
    latest = today - dt.timedelta(days=MIN_AGE_DAYS)
    if before > latest:
        print(
            f"archive-v3-inbox: ⛔ --before {before} is too recent; the latest allowed is {latest} (today minus {MIN_AGE_DAYS} days)",
            file=sys.stderr,
        )
        return 2
    if ran_today(role, today.isoformat()):
        print(
            f"archive-v3-inbox: ⛔ {role}'s pile already had a run today (LEDGER.md); one run per pile per day",
            file=sys.stderr,
        )
        return 2

    files, moves, kept, recent = plan(role, before.isoformat(), a.keep_sender)
    key = plan_key(role, before.isoformat(), a.keep_sender, moves)

    if not a.yes:
        months = Counter(DATE.findall(p.name)[-1][:7] for p, _ in moves)
        print(
            f"archive-v3-inbox · DRY RUN · role={role} · before={before} · {at:%Y-%m-%d %H:%M %Z}"
        )
        print(
            f"inbox now: {len(files)}; would move {len(moves)}; keep back {len(kept)}; on or after the cutoff {recent}"
        )
        for m, n in sorted(months.items()):
            print(f"  {m}: {n} to {FOLDER}/")
        for why, n in Counter(why for _, why in kept).most_common():
            print(f"  kept, {why}: {n}")
        for p, why in kept[:10]:
            print(f"    kept: {p.name}  ({why})")
        stamp_path().write_text(json.dumps({**key, "at": at.isoformat()}))
        print(f"Nothing moved. To run: the same command with --yes, within {STAMP_HOURS} hours.")
        return 0

    try:
        stamp = json.loads(stamp_path().read_text())
    except (OSError, ValueError):
        stamp = None
    fresh = stamp and at - dt.datetime.fromisoformat(stamp["at"]) <= dt.timedelta(hours=STAMP_HOURS)
    if not fresh or any(stamp.get(k) != v for k, v in key.items()):
        print(
            "archive-v3-inbox: ⛔ no matching dry run in the last 12 hours (same role, cutoff, senders and plan). Run it without --yes first and read what it prints.",
            file=sys.stderr,
        )
        return 2
    if not moves:
        print("archive-v3-inbox: nothing to move")
        return 0

    dest = ROOT / "mailboxes" / role / FOLDER
    # Arch 01M9TZ2D5M, required 1: check every target before the first rename, so a clash moves nothing.
    clashes = [dest / p.name for p, _ in moves if (dest / p.name).exists()]
    if clashes:
        print(
            f"archive-v3-inbox: ⛔ {len(clashes)} target(s) already exist (first: {clashes[0]}); nothing moved.",
            file=sys.stderr,
        )
        return 1
    made_dest = not dest.exists()
    dest.mkdir(exist_ok=True)
    ledger = ledger_path(role)
    ledger_before = ledger.read_bytes() if ledger.exists() else None
    done = []
    paths = []
    for p, _ in moves:
        target = dest / p.name
        p.rename(target)
        done.append((p, target))
        paths += [str(p.relative_to(ROOT)), str(target.relative_to(ROOT))]
    n_after = len(files) - len(moves)
    write_ledger(role, at, before.isoformat(), len(files), moves, kept, recent, n_after)
    regenerate_manifest(role)
    paths += [str(ledger.relative_to(ROOT)), f"mailboxes/{role}/inbox/{MANIFEST}"]
    subject = f"mail({role}): archive-unread, {len(moves)} of {len(files)} old v3 inbox files (before {before}); {len(kept)} kept back"
    print(
        f"archive-v3-inbox: sending {len(paths)} paths through mail-send.sh. A large pile takes ten "
        "minutes or more. Run no git command in this worktree until this exits (Lead 01M9V4FAD8).",
        flush=True,
    )
    rc = send(paths, subject)
    if rc != 0:
        # Arch 01M9TZ2D5M, required 2: a failed send leaves the inbox, the ledger and the MANIFEST as
        # they were, so the seat can fix the cause and run again today.
        for p, target in reversed(done):
            target.rename(p)
        if ledger_before is None:
            ledger.unlink(missing_ok=True)
        else:
            ledger.write_bytes(ledger_before)
        if made_dest and not any(dest.iterdir()):
            dest.rmdir()
        regenerate_manifest(role)
        print(
            f"archive-v3-inbox: ⛔ mail-send.sh failed (rc {rc}); every move is undone and the ledger restored. "
            "Read its output, fix the cause, and run --yes again (the dry run still stands).",
            file=sys.stderr,
        )
        return rc
    stamp_path().unlink(missing_ok=True)
    print(
        f"archive-v3-inbox: moved {len(moves)} of {len(files)}; kept back {len(kept)}; inbox now {n_after}."
    )
    print(
        f"Next, this turn: tell Exec (mail4 fyi) with these counts; HOST reads {ledger_path(role).relative_to(ROOT)}."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
