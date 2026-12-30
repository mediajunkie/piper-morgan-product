#!/usr/bin/env python3
"""guard-issue-edit-body: PreToolUse hook for Bash. Refuses `gh issue edit --body-file F` when F is
missing or empty at the moment of the call.

Concept: docs/internal/operations/hooks-registry.md (row for this hook); memory-only rules review
section 3 (docs/internal/operations/memory-only-rules-review-2026-12-29-cio.md); memory
issue_body_edit_guard_the_fetched_file.

That edit replaces the whole issue description with nothing. A file written earlier in the same
command doesn't exist yet when this runs, so the fix is to fetch the body in one call, look at it,
and edit in the next. `-` (stdin) is let through. A path holding `$` or a backtick (a variable or a
command substitution) can't be judged before the shell runs, so it passes too (Arch 01MB2SKXVK): the
guard's reach is literal paths, and a same-command fetch into a variable path isn't caught. It only stats the file (size), never reads it.
Kept apart from guard-issue-say, whose test pins it to no I/O. Fails open on input it can't parse.
"""

import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from guard_issue_say import stages  # noqa: E402  (its stage split: quotes, heredocs are data)


def issue_edit_args(stage):
    words = [w for w in stage if not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*=.*", w)]
    if words and words[0] in ("env", "command", "nohup", "time"):
        words = [w for w in words[1:] if not w.startswith("-")]
    if not words or words[0].rsplit("/", 1)[-1] != "gh":
        return None
    rest, i = words[1:], 0
    while i < len(rest):
        if rest[i] in ("-R", "--repo"):
            i += 2
        elif rest[i].startswith("--repo=") or (rest[i].startswith("-R") and len(rest[i]) > 2):
            i += 1
        else:
            break
    rest = rest[i:]
    if len(rest) >= 2 and rest[0] == "issue" and rest[1] == "edit":
        return rest[2:]
    return None


def body_files(args):
    for k, a in enumerate(args):
        if a in ("--body-file", "-F") and k + 1 < len(args):
            yield args[k + 1]
        elif a.startswith("--body-file="):
            yield a.split("=", 1)[1]
        elif a.startswith("-F") and len(a) > 2:
            yield a[2:]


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
        args = issue_edit_args(stage)
        if args is None:
            continue
        for f in body_files(args):
            if f == "-" or "$" in f or "`" in f:
                continue
            try:
                if os.path.getsize(os.path.join(cwd, os.path.expanduser(f))) > 0:
                    continue
            except OSError:
                pass
            print(
                f"guard-issue-edit-body: refused: `gh issue edit` with body file {f!r}, which is missing "
                "or empty right now. That edit would replace the whole issue description with nothing. "
                "Fetch the body in one call, check it is non-empty, and edit in the next call.",
                file=sys.stderr,
            )
            return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
