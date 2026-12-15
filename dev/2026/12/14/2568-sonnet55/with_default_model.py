"""Issue 2568: run a measurement script with Anthropic's default tier pointed at another model.

A HARNESS, modeled on dev/2026/12/06/2548-haiku55/with_light_model.py. Nothing in the app
imports this. In this process only, it sets ``PROVIDER_MODELS["anthropic"]["default"]`` to
the named model, sets that model's request-shape row to the chosen arm, and runs the
target script as ``__main__`` with the remaining arguments. The measured calls take the
app's own entry point (``LLMClient.complete`` and its Anthropic leg), which reads the
shape row and reserves under the cap the target script binds. This file binds no cap and
names no key.

    with_default_model.py --model MODEL --arm ARM -- SCRIPT [ARGS...]

Arms (Arch, mail 01M9VX1TD7):
- ``asis``           no shape change: the model as the app calls it today (the
                     claude-sonnet-4-6 baseline).
- ``between-low``    the committed claude-sonnet-5-5 row: no temperature, thinking
                     ``between_tools``, effort low.
- ``adaptive-low``   adaptive thinking at effort low, ``max_tokens`` raised to at least
                     2048 so thinking has room.
- ``adaptive-medium`` the same at effort medium. Run ONLY if both arms above miss the bar.

Rules built in:
- The arm STOPS on its first 400 (Arch, mail 01M9VYP8WN): the request shape is from the
  packaged reference and has not been seen accepted by the API. After one
  ``BadRequestError`` on the measured model, no further measured call is sent.
- Refusals are counted apart (HOST, mail 01M9VYS1G7): a reply whose ``stop_reason`` is
  ``refusal`` is counted by its ``stop_details`` category, whatever the app then does.
- At exit it prints, for the measured model: calls, characters per input token (prompt
  and system characters over every input token the provider counted), output tokens
  (thinking included), the settled dollars by ``spend_cap.usage_usd``, the refusals by
  category, and whether the arm was stopped.
"""

import argparse
import atexit
import collections
import contextvars
import runpy
import sys
from pathlib import Path

sys.path.insert(0, str(Path.cwd()))
sys.path.insert(0, str(Path.cwd() / "scripts"))

ARMS = {
    "asis": None,
    "between-low": {
        "omit_temperature": True,
        "thinking": {"type": "between_tools"},
        "extra_body": {"output_config": {"effort": "low"}},
    },
    "adaptive-low": {
        "omit_temperature": True,
        "thinking": {"type": "adaptive"},
        "extra_body": {"output_config": {"effort": "low"}},
        "min_max_tokens": 2048,
    },
    "adaptive-medium": {
        "omit_temperature": True,
        "thinking": {"type": "adaptive"},
        "extra_body": {"output_config": {"effort": "medium"}},
        "min_max_tokens": 2048,
    },
}

parser = argparse.ArgumentParser()
parser.add_argument("--model", required=True)
parser.add_argument("--arm", choices=sorted(ARMS), required=True)
parser.add_argument("rest", nargs=argparse.REMAINDER)
args = parser.parse_args()
rest = [a for a in args.rest if a != "--"]
if not rest:
    raise SystemExit("name the script to run after --")

import anthropic  # noqa: E402

from services.llm import clients, config, spend_cap  # noqa: E402

model = config.LLMModel(args.model)
config.PROVIDER_MODELS["anthropic"]["default"] = model
if ARMS[args.arm] is not None:
    config.MODEL_REQUEST_SHAPES[args.model] = ARMS[args.arm]
shape = config.MODEL_REQUEST_SHAPES.get(args.model)
print(f"HARNESS: anthropic default tier -> {args.model}; arm {args.arm}; shape row {shape}")

_seen = {"chars": 0, "calls": 0, "in": 0, "write": 0, "read": 0, "out": 0, "usd": 0.0}
_refusals: collections.Counter = collections.Counter()
_stopped = {"on": None}
_real = clients.LLMClient._anthropic_complete
_real_counts = clients._anthropic_usage_counts
# A ContextVar, not a shared flag: concurrent calls each carry their own value (the
# 2548 harness's first version undercounted concurrent calls with a shared flag).
_measuring: contextvars.ContextVar = contextvars.ContextVar("measuring_2568", default=False)


def _counts(response):
    counts = _real_counts(response)
    if _measuring.get():
        if counts:
            _seen["in"] += counts.get("input_tokens") or 0
            _seen["write"] += counts.get("cache_creation_input_tokens") or 0
            _seen["read"] += counts.get("cache_read_input_tokens") or 0
            _seen["out"] += counts.get("output_tokens") or 0
            _seen["usd"] += spend_cap.usage_usd(args.model, counts)
        if getattr(response, "stop_reason", None) == "refusal":
            details = getattr(response, "stop_details", None)
            category = getattr(details, "category", None) or (
                details.get("category") if isinstance(details, dict) else None
            )
            _refusals[str(category or "no category given")] += 1
            print(f"HARNESS: REFUSAL on {args.model} arm {args.arm}: category {category}")
    return counts


async def _counting(self, prompt, cfg, *a, **kw):
    measured = getattr(cfg.get("model"), "value", None) == args.model
    if measured and _stopped["on"] is not None:
        raise RuntimeError(
            f"HARNESS: arm {args.arm} was stopped on its first 400; this call was not sent"
        )
    token = _measuring.set(measured)
    try:
        out = await _real(self, prompt, cfg, *a, **kw)
    except anthropic.BadRequestError as error:
        if measured and _stopped["on"] is None:
            _stopped["on"] = str(error)[:300]
            print(f"HARNESS: FIRST 400 on {args.model} arm {args.arm}; the arm stops: {error}")
        raise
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
    per_token = f"{_seen['chars'] / tokens:.2f}" if tokens else "not measured"
    print(
        f"HARNESS: {args.model} arm {args.arm}: {_seen['calls']} calls answered; "
        f"{_seen['chars']} prompt+system characters over {tokens} input tokens (fresh "
        f"{_seen['in']}, cache write {_seen['write']}, cache read {_seen['read']}) = "
        f"{per_token} characters per input token; {_seen['out']} output tokens "
        f"(thinking included); settled ${_seen['usd']:.4f}; refusals "
        f"{dict(_refusals) or 'none'}; stopped on a 400: {_stopped['on'] or 'no'}."
    )


atexit.register(_report)
sys.argv = rest
runpy.run_path(rest[0], run_name="__main__")
