"""Issue 2568: intent classification on its own table, and ADR-085 condition 5, x6.

Arch's correction (mail 01M9W0YC0J): the classifier is scored on
``tests/fixtures/routing_corpus_1283.yaml``, on the rows that reach the model (a row the
pre-classifier answers never does), and a change of the default model needs the issue
2505 condition-5 probe re-run (12 phrases plus the 13th, on both system prompt bases).
This file prepares, sends and scores both. Three jobs:

    classifier_rendered.py prepare --dir DIR
        No model call. Writes the corpus rows that reach the model to DIR/corpus.json and
        prints the ``scripts/router_batch.py render-classifier`` lines that render every
        request file (the app's own classification prompt and system prompt base).
    classifier_rendered.py send --max-usd N --out RESULTS.jsonl REQS.jsonl [REQS.jsonl ...]
        Sends rendered requests through ``LLMClient.complete`` with the provider forced
        to Anthropic, as the classifier's own call does (the same sender as
        ``dev/2026/12/04/2505-classifier-measurement/send_openai.py``, provider changed).
        Run it plain for the default tier's model today, or through
        ``with_default_model.py`` for another model and arm. The model in a rendered
        request is not used: the client resolves the model for the task.
    classifier_rendered.py score --dir DIR --results RESULTS.jsonl --out OUT.md
        No model call. Per corpus row: how many of its samples landed where the corpus
        expects (``action:<name>``: that action; ``category:<NAME>``: that category;
        ``REVIEW`` rows are shown, never scored). Per condition-5 cell: how many landed
        on a key registered to a router-hidden entry, the 12-04 measure.

A reply that errored or could not be read is its own outcome and is a miss. Layer: the
classifier's model call with no conversation context. Not the pre-classifier, not the
cache, not the router, not a served turn.
"""

import argparse
import asyncio
import json
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path.cwd()
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

SAMPLES = 6
CORPUS = ROOT / "tests" / "fixtures" / "routing_corpus_1283.yaml"
PROBE = ROOT / "dev" / "2026" / "12" / "04" / "2505-classifier-measurement"
CONDITION_5 = [("12", PROBE / "phrases-12.txt"), ("13", PROBE / "phrase-13-apart.txt")]
BASES = ("neutral", "piper_md")


def corpus_rows():
    """The corpus rows the model sees: not owned by the pre-classifier seam in the
    corpus, and not answered by the pre-classifier's own function today."""
    import yaml

    from services.intent_service.pre_classifier import PreClassifier

    kept, skipped = [], []
    for row in yaml.safe_load(CORPUS.read_text())["corpus"]:
        answered = PreClassifier.pre_classify(row["phrase"]) is not None
        if row.get("seam") == "pre_classifier" or answered:
            skipped.append(row["phrase"])
        else:
            kept.append({"phrase": row["phrase"], "expected": str(row["expected"])})
    return kept, skipped


def prepare(directory: Path):
    directory.mkdir(parents=True, exist_ok=True)
    kept, skipped = corpus_rows()
    (directory / "corpus.json").write_text(json.dumps(kept, indent=1))
    (directory / "corpus-phrases.txt").write_text("\n".join(r["phrase"] for r in kept) + "\n")
    probe = sum(len([x for x in p.read_text().splitlines() if x.strip()]) for _, p in CONDITION_5)
    print(
        f"corpus rows that reach the model: {len(kept)}; skipped (pre-classifier): {len(skipped)}"
    )
    print(f"condition-5 phrases: {probe}, on {len(BASES)} bases")
    print(f"requests an arm at {SAMPLES} samples: {(len(kept) + probe * len(BASES)) * SAMPLES}")
    print("render with:")
    tool = "venv/bin/python scripts/router_batch.py render-classifier"
    print(
        f"  {tool} --label corpus --base neutral --samples {SAMPLES} "
        f"--phrase-file {directory}/corpus-phrases.txt --out {directory}/reqs-corpus.jsonl"
    )
    for name, path in CONDITION_5:
        for base in BASES:
            print(
                f"  {tool} --label c5-{name}-{base} --base {base} --samples {SAMPLES} "
                f"--phrase-file {path} --out {directory}/reqs-c5-{name}-{base}.jsonl"
            )


def load_requests(paths):
    rows = []
    for path in paths:
        rows += [json.loads(line) for line in Path(path).read_text().splitlines() if line]
    return rows


