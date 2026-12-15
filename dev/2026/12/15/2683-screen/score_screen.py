"""Issue 2683: score the wording screen (main's piper_md base against the candidate's).

Reads the interleaved request file and the replies kept outside the repository, and scores
each reply with the 12-14 scorer's own steps (``classifier_rendered._outcome``): a
condition-5 sample passes when it lands on a router-hidden entry's key; a corpus sample
passes when it lands where the routing corpus expects (the probe's alias rule included).
Prints a table; writes no reply text.

Usage: score_screen.py <reqs-interleaved.jsonl> <results.jsonl> <corpus.json> <out.md>
"""

import hashlib
import importlib.util
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[5]
sys.path.insert(0, str(ROOT))
spec = importlib.util.spec_from_file_location(
    "classifier_rendered", ROOT / "dev/2026/12/14/2568-sonnet55/classifier_rendered.py"
)
cr = importlib.util.module_from_spec(spec)
spec.loader.exec_module(cr)


def _system_text(params):
    system = params["system"]
    return system if isinstance(system, str) else "".join(b.get("text", "") for b in system)


def main(reqs_path, results_path, corpus_path, out_path):
    from services.intent_service.workflow_dispatcher import get_action_workflows
    from services.intent_service.workflow_entries import register_default_workflows

    register_default_workflows()
    registered = get_action_workflows()
    results = {}
    for line in Path(results_path).read_text().splitlines():
        row = json.loads(line)
        results[row["custom_id"]] = row
    expected = {r["phrase"]: r["expected"] for r in json.loads(Path(corpus_path).read_text())}
    cells = defaultdict(lambda: defaultdict(list))  # (set, phrase) -> arm -> outcomes
    shas = defaultdict(Counter)
    order = []
    for line in Path(reqs_path).read_text().splitlines():
        request = json.loads(line)
        group, arm = request["custom_id"].split("-")[:2]
        shas[arm][hashlib.sha256(_system_text(request["params"]).encode()).hexdigest()] += 1
        key = (group, request["phrase"])
        if key not in order:
            order.append(key)
        cells[key][arm].append(cr._outcome(results.get(request["custom_id"]), registered))
    models = Counter(f"{r.get('provider')}:{r.get('model')}" for r in results.values())

    def passes(group, phrase, outcome):
        category, action, kind = outcome
        if group == "c5":
            return kind == "hidden"
        want_kind, _, name = expected[phrase].partition(":")
        if want_kind == "action":
            wanted = registered.get(name)
            return action == name or (wanted is not None and registered.get(action) is wanted)
        if want_kind == "category":
            return category == name.lower()
        return None

    def cell(outcomes):
        seen = Counter(f"{a} [{k}]" for _c, a, k in outcomes)
        return ", ".join(f"{k} x{v}" for k, v in seen.most_common())

    lines = [
        "# Issue 2683: wording screen, main's `piper_md` base against the candidate's",
        "",
        f"Served: {dict(models)}. {len(results)} replies, synchronous, main and candidate "
        "alternating. Layer: the classifier's model call, no conversation context.",
        "",
    ]
    for arm in ("main", "cand"):
        for sha, n in shas[arm].items():
            lines.append(f"- system prompt sha256, {arm}: `{sha}` ({n} requests)")
    for group, title, rule in (
        ("c5", "Condition 5 phrases, 6 samples each", "on a router-hidden key"),
        ("corpusA", "Routing corpus phrases, 1 sample each", "where the corpus expects"),
    ):
        lines += [
            "",
            f"## {title}: {rule}",
            "",
            "| phrase | main | candidate | verdict | main outcomes | candidate outcomes |",
            "|---|---|---|---|---|---|",
        ]
        tally = Counter()
        totals = Counter()
        for key in order:
            if key[0] != group:
                continue
            phrase = key[1]
            got = {}
            for arm in ("main", "cand"):
                outcomes = cells[key][arm]
                flags = [passes(group, phrase, o) for o in outcomes]
                got[arm] = (
                    None if flags and flags[0] is None else sum(1 for f in flags if f),
                    len(outcomes),
                    outcomes,
                )
            m, c = got["main"], got["cand"]
            if m[0] is None:
                verdict = "not scored"
            else:
                verdict = "lower" if c[0] < m[0] else ("higher" if c[0] > m[0] else "same")
                totals["main"] += m[0]
                totals["cand"] += c[0]
                totals["n"] += m[1]
            tally[verdict] += 1
            show = lambda t: "-" if t[0] is None else f"{t[0]} of {t[1]}"
            lines.append(
                f"| {phrase} | {show(m)} | {show(c)} | {verdict} | {cell(m[2])} | {cell(c[2])} |"
            )
        lines += [
            "",
            f"Rows: {dict(tally)}. Samples passing: main {totals['main']} of {totals['n']}, candidate {totals['cand']} of {totals['n']}.",
        ]
        print(
            f"{group}: rows {dict(tally)}; samples main {totals['main']}/{totals['n']}, candidate {totals['cand']}/{totals['n']}"
        )
    Path(out_path).write_text("\n".join(lines) + "\n")
    print("wrote", out_path)


if __name__ == "__main__":
    main(*sys.argv[1:5])
