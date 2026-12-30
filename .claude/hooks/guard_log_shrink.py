#!/usr/bin/env python3
"""guard-log-shrink: PreToolUse hook for Bash. Refuses a `git commit` whose staged change makes a
session log (`dev/YYYY/MM/DD/*-log.md`) shorter than it is at HEAD.

Concept: docs/internal/operations/hooks-registry.md (row for this hook); memory-only rules review
section 3 (docs/internal/operations/memory-only-rules-review-2026-12-29-cio.md); memory
log_edits_append_only_never_whole_file_replace.

Session logs are append-only: a whole-file rewrite has lost entries before. The test is net lines
(`git diff --cached --numstat`: deleted > added), so a corrected line (one out, one in) passes and a
rewrite that drops entries doesn't. Override for a deliberate cut: put `LOG_SHRINK_OK="<reason>"`
before `git commit` in the same command; say the reason in the log too. It reads the index of the
directory the call runs in (or `git -C DIR`). A `git add` in the same command hasn't run yet, so
stage in one call and commit in the next, as CLAUDE.md already says. Fails open on anything it
can't run or parse.
"""

import json
import os
import re
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from guard_issue_say import stages  # noqa: E402

LOG = re.compile(r"^dev/\d{4}/\d{2}/\d{2}/[^/]+-log\.md$")


def commit_dir(stage, cwd):
    """The repo dir of a `git [-C DIR] commit` stage and whether it carries the override, else None."""
    override = any(re.fullmatch(r"LOG_SHRINK_OK=.+", w) for w in stage)
    words = [w for w in stage if not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*=.*", w)]
    if words and words[0] in ("env", "command", "nohup", "time"):
        words = [w for w in words[1:] if not w.startswith("-")]
    if not words or words[0].rsplit("/", 1)[-1] != "git":
        return None
    rest, d = words[1:], cwd
    while rest and rest[0].startswith("-"):
        if rest[0] == "-C" and len(rest) > 1:
            d = os.path.join(d, os.path.expanduser(rest[1]))
            rest = rest[2:]
        elif rest[0] == "-c" and len(rest) > 1:
            rest = rest[2:]
        else:
            rest = rest[1:]
    if rest and rest[0] == "commit":
        return d, override
    return None


def shrunk_logs(d):
    try:
        out = subprocess.run(
            ["git", "-C", d, "diff", "--cached", "--numstat", "--no-renames"],
            capture_output=True,
            text=True,
            timeout=10,
        )
    except (OSError, subprocess.SubprocessError):
        return []
    if out.returncode != 0:
        return []
    bad = []
    for line in out.stdout.splitlines():
        parts = line.split("\t")
        if (
            len(parts) != 3
            or not LOG.match(parts[2])
            or not parts[0].isdigit()
            or not parts[1].isdigit()
        ):
            continue
        added, deleted = int(parts[0]), int(parts[1])
        if deleted > added:
            bad.append((parts[2], added, deleted))
    return bad


def main():
    try:
        event = json.load(sys.stdin)
    except ValueError:
        return 0
    command = (event.get("tool_input") or {}).get("command") or ""
    if not isinstance(command, str):
        return 0
    cwd = event.get("cwd") or os.getcwd()
    for stage in stages(command):
        hit = commit_dir(stage, cwd)
        if not hit or hit[1]:
            continue
        bad = shrunk_logs(hit[0])
        if bad:
            for path, added, deleted in bad:
                print(
                    f"guard-log-shrink: refused: the staged {path} loses lines against HEAD "
                    f"(+{added} -{deleted}). Session logs are append-only. Restore what was cut and "
                    'append instead; for a deliberate cut, put LOG_SHRINK_OK="<reason>" before '
                    "`git commit` and say why in the log.",
                    file=sys.stderr,
                )
            return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
