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
  python3 scripts/mailbox_root.py           prints the mailboxes directory
  python3 scripts/mailbox_root.py --repo    prints the git repo that holds it (writers commit there)
  python3 scripts/mailbox_root.py --mode    prints the mode in force
Exit 0 on success; 3 if in-repo mode finds no git toplevel, or clone mode finds no clone at its
path (it must be a checkout's own top level): never a guessed path.
"""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

# Flipped to "clone" by the cutover commit (plan step 8), and nowhere else.
MODE = "in-repo"

DEFAULT_CLONE = Path.home() / "Development" / "piper-morgan-mailboxes"
MODES = ("in-repo", "clone")


class MailboxRootError(RuntimeError):
    pass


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
