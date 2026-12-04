"""Issue 2505, Arch's question (a): what the live router decides on a phrasing, on
OpenAI. Calls ``inversion_router.route`` (the router's own request, with no session
state) through the app's client with the provider forced to OpenAI, and prints each
decision whole. Layer: the router's model call. Not a served turn.

Usage: router_openai.py --max-usd 0.20 --samples 10 "phrase" ["phrase" ...]"""

import argparse
import asyncio
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path.cwd()))
sys.path.insert(0, str(Path.cwd() / "scripts"))


async def _run(phrases, samples):
    from services.intent_service.inversion_router import derive_routing_grammar, route
    from services.llm.clients import LLMClient

    client = LLMClient()
    client._config_service.get_default_provider = lambda user_id=None: os.environ.get("PROVIDER", "openai")
    grammar = derive_routing_grammar()
    for phrase in phrases:
        print(f"PHRASE {phrase!r}")
        for n in range(1, samples + 1):
            try:
                d = await route(phrase, None, llm_service=client, grammar=grammar, user_id=None)
                print(f"  {n}: {d}")
            except Exception as e:
                print(f"  {n}: ERROR {type(e).__name__}: {e}"[:300])


def main():
    from dev_key_binding import developer_keys_bound

    p = argparse.ArgumentParser()
    p.add_argument("phrases", nargs="+")
    p.add_argument("--max-usd", type=float, required=True)
    p.add_argument("--samples", type=int, default=10)
    a = p.parse_args()
    with developer_keys_bound(
        providers=[os.environ.get("PROVIDER", "openai")],
        max_usd=a.max_usd,
        planned_calls=len(a.phrases) * a.samples,
        require=True,
    ):
        asyncio.run(_run(a.phrases, a.samples))


if __name__ == "__main__":
    main()
