"""Tabulate the rule-7 screen: per phrase, the spread of (outcome/operation) and of the
create op's text/task/items argument, main beside candidate."""
import re
import sys
from collections import Counter, OrderedDict
from pathlib import Path

D = Path(__file__).parent


def load(name):
    out, cur = OrderedDict(), None
    for line in (D / name).read_text(errors="ignore").splitlines():
        if line.startswith("PHRASE "):
            cur = eval(line[len("PHRASE "):])
            out[cur] = []
        elif cur is not None and re.match(r"^\s+\d+: ", line):
            out[cur].append(line.split(": ", 1)[1])
    return out


def key(decision):
    m = re.search(r"outcome='(\w+)'", decision)
    o = re.search(r"operation='?([\w]+)'?", decision)
    c = re.search(r"confidence=([\d.]+)", decision)
    op = o.group(1) if o and o.group(1) != "None" else ""
    return f"{m.group(1) if m else '?'}{'/' + op if op else ''}"


def args(decision):
    m = re.search(r"args=(\{.*?\}), confidence", decision)
    return m.group(1) if m else ""


main, cand = load("x6-main.txt"), load("x6-candidate.txt")
moved = 0
for phrase in main:
    a, b = Counter(map(key, main[phrase])), Counter(map(key, cand.get(phrase, [])))
    flag = "" if a == b else "   <-- MOVED"
    moved += bool(flag)
    print(f"{phrase!r}")
    print(f"    main      {dict(a)}{flag}")
    print(f"    candidate {dict(b)}")
    aa, bb = Counter(map(args, main[phrase])), Counter(map(args, cand.get(phrase, [])))
    if any("create_todo" in k for k in list(a) + list(b)):
        print(f"    main args      {dict(aa)}")
        print(f"    candidate args {dict(bb)}")
print(f"\nphrases: {len(main)}; with a different operation spread: {moved}")
