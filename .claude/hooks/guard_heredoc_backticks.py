#!/usr/bin/env python3
# Concept: docs/internal/operations/hooks-registry.md (the guard-heredoc-backticks row).
# Logic for guard-heredoc-backticks.sh. Any error exits 0 (fail open); only a judged case exits 2.
#
# An unquoted heredoc (<<EOF, <<-EOF) expands its body: `...` and $(...) run as commands. A memo,
# log entry or issue body written that way runs any backticked command in its prose. On 2026-12-04
# Pard wrote a memo body through `cat <<EOF` with "`limactl stop piper-clean && limactl delete
# piper-clean`" in the text, and the VM was deleted (HOST 01M918XPR9, Docs 01M918MW5H).
#
# Rule: refuse an UNQUOTED heredoc whose body contains an UNESCAPED backtick. In prose a backtick
# is markdown and meant literally; when it isn't, \` or a quoted delimiter (<<'EOF') says so.
# $(...) is left alone: seats expand clock stamps and hashes that way on purpose, and it can't be
# confused with markdown.
import json
import re
import sys

# A quoted or escaped delimiter ('EOF', "EOF", \EOF) doesn't expand its body.
QUOTED = re.compile(r"<<-?[ \t]*(?:'[^']*'|\"[^\"]*\"|\\[A-Za-z_])")
UNESCAPED_TICK = re.compile(r"(?<!\\)`")


def judged(cmd: str) -> str | None:
    lines = cmd.split("\n")
    i = 0
    while i < len(lines):
        line = lines[i]
        # Every heredoc that opens on this line, in order; bodies follow one after another.
        opens = []
        for m in re.finditer(
            r"(?<!<)<<(?!<)-?[ \t]*(?:'[^']*'|\"[^\"]*\"|\\?[A-Za-z_][A-Za-z0-9_]*)", line
        ):
            tok = m.group(
                0
            )  # here-strings (<<<) never match: the opener is anchored (Arch 01M919S28M)
            q = QUOTED.match(tok)
            word = re.sub(r"^<<-?[ \t]*", "", tok).strip("'\"\\")
            opens.append((word, q is None, tok.startswith("<<-")))
        i += 1
        for word, unquoted, dash in opens:
            body = []
            while i < len(lines):
                end = lines[i].lstrip("\t") if dash else lines[i]
                if end == word:
                    i += 1
                    break
                body.append(lines[i])
                i += 1
            if unquoted:
                for n, b in enumerate(body, 1):
                    if UNESCAPED_TICK.search(b):
                        return f"<<{word} body line {n}: {b.strip()[:80]}"
    return None


def main() -> int:
    try:
        data = json.load(sys.stdin)
        cmd = data.get("tool_input", {}).get("command", "")
    except Exception:
        return 0
    if "<<" not in cmd or "`" not in cmd:
        return 0
    try:
        hit = judged(cmd)
    except Exception:
        return 0
    if hit:
        print(
            "guard-heredoc-backticks: refused. An unquoted heredoc runs every `...` in its body as a "
            f"command ({hit}). Quote the delimiter (<<'EOF') for prose, or escape each backtick (\\`) "
            "if you need $(...) expanded in the same text. On 2026-12-04 this shape deleted a VM.",
            file=sys.stderr,
        )
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
