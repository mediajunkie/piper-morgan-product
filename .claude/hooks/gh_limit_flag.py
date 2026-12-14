#!/usr/bin/env python3
"""gh-limit-flag: PostToolUse hook for Bash. Warns when a `gh` listing returns exactly its limit.

Concept: docs/internal/operations/hooks-registry.md (row for this hook); root-cause proposal item 7
(docs/internal/operations/recurring-patterns-root-cause-proposal-2026-12-11.md).

A listing cut at its limit looks like a complete one: `gh issue list` stops at 30 rows by default,
and an "N of M" written from it is a guess. CIO hit a 1,000-row cap on 12-11 while writing the
proposal. This hook counts what `gh` printed and, when the count equals the limit (the explicit
`--limit`/`-L`, or gh's default for the listing commands below), prints a warning. Exit 2 from a
PostToolUse hook shows stderr to the agent; the command has already run, so it never blocks.

Counted only when the `gh` call is the last stage of the command (a later `| grep` or `| head`
changes the count, so that case is left alone). Output counted as a JSON array's length when it
parses as one, else as non-empty lines. Silent on anything it can't read.
"""

import json
import re
import sys

# gh's own defaults, read from each command's --help on gh 2.103.3 (CIO 12-14): 30 for issue/pr/release/search,
# 20 for run list.
DEFAULTS = {
    ("issue", "list"): 30,
    ("pr", "list"): 30,
    ("release", "list"): 30,
    ("run", "list"): 20,
    ("search", "issues"): 30,
    ("search", "prs"): 30,
    ("search", "code"): 30,
    ("search", "commits"): 30,
    ("search", "repos"): 30,
}
LIMIT = re.compile(r"(?:--limit|-L)(?:=|\s+)(\d+)")
SPLIT = re.compile(r"\|\||&&|;|\n")


def last_gh_stage(command):
    """The gh call if it is the last pipeline stage of the last command, else None."""
    last_cmd = SPLIT.split(command)[-1]
    stages = [s.strip() for s in last_cmd.split("|")]
    stage = stages[-1] if stages else ""
    words = stage.split()
    if not words or words[0] != "gh":
        return None
    return stage


def limit_for(stage):
    m = LIMIT.search(stage)
    if m:
        return int(m.group(1))
    words = stage.split()
    return DEFAULTS.get(tuple(words[1:3]))


def count_rows(out):
    text = out.strip()
    if not text:
        return 0
    try:
        data = json.loads(text)
        if isinstance(data, list):
            return len(data)
    except ValueError:
        pass
    return sum(1 for line in text.splitlines() if line.strip())


def stdout_of(response):
    if isinstance(response, dict):
        out = response.get("stdout")
        return out if isinstance(out, str) else None
    return response if isinstance(response, str) else None


def main():
    try:
        event = json.load(sys.stdin)
    except ValueError:
        return 0
    command = (event.get("tool_input") or {}).get("command") or ""
    stage = last_gh_stage(command)
    if stage is None:
        return 0
    limit = limit_for(stage)
    out = stdout_of(event.get("tool_response"))
    if not limit or out is None:
        return 0
    rows = count_rows(out)
    if rows != limit:
        return 0
    print(
        f"gh-limit-flag: TRUNCATED? {rows} rows = the limit ({limit}). The listing may be cut: "
        "raise --limit above the expected total, or count with the API, before writing any "
        "'N of M' or 'none left' from it.",
        file=sys.stderr,
    )
    return 2


if __name__ == "__main__":
    sys.exit(main())
