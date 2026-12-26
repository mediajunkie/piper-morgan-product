#!/usr/bin/env python3
"""
archive-mailbox-read.py: quarterly archival for mailboxes/{role}/read/, built from origin/main.

Standing item 7x (cio-standing-items.md), Exec's process proposal (Sept 11 2026):
`mailboxes/*/read/` accumulates every triaged memo forever, with no archival step. This moves
memos from COMPLETED quarters into `read/archive/YYYY-QN/`, leaving the current quarter's memos
live in `read/` directly.

How it moves them (issue 2600 step 5 class (b); Arch, decisions.log 2026-12-26 10:31): like
scripts/mailbox_file.py, whose helpers it imports. It reads read/ from origin/main of the repo
`scripts/mailbox_root.py --repo` names, builds both halves of every move in one commit on a
temporary index, and pushes that commit fast-forward. It never writes any working tree, so it
works the same before the cutover (this checkout's repo) and after it (the private mail clone).

Rules it keeps (HOST 12-24, restated 12-26): fast-forward pushes only, a rejection re-fetches and
rebuilds, never a force; a failed push or git error exits non-zero with no fallback; an SSH remote
is refused; ROLE must be a plain folder name; every git call clears an inherited GIT_DIR,
GIT_WORK_TREE and GIT_INDEX_FILE; the only deletes are the read/ half of each move; it prints
counts, never memo names.

Whose mailbox: your own. The role comes from your branch, `claude/<role>-cycle`. To archive any
other role's read/ (a seat with no cycle branch, such as Desktop or a cloud session, or a
coordinated run someone has agreed to), name it with --role and add --other-role.

A memo whose archive copy already exists is left in read/ (never overwritten), as is one whose
archived path would exceed the mailbox path cap, and one with no date in its front matter or name.

Dry-run by default. Pass --execute to push the moves.

Usage:
    python3 scripts/archive-mailbox-read.py                                 # dry-run, own role
    python3 scripts/archive-mailbox-read.py --execute                       # do it, own role
    python3 scripts/archive-mailbox-read.py --role docs --other-role        # dry-run, another role

Exit: 0 done (or nothing to do, or dry-run), 1 refused or failed, 2 usage.
Concept: docs/internal/operations/mailboxes-private-move-plan-2026-12.md (step 5).
"""

from __future__ import annotations

import argparse
import datetime as _dt
import os
import re
import subprocess
import sys
import tempfile
from collections import defaultdict
from pathlib import Path
from zoneinfo import ZoneInfo

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import mailbox_file as mf  # noqa: E402
import mailbox_root  # noqa: E402
from mailbox_file import Refused, git  # noqa: E402
from mailbox_filename_lint import MAX_PATH_LENGTH  # noqa: E402  (single source for the cap)

_DATE_RE = re.compile(r"(\d{4}-\d{2}-\d{2})")
MANIFEST_FILENAME = "MANIFEST.md"
FRONTMATTER_LINES = 60


def my_role() -> str | None:
    """The caller's role from its branch `claude/<role>-cycle` (as mail4.py's my_role), or None.

    Read in the caller's own checkout (the current directory), not the mail repo, with an
    inherited GIT_DIR cleared so a hook's repo never decides whose mail this is.
    """
    r = subprocess.run(
        ["git", "branch", "--show-current"], capture_output=True, text=True, env=mf._env()
    )
    b = r.stdout.strip()
    if r.returncode == 0 and b.startswith("claude/") and b.endswith("-cycle"):
        return b[len("claude/") : -len("-cycle")]
    return None


def parse_frontmatter(text: str) -> dict:
    lines = text.splitlines()[:FRONTMATTER_LINES]
    if not lines or lines[0].strip() != "---":
        return {}
    fields: dict = {}
    for line in lines[1:]:
        if line.strip() == "---":
            break
        if ":" in line:
            key, _, val = line.partition(":")
            fields[key.strip().lower()] = val.strip()
    return fields


def extract_date(frontmatter: dict, filename: str) -> str:
    m = _DATE_RE.search(frontmatter.get("date", ""))
    if m:
        return m.group(1)
    m = _DATE_RE.search(filename)
    return m.group(1) if m else ""


def quarter_of(date_str: str) -> str:
    """'2026-07-14' -> '2026-Q3'."""
    return f"{date_str[:4]}-Q{(int(date_str[5:7]) - 1) // 3 + 1}"


