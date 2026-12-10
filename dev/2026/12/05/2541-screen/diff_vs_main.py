"""Issue 2541, rule 7: the candidate's full run against main's routes for the same rows.

Main's routes come from the 2510 screen of 2026-12-05 (six samples a row on OpenAI,
``results.jsonl``; one sample a row on Anthropic, ``results-anthropic-x1.jsonl``), taken on
main that morning. The catalog has not changed on main since, except by this candidate.
A row is CHANGED when the candidate's route is one main never returned for it.

    diff_vs_main.py CANDIDATE_REPORT.md MAIN_RESULTS.jsonl
"""

import collections
import json
import re
import sys

report, main_path = sys.argv[1], sys.argv[2]
main = collections.defaultdict(collections.Counter)
for line in open(main_path):
    r = json.loads(line)
    if r.get("kind") != "corpus":
        continue
    route = r.get("operation") or (
        "PLAN[" + "→".join(o.get("operation", "?") for o in r.get("operations") or []) + "]"
        if r.get("outcome") == "plan"
        else str(r.get("outcome")).upper()
    )
    main[" ".join(r["phrase"].split()).casefold()][route] += 1

lines = open(report).read().splitlines()
start = next(i for i, l in enumerate(lines) if l.strip() == "## Row detail (asserted rows)")
rows = []
for l in lines[start:]:
    if not l.startswith("| ") or l.startswith("| phrase") or set(l) <= set("|- "):
        continue
    c = [x.strip() for x in l.strip().strip("|").split("|")]
    if len(c) < 5:
        continue
    m = re.search(r"`([^`]*)`", c[3])
    rows.append((" ".join(c[0].split()).casefold(), c[2], m.group(1) if m else c[3], c[4]))


def find(phrase):
    if phrase in main:
        return main[phrase]
    hits = [k for k in main if k.startswith(phrase) or phrase.startswith(k)]
    return main[hits[0]] if len(hits) == 1 else None


changed, new, verdicts = [], [], collections.Counter()
for phrase, expected, route, verdict in rows:
    verdicts[verdict] += 1
    seen = find(phrase)
    if seen is None:
        new.append((phrase, expected, route, verdict))
    elif route not in seen and route.upper() not in seen:
        changed.append((phrase, expected, route, verdict, dict(seen)))
print(f"candidate rows: {len(rows)}; verdicts: {dict(verdicts)}")
print(f"rows main never saw (new or unmatched): {len(new)}")
for r in new:
    print("  NEW", r)
print(f"rows whose route main never returned: {len(changed)}")
for r in changed:
    print("  CHANGED", r)
