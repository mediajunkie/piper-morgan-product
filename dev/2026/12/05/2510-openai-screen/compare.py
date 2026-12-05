"""Issue 2510: OpenAI x6 beside Anthropic x1, same code, same day. No model call.

For each corpus row: Anthropic's one decision, OpenAI's most common decision of six
(operation name, or NONE / CLARIFY / PLAN / REFUSED; confidence ignored), and whether
they name the same destination. Prints totals and every row where they differ.

Usage: compare.py results.jsonl results-anthropic-x1.jsonl
"""

import json
import sys
from collections import Counter, defaultdict
from pathlib import Path


def dest(r):
    if r["outcome"] == "operation":
        return r["operation"]
    if r["outcome"] == "plan":
        return "PLAN[" + "→".join(str(e.get("operation")) for e in r.get("operations") or []) + "]"
    return r["outcome"].upper()


def main(openai_path, anthropic_path):
    o = defaultdict(list)
    for l in Path(openai_path).read_text().splitlines():
        r = json.loads(l)
        if r["kind"] == "corpus":
            o[r["row"]].append(r)
    a = {}
    for l in Path(anthropic_path).read_text().splitlines():
        r = json.loads(l)
        if r["kind"] == "corpus":
            a[r["row"]] = r
    same = part = diff = 0
    rows = []
    for i in sorted(a):
        ad = dest(a[i])
        c = Counter(dest(r) for r in o[i])
        top, n = c.most_common(1)[0]
        if top == ad and n == len(o[i]):
            same += 1
        elif ad in c:
            part += 1
            rows.append((i, a[i], ad, c, "some samples agree"))
        else:
            diff += 1
            rows.append((i, a[i], ad, c, "no sample agrees"))
    print("# Issue 2510: OpenAI's router (six samples) beside Anthropic's (one sample), main, 2026-12-05\n")
    print(f"- Rows: {len(a)}. Same destination in all six OpenAI samples: {same}. Anthropic's destination in some OpenAI samples: {part}. In none: {diff}.")
    print("- Destination is the operation name, or NONE, CLARIFY, PLAN, REFUSED. Confidence is not compared. Anthropic is one sample, so a row it would vary on is not shown as varying.\n")
    for title in ("no sample agrees", "some samples agree"):
        print(f"## Rows where {title}\n")
        print("| row | phrase | expected | category | Anthropic | OpenAI (count of 6) |")
        print("|---|---|---|---|---|---|")
        for i, r, ad, c, kind in rows:
            if kind == title:
                print(f"| {i} | `{r['phrase']}` | {r['expected']} | {r['category']} | {ad} | " + "; ".join(f"{k} x{v}" for k, v in c.most_common()) + " |")
        print()


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
