#!/usr/bin/env python3
"""mailbox_root.py — the one place that says where the v3 file mailboxes live.

Concept: docs/internal/operations/mailboxes-private-move-plan-2026-12.md (step 3).

Issue 2600 (MAIL-OUT-OF-PUBLIC-TREE), plan step 3:
docs/internal/operations/mailboxes-private-move-plan-2026-12.md. xian ruled the move on 12-10
(decisions.log 2026-12-10 06:45): the in-repo `mailboxes/` tree moves to the private repo
`mediajunkie/piper-morgan-mailboxes`, with no history rewrite.

Every reader and writer of `mailboxes/` asks this helper instead of hard-coding the path, so the
cutover changes one constant (MODE below) in the same commit that removes `mailboxes/` from the
public tree. Reverting that commit points everything back (the plan's rollback).

Modes:
  in-repo  `<git toplevel of the caller's checkout>/mailboxes` — today's layout. The default
           until the cutover commit.
  clone    `<clone>/mailboxes`, where <clone> is the private repo's local clone,
           ~/Development/piper-morgan-mailboxes unless PIPER_MAILBOX_REPO names another.

PIPER_MAILBOX_REPO, when set, always wins and implies `clone` (tests and dry runs use it).
PIPER_MAILBOX_MODE=in-repo|clone overrides MODE for one process (to rehearse the cutover).

CLI:
  python3 scripts/mailbox_root.py              prints the mailboxes directory
  python3 scripts/mailbox_root.py --repo       prints the git repo that holds it (writers commit there)
  python3 scripts/mailbox_root.py --mode       prints the mode in force
  python3 scripts/mailbox_root.py --ls PATH    lists the names under PATH (a path under mailboxes/)
  python3 scripts/mailbox_root.py --show PATH  prints one file under mailboxes/
  python3 scripts/mailbox_root.py --tree PATH [-z]
                                               lists every file under PATH, recursively, as a path
                                               relative to PATH, in one read (-z: NUL-terminated)
  python3 scripts/mailbox_root.py --added SINCE [--until UNTIL] PATH [-z]
                                               files added under PATH in that window, from git
                                               history: "<committer time UTC>\\t<path>", oldest first
  python3 scripts/mailbox_root.py --counts     prints "<role>\t<n>" (a tab: a role folder may hold a
                                               space) for each inbox holding mail, in one read
Exit 0 on success; 3 if in-repo mode finds no git toplevel, or clone mode finds no clone at its
path (it must be a checkout's own top level): never a guessed path. --ls, --tree and --show: 4 when the
fetch failed ("mail not measured": never read that as an empty inbox), 5 when PATH isn't there,
2 when PATH isn't a plain path under mailboxes/.

The read API (2600 step 5; HOST 01MANBMQC6, Arch 01MAN8HMJ9). In-repo mode reads the caller's
worktree, as every reader did before. Clone mode fetches the clone (PIPER_MAIL_FETCH_TRIES tries,
default 3, each up to PIPER_MAIL_FETCH_TIMEOUT seconds, default 10: the worst case is their product,
so a hook sets PIPER_MAIL_FETCH_TRIES=1; HOST 01MANDEEY3, Arch 01MANE1P1B) and reads origin/main
with ls-tree and show, never the clone's working tree, which every seat shares, and names the sha
it read on stderr ("read at <sha>"); in-repo mode prints no such line, as there is no remote sha to
name (HOST's note). Both modes print the same output for the same content (Arch). --show prints a
memo's text: only for the reader that asked. Never log it, never put it in hook output other seats
see, never cache it outside your own worktree; hooks use --ls and counts. Every git call here runs
with an inherited GIT_DIR, GIT_WORK_TREE and GIT_INDEX_FILE cleared, so a hook's GIT_DIR never
chooses the repo.

PIPER_MAIL_AT=<sha> pins a reader's run to one commit (Arch 01MANQXKYH): every git read uses it
without fetching (it must be a full 40-hex sha already in the repo, else "mail not measured"), and
--ls, --tree and --show read that commit in in-repo mode too, not the worktree. A reader that makes
several calls takes the sha from its first call's "read at <sha>" line and sets it for the rest: one
fetch per run, and one snapshot. --counts in in-repo mode still reads the worktree.
"""

