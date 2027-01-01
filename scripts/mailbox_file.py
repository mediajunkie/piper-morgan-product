#!/usr/bin/env python3
"""mailbox_file.py: file v3 mail (inbox to read) from origin/main, touching no working tree.

Usage:
    scripts/mailbox_file.py ROLE NAME [NAME ...]     move mailboxes/ROLE/inbox/NAME to .../read/NAME
    scripts/mailbox_file.py ROLE --archive-pre-v4 RULING NAME [NAME ...]
                                                     move to .../archive-pre-v4/NAME: archived, NOT read

Why (issue 2600 step 5; Arch 01MAN8HMJ9, 12-24): once mail lives in the private clone, one clone serves
every seat, so nobody may write its working tree. A filing move is built like a send: the blob is read
from the mail repo's origin/main, both halves go in one commit built on a temporary index, and the
commit is pushed fast-forward. It works the same in in-repo mode (the repo is this worktree's own).

Rules it keeps (HOST 01MAN8KDK7): fast-forward pushes only, a rejection re-fetches and rebuilds, never a
force, and no delete except the inbox half of a move. An SSH remote is refused, and a failed push stops
loudly with no fallback. Every git call clears an inherited GIT_DIR, GIT_WORK_TREE and GIT_INDEX_FILE
(Arch: a hook's GIT_DIR wins over -C).

ROLE must be a plain folder name (letters, digits and hyphens; HOST 01MANA5ZWA), since the tool deletes the
inbox half. It does not check that the caller IS that role: any seat can file any role's mail, as with
`git mv` today. Fencing that would need a sender check like mail4.py's branch-name check.

A NAME already in read/ with the same content is filed by removing the inbox copy; with other content it
is refused. A NAME not in the inbox is refused. Nothing is sent unless every NAME passes.

--archive-pre-v4 (HOST ruling 01MB98HMD2, 2027-01-01): a one-time move of pre-v4 mail nobody can show was
read. read/ is a claim of a read, so this goes to archive-pre-v4/ instead, which claims nothing. Every NAME
must carry a filename date (the last YYYY-MM-DD in it) before 2026-11-24, the day after the v3 fallback
ended; one name without one refuses the whole batch. So does a name whose archive path would be longer than
the filename lint's MAX_PATH_LENGTH (archive-pre-v4 is nine characters longer than inbox; 01-01, 23 moved
paths crossed 180 and turned Code Quality red): read that one and file it to read/, which is shorter. RULING is the mail id that allowed it, and it goes in
the commit message with the count and the words "archived, not read". Find and read the live asks first
(the ruling's condition 2); this mode only moves.

Exit: 0 filed (or nothing to do), 1 refused or failed, 2 usage.
Concept: docs/internal/operations/mailboxes-private-move-plan-2026-12.md (step 5).
"""

from __future__ import annotations

import os
import re
import subprocess
import sys
import tempfile
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import mailbox_root  # noqa: E402
from mailbox_filename_lint import MAX_PATH_LENGTH  # noqa: E402

GIT_ENV_DROP = ("GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE")
MAX_ATTEMPTS = 6
REMOTE = os.environ.get("PIPER_MAIL_REMOTE", "origin")
BRANCH = os.environ.get("PIPER_MAIL_BRANCH", "main")
AUTH_SIGNS = (
    "invalid username or token",
    "authentication failed",
    "could not read username",
    "returned error: 403",
)


ROLE_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9-]*$")
ARCHIVE_DIR = "archive-pre-v4"
ARCHIVE_CUT = "2026-11-24"  # v3 fallback ended 11-23 (HOST 01MB98HMD2, condition 1)
DATE_RE = re.compile(r"(20\d\d-\d\d-\d\d)")
RULING_RE = re.compile(r"^[0-9A-Z]{10,26}$")


class Refused(Exception):
    pass


def _env(index: str | None = None) -> dict:
    env = {k: v for k, v in os.environ.items() if k not in GIT_ENV_DROP}
    if index:
        env["GIT_INDEX_FILE"] = index
    return env


def git(repo: Path, *args: str, index: str | None = None, check: bool = True) -> str:
    r = subprocess.run(
        ["git", "-C", str(repo), *args], capture_output=True, text=True, env=_env(index)
    )
    if check and r.returncode != 0:
        raise Refused(f"git {args[0]} failed: {r.stderr.strip()[:200]}")
    return r.stdout.strip()


def _exists(repo: Path, spec: str) -> str | None:
    r = subprocess.run(
        ["git", "-C", str(repo), "rev-parse", "-q", "--verify", spec],
        capture_output=True,
        text=True,
        env=_env(),
    )
    return r.stdout.strip() if r.returncode == 0 else None


def _fetch(repo: Path) -> str:
    for attempt in range(3):
        r = subprocess.run(
            ["git", "-C", str(repo), "fetch", "-q", REMOTE, BRANCH],
            capture_output=True,
            text=True,
            env=_env(),
        )
        if r.returncode == 0:
            return git(repo, "rev-parse", f"{REMOTE}/{BRANCH}")
        time.sleep(1 + attempt)
    raise Refused(f"fetch {REMOTE}/{BRANCH} failed: {r.stderr.strip()[:200]}")


def _trailers() -> str:
    script = HERE / "session_trailers.sh"
    if not script.exists():
        return ""
    r = subprocess.run([str(script)], capture_output=True, text=True)
    return r.stdout.strip()


def pre_v4(name: str) -> bool:
    """True when the last filename date is before ARCHIVE_CUT; a name with no date is False."""
    dates = DATE_RE.findall(name)
    return bool(dates) and dates[-1] < ARCHIVE_CUT