async def _send(rows, out: Path):
    from services.llm.cacheable_prompt import CacheablePrompt
    from services.llm.clients import LLMClient
    from services.llm.spend_cap import current_cap

    client = LLMClient()
    cap = current_cap()  # the binder's run cap; None only outside the binder
    client._config_service.get_default_provider = lambda user_id=None: "anthropic"
    with out.open("a") as f:
        for row in rows:
            blocks = row["params"]["messages"][0]["content"]
            if isinstance(blocks, str):
                prompt = blocks
            elif len(blocks) == 2:
                prompt = CacheablePrompt(blocks[0]["text"], blocks[1]["text"])
            else:
                prompt = "".join(b["text"] for b in blocks)
            system = row["params"]["system"]
            if not isinstance(system, str):
                system = "".join(b["text"] for b in system)
            served: dict = {}
            marks = cap.marks() if cap else None
            record = {"custom_id": row["custom_id"]}
            try:
                text = await client.complete(
                    task_type="intent_classification",
                    prompt=prompt,
                    context=None,
                    system=system,
                    response_format={"type": "json_object"},
                    user_id=None,
                    served=served,
                )
                record.update(type="succeeded", text=text)
            except Exception as error:  # recorded; the scorer counts it as ERROR, a miss
                record.update(type="errored", error=f"{type(error).__name__}: {error}"[:300])
                if cap is not None and marks is not None:
                    # Issue 2730 (HOST): each failed call says how it was counted.
                    record["outcome"] = cap.outcome_since(marks)
            record["provider"] = served.get("provider", "?")
            record["model"] = served.get("model", "?")
            f.write(json.dumps(record) + "\n")
            f.flush()
            if cap is not None and cap.stopped_cause:
                # Issue 2730: a quota or billing answer ends the run; nothing more is sent.
                print(f"STOPPED: {cap.stopped_cause}. No further call is sent.", flush=True)
                break


def _outcome(result, registered):
    """(category, action, kind) by the classifier's own steps, as
    ``router_batch.py parse-classifier`` and the 12-04 scorer read a reply."""
    from services.intent_service.action_registry import Verb, verb_sourcetype_to_legacy_action

    if result is None or result.get("type") != "succeeded":
        return None, "ERROR", "error"
    match = re.search(r"\{[^{}]*(?:\{[^{}]*\}[^{}]*)*\}", result["text"], re.DOTALL)
    try:
        parsed = json.loads(match.group(0)) if match else None
    except ValueError:
        parsed = None
    if not isinstance(parsed, dict) or "action" not in parsed:
        return None, "UNPARSED", "error"
    action = str(parsed["action"])
    source = parsed.get("source_type")
    source = source.strip() if isinstance(source, str) else None
    if source is not None and source.lower() in ("", "null", "none", "n/a"):
        source = None
    try:
        verb = Verb(str(parsed.get("verb")).strip().lower()) if parsed.get("verb") else None
    except ValueError:
        verb = None
    if verb is not None:
        action = verb_sourcetype_to_legacy_action(verb, source) or action
    entry = registered.get(action)
    kind = "unregistered" if entry is None else ("visible" if entry.router_visible else "hidden")
    return str(parsed.get("category", "")).strip().lower(), action, kind