from __future__ import annotations

import os
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

# Flipped to "clone" by the cutover commit (plan step 8), and nowhere else.
MODE = "in-repo"

DEFAULT_CLONE = Path.home() / "Development" / "piper-morgan-mailboxes"
MODES = ("in-repo", "clone")
GIT_ENV_DROP = ("GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE")
REMOTE = os.environ.get("PIPER_MAIL_REMOTE", "origin")
BRANCH = os.environ.get("PIPER_MAIL_BRANCH", "main")
# A slow GitHub must not hold a session start (HOST 2): each fetch try gives up after this many seconds.
FETCH_TIMEOUT = int(os.environ.get("PIPER_MAIL_FETCH_TIMEOUT", "10"))


# History reads (--added), 2600 step 5 (design agreed: HOST 01MANMFW8B, Arch 01MANMMR6S).
# Set in the cutover commit (plan step 8), and nowhere else: CUTOVER_TIME is the committer time
# (Unix seconds) of the public repo's commit that removes mailboxes/; MAIL_BASE is the mail
# repo's catch-up commit. The seed and catch-up commits are never read as additions. The
# PIPER_MAIL_CUTOVER_TIME and PIPER_MAIL_BASE variables exist for tests and the rehearsal.
CUTOVER_TIME: int | None = None
MAIL_BASE: str | None = None
ADDED_WINDOW_DAYS = 92
ADDED_MAX_COMMITS = 10000


def _cutover() -> tuple[int | None, str | None]:
    t = os.environ.get("PIPER_MAIL_CUTOVER_TIME")
    base = os.environ.get("PIPER_MAIL_BASE") or MAIL_BASE
    return (int(t) if t else CUTOVER_TIME), base


def _max_commits() -> int:
    """At most ADDED_MAX_COMMITS; PIPER_MAIL_ADDED_MAX can only lower it (a test sets it low)."""
    try:
        return max(1, min(ADDED_MAX_COMMITS, int(os.environ.get("PIPER_MAIL_ADDED_MAX", ""))))
    except ValueError:
        return ADDED_MAX_COMMITS


def _tries() -> int:
    """PIPER_MAIL_FETCH_TRIES, at least 1; a value that isn't a whole number means the default 3."""
    try:
        return max(1, int(os.environ.get("PIPER_MAIL_FETCH_TRIES", "3")))
    except ValueError:
        return 3


class MailboxRootError(RuntimeError):
    pass


class MailNotMeasured(RuntimeError):
    """The fetch failed: the caller reports "mail not measured", never an empty inbox."""


class NoSuchMailPath(RuntimeError):
    pass


def _git_env() -> dict:
    return {k: v for k, v in os.environ.items() if k not in GIT_ENV_DROP}


def mode() -> str:
    if os.environ.get("PIPER_MAILBOX_REPO"):
        return "clone"
    m = os.environ.get("PIPER_MAILBOX_MODE") or MODE
    if m not in MODES:
        raise MailboxRootError(f"PIPER_MAILBOX_MODE={m!r} is not one of {', '.join(MODES)}")
    return m


def _toplevel(cwd: Path | None) -> Path:
    try:
        out = subprocess.run(
            ["git", "rev-parse", "--show-toplevel"],
            cwd=str(cwd) if cwd else None,
            capture_output=True,
            text=True,
            check=True,
            env=_git_env(),
        ).stdout.strip()
    except (subprocess.CalledProcessError, FileNotFoundError) as e:
        raise MailboxRootError(
            f"in-repo mode needs a git checkout; none at {cwd or os.getcwd()}"
        ) from e
    return Path(out)


