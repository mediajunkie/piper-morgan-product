"""Issue 2691: the router's own answer for a few phrases, x N, through its synchronous path.

A measurement script; nothing in the app imports it. Arch's ruling of 12-15: a record that
claims what a person's turn gets runs synchronously, not through the batch API. So this
calls the app's own entry point, ``services.intent_service.inversion_router.route``, once a
sample: the same prompt builder, model, repair retry and validation a live turn uses. No
session state and no user (``user_id=None``, a measurement call), as ``router_batch.py
render`` renders it.

    router_sync.py --max-usd N --samples 6 --out RESULTS.jsonl --phrase "..." [--phrase ...]
                   [--provider anthropic|openai] [--phrase-file FILE] [--arm LABEL]

``--provider`` picks whose routing-tier model answers (``claude-haiku-4-5`` or
``gpt-4o-mini``, from the app's config); the caller names that provider's seat key on the
command line. ``--arm`` is a label only (``main`` or ``candidate``): the code under test is
whatever tree the script is run from, so a main-against-candidate screen runs this once a
sample from each tree, in turn. ``--phrase-file`` reads one phrase a line.

It binds the seat's cap itself (``developer_keys_bound``), which prints the PLANNED and
COST lines. The key is named on the command line by the caller and is never printed. The
results file holds the router's rationale text and stays outside the repository; the
summary this prints holds outcomes and operation names only.

Layer: the router's one model call (two when it repairs). Not the pre-classifier, not the
classifier, not the action rail, not a served turn.
"""

import argparse
import asyncio
import collections
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path.cwd()))
sys.path.insert(0, str(Path.cwd() / "scripts"))

parser = argparse.ArgumentParser()
parser.add_argument("--max-usd", type=float, required=True)
parser.add_argument("--samples", type=int, default=6)
parser.add_argument("--out", required=True)
parser.add_argument("--phrase", action="append", default=[])
parser.add_argument("--phrase-file")
parser.add_argument("--provider", choices=("anthropic", "openai"), default="anthropic")
parser.add_argument("--arm", default="")
args = parser.parse_args()
if args.phrase_file:
    args.phrase += [
        line.strip() for line in Path(args.phrase_file).read_text().splitlines() if line.strip()
    ]
if not args.phrase:
    parser.error("no phrase given")

from dev_key_binding import developer_keys_bound  # noqa: E402


async def _run():
    from services.intent_service.inversion_router import derive_routing_grammar, route
    from services.llm.clients import LLMClient

    client = LLMClient()
    client._config_service.get_default_provider = lambda user_id=None: args.provider
    grammar = derive_routing_grammar()
    tally = collections.defaultdict(collections.Counter)
    with Path(args.out).open("a") as f:
        for sample in range(1, args.samples + 1):
            for phrase in args.phrase:
                decision = await route(
                    phrase, None, llm_service=client, grammar=grammar, user_id=None
                )
                if decision.outcome == "plan":
                    name = "plan: " + ", ".join(
                        str(element.get("operation")) for element in decision.operations
                    )
                elif decision.outcome == "operation":
                    name = str(decision.operation)
                else:
                    name = decision.outcome.upper()
                tally[phrase][name] += 1
                record = {
                    "phrase": phrase,
                    "arm": args.arm,
                    "provider": args.provider,
                    "sample": sample,
                    "outcome": decision.outcome,
                    "operation": getattr(decision, "operation", None),
                    "args": getattr(decision, "args", None),
                    "confidence": getattr(decision, "confidence", None),
                    "rationale": getattr(decision, "rationale", None),
                }
                f.write(json.dumps(record, default=str) + "\n")
                f.flush()
    for phrase in args.phrase:
        cells = ", ".join(f"{name} x{count}" for name, count in tally[phrase].most_common())
        print(f"ROUTER[{args.provider} {args.arm}]: {phrase} | {cells}")


with developer_keys_bound(
    providers=(args.provider,),
    max_usd=args.max_usd,
    planned_calls=len(args.phrase) * args.samples,
    require=True,
):
    asyncio.run(_run())
