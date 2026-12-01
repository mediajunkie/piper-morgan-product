"""Pass 2 of the 2410 classifier screen (Arch's bar, mail 01M8SNPMTY): each row that
differed in pass 1, six samples on the arm's main text and six on the candidate. A row
is a HELD MOVE when at least 4 of 6 on the candidate share one outcome, at least 4 of 6
on main share one outcome, and the two differ. This prints the counts and the raw action
names for every row; the class of each held move (neutral, write gain, wrong object,
toward, away) is read by a person and written in p2-verdict.txt. Usage: analyze_p2.py DIR"""

import re
import sys
from collections import Counter
from pathlib import Path

D = Path(sys.argv[1])
NOISE = {"time spent in meetings is high lately", "make clear mark them done"}


def load(name: str) -> dict:
    rows = {}
    for line in (D / f"report-p2-{name}.md").read_text().splitlines():
        if not line.startswith("| ") or line.startswith("| phrase"):
            continue
        cells = [c.strip() for c in line.strip().strip("|").split(" | ")]
        counts: Counter = Counter()
        for part in cells[1].split(", "):
            m = re.match(r"`(.*)` ×(\d+)$", part)
            if m:
                counts[m.group(1)] += int(m.group(2))
        rows[cells[0]] = (counts, cells[2])
    return rows


def show(c: Counter) -> str:
    return ", ".join(f"{k} ×{v}" for k, v in c.most_common())


for arm in "AF":
    main, cand = load(f"main-{arm}"), load(f"cand-{arm}")
    held = 0
    print(f"## arm {arm}: {len(main)} rows re-screened")
    for phrase, (m, m_raw) in main.items():
        c, c_raw = cand[phrase]
        (m_label, m_n), (c_label, c_n) = m.most_common(1)[0], c.most_common(1)[0]
        is_held = m_n >= 4 and c_n >= 4 and m_label != c_label
        held += is_held
        tag = "HELD" if is_held else "not held"
        if phrase in NOISE:
            tag += " (in the candidate's own pass-1 noise)"
        print(f"{tag} | {phrase}")
        print(f"     main: {show(m)}   raw: {m_raw}")
        print(f"     cand: {show(c)}   raw: {c_raw}")
    print(f"held moves on arm {arm}: {held}")
    print()