def _clone_repo() -> Path:
    """The private repo's clone, checked: it must be a git checkout's own top level.

    A seat without the clone (a fresh host, a cloud session) gets an error, never a path a
    writer could mkdir into and leave unpushed (Arch 01MAMYAFR3).
    """
    want = Path(os.environ.get("PIPER_MAILBOX_REPO") or DEFAULT_CLONE).expanduser()
    if not want.is_dir():
        raise MailboxRootError(f"clone mode needs the mailboxes clone; nothing at {want}")
    try:
        top = _toplevel(want)
    except MailboxRootError as e:
        raise MailboxRootError(f"clone mode: {want} is not a git checkout") from e
    if top.resolve() != want.resolve():
        raise MailboxRootError(
            f"clone mode: {want} is inside the checkout {top}, not its top level"
        )
    return want


def mailbox_repo(cwd: Path | None = None) -> Path:
    """The git repo whose tree holds `mailboxes/`."""
    if mode() == "clone":
        return _clone_repo()
    return _toplevel(cwd)


def mailbox_root(cwd: Path | None = None) -> Path:
    """The `mailboxes` directory (holding `<role>/{inbox,read,sent}/`)."""
    return mailbox_repo(cwd) / "mailboxes"


def check_path(path: str) -> str:
    """A plain relative path under mailboxes/ (HOST 3): no leading slash, no '.' or '..' segment."""
    p = path.rstrip("/")
    parts = p.split("/")
    if (
        not p
        or p.startswith("/")
        or parts[0] != "mailboxes"
        or any(x in ("", ".", "..") for x in parts)
    ):
        raise ValueError(f"{path!r} is not a plain path under mailboxes/")
    return p


def _pinned() -> bool:
    return bool(os.environ.get("PIPER_MAIL_AT", "").strip())


def _pin(repo: Path) -> str:
    """PIPER_MAIL_AT's commit, checked: a full sha present in repo. No fetch."""
    sha = os.environ.get("PIPER_MAIL_AT", "").strip()
    if len(sha) != 40 or any(c not in "0123456789abcdef" for c in sha):
        raise MailNotMeasured("PIPER_MAIL_AT is not a full 40-hex sha")
    r = subprocess.run(
        ["git", "-C", str(repo), "cat-file", "-e", f"{sha}^{{commit}}"],
        capture_output=True,
        env=_git_env(),
    )
    if r.returncode != 0:
        raise MailNotMeasured(f"PIPER_MAIL_AT {sha[:10]} is not a commit in the mail repo here")
    print(f"mailbox_root: read at {sha}", file=sys.stderr)
    return sha


def _fetch(repo: Path) -> str:
    """Fetch, and return the sha read; a clone-mode read names it on stderr (Arch, 01MANBR4XD).
    Under PIPER_MAIL_AT, the pinned commit, with no fetch."""
    if _pinned():
        return _pin(repo)
    err = ""
    for _ in range(_tries()):
        try:
            r = subprocess.run(
                ["git", "-C", str(repo), "fetch", "-q", REMOTE, BRANCH],
                capture_output=True,
                text=True,
                env=_git_env(),
                timeout=FETCH_TIMEOUT,
            )
        except subprocess.TimeoutExpired:
            err = f"no answer in {FETCH_TIMEOUT}s"
            continue
        if r.returncode == 0:
            rp = subprocess.run(
                [
                    "git",
                    "-C",
                    str(repo),
                    "rev-parse",
                    "-q",
                    "--verify",
                    f"{REMOTE}/{BRANCH}^{{commit}}",
                ],
                capture_output=True,
                text=True,
                env=_git_env(),
            )
            sha = rp.stdout.strip()
            if rp.returncode != 0 or not sha:
                # A good fetch with no ref to read is not "no mail" (Arch fix 2, 01MANCCVVD).
                raise MailNotMeasured(f"{REMOTE}/{BRANCH} does not resolve after the fetch")
            print(f"mailbox_root: read at {sha}", file=sys.stderr)
            return sha
        err = r.stderr.strip()
    raise MailNotMeasured(f"fetch {REMOTE}/{BRANCH} failed: {err[:160]}")


