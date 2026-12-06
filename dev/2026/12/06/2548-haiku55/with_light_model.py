"""Issue 2548: run a measurement script with Anthropic's light tier pointed at another model.

A HARNESS. Nothing in the app imports this. In this process only, it sets
``PROVIDER_MODELS["anthropic"]["light"]`` to the named model, optionally replaces that
model's request-shape row with the second measurement arm, and then runs the target
script as ``__main__`` with the remaining arguments. The entry point the measured calls
take is the app's own: ``LLMClient.complete`` and its Anthropic leg
(``_anthropic_complete``), which reads the shape row and reserves under the seat binder's
cap that the target script binds.

At exit it prints characters per input token for the measured model (Arch, mail
01M95ZMJJF): the prompt and system characters the leg sent, over every input token the
provider counted (fresh, cache write, cache read).

    with_light_model.py --model claude-haiku-5-5 --arm {off,low} -- SCRIPT [ARGS...]

Arms (Arch, mail 01M95Z1GEH): ``off`` is the committed row (no temperature, thinking
disabled). ``low`` is thinking on at effort low through ``extra_body``, with ``max_tokens``
raised to 2048 so thinking has room.
"""

import argparse
import atexit
import contextvars
import runpy
import sys
from pathlib import Path

sys.path.insert(0, str(Path.cwd()))
sys.path.insert(0, str(Path.cwd() / "scripts"))

parser = argparse.ArgumentParser()
parser.add_argument("--model", required=True)
parser.add_argument("--arm", choices=["off", "low"], required=True)
parser.add_argument("rest", nargs=argparse.REMAINDER)
args = parser.parse_args()
rest = [a for a in args.rest if a != "--"]
if not rest:
    raise SystemExit("name the script to run after --")

from services.llm import clients, config  # noqa: E402

model = config.LLMModel(args.model)
config.PROVIDER_MODELS["anthropic"]["light"] = model
if args.arm == "low":
    config.MODEL_REQUEST_SHAPES[args.model] = {
        "omit_temperature": True,
        "extra_body": {"output_config": {"effort": "low"}},
        "min_max_tokens": 2048,
    }
shape = config.MODEL_REQUEST_SHAPES.get(args.model)
print(f"HARNESS: anthropic light tier -> {args.model}; arm {args.arm}; shape row {shape}")

_seen = {"chars": 0, "calls": 0, "in": 0, "write": 0, "read": 0, "out": 0}
_real = clients.LLMClient._anthropic_complete
_real_counts = clients._anthropic_usage_counts
# A ContextVar, not a shared flag: calls made concurrently (the summary's map calls, the
# gate recorder's six-at-once) each carry their own value. The first version used a
# shared flag and counted only part of concurrent calls' tokens (CXO found a line saying
# 82.39 characters per token on 2026-12-06). Figures from SERIAL runs were unaffected:
# 2.81 on the router corpus, 2.78 on the three light tasks.
_measuring: contextvars.ContextVar = contextvars.ContextVar("measuring_2548", default=False)


def _counts(response):
    counts = _real_counts(response)
    if _measuring.get() and counts:
        _seen["in"] += counts.get("input_tokens") or 0
        _seen["write"] += counts.get("cache_creation_input_tokens") or 0
        _seen["read"] += counts.get("cache_read_input_tokens") or 0
        _seen["out"] += counts.get("output_tokens") or 0
    return counts


async def _counting(self, prompt, cfg, *a, **kw):
    measured = getattr(cfg.get("model"), "value", None) == args.model
    token = _measuring.set(measured)
    try:
        out = await _real(self, prompt, cfg, *a, **kw)
    finally:
        _measuring.reset(token)
    if measured:
        system = kw.get("system") or (a[2] if len(a) > 2 else "")
        _seen["chars"] += len(str(prompt)) + len(str(system or ""))
        _seen["calls"] += 1
    return out


clients._anthropic_usage_counts = _counts
clients.LLMClient._anthropic_complete = _counting


def _report():
    tokens = _seen["in"] + _seen["write"] + _seen["read"]
    if _seen["calls"] and tokens:
        print(
            f"HARNESS: {args.model} arm {args.arm}: {_seen['calls']} calls; {_seen['chars']} "
            f"prompt+system characters over {tokens} input tokens (fresh {_seen['in']}, "
            f"cache write {_seen['write']}, cache read {_seen['read']}) = "
            f"{_seen['chars'] / tokens:.2f} characters per input token; "
            f"{_seen['out']} output tokens."
        )


atexit.register(_report)
sys.argv = rest
runpy.run_path(rest[0], run_name="__main__")
