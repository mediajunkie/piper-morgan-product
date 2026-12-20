"""Issue 2547 (with 2567's example): tally a decline-screen results file. No model call.

    score_decline.py --requests SEND.jsonl --results RESULTS.jsonl --corpus corpus.json --out OUT.md

Each request's custom_id is ``<arm>-<kind>-<base>-<row>-<sample>`` (arm control or
candidate; kind p12 or corpus; base neutral or piper_md). A reply is read by the scorer
in ``dev/2026/12/14/2568-sonnet55/classifier_rendered.py`` (the classifier's own
verb-to-action step). The output holds phrases, action names and counts only.

Layer: the classifier's model call with no conversation context.
"""

import argparse
import importlib.util
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path.cwd()
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

parser = argparse.ArgumentParser()
parser.add_argument("--requests", required=True)
parser.add_argument("--results", required=True)
parser.add_argument("--corpus", required=True)
parser.add_argument("--out", required=True)
args = parser.parse_args()

spec = importlib.util.spec_from_file_location(
    "classifier_rendered", ROOT / "dev/2026/12/14/2568-sonnet55/classifier_rendered.py"
)
scorer = importlib.util.module_from_spec(spec)
spec.loader.exec_module(scorer)

from services.intent_service.workflow_dispatcher import get_action_workflows  # noqa: E402
from services.intent_service.workflow_entries import register_default_workflows  # noqa: E402

register_default_workflows()
registered = get_action_workflows()
results = {}
for line in Path(args.results).read_text().splitlines():
    row = json.loads(line)
    results[row["custom_id"]] = row
expected = {r["phrase"]: r["expected"] for r in json.loads(Path(args.corpus).read_text())}

cells = defaultdict(lambda: defaultdict(list))  # (kind, base, phrase) -> arm -> outcomes
order = []
missing = 0
for line in Path(args.requests).read_text().splitlines():
    request = json.loads(line)
    arm, kind, rest = request["custom_id"].split("-", 2)
    base = rest.rsplit("-", 2)[0]
    key = (kind, base, request["phrase"])
    if key not in order:
        order.append(key)
    result = results.get(request["custom_id"])
    if result is None:
        missing += 1
        continue
    cells[key][arm].append(scorer._outcome(result, registered))


def tally(outcomes):
    names = Counter(
        action if kind != "error" else action for _category, action, kind in outcomes
    )
    return ", ".join(f"{name} {count}" for name, count in names.most_common()) or "-"


def landed(outcomes, want):
    kind, _, name = want.partition(":")
    if kind == "action":
        return sum(1 for _c, action, _k in outcomes if action == name)
    if kind == "category":
        return sum(1 for category, _a, _k in outcomes if category == name.lower())
    return None


models = Counter(f"{r.get('provider')}:{r.get('model')}" for r in results.values())
errors = sum(1 for r in results.values() if r.get("type") != "succeeded")
lines = [
    "# Issue 2547 decline and 2567 example: classifier screen",
    "",
    f"Served: {dict(models)}. {len(results)} replies, {errors} errored, "
    f"{missing} requests with no reply. Layer: the classifier's model call.",
]
for base in ("neutral", "piper_md"):
    rows = [k for k in order if k[0] == "p12" and k[1] == base]
    if not rows:
        continue
    lines += [
        "",
        f"## The 12 phrases, base `{base}` (action and count of 6)",
        "",
        "| phrase | control | candidate |",
        "|---|---|---|",
    ]
    for key in rows:
        lines.append(
            f"| {key[2]} | {tally(cells[key]['control'])} | {tally(cells[key]['candidate'])} |"
        )
for base in ("neutral", "piper_md"):
    rows = [k for k in order if k[0] == "corpus" and k[1] == base]
    if not rows:
        continue
    lines += [
        "",
        f"## Corpus rows that reach the model, base `{base}` (x1 an arm)",
        "",
        "| phrase | expected | control | candidate | flip |",
        "|---|---|---|---|---|",
    ]
    passed = Counter()
    flips = 0
    for key in rows:
        want = expected[key[2]]
        marks = {}
        for arm in ("control", "candidate"):
            got = landed(cells[key][arm], want)
            marks[arm] = None if got is None else got == len(cells[key][arm]) and got > 0
            if marks[arm]:
                passed[arm] += 1
        flip = ""
        if marks["control"] is True and marks["candidate"] is False:
            flip = "PASS to FAIL"
            flips += 1
        elif marks["control"] is False and marks["candidate"] is True:
            flip = "fail to pass"
        show = {True: "pass", False: "FAIL", None: "review"}
        lines.append(
            f"| {key[2]} | {want} | {show[marks['control']]}: {tally(cells[key]['control'])} "
            f"| {show[marks['candidate']]}: {tally(cells[key]['candidate'])} | {flip} |"
        )
    lines += [
        "",
        f"Base `{base}`: control passes {passed['control']}, candidate passes "
        f"{passed['candidate']}, of {len(rows)} rows; pass-to-fail flips: {flips}.",
    ]
Path(args.out).write_text("\n".join(lines) + "\n")
print(f"wrote {args.out}: {len(results)} replies, {errors} errored, {missing} without a reply")
