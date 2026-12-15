#!/usr/bin/env python3
"""guard-issue-say: PreToolUse hook for Bash. Refuses a raw `gh issue comment` or `gh issue close`.

Concept: docs/internal/operations/hooks-registry.md (row for this hook); root-cause proposal item 8
(docs/internal/operations/recurring-patterns-root-cause-proposal-2026-12-11.md).

The route is `scripts/issue-say.py comment|close N --body-file F`, which runs mail4's git-state,
elided-id and clock checks on the body before it calls gh. A stage whose words begin `gh issue
comment` or `gh issue close` (after any `--repo`/`-R` given before the subcommand) is refused.
Quoted text and heredoc bodies are data, as in guard-inbox-cut. Fails open on input it can't parse.
"""

import json
import re
import shlex
import sys

OPERATORS = set(";|&\n")
HEREDOC = re.compile(r"(?<!<)<<(?!<)-?\s*(['\"]?)([A-Za-z_][A-Za-z0-9_]*)\1")
REFUSED = ("comment", "close")


def without_heredoc_bodies(command):
    out, ends = [], []
    for line in command.split("\n"):
        if ends:
            if line.strip() == ends[0]:
                ends.pop(0)
            continue
        out.append(line)
        ends += [m.group(2) for m in HEREDOC.finditer(line)]
    return "\n".join(out)


def stages(command):
    lex = shlex.shlex(without_heredoc_bodies(command), posix=True, punctuation_chars=";|&\n()<>")
    lex.whitespace = " \t\r"
    lex.whitespace_split = True
    try:
        toks = list(lex)
    except ValueError:
        return []
    out, stage = [], []
    for tok in toks:
        if tok and set(tok) <= OPERATORS | set("()<>"):
            out.append(stage)
            stage = []
        else:
            stage.append(tok)
    out.append(stage)
    return out


def is_raw_issue_say(stage):
    words = [w for w in stage if not re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*=.*", w)]
    if words and words[0] in ("env", "command", "nohup", "time"):
        words = [w for w in words[1:] if not w.startswith("-")]
    if not words or words[0].rsplit("/", 1)[-1] != "gh":
        return False
    rest = words[1:]
    i = 0
    while i < len(rest):
        if rest[i] in ("-R", "--repo"):
            i += 2
        elif rest[i].startswith("--repo=") or (rest[i].startswith("-R") and len(rest[i]) > 2):
            i += 1  # the value joined to the flag (Arch 01M9VKW5R7)
        else:
            break
    rest = rest[i:]
    return len(rest) >= 2 and rest[0] == "issue" and rest[1] in REFUSED


def main():
    try:
        event = json.load(sys.stdin)
    except ValueError:
        return 0
    command = (event.get("tool_input") or {}).get("command") or ""
    if not isinstance(command, str) or not any(is_raw_issue_say(s) for s in stages(command)):
        return 0
    print(
        "guard-issue-say: refused: post issue comments and closes through scripts/issue-say.py "
        "(comment|close N --body-file F), which checks hashes, branches, mail ids and times in the "
        "body first (root-cause proposal item 8).",
        file=sys.stderr,
    )
    return 2


if __name__ == "__main__":
    sys.exit(main())
