"""Issue 2562 (derived from dev/2026/12/04/2505-classifier-measurement/send_openai.py, with a
--provider flag): send classifier requests already rendered by
``scripts/router_batch.py render-classifier`` through the app's own client on OpenAI.

The Anthropic half of the measurement goes through the batch tool. The batch tool is
Anthropic-only, so this sends the SAME rendered request (the same system prompt and the
same classification prompt, split at the same cacheable head) through
``LLMClient.complete`` with the provider forced to OpenAI, as the classifier's own call
does (``task_type="intent_classification"``, a JSON response format). The model, the
temperature and max_tokens are the app's own choice for that task on OpenAI; the model
that answered is recorded on every row.

It writes results in the shape ``router_batch.py parse-classifier`` reads, plus a
``provider`` field, so both halves are scored by the same code.

Usage (from the repository root; one provider, a cap is required):

    env -u ANTHROPIC_API_KEY -u ANTHROPIC_BASE_URL -u ANTHROPIC_AUTH_TOKEN \\
        -u ANTHROPIC_CUSTOM_HEADERS PIPER_CREDENTIAL_STORE=db POSTGRES_PORT=5433 \\
        OPENAI_API_KEY=... venv/bin/python dev/2026/12/04/2505-classifier-measurement/send_openai.py \\
        --max-usd 0.50 --out results.jsonl [--first-sample-only] reqs-a.jsonl reqs-b.jsonl

Layer: the classifier's model call with no conversation context. Not the pre-classifier,
not the cache, not the router, not a served turn.
"""

from __future__ import annotations

import argparse
import asyncio
import json
import sys
from pathlib import Path

ROOT = Path.cwd()
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))


async def _send(rows: list, out: Path, provider: str) -> None:
    from services.llm.cacheable_prompt import CacheablePrompt
    from services.llm.clients import LLMClient
    from services.llm.spend_cap import current_cap

    client = LLMClient()
    cap = current_cap()  # the binder's run cap; None only outside the binder
    client._config_service.get_default_provider = lambda user_id=None: provider
    with out.open("a") as f:
        for row in rows:
            blocks = row["params"]["messages"][0]["content"]
            if isinstance(blocks, str):
                prompt = blocks
            elif len(blocks) == 2:
                prompt = CacheablePrompt(blocks[0]["text"], blocks[1]["text"])
            else:
                prompt = "".join(b["text"] for b in blocks)
            served: dict = {}
            marks = cap.marks() if cap else None
            record = {"custom_id": row["custom_id"], "provider": provider}
            try:
                text = await client.complete(
                    task_type="intent_classification",
                    prompt=prompt,
                    context=None,
                    system=row["params"]["system"],
                    response_format={"type": "json_object"},
                    user_id=None,
                    served=served,
                )
                record.update(type="succeeded", text=text)
            except Exception as e:  # recorded, and the parser counts it as an ERROR
                record.update(type="errored", error=f"{type(e).__name__}: {e}"[:300])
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


def main() -> int:
    from dev_key_binding import developer_keys_bound

    parser = argparse.ArgumentParser()
    parser.add_argument("requests", nargs="+")
    parser.add_argument("--out", required=True)
    parser.add_argument("--max-usd", type=float, required=True)
    parser.add_argument("--provider", choices=["openai", "anthropic"], required=True)
    parser.add_argument(
        "--first-sample-only", action="store_true", help="one request per phrase: the probe"
    )
    parser.add_argument(
        "--skip-first-sample", action="store_true", help="the rest, after the probe"
    )
    args = parser.parse_args()
    rows = []
    for path in args.requests:
        for line in Path(path).read_text().splitlines():
            row = json.loads(line)
            sample = int(row["custom_id"].rsplit("-", 1)[1])
            if args.first_sample_only and sample != 1:
                continue
            if args.skip_first_sample and sample == 1:
                continue
            rows.append(row)
    with developer_keys_bound(
        providers=[args.provider], max_usd=args.max_usd, planned_calls=len(rows), require=True
    ):
        asyncio.run(_send(rows, Path(args.out), args.provider))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
