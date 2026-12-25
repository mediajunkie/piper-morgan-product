#!/usr/bin/env python3
"""
generate-delta.py — MEM-975 delta-since-last-session generator.

Per #975 MEM-DELTA AC: generate a "delta since last session" injection
for an agent at session start — structured "what changed" summary that
eliminates the 5-15 min manual reconstruction agents currently perform.

Per CIO May 26 design (dev/active/mem-975-delta-generator-design.md):
- Detect cutoff via filename-encoded timestamp of newest role session log
- 24h fallback if no log found in last 7 days
- Output to dev/active/delta-{role-slug}-{date}.md
- Print one-line signal to stdout for hook consumption (~50 tokens)
- <500 token target for full delta file
- Read-only (does not mutate state)

Usage:
    python scripts/generate-delta.py --role cio
    python scripts/generate-delta.py --role lead --cutoff 2026-05-26T08:00
    python scripts/generate-delta.py --roles "cio lead host"   # session-start: one mail read for all

New memos (2600 step 5; Arch 01MANQXKYH, HOST 01MANQVR9W): files added under a role's inbox/ or
read/ after its cutoff, by commit time on origin/main, from one mailbox_root.py --added read over
mailboxes/ for every role asked (one fetch; was file mtime, which moves on every checkout and
merge). A memo added and filed within the window shows once, under read/. Each delta file names its
source and the sha read; a failed read writes "not measured", never an empty list.
"""

import argparse
import contextlib
import importlib.util
import io
import re
import subprocess
import sys
from datetime import datetime, timedelta
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent

# Filename pattern (both formats supported; model dropped from filenames 2026-06-29):
#   New: YYYY-MM-DD-HHMM-{role-slug}-code-log.md
#   Old: YYYY-MM-DD-HHMM-{role-slug}-code-opus-log.md (or -sonnet-, -haiku-)
LOG_FILENAME_RE = re.compile(
    r"^(\d{4})-(\d{2})-(\d{2})-(\d{2})(\d{2})-([a-z0-9 ()-]+)-code(?:-(?:opus|sonnet|haiku))?-log\.md$",
    re.IGNORECASE,
)


def find_last_session_cutoff(role: str, lookback_days: int = 7) -> tuple[datetime, str | None]:
    """
    Find newest session log file for {role}. Return (cutoff_datetime, source_filename).
    Falls back to (now - 24h, None) if no log found within lookback_days.
    """
    dev_root = REPO_ROOT / "dev"
    if not dev_root.exists():
        return _fallback_cutoff(), None

    candidates: list[tuple[datetime, Path]] = []
    cutoff_floor = datetime.now() - timedelta(days=lookback_days)

    for path in dev_root.rglob(f"*-{role}-code*-log.md"):
        m = LOG_FILENAME_RE.match(path.name)
        if not m:
            continue
        year, month, day, hour, minute = map(int, m.group(1, 2, 3, 4, 5))
        try:
            ts = datetime(year, month, day, hour, minute)
        except ValueError:
            continue
        if ts < cutoff_floor:
            continue
        candidates.append((ts, path))

    if not candidates:
        return _fallback_cutoff(), None

    candidates.sort(key=lambda t: t[0], reverse=True)
    newest_ts, newest_path = candidates[0]
    return newest_ts, newest_path.name


def _fallback_cutoff() -> datetime:
    return datetime.now() - timedelta(hours=24)


# Valid role-slug charset (matches the mailbox/log convention: lowercase, digits,
# spaces, parens, hyphens — e.g. "cio", "xian (ceo)"). Notably excludes ".", so a
# filename fragment like "opus-log.md" (the #1153 mis-parse) is rejected.
# Tightened 12-24 (HOST 01MANSBAXA): the script writes and prunes files named by the role, so a
# role is a letter or digit then letters, digits and hyphens, as the filing tool requires.
ROLE_SLUG_RE = re.compile(r"[a-z0-9][a-z0-9-]*")

# One read serves every role from the oldest cutoff, and mailbox_root.py refuses a window over 92
# days; a dormant seat's old log would make every role "not measured". So each role's cutoff is
# held to at most this many days back, and its file says so (Arch 01MANSD096).
MAX_CUTOFF_DAYS = 14


def prune_old_deltas(role: str, out_dir: Path, retention_days: int = 7) -> int:
    """
    Remove this role's own delta files older than retention_days (#1153 no-prune fix).
    Deltas are gitignored but accumulated one-per-role-per-day on disk forever.
    Scoped to delta-{role}-*.md so concurrent roles don't delete each other's files.
    Returns count removed. Best-effort: tolerates races/permission errors.
    """
    if not out_dir.exists():
        return 0
    cutoff_ts = (datetime.now() - timedelta(days=retention_days)).timestamp()
    removed = 0
    for p in out_dir.glob(f"delta-{role}-*.md"):
        try:
            if p.is_file() and p.stat().st_mtime < cutoff_ts:
                p.unlink()
                removed += 1
        except OSError:
            continue
    return removed


