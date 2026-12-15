#!/usr/bin/env python3
"""guard-inbox-cut: PreToolUse hook for Bash. Refuses an inbox listing cut by `head` or `tail`.

Concept: docs/internal/operations/hooks-registry.md (row for this hook); root-cause proposal item 6
(docs/internal/operations/recurring-patterns-root-cause-proposal-2026-12-11.md).

A listing cut by `head` or `tail` reads like a whole one. Three seats read their inbox that way on
12-02 alone, and wrote "nothing new" over mail they never saw. `mail4.py read` already refuses an
ack after a piped read; this covers the listing.

Refused: in one pipeline, an inbox listing followed by a `head` or `tail` stage, or the same cut
by `sed -n`, `grep -m` or awk on `NR` (Arch 01M9VH4MET). An inbox listing is
`mail4.py inbox`, or `ls`, `find` or `git ls-tree` naming a `mailboxes/.../inbox` path. Quoted text
stays inside its word (shell tokenizing), so a log line or a commit message that quotes such a
command is not judged. Silent on input it can't parse (fails open).
"""

import json
import re
import shlex
import sys

OPERATORS = set(";|&\n")
LISTERS = {"ls", "find"}


HEREDOC = re.compile(r"(?<!<)<<(?!<)-?\s*(['\"]?)([A-Za-z_][A-Za-z0-9_]*)\1")


def without_heredoc_bodies(command):
    """Heredoc text is data (a log entry may quote a refused command); keep only the command lines."""
    out, ends = [], []
    for line in command.split("\n"):
        if ends:
            if line.strip() == ends[0]:
                ends.pop(0)
            continue
        out.append(line)
        ends += [m.group(2) for m in HEREDOC.finditer(line)]
    return "\n".join(out)


def tokens_of(command):
    lex = shlex.shlex(command, posix=True, punctuation_chars=";|&\n()<>")
    lex.whitespace = " \t\r"
    lex.whitespace_split = True
    try:
        return list(lex)
    except ValueError:
        return None


def pipelines(toks):
    """Each pipeline as a list of stages (token lists). `|` joins stages; ;, &&, ||, newline end one."""
    out, stages, stage = [], [], []
    for tok in toks:
        if tok and set(tok) <= OPERATORS:
            stages.append(stage)
            stage = []
            if tok != "|":
                out.append(stages)
                stages = []
        else:
            stage.append(tok)
    stages.append(stage)
    out.append(stages)
    return out


def names_inbox_path(words):
    return any("mailboxes/" in w and "/inbox" in w for w in words)


def is_listing(stage):
    words = [w for w in stage if "=" not in w or w.startswith("-")]
    if not words:
        return False
    for i, w in enumerate(words):
        if w.endswith("mail4.py") and "inbox" in words[i + 1 :]:
            return True
    prog = words[0].rsplit("/", 1)[-1]
    if prog in LISTERS and names_inbox_path(words[1:]):
        return True
    if prog == "git" and "ls-tree" in words and names_inbox_path(words):
        return True
    return False


def is_cut(stage):
    """head or tail; and the same cut by other tools (Arch 01M9VH4MET): `sed -n`, `grep -m`, awk on NR."""
    if not stage:
        return False
    prog = stage[0].rsplit("/", 1)[-1]
    if prog in ("head", "tail"):
        return True
    if prog == "sed":
        return any(
            w == "-n" or (w.startswith("-") and not w.startswith("--") and "n" in w)
            for w in stage[1:]
        )
    if prog == "grep":
        return any(
            w == "-m" or w.startswith("--max-count") or (w.startswith("-m") and w[2:].isdigit())
            for w in stage[1:]
        )
    if prog in ("awk", "gawk"):
        return any("NR" in w for w in stage[1:])
    return False


def refused(command):
    toks = tokens_of(without_heredoc_bodies(command))
    if not toks:
        return False
    for stages in pipelines(toks):
        seen_listing = False
        for stage in stages:
            if seen_listing and is_cut(stage):
                return True
            seen_listing = seen_listing or is_listing(stage)
    return False


def main():
    try:
        event = json.load(sys.stdin)
    except ValueError:
        return 0
    command = (event.get("tool_input") or {}).get("command") or ""
    if not isinstance(command, str) or not refused(command):
        return 0
    print(
        "guard-inbox-cut: refused: an inbox listing piped through head or tail shows part of it as "
        "if it were all (root-cause proposal item 6). Run the listing whole; it is short when "
        "drained. For a count, `grep -c` the listing, or `mail4.py check` prints the cohort's "
        "denominator line.",
        file=sys.stderr,
    )
    return 2


if __name__ == "__main__":
    sys.exit(main())