def plan(
    repo: Path, base: str, role: str, names: list[str], dest: str = "read"
) -> list[tuple[str, str, str, bool]]:
    """(src, dst, blob, dst_already_same) per NAME, or Refused. Reads only origin/main."""
    if not ROLE_RE.match(role):
        raise Refused(f"'{role}' is not a plain role folder name (letters, digits, hyphens)")
    if not _exists(repo, f"{base}:mailboxes/{role}/inbox"):
        raise Refused(f"there is no mailboxes/{role}/inbox on {REMOTE}/{BRANCH} (Arch, 01MANA90R0)")
    out = []
    for name in names:
        if not name or "/" in name or name in (".", "..") or name == "MANIFEST.md":
            raise Refused(f"'{name}' is not a memo name in the inbox")
        if dest == ARCHIVE_DIR and not pre_v4(name):
            raise Refused(
                f"'{name}' has no filename date before {ARCHIVE_CUT}; only pre-v4 mail is archived, "
                "nothing was moved"
            )
        src = f"mailboxes/{role}/inbox/{name}"
        dst = f"mailboxes/{role}/{dest}/{name}"
        if dest == ARCHIVE_DIR and len(dst) > MAX_PATH_LENGTH:
            raise Refused(
                f"'{dst}' would be {len(dst)} characters, over the filename lint's {MAX_PATH_LENGTH}; "
                "read it and file it to read/ instead. Nothing was moved"
            )
        blob = _exists(repo, f"{base}:{src}")
        if not blob:
            raise Refused(f"'{src}' is not on {REMOTE}/{BRANCH} (already filed, or misspelled)")
        have = _exists(repo, f"{base}:{dst}")
        if have and have != blob:
            raise Refused(f"'{dst}' already exists with other content; nothing was filed")
        out.append((src, dst, blob, bool(have)))
    return out


def build(repo: Path, base: str, moves) -> str:
    fd, idx = tempfile.mkstemp(prefix="mail-file-idx.")
    os.close(fd)
    try:
        git(repo, "read-tree", base, index=idx)
        for src, dst, blob, same in moves:
            if not same:
                git(repo, "update-index", "--add", "--cacheinfo", f"100644,{blob},{dst}", index=idx)
            git(repo, "update-index", "--force-remove", src, index=idx)
        tree = git(repo, "write-tree", index=idx)
    finally:
        os.unlink(idx)
    for src, dst, blob, _ in moves:
        if _exists(repo, f"{tree}:{dst}") != blob or _exists(repo, f"{tree}:{src}"):
            raise Refused(f"the tree to push does not hold the move of {src}; nothing was pushed")
    return tree


def file_mail(role: str, names: list[str], ruling: str | None = None) -> int:
    repo = mailbox_root.mailbox_repo()
    url = git(repo, "remote", "get-url", REMOTE)
    if url.startswith(("git@", "ssh://")):
        raise Refused(
            "the mail repo's remote is SSH; it must be HTTPS with the App's helper (HOST 4)"
        )
    dest = ARCHIVE_DIR if ruling else "read"
    if ruling:
        msg = f"mail({role}): {len(names)} pre-v4 files archived, not read (ruling {ruling})"
    else:
        msg = f"mail({role}): file {len(names)} to read"
    trailers = _trailers()
    for attempt in range(1, MAX_ATTEMPTS + 1):
        base = _fetch(repo)
        moves = plan(repo, base, role, names, dest)
        tree = build(repo, base, moves)
        args = ["commit-tree", tree, "-p", base, "-m", msg]
        if trailers:
            args += ["-m", trailers]
        commit = git(repo, *args)
        r = subprocess.run(
            ["git", "-C", str(repo), "push", REMOTE, f"{commit}:refs/heads/{BRANCH}"],
            capture_output=True,
            text=True,
            env=_env(),
        )
        if r.returncode == 0:
            done = f"archived {len(moves)}, not read," if ruling else f"filed {len(moves)} to read,"
            print(f"mailbox_file: {done} {commit[:9]} on {REMOTE}/{BRANCH}")
            return 0
        err = r.stderr.lower()
        if any(s in err for s in AUTH_SIGNS):
            raise Refused(
                "push refused by authentication, not contention; nothing was filed. On Amber this is "
                "an expired App token: wait for the next mint and run the same command again."
            )
        print(
            f"mailbox_file: push rejected, rebuilding on the new tip (attempt {attempt})",
            file=sys.stderr,
        )
    raise Refused(f"push rejected after {MAX_ATTEMPTS} attempts; nothing was filed")


def main(argv: list[str]) -> int:
    if len(argv) < 2 or argv[0].startswith("-"):
        print(__doc__.split("\n\n")[1], file=sys.stderr)
        return 2
    for k in GIT_ENV_DROP:
        os.environ.pop(
            k, None
        )  # mailbox_root's own git call must not follow a hook's GIT_DIR either
    ruling = None
    names = argv[1:]
    if names[0] == "--archive-pre-v4":
        if len(names) < 3 or not RULING_RE.match(names[1]):
            print(
                "mailbox_file: --archive-pre-v4 needs RULING (a mail id) and at least one NAME",
                file=sys.stderr,
            )
            return 2
        ruling, names = names[1], names[2:]
    try:
        return file_mail(argv[0], names, ruling)
    except (Refused, mailbox_root.MailboxRootError) as e:
        print(f"mailbox_file: ⛔ {e}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