def ls(path: str, cwd: Path | None = None) -> list[str]:
    """Names directly under PATH, sorted."""
    p = check_path(path)
    repo = mailbox_repo(cwd)
    if mode() == "in-repo" and not _pinned():
        d = repo / p
        if not d.is_dir():
            raise NoSuchMailPath(p)
        return sorted(x.name for x in d.iterdir())
    sha = _fetch(repo)
    r = subprocess.run(
        ["git", "-C", str(repo), "ls-tree", "-z", "--name-only", f"{sha}:{p}"],
        capture_output=True,
        env=_git_env(),
    )
    if r.returncode != 0:
        raise NoSuchMailPath(p)
    # -z: git quotes a non-ASCII or newline name without it (Arch fix 1, 01MANCCVVD).
    return sorted(n for n in r.stdout.decode("utf-8", "surrogateescape").split("\0") if n)


def tree(path: str, cwd: Path | None = None) -> list[str]:
    """Every file under PATH, recursively, relative to PATH, sorted: one read (one fetch in clone
    mode) for a reader that walks a role's folders."""
    p = check_path(path)
    repo = mailbox_repo(cwd)
    if mode() == "in-repo" and not _pinned():
        d = repo / p
        if not d.is_dir():
            raise NoSuchMailPath(p)
        return sorted(
            f.relative_to(d).as_posix() for f in d.rglob("*") if f.is_file() and not f.is_symlink()
        )
    sha = _fetch(repo)
    r = subprocess.run(
        ["git", "-C", str(repo), "ls-tree", "-r", "-z", "--name-only", f"{sha}:{p}"],
        capture_output=True,
        env=_git_env(),
    )
    if r.returncode != 0:
        raise NoSuchMailPath(p)
    return sorted(n for n in r.stdout.decode("utf-8", "surrogateescape").split("\0") if n)


def _when(text: str) -> int:
    """An ISO 8601 time as Unix seconds; a time with no zone is local time, as git reads it."""
    try:
        t = datetime.fromisoformat(text)
    except ValueError as e:
        raise ValueError(f"{text!r} is not an ISO 8601 time") from e
    if t.tzinfo is None:
        t = t.astimezone()
    return int(t.timestamp())


def _log_added(repo: Path, rev: str, p: str, lo: int, hi: int, cap: int) -> list[tuple[int, str]]:
    """(committer time, path) for each file added under p by a non-merge commit in rev with
    lo < time <= hi. Only %ct and the names are read: never a subject, author or body (HOST)."""
    # git stops its walk at commits older than --since, so a merged side whose committer times
    # are older than the merge can be cut short, and the filter below can't recover what git
    # didn't print. Commit-tree sends and squashes stamp landing time, so none is expected; if
    # a reader ever undercounts, look here first (Arch 01MANNHTT6).
    since = datetime.fromtimestamp(lo - 1, timezone.utc).isoformat()
    until = datetime.fromtimestamp(hi + 1, timezone.utc).isoformat()
    r = subprocess.run(
        [
            "git",
            "-C",
            str(repo),
            "log",
            rev,
            "--no-merges",
            "--full-history",
            "--no-renames",
            "--diff-filter=A",
            "-z",
            "--format=@%ct",
            "--name-only",
            f"--since={since}",
            f"--until={until}",
            f"-n{cap + 1}",
            "--",
            p + "/",
        ],
        capture_output=True,
        env=_git_env(),
    )
    if r.returncode != 0:
        # git's own words are not printed: they could quote a commit (HOST).
        raise MailNotMeasured(f"git log in {repo.name} failed (exit {r.returncode})")
    out: list[tuple[int, str]] = []
    commits = 0
    when = None
    for tok in r.stdout.decode("utf-8", "surrogateescape").split("\0"):
        tok = tok.strip("\n")
        if tok.startswith("@") and tok[1:].isdigit():
            commits += 1
            when = int(tok[1:])
        elif tok.startswith(p + "/") and when is not None and lo < when <= hi:
            out.append((when, tok[len(p) + 1 :]))
    if commits > cap:
        raise MailNotMeasured(f"more than {cap} commits in the window; narrow it")
    return out