def git_commits_since(cutoff: datetime, limit: int = 20) -> list[str]:
    """Return list of commit summary lines since cutoff (oneline format)."""
    iso = cutoff.strftime("%Y-%m-%dT%H:%M:%S")
    try:
        out = subprocess.check_output(
            ["git", "-C", str(REPO_ROOT), "log", f"--since={iso}", "--oneline", f"-{limit}"],
            stderr=subprocess.DEVNULL,
            text=True,
        )
    except subprocess.CalledProcessError:
        return []
    return [line.rstrip() for line in out.splitlines() if line.strip()]


Memos = dict[str, tuple[list[str], list[str]]]


def _mailbox_root():
    spec = importlib.util.spec_from_file_location(
        "mailbox_root", Path(__file__).with_name("mailbox_root.py")
    )
    mr = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mr)
    return mr


def new_memos_since(cutoffs: dict[str, datetime]) -> tuple[Memos | None, str]:
    """
    One read for every role: memos added under each role's inbox/ or read/ after its cutoff.
    Returns ({role: (inbox_names, read_names)}, source line), or (None, reason) when the mail
    could not be read: the caller writes "not measured", never an empty list.
    """
    mr = _mailbox_root()
    oldest = min(cutoffs.values())
    err = io.StringIO()
    try:
        with contextlib.redirect_stderr(err):
            rows = mr.added("mailboxes", oldest.isoformat(), cwd=REPO_ROOT)
    except (mr.MailNotMeasured, mr.MailboxRootError, mr.NoSuchMailPath, ValueError) as e:
        return None, f"mail not measured ({e})"
    m = re.search(r"read at ([0-9a-f]{40})", err.getvalue())
    source = (
        f"commit time on {mr.REMOTE}/{mr.BRANCH} ({mr.mode()} mail, read at "
        f"{m.group(1)[:10] if m else 'unknown'})"
    )
    out: Memos = {r: ([], []) for r in cutoffs}
    for row in rows:
        when, _, rel = row.partition("\t")
        parts = rel.split("/")
        if len(parts) != 3 or parts[0] not in cutoffs or parts[1] not in ("inbox", "read"):
            continue
        name = parts[2]
        if name == "MANIFEST.md" or not name.endswith(".md"):
            continue
        t = datetime.fromisoformat(when.replace("Z", "+00:00"))
        if t <= cutoffs[parts[0]].astimezone():
            continue
        out[parts[0]][0 if parts[1] == "inbox" else 1].append(name)
    for inbox, read in out.values():
        filed = set(read)
        inbox[:] = sorted(set(inbox) - filed)
        read[:] = sorted(filed)
    return out, source


def omnibus_refs_since(cutoff: datetime) -> list[Path]:
    """Find omnibus log files created/modified since cutoff."""
    out: list[Path] = []
    cutoff_ts = cutoff.timestamp()
    dev_root = REPO_ROOT / "dev"
    if not dev_root.exists():
        return out
    for p in dev_root.rglob("omnibus-*.md"):
        try:
            if p.stat().st_mtime >= cutoff_ts:
                out.append(p)
        except OSError:
            continue
    return out


def write_delta_file(
    role: str,
    cutoff: datetime,
    cutoff_source: str | None,
    commits: list[str],
    inbox_memos: list[str] | None,
    read_memos: list[str] | None,
    omnibus: list[Path],
    out_path: Path,
    memo_source: str = "",
) -> None:
    """Write the delta detail file. Truncates long lists with '+N more' footer."""
    today = datetime.now().strftime("%Y-%m-%d")
    cutoff_str = cutoff.strftime("%Y-%m-%d %H:%M")

    lines: list[str] = []
    lines.append(f"# Delta — {role} — {today}")
    lines.append("")
    src = (
        cutoff_source
        if cutoff_source and cutoff_source.startswith(("window clamped", "manual override"))
        else f"from session log `{cutoff_source}`"
        if cutoff_source
        else "24h fallback (no recent log found)"
    )
    lines.append(f"**Cutoff**: {cutoff_str} ({src})")
    lines.append("")

    # Commits
    lines.append(f"## Commits ({len(commits)})")
    if not commits:
        lines.append("- (none)")
    else:
        for c in commits[:15]:
            lines.append(f"- {c}")
        if len(commits) > 15:
            lines.append(f"- +{len(commits) - 15} more (truncated)")
    lines.append("")

    # Memos (None: the mail read failed; never written as an empty list)
    if inbox_memos is None or read_memos is None:
        lines.append("## New memos (not measured)")
        lines.append(f"- {memo_source or 'mail not measured'}: NOT a clear inbox.")
        lines.append("")
        inbox_memos, read_memos = [], []
        total_memos = -1
    else:
        total_memos = len(inbox_memos) + len(read_memos)
        lines.append(f"## New memos ({total_memos})")
        if memo_source:
            lines.append(f"*Source: {memo_source}*")
    if total_memos == 0:
        lines.append("- (none)")
    elif total_memos > 0:
        for n in inbox_memos[:10]:
            lines.append(f"- inbox: `{n}`")
        for n in read_memos[:10]:
            lines.append(f"- read: `{n}`")
        remaining = max(0, (len(inbox_memos) - 10)) + max(0, (len(read_memos) - 10))
        if remaining:
            lines.append(f"- +{remaining} more (truncated)")
    if total_memos >= 0:
        lines.append("")

    # Omnibus
    lines.append(f"## Omnibus refs ({len(omnibus)})")
    if not omnibus:
        lines.append("- (none)")
    else:
        for p in omnibus[:5]:
            rel = p.relative_to(REPO_ROOT) if p.is_absolute() else p
            lines.append(f"- `{rel}`")
        if len(omnibus) > 5:
            lines.append(f"- +{len(omnibus) - 5} more (truncated)")
    lines.append("")

    lines.append("---")
    lines.append(f"*Regenerated at session-start by `scripts/generate-delta.py --role {role}`*")

    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text("\n".join(lines) + "\n")