def _read_blobs(repo: Path, blobs: list[str]) -> dict[str, str]:
    """Text of each blob in one `cat-file --batch` call; undecodable text reads as ''."""
    if not blobs:
        return {}
    r = subprocess.run(
        ["git", "-C", str(repo), "cat-file", "--batch"],
        input=("\n".join(blobs) + "\n").encode(),
        capture_output=True,
        env=mf._env(),
    )
    if r.returncode != 0:
        raise Refused(f"git cat-file failed: {r.stderr.decode(errors='replace').strip()[:200]}")
    out, data, pos = {}, r.stdout, 0
    for sha in blobs:
        nl = data.index(b"\n", pos)
        header = data[pos:nl].split()
        if len(header) != 3:
            raise Refused(f"git cat-file could not read blob {sha[:9]}")
        size = int(header[2])
        body = data[nl + 1 : nl + 1 + size]
        pos = nl + 1 + size + 1
        try:
            out[sha] = body.decode("utf-8")
        except UnicodeDecodeError:
            out[sha] = ""
    return out


def plan(repo: Path, base: str, role: str, current_q: str) -> dict:
    """Sort read/ on `base` into moves and left-in-place counts. Reads only that commit."""
    if not mf.ROLE_RE.match(role):
        raise Refused(f"'{role}' is not a plain role folder name (letters, digits, hyphens)")
    read = f"mailboxes/{role}/read"
    if not mf._exists(repo, f"{base}:{read}"):
        raise Refused(f"there is no {read} on {mf.REMOTE}/{mf.BRANCH}")
    entries = []
    for line in git(repo, "ls-tree", "-z", f"{base}:{read}").split("\0"):
        if not line:
            continue
        meta, _, name = line.partition("\t")
        fmode, ftype, blob = meta.split()
        if ftype != "blob" or fmode not in ("100644", "100755"):
            continue  # archive/ itself, any other subdir, a link: never touched
        if name == MANIFEST_FILENAME or not name.endswith(".md"):
            continue
        entries.append((name, fmode, blob))
    texts = _read_blobs(repo, sorted({b for _, _, b in entries}))
    moves: list[tuple[str, str, str, str]] = []
    by_quarter: dict[str, int] = defaultdict(int)
    left = {"current": 0, "undated": 0, "too_long": 0, "exists": 0}
    for name, fmode, blob in entries:
        date_str = extract_date(parse_frontmatter(texts.get(blob, "")), name)
        if not date_str:
            left["undated"] += 1
            continue
        q = quarter_of(date_str)
        if q >= current_q:
            left["current"] += 1
            continue
        # 2026-10-01 (CIO): archiving LENGTHENS the path by "/archive/YYYY-QN" (16 chars); a memo
        # within the cap in read/ can exceed it once archived. Leave such files where they are.
        dst = f"{read}/archive/{q}/{name}"
        if len(dst) > MAX_PATH_LENGTH:
            left["too_long"] += 1
            continue
        if mf._exists(repo, f"{base}:{dst}"):
            left["exists"] += 1
            continue
        moves.append((f"{read}/{name}", dst, blob, fmode))
        by_quarter[q] += 1
    return {"moves": moves, "by_quarter": dict(by_quarter), "left": left}


def build(repo: Path, base: str, moves) -> str:
    fd, idx = tempfile.mkstemp(prefix="mail-archive-idx.")
    os.close(fd)
    try:
        git(repo, "read-tree", base, index=idx)
        for src, dst, blob, fmode in moves:
            git(repo, "update-index", "--add", "--cacheinfo", f"{fmode},{blob},{dst}", index=idx)
            git(repo, "update-index", "--force-remove", src, index=idx)
        tree = git(repo, "write-tree", index=idx)
    finally:
        os.unlink(idx)
    for src, dst, blob, _ in moves:
        if mf._exists(repo, f"{tree}:{dst}") != blob or mf._exists(repo, f"{tree}:{src}"):
            raise Refused(f"the tree to push does not hold the move of {src}; nothing was pushed")
    return tree


def report(role: str, today: str, current_q: str, execute: bool, p: dict) -> None:
    n = len(p["moves"])
    left = p["left"]
    print(f"── archive-mailbox-read · role={role} · today={today} · current_quarter={current_q} ──")
    print(f"mode: {'EXECUTE' if execute else 'DRY-RUN (pass --execute to push the moves)'}")
    print(f"{n} file(s) eligible for archival (completed quarters, strictly before {current_q}):")
    for q in sorted(p["by_quarter"]):
        print(f"  {q}: {p['by_quarter'][q]} file(s) -> read/archive/{q}/")
    print(f"left in place: {left['current']} file(s) in {current_q} or later (current quarter)")
    print(f"left in place: {left['undated']} file(s) with no extractable date")
    print(
        f"left in place: {left['too_long']} file(s) whose archived path would exceed "
        f"{MAX_PATH_LENGTH} chars"
    )
    print(f"left in place: {left['exists']} file(s) whose archive copy already exists")


