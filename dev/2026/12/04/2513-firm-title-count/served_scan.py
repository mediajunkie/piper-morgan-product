"""Issue 2513 finding 2: a rough scan of served and local transcripts under ``dev/`` for
one-item completions said as done at once ("I've marked 'X' as done"), and whether the
message that asked for it contains the whole title X.

Heuristic and read-only: it pairs each such reply with the nearest earlier line in the
same file that holds a backquoted or quoted user message with a completion verb. A pair
it cannot find is counted as unpaired, not guessed.
"""

import re
from pathlib import Path

DONE = re.compile(r"marked\s+['\"“‘`]+(?P<title>[^'\"”’`\n]{2,80})['\"”’`]+\s+as\s+(?:done|complete)", re.I)
ASK = re.compile(r"[`'\"“](?P<msg>[^`'\"”\n]{3,120}\b(?:done|complete|completed|finish|finished|check off)\b[^`'\"”\n]{0,60})[`'\"”]", re.I)
NAME = re.compile(r"served|transcript|control|retest|replay|report|rerun|turn-read|log", re.I)


def norm(s):
    return " ".join(s.casefold().split())


pairs, unpaired, seen = [], 0, set()
for path in sorted(Path("dev").rglob("*")):
    if not path.is_file() or path.suffix not in (".md", ".txt") or not NAME.search(path.name):
        continue
    if "2513-firm-title-count" in str(path):
        continue
    try:
        lines = path.read_text(encoding="utf-8", errors="ignore").split("\n")
    except OSError:
        continue
    for i, line in enumerate(lines):
        for m in DONE.finditer(line):
            title = m.group("title").strip()
            ask = None
            for j in range(i, max(-1, i - 8), -1):
                hay = lines[j][: m.start()] if j == i else lines[j]
                found = [a.group("msg") for a in ASK.finditer(hay) if "marked" not in a.group("msg").lower()]
                if found:
                    ask = found[-1]
                    break
            if ask is None:
                unpaired += 1
                continue
            key = (norm(ask), norm(title))
            if key in seen:
                continue
            seen.add(key)
            pairs.append((norm(title) in norm(ask), ask, title, str(path)))
inside = [p for p in pairs if p[0]]
outside = [p for p in pairs if not p[0]]
print(f"distinct (ask, title) pairs found: {len(pairs)}; replies with no ask found nearby: {unpaired}")
print(f"  the ask contains the whole title (stays firm): {len(inside)}")
print(f"  the ask does not contain the whole title (would newly confirm): {len(outside)}")
for _, ask, title, where in outside:
    print(f"    - ask {ask!r} -> title {title!r}\n        [{where}]")
