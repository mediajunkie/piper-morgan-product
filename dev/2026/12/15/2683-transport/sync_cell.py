"""Issue 2683: send rendered classifier requests through the app's synchronous path and
keep every raw reply with the ``model`` field the provider's response returned.

A measurement script; nothing in the app imports it. The sender is the one in
``dev/2026/12/14/2568-sonnet55/classifier_rendered.py`` (``LLMClient.complete``, task
``intent_classification``, provider forced to Anthropic), with one addition asked by Arch
(mail 01M9X2N4C4Q0J76C00FCFB82MD): the response's own ``model`` value is recorded for each
call, read where the client reads the provider's token counts.

    sync_cell.py --max-usd N --out RESULTS.jsonl REQS.jsonl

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
parser.add_argument("requests")
args = parser.parse_args()

from dev_key_binding import developer_keys_bound  # noqa: E402

from services.llm import clients  # noqa: E402
from services.llm.cacheable_prompt import CacheablePrompt  # noqa: E402

rows = [json.loads(line) for line in Path(args.requests).read_text().splitlines() if line]
_models: list = []
_real_counts = clients._anthropic_usage_counts


def _counts(response):
    _models.append(getattr(response, "model", None))
    return _real_counts(response)


clients._anthropic_usage_counts = _counts


async def _send():
    client = clients.LLMClient()
    client._config_service.get_default_provider = lambda user_id=None: "anthropic"
    with open(args.out, "a") as f:
        for row in rows:  # one at a time, so each reply pairs with its response model
            blocks = row["params"]["messages"][0]["content"]
            prompt = CacheablePrompt(blocks[0]["text"], blocks[1]["text"])
            system = row["params"]["system"]
            if not isinstance(system, str):
                system = "".join(b["text"] for b in system)
            record = {"custom_id": row["custom_id"]}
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
            f.write(json.dumps(record) + "\n")
            f.flush()


with developer_keys_bound(
    providers=("anthropic",), max_usd=args.max_usd, planned_calls=len(rows), require=True
):
    asyncio.run(_send())
