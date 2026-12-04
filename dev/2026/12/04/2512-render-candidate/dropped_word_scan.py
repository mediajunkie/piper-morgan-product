"""Issue 2512 (CXO's ask, 2026-12-04): is there any record of the router dropping a REAL
word from a todo's title, or only our own disposable prefix "zz"?

Read-only and heuristic. Two sources:
1. files under dev/ that hold an ask and the reply on nearby lines: an ask of the form
   `add a todo: X` / `add a todo to X` / `add todo X` / `add a task: X`, and a reply
   "I've added 'Y' to your list" within the next 6 lines;
2. the corpus rows that carry an expected `text` for create_todo.
For each pair it reports the words of X missing from Y, ignoring the command words.
"""
import re
from collections import Counter
from pathlib import Path

ASK = re.compile(r"add (?:a |another )?(?:todo|task|to-do)(?: to| for me)?[:,]?\s+(?P<x>[^`'\"*\n|→]{3,120})", re.I)
ADDED = re.compile(r"added ['\"“‘](?P<y>[^'\"”’\n]{2,120})['\"”’] to your", re.I)


def words(s):
    return [w.strip(".,!?:;()[]{}'\"`*").lower() for w in s.split() if w.strip(".,!?:;()[]{}'\"`*")]


pairs, seen = [], set()
for path in sorted(Path("dev").rglob("*")):
    if not path.is_file() or path.suffix not in (".md", ".txt"):
        continue
    if "2512-render-candidate" in str(path):
        continue
    try:
        lines = path.read_text(encoding="utf-8", errors="ignore").split("\n")
    except OSError:
        continue
    for i, line in enumerate(lines):
        m = ASK.search(line)
        if not m:
            continue
        x = m.group("x").strip()
        for j in range(i, min(len(lines), i + 7)):
            r = ADDED.search(lines[j])
            if r:
                y = r.group("y").strip()
                k = (" ".join(words(x)), " ".join(words(y)))
                if k not in seen:
                    seen.add(k)
                    pairs.append((x, y, str(path)))
                break
dropped = Counter()
rows = []
for x, y, where in pairs:
    yw = set(words(y))
    xs = words(x)
    # the typed title is at least as long as the stored one; take the tail of the ask that
    # ends where the stored title ends, when it does
    missing = [w for w in xs if w not in yw]
    if not missing or not yw <= set(xs):
        continue  # nothing dropped, or the pair is not the same title
    rows.append((missing, x, y, where))
    for w in missing:
        dropped[w] += 1
print(f"ask-and-reply pairs found: {len(pairs)}")
print(f"pairs where the stored title is the typed words minus some: {len(rows)}")
print("the dropped words, counted:", dict(dropped.most_common(20)))
for missing, x, y, where in rows[:40]:
    print(f"  - dropped {missing}: typed {x!r} -> stored {y!r}\n      [{where}]")