def emit_signal(
    role: str,
    cutoff: datetime,
    commit_count: int,
    memo_count: int | None,
    omnibus_count: int,
    out_path: Path,
) -> str:
    """Return one-line signal for SessionStart hook consumption."""
    cutoff_str = cutoff.strftime("%Y-%m-%d %H:%M")
    rel = out_path.relative_to(REPO_ROOT) if out_path.is_absolute() else out_path
    memos = "new memos not measured" if memo_count is None else f"{memo_count} new memos"
    return (
        f"📋 Delta available: {commit_count} commits, {memos}, "
        f"{omnibus_count} omnibus refs since {cutoff_str} — see {rel}"
    )


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Generate delta-since-last-session for an agent role"
    )
    who = parser.add_mutually_exclusive_group(required=True)
    who.add_argument("--role", help="Role slug (e.g., cio, lead, host)")
    who.add_argument(
        "--roles",
        help="Space-separated role slugs: one mail read for all (session-start); prints each "
        "role whose delta file was written, one per line",
    )
    parser.add_argument(
        "--cutoff", help="Override cutoff ISO timestamp (default: detect from session log)"
    )
    parser.add_argument(
        "--quiet", action="store_true", help="Suppress signal output (still writes file)"
    )
    args = parser.parse_args()

    roles = [args.role.lower()] if args.role else args.roles.lower().split()
    if not roles:
        print("error: --roles is empty", file=sys.stderr)
        return 1

    # Defense-in-depth (#1153): reject implausible role slugs. The hook is the
    # primary fix, but if a caller ever passes a filename fragment (e.g.
    # "opus-log.md" from a mis-parse), fail loudly instead of writing a malformed
    # delta-opus-log.md-{date}.md file.
    for role in roles:
        if not ROLE_SLUG_RE.fullmatch(role):
            print(
                f"error: implausible role slug {role!r} (looks like a filename fragment, not a role)",
                file=sys.stderr,
            )
            return 1

    cutoffs: dict[str, tuple[datetime, str | None]] = {}
    floor = datetime.now() - timedelta(days=MAX_CUTOFF_DAYS)
    for role in roles:
        if args.cutoff:
            try:
                c, src = datetime.fromisoformat(args.cutoff), "manual override"
            except ValueError:
                print(f"error: invalid --cutoff value: {args.cutoff}", file=sys.stderr)
                return 1
        else:
            c, src = find_last_session_cutoff(role)
        if c.tzinfo is not None:
            c = c.astimezone().replace(tzinfo=None)
        if c < floor:
            src = f"window clamped to {MAX_CUTOFF_DAYS} days; last session {c:%Y-%m-%d} ({src or 'none'})"
            c = floor
        cutoffs[role] = (c, src)

    memos, memo_source = new_memos_since({r: c for r, (c, _) in cutoffs.items()})

    today = datetime.now().strftime("%Y-%m-%d")
    for role in roles:
        cutoff, cutoff_source = cutoffs[role]
        commits = git_commits_since(cutoff)
        inbox_memos, read_memos = memos[role] if memos is not None else (None, None)
        omnibus = omnibus_refs_since(cutoff)
        out_path = REPO_ROOT / "dev" / "active" / f"delta-{role}-{today}.md"

        prune_old_deltas(role, out_path.parent)

        write_delta_file(
            role=role,
            cutoff=cutoff,
            cutoff_source=cutoff_source,
            commits=commits,
            inbox_memos=inbox_memos,
            read_memos=read_memos,
            omnibus=omnibus,
            out_path=out_path,
            memo_source=memo_source,
        )

        if args.roles:
            if not args.quiet:
                print(role)
            continue
        signal = emit_signal(
            role=role,
            cutoff=cutoff,
            commit_count=len(commits),
            memo_count=None if memos is None else len(inbox_memos) + len(read_memos),
            omnibus_count=len(omnibus),
            out_path=out_path,
        )
        if not args.quiet:
            print(signal)

    return 0


if __name__ == "__main__":
    sys.exit(main())