def added(path: str, since: str, until: str | None = None, cwd: Path | None = None) -> list[str]:
    """Files added under PATH after SINCE (and at or before UNTIL, default now), as
    "<committer time ISO UTC>\\t<path relative to PATH>", oldest first. A commit's time and its
    paths only. Both modes fetch and name the sha; the window is at most ADDED_WINDOW_DAYS and
    the log at most ADDED_MAX_COMMITS commits (past it: MailNotMeasured, never a short answer).

    A memo that reaches main through a merge is counted once, at its own non-merge commit: git
    lists no files for a merge here (no -m), and --no-merges says so in the command too; the
    merge test pins it (Arch). --full-history is required: with a pathspec, git otherwise drops
    the side of a merge whose result matches the other parent, and with it a memo added and
    filed there (found on the real repo, 12-24). --no-renames makes filing a
    memo (inbox to read) an addition under read/. Committer time, not author time: a rebased
    commit keeps its author time, and "new since" means when it landed (Arch).

    Clone mode with the cutover set reads the part of the window up to CUTOVER_TIME from the
    caller's public checkout (origin/main, which still holds mailboxes/ history up to the
    cutover) and the part after from the mail repo as MAIL_BASE..sha, so the seed and catch-up
    commits never read as additions (Arch)."""
    p = check_path(path)
    lo = _when(since)
    hi = _when(until) if until else int(datetime.now(timezone.utc).timestamp())
    if hi < lo:
        raise ValueError("UNTIL is before SINCE")
    if hi - lo > ADDED_WINDOW_DAYS * 86400:
        raise ValueError(f"the window is over {ADDED_WINDOW_DAYS} days; narrow it")
    cap = _max_commits()
    repo = mailbox_repo(cwd)
    sha = _fetch(repo)
    if (
        subprocess.run(
            ["git", "-C", str(repo), "cat-file", "-e", f"{sha}:{p}"],
            capture_output=True,
            env=_git_env(),
        ).returncode
        != 0
    ):
        raise NoSuchMailPath(p)
    rows: list[tuple[int, str]] = []
    cut, base = _cutover()
    if mode() == "clone" and not base:
        # Without the catch-up base, the mail repo's history starts at the seed, which would
        # read as every archived memo "added" at once: refuse, as for a rehearsal (Arch).
        raise MailNotMeasured(
            "the cutover base (MAIL_BASE) is not set; clone history can't be read"
        )
    if mode() == "clone" and cut is not None:
        if lo < cut:
            pub = _toplevel(cwd)
            rp = subprocess.run(
                [
                    "git",
                    "-C",
                    str(pub),
                    "rev-parse",
                    "-q",
                    "--verify",
                    f"{REMOTE}/{BRANCH}^{{commit}}",
                ],
                capture_output=True,
                text=True,
                env=_git_env(),
            )
            if rp.returncode != 0 or not rp.stdout.strip():
                raise MailNotMeasured(
                    "the public checkout has no origin/main to read before the cutover"
                )
            rows += _log_added(pub, rp.stdout.strip(), p, lo, min(hi, cut), cap)
        if hi > cut:
            rows += _log_added(repo, f"{base}..{sha}", p, max(lo, cut), hi, cap)
    else:
        rev = f"{base}..{sha}" if mode() == "clone" else sha
        rows = _log_added(repo, rev, p, lo, hi, cap)
    return [
        datetime.fromtimestamp(t, timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ") + "\t" + n
        for t, n in sorted(rows)
    ]


def _is_memo(name: str) -> bool:
    return not name.startswith(".") and name != "MANIFEST.md"


def counts(cwd: Path | None = None) -> dict[str, int]:
    """Unread memos per role inbox (files directly in inbox/, not dotfiles, not MANIFEST.md), in one
    read: what session-start shows. Roles with none are left out."""
    repo = mailbox_repo(cwd)
    out: dict[str, int] = {}
    if mode() == "in-repo":
        root = repo / "mailboxes"
        if not root.is_dir():
            return out
        for inbox in sorted(root.glob("*/inbox")):
            n = sum(1 for f in inbox.iterdir() if f.is_file() and _is_memo(f.name))
            if n:
                out[inbox.parent.name] = n
        return out
    sha = _fetch(repo)
    r = subprocess.run(
        ["git", "-C", str(repo), "ls-tree", "-r", "-z", "--name-only", sha, "--", "mailboxes/"],
        capture_output=True,
        env=_git_env(),
    )
    if r.returncode != 0:
        raise MailNotMeasured(f"ls-tree at {sha} failed")
    for line in r.stdout.decode("utf-8", "surrogateescape").split("\0"):
        parts = line.split("/")
        if len(parts) == 4 and parts[2] == "inbox" and _is_memo(parts[3]):
            out[parts[1]] = out.get(parts[1], 0) + 1
    return dict(sorted(out.items()))


def show(path: str, cwd: Path | None = None) -> bytes:
    """One file's bytes. Only for the reader that asked (HOST 1)."""
    p = check_path(path)
    repo = mailbox_repo(cwd)
    if mode() == "in-repo" and not _pinned():
        f = repo / p
        if not f.is_file():
            raise NoSuchMailPath(p)
        return f.read_bytes()
    sha = _fetch(repo)
    r = subprocess.run(
        ["git", "-C", str(repo), "cat-file", "blob", f"{sha}:{p}"],
        capture_output=True,
        env=_git_env(),
    )
    if r.returncode != 0:
        raise NoSuchMailPath(p)
    return r.stdout


def main(argv: list[str]) -> int:
    args = argv[1:]
    if args and args[0] in ("-h", "--help"):
        print(__doc__)
        return 0
    try:
        if args == ["--mode"]:
            print(mode())
        elif args == ["--repo"]:
            print(mailbox_repo())
        elif args == ["--counts"]:
            try:
                for role, n in counts().items():
                    print(f"{role}\t{n}")
            except MailNotMeasured as e:
                print(f"mailbox_root: mail not measured ({e})", file=sys.stderr)
                return 4
        elif (len(args) == 2 and args[0] in ("--ls", "--show", "--tree")) or (
            len(args) == 3 and args[0] == "--tree" and args[2] == "-z"
        ):
            try:
                check_path(args[1])
            except ValueError as e:
                print(f"mailbox_root: {e}", file=sys.stderr)
                return 2
            try:
                if args[0] == "--ls":
                    for name in ls(args[1]):
                        print(name)
                elif args[0] == "--tree":
                    end = "\0" if args[2:] == ["-z"] else "\n"
                    for name in tree(args[1]):
                        sys.stdout.buffer.write(
                            name.encode("utf-8", "surrogateescape") + end.encode()
                        )
                else:
                    sys.stdout.buffer.write(show(args[1]))
            except MailNotMeasured as e:
                print(f"mailbox_root: mail not measured ({e})", file=sys.stderr)
                return 4
            except NoSuchMailPath as e:
                print(f"mailbox_root: no {e} in the {mode()} mailboxes", file=sys.stderr)
                return 5
        elif args[:1] == ["--added"]:
            rest = args[1:]
            z = rest[-1:] == ["-z"]
            rest = rest[:-1] if z else rest
            until = None
            if len(rest) == 4 and rest[1] == "--until":
                since, until, path = rest[0], rest[2], rest[3]
            elif len(rest) == 2:
                since, path = rest
            else:
                print("mailbox_root: --added SINCE [--until UNTIL] PATH [-z]", file=sys.stderr)
                return 2
            try:
                lines = added(path, since, until)
            except ValueError as e:
                print(f"mailbox_root: {e}", file=sys.stderr)
                return 2
            except MailNotMeasured as e:
                print(f"mailbox_root: mail not measured ({e})", file=sys.stderr)
                return 4
            except NoSuchMailPath as e:
                print(f"mailbox_root: no {e} in the {mode()} mailboxes", file=sys.stderr)
                return 5
            end = b"\0" if z else b"\n"
            for line in lines:
                sys.stdout.buffer.write(line.encode("utf-8", "surrogateescape") + end)
        elif not args:
            print(mailbox_root())
        else:
            print(f"mailbox_root: unknown arguments {args}; see --help", file=sys.stderr)
            return 2
    except MailboxRootError as e:
        print(f"mailbox_root: {e}", file=sys.stderr)
        return 3
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