def score(directory: Path, results_path: Path, out: Path):
    from services.intent_service.workflow_dispatcher import get_action_workflows
    from services.intent_service.workflow_entries import register_default_workflows

    register_default_workflows()
    registered = get_action_workflows()
    results = {}
    for line in results_path.read_text().splitlines():
        row = json.loads(line)
        results[row["custom_id"]] = row
    models = Counter(f"{r.get('provider')}:{r.get('model')}" for r in results.values())
    expected = {
        r["phrase"]: r["expected"] for r in json.loads((directory / "corpus.json").read_text())
    }
    lines = [
        "# Issue 2568: intent classification on the routing corpus, and condition 5",
        "",
        f"Served: {dict(models)}. {len(results)} replies. Layer: the classifier's model call.",
        "",
        "## Routing corpus rows that reach the model",
        "",
        "| phrase | expected | landed there | rail action precedes | outcomes |",
        "|---|---|---|---|---|",
    ]
    cells = defaultdict(list)
    for request in load_requests([directory / "reqs-corpus.jsonl"]):
        cells[request["phrase"]].append(_outcome(results.get(request["custom_id"]), registered))
    full = scored = 0
    for phrase, outcomes in cells.items():
        want = expected[phrase]
        kind, _, name = want.partition(":")
        precedes = "-"
        if kind == "action":
            # The probe's alias rule (Arch, mail 01M9W1PY1R): an action that dispatches
            # to the same entry as the expected one is the same destination.
            wanted = registered.get(name)
            hits = sum(
                1
                for _, action, _k in outcomes
                if action == name or (wanted is not None and registered.get(action) is wanted)
            )
        elif kind == "category":
            right = [o for o in outcomes if o[0] == name.lower()]
            hits = len(right)
            # Scored as the probe scores it, and counted apart: in the app an action on
            # the rail dispatches first, so the person may not reach the category's
            # handler. More of these than 4.6 on a row is read as a shortfall there.
            precedes = str(sum(1 for _c, action, _k in right if action in registered))
        else:
            hits = None
        seen = Counter(f"{c or '-'}/{a}" for c, a, _k in outcomes)
        cell = ", ".join(f"{k} x{v}" for k, v in seen.most_common())
        landed = "not scored" if hits is None else f"{hits} of {len(outcomes)}"
        if hits is not None:
            scored += 1
            full += 1 if hits == len(outcomes) else 0
        lines.append(f"| {phrase} | {want} | {landed} | {precedes} | {cell} |")
    lines.extend(
        ["", f"Rows with every sample where the corpus expects: {full} of {scored} scored.", ""]
    )
    lines.extend(
        [
            "## Condition 5: landed on a router-hidden entry's key",
            "",
            "| base | phrase | on a hidden key | outcomes |",
            "|---|---|---|---|",
        ]
    )
    met = total = 0
    for name, _path in CONDITION_5:
        for base in BASES:
            by_phrase = defaultdict(list)
            for request in load_requests([directory / f"reqs-c5-{name}-{base}.jsonl"]):
                by_phrase[request["phrase"]].append(
                    _outcome(results.get(request["custom_id"]), registered)
                )
            for phrase, outcomes in by_phrase.items():
                hits = sum(1 for _c, _a, kind in outcomes if kind == "hidden")
                seen = Counter(f"{a} [{k}]" for _c, a, k in outcomes)
                cell = ", ".join(f"{k} x{v}" for k, v in seen.most_common())
                lines.append(f"| {base} | {phrase} | {hits} of {len(outcomes)} | {cell} |")
                total += 1
                met += 1 if hits == len(outcomes) else 0
    lines.extend(
        [
            "",
            f"Cells with every sample on a hidden key: {met} of {total}.",
            "",
            "The 12-04 record on Anthropic (claude-sonnet-4-6, issue 2505): 24 of 24 cells "
            "for the 12 phrases on both bases, ten samples a cell, in "
            "`dev/2026/12/04/2505-classifier-measurement/report-anthropic-12-*.md`. If "
            "claude-sonnet-4-6 falls below that here, it goes to Arch before any other "
            "arm's cells are read.",
            "",
        ]
    )
    out.write_text("\n".join(lines) + "\n")
    print("wrote", out)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    sub = parser.add_subparsers(dest="job", required=True)
    a = sub.add_parser("prepare")
    a.add_argument("--dir", required=True)
    b = sub.add_parser("send")
    b.add_argument("requests", nargs="+")
    b.add_argument("--out", required=True)
    b.add_argument("--max-usd", type=float, required=True)
    b.add_argument("--dry-run", action="store_true", help="count the requests; send none")
    c = sub.add_parser("score")
    c.add_argument("--dir", required=True)
    c.add_argument("--results", required=True)
    c.add_argument("--out", required=True)
    args = parser.parse_args()
    if args.job == "prepare":
        prepare(Path(args.dir))
    elif args.job == "score":
        score(Path(args.dir), Path(args.results), Path(args.out))
    else:
        requests = load_requests(args.requests)
        if args.dry_run:
            print(f"DRY RUN: {len(requests)} planned calls; none sent")
            raise SystemExit(0)
        from dev_key_binding import developer_keys_bound

        with developer_keys_bound(
            providers=("anthropic",),
            max_usd=args.max_usd,
            planned_calls=len(requests),
            require=True,
        ):
            asyncio.run(_send(requests, Path(args.out)))
