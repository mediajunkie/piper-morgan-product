"""Pass 1 of the 2410 classifier screen (Arch's bar, mail 01M8SNPMTY). Per arm (A:
PIPER.md, F: the fallback), main against its own control and main against the
candidate (base B's text), on the counted outcome; and the candidate against its own
control (base B twice), the candidate's noise. Pass 1 decides nothing: it lists the
rows pass 2 samples six times. Usage: analyze_p1.py DIR"""

import sys
from pathlib import Path

D = Path(sys.argv[1])


def load(name: str) -> dict:
    rows = {}
    for line in (D / f"report-p1-{name}.md").read_text().splitlines():
        if not line.startswith("| ") or line.startswith("| phrase"):
            continue
        cells = [c.strip() for c in line.strip().strip("|").split(" | ")]
        rows[cells[0]] = (cells[1].rsplit(" ×", 1)[0].strip("`"), cells[2])
    return rows


cand, control_b = load("cand"), load("control-B")
noise_b = [p for p in cand if cand[p][0] != control_b[p][0]]
print(f"## candidate against its own control (base B twice): {len(noise_b)} of {len(cand)} differ")
for p in noise_b:
    print(f"  {p!r}: cand {cand[p][0]} | control-B {control_b[p][0]}")
print()
for arm in "AF":
    main, control = load(f"main-{arm}"), load(f"control-{arm}")
    floor = [p for p in main if main[p][0] != control[p][0]]
    moved = [p for p in main if main[p][0] != cand[p][0]]
    print(f"## arm {arm}: {len(main)} rows")
    print(f"main against its control differ: {len(floor)}")
    print(f"main against candidate differ: {len(moved)}")
    for p in moved:
        note = " (also in the candidate's own noise)" if p in noise_b else ""
        print(
            f"  {p!r}: main {main[p][0]} | control {control[p][0]} | cand {cand[p][0]}{note}"
            f"   raw: {main[p][1]} -> {cand[p][1]}"
        )
    print("rows where main and its control differ:")
    for p in floor:
        print(f"  {p!r}: main {main[p][0]} | control {control[p][0]}")
    errs = [p for p in main if any(x[p][0] in ("ERROR", "UNPARSED") for x in (main, control, cand))]
    print(f"rows with an ERROR or UNPARSED on any side: {len(errs)} {errs}")
    (D / f"phrases-p2-{arm}.txt").write_text("".join(f"{p}\n" for p in moved))
    print(f"wrote phrases-p2-{arm}.txt ({len(moved)} rows)")
    print()
