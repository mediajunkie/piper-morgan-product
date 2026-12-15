"""Issue 2683: send rendered classifier requests through the app's synchronous path and
keep every raw reply with the ``model`` field the provider's response returned.

A measurement script; nothing in the app imports it. The sender is the one in
``dev/2026/12/14/2568-sonnet55/classifier_rendered.py`` (``LLMClient.complete``, task
``intent_classification``, provider forced to Anthropic), with one addition asked by Arch
(mail 01M9X2N4C4Q0J76C00FCFB82MD): the response's own ``model`` value is recorded for each
call, read where the client reads the provider's token counts.

    sync_cell.py --max-usd N --out RESULTS.jsonl REQS.jsonl
    sync_cell.py --max-usd N --out RESULTS.jsonl --cache-pairs REQS.jsonl

``--cache-pairs`` (Arch, mail 01M9X3ECWT8X0AS8WF6XZXY0BH): each request is sent twice, one
after the other: first as the app sends it, then with every ``cache_control`` marker taken
off the outgoing request (the only byte change). Each reply records its arm and the
provider's ``cache_read_input_tokens`` and ``cache_creation_input_tokens``.

It binds the seat's cap itself and prints PLANNED and COST lines. The key is named on the
command line by the caller and is never printed. The results file holds reply text and
stays outside the repository.
"""

import argparse
import asyncio
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path.cwd()))
sys.path.insert(0, str(Path.cwd() / "scripts"))

parser = argparse.ArgumentParser()
parser.add_argument("--max-usd", type=float, required=True)
parser.add_argument("--out", required=True)
parser.add_argument("--cache-pairs", action="store_true")
parser.add_argument("requests")
args = parser.parse_args()

from dev_key_binding import developer_keys_bound  # noqa: E402

from services.llm import clients  # noqa: E402
from services.llm.cacheable_prompt import CacheablePrompt  # noqa: E402

rows = [json.loads(line) for line in Path(args.requests).read_text().splitlines() if line]
_models: list = []
_usage: list = []
_strip = {"on": False}
_real_counts = clients._anthropic_usage_counts
_real_run = clients.run_provider_call


def _counts(response):
    _models.append(getattr(response, "model", None))
    usage = getattr(response, "usage", None)
    _usage.append(
        {
            field: getattr(usage, field, None)
            for field in (
                "input_tokens",
                "cache_read_input_tokens",
                "cache_creation_input_tokens",
                "output_tokens",
            )
        }
    )
    return _real_counts(response)


def _without_cache_control(value):
    if isinstance(value, list):
        return [_without_cache_control(item) for item in value]
    if isinstance(value, dict):
        return {k: _without_cache_control(v) for k, v in value.items() if k != "cache_control"}
    return value


async def _run(fn, **params):
    if _strip["on"]:
        params = _without_cache_control(params)
    return await _real_run(fn, **params)


clients._anthropic_usage_counts = _counts
clients.run_provider_call = _run


async def _send():
    client = clients.LLMClient()
    client._config_service.get_default_provider = lambda user_id=None: "anthropic"
    with open(args.out, "a") as f:
        arms = ("as-sent", "no-cache-control") if args.cache_pairs else ("as-sent",)
        # one call at a time, so each reply pairs with its response model and usage
        for row, arm in [(r, a) for r in rows for a in arms]:
            _strip["on"] = arm == "no-cache-control"
            blocks = row["params"]["messages"][0]["content"]
            prompt = CacheablePrompt(blocks[0]["text"], blocks[1]["text"])
            system = row["params"]["system"]
            if not isinstance(system, str):
                system = "".join(b["text"] for b in system)
            record = {"custom_id": row["custom_id"], "arm": arm}
            before = len(_models)
            try:
                text = await client.complete(
                    task_type="intent_classification",
                    prompt=prompt,
                    context=None,
                    system=system,
                    response_format={"type": "json_object"},
                    user_id=None,
                    served={},
                )
                record.update(type="succeeded", text=text)
            except Exception as error:  # recorded as its own outcome
                record.update(type="errored", error=f"{type(error).__name__}: {error}"[:300])
            record["response_models"] = _models[before:]
            record["usage"] = _usage[before:]
            f.write(json.dumps(record) + "\n")
            f.flush()


with developer_keys_bound(
    providers=("anthropic",),
    max_usd=args.max_usd,
    planned_calls=len(rows) * (2 if args.cache_pairs else 1),
    require=True,
):
    asyncio.run(_send())
