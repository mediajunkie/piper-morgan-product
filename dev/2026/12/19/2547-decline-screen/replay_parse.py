"""Issue 2547: run stored classifier replies through the classifier's own parsing code
in the tree this is run from. No model call: the client returns the stored reply.

    replay_parse.py --requests SEND.jsonl --results RESULTS.jsonl --out OUT.md

Used to measure a change to the step after the model (the verb step) exactly, on
replies already paid for. Prints the 12-phrase tables only (action names and counts).
"""

import argparse
import asyncio
import json
import sys
from collections import Counter, defaultdict
from pathlib import Path
from unittest.mock import AsyncMock, patch

sys.path.insert(0, str(Path.cwd()))

parser = argparse.ArgumentParser()
parser.add_argument("--requests", required=True)
parser.add_argument("--results", required=True)
parser.add_argument("--out", required=True)
args = parser.parse_args()

from services.intent_service.classifier import IntentClassifier  # noqa: E402

results = {}
for line in Path(args.results).read_text().splitlines():
    row = json.loads(line)
    results[row["custom_id"]] = row


async def parsed_action(classifier, text, phrase):
    with (
        patch.object(classifier, "_llm", create=True),
        patch(
            "services.configuration.personalization_service.personalization_service"
            ".resolve_system_prompt_standalone",
            new=AsyncMock(return_value="sys"),
        ),
    ):
        classifier._llm = AsyncMock()
        classifier._llm.complete = AsyncMock(return_value=text)
        try:
            intent, _ = await classifier._classify_with_reasoning(phrase, user_id=None)
        except Exception as error:  # a reply the classifier itself cannot read
            return f"UNREAD:{type(error).__name__}"
    return intent.action


async def main():
    classifier = IntentClassifier()
    cells = defaultdict(lambda: defaultdict(Counter))
    order = []
    for line in Path(args.requests).read_text().splitlines():
        request = json.loads(line)
        arm, kind, rest = request["custom_id"].split("-", 2)
        if kind != "p12":
            continue
        base = rest.rsplit("-", 2)[0]
        key = (base, request["phrase"])
        if key not in order:
            order.append(key)
        result = results.get(request["custom_id"])
        if result is None or result.get("type") != "succeeded":
            cells[key][arm]["ERROR"] += 1
            continue
        cells[key][arm][await parsed_action(classifier, result["text"], request["phrase"])] += 1
    lines = ["# Stored replies through the classifier's parsing code in this tree", ""]
    for base in ("neutral", "piper_md"):
        rows = [k for k in order if k[0] == base]
        if not rows:
            continue
        lines += [f"## Base `{base}` (action and count of 6)", "", "| phrase | control | candidate |", "|---|---|---|"]
        for key in rows:
            show = lambda c: ", ".join(f"{n} {k}" for n, k in c.most_common()) or "-"  # noqa: E731
            lines.append(f"| {key[1]} | {show(cells[key]['control'])} | {show(cells[key]['candidate'])} |")
        lines.append("")
    Path(args.out).write_text("\n".join(lines))
    print(f"wrote {args.out}")


asyncio.run(main())