def archive(role: str, today: str, current_q: str, execute: bool) -> int:
    repo = mailbox_root.mailbox_repo()
    url = git(repo, "remote", "get-url", mf.REMOTE)
    if url.startswith(("git@", "ssh://")):
        raise Refused(
            "the mail repo's remote is SSH; it must be HTTPS with the App's helper (HOST 4)"
        )
    trailers = mf._trailers()
    for attempt in range(1, mf.MAX_ATTEMPTS + 1):
        base = mf._fetch(repo)
        p = plan(repo, base, role, current_q)
        if attempt == 1:
            report(role, today, current_q, execute, p)
        if not execute:
            print("Dry-run only: nothing moved. Re-run with --execute to push the moves.")
            return 0
        if not p["moves"]:
            print("archive-mailbox-read: nothing to move; no commit made")
            return 0
        tree = build(repo, base, p["moves"])
        msg = f"mail({role}): archive {len(p['moves'])} read memos from completed quarters"
        args = ["commit-tree", tree, "-p", base, "-m", msg]
        if trailers:
            args += ["-m", trailers]
        commit = git(repo, *args)
        r = subprocess.run(
            ["git", "-C", str(repo), "push", mf.REMOTE, f"{commit}:refs/heads/{mf.BRANCH}"],
            capture_output=True,
            text=True,
            env=mf._env(),
        )
        if r.returncode == 0:
            print(
                f"archive-mailbox-read: archived {len(p['moves'])}, {commit[:9]} on "
                f"{mf.REMOTE}/{mf.BRANCH}"
            )
            return 0
        err = r.stderr.lower()
        if any(s in err for s in mf.AUTH_SIGNS):
            raise Refused(
                "push refused by authentication, not contention; nothing was archived. On Amber "
                "this is an expired App token: wait for the next mint and run the same command again."
            )
        print(
            f"archive-mailbox-read: push rejected, rebuilding on the new tip (attempt {attempt})",
            file=sys.stderr,
        )
    raise Refused(f"push rejected after {mf.MAX_ATTEMPTS} attempts; nothing was archived")


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    ap.add_argument(
        "--role",
        default=None,
        help="the role whose read/ to archive (default: yours, from your claude/<role>-cycle "
        "branch). A role other than yours also needs --other-role.",
    )
    ap.add_argument(
        "--other-role",
        action="store_true",
        help="allow --role to name a role that is not your branch's: for a seat with no "
        "claude/<role>-cycle branch (Desktop, cloud) or a run on another seat's mailbox that its "
        "owner has agreed to. Each role normally archives its own.",
    )
    ap.add_argument(
        "--execute", action="store_true", help="push the moves (default: dry-run, report only)"
    )
    ap.add_argument(
        "--current-quarter",
        default=None,
        help="for tests and dry runs only, e.g. 2026-Q3 (default: derived from --today); refused with --execute, since a later quarter given by mistake would archive live memos (HOST, Arch 12-26)",
    )
    ap.add_argument(
        "--today",
        default=None,
        help="YYYY-MM-DD override for 'today', for reproducible dry-runs (default: real today)",
    )
    args = ap.parse_args(argv)

    for k in mf.GIT_ENV_DROP:
        os.environ.pop(k, None)  # mailbox_root's own git call must not follow a hook's GIT_DIR
    try:
        mine = my_role()
        role = args.role or mine
        if not role:
            raise Refused(
                "no role: you are not on a claude/<role>-cycle branch. Name one with --role ROLE "
                "--other-role."
            )
        if not mf.ROLE_RE.match(role):
            raise Refused(f"'{role}' is not a plain role folder name (letters, digits, hyphens)")
        if role != mine and not args.other_role:
            raise Refused(
                f"'{role}' is not your role (branch says {mine or 'none'}); add --other-role to "
                "archive another role's read/"
            )
        if args.current_quarter and args.execute:
            raise Refused(
                "--current-quarter is for tests and dry runs; it is refused with --execute "
                "(a later quarter by mistake would archive live memos)"
            )
        # Pacific, as the cohort's tools date things (Arch 12-26): on a UTC seat the last evening
        # of a quarter would otherwise count that quarter as complete a few hours early.
        today = args.today or _dt.datetime.now(ZoneInfo("America/Los_Angeles")).date().isoformat()
        current_q = args.current_quarter or quarter_of(today)
        return archive(role, today, current_q, args.execute)
    except (Refused, mailbox_root.MailboxRootError) as e:
        print(f"archive-mailbox-read: ⛔ {e}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
