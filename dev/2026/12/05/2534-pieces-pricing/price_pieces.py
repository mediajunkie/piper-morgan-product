"""Issue 2534 (Arch's ruling, 2026-12-05, row 1 "priced before the build"): what reading a
long file in pieces costs on the person's own key, measured.

A PROTOTYPE of the ruled shape, for pricing only. It is not the build and holds no words
a person reads: the map prompt below is a stand-in of about the size the real one will be.

One file, one provider, one mode per run, so the binder's COST line (calls, tokens,
dollars, from the provider's own counts) belongs to that file alone:

  single  today's call: the app's JSON summary prompt over the first 3,000 characters.
  pieces  the ruled shape: the extracted text split into pieces of about 12,000 characters
          (a split prefers a paragraph break near the limit), at most 8 pieces, one map
          call per piece with at most 4 running at once, then one reduce call with the
          app's JSON summary prompt over the digests. A one-piece file takes the single
          call.

Text comes from the app's own extractor (``extract_document_text``); ``--pages N`` reads
the first N pages of a PDF, to make a 10-page and a 40-page file from longer real ones.

Usage (repo root, env-stripped, PIPER_CREDENTIAL_STORE=db, the key named on the line):
    price_pieces.py FILE --provider anthropic --mode pieces --max-usd 0.60 [--pages 10]
"""

import argparse
import asyncio
import json
import math
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path.cwd()))
sys.path.insert(0, str(Path.cwd() / "scripts"))

PIECE_CHARS = 12_000
MAX_PIECES = 8
MAP_BOUND = 4
MAP_PROMPT = (
    "You are reading one part of a longer document. Return JSON with two keys: "
    '"points" (a list of up to 8 short strings, the main points of this part, each a '
    'full sentence) and "facts" (a list of up to 8 short strings: names, numbers, dates '
    "and decisions stated in this part). Use only what this part says.\n\n"
    "PART {n} OF {total}:\n\n{content}"
)


def split_pieces(text: str, limit: int = PIECE_CHARS) -> list:
    """By length; a cut prefers a paragraph break, then a line break, in the last fifth
    of the piece. Reads no meaning."""
    pieces, rest = [], text
    while len(rest) > limit:
        window = rest[:limit]
        cut = window.rfind("\n\n", int(limit * 0.8))
        if cut == -1:
            cut = window.rfind("\n", int(limit * 0.8))
        if cut == -1:
            cut = limit
        pieces.append(rest[:cut])
        rest = rest[cut:].lstrip("\n")
    if rest.strip():
        pieces.append(rest)
    return pieces


# Arch's levers for the re-price (2026-12-05, after 2536's tiers landed): the map call on
# the LIGHT tier with a 300-token cap and at most five points; the reduce call on the
# default tier (what "summarize" is now); at most 8 pieces. ``--levers`` prices that.
# The light-tier map task is added to the model table IN THIS PROCESS ONLY: it is a
# pricing stand-in, not an app task name.
LEVER_MAP_TASK = "document_map_pricing_prototype"
LEVER_MAP_CONFIG = {"model_tier": "light", "temperature": 0.2, "max_tokens": 300}
LEVER_MAP_PROMPT = (
    "You are reading one part of a longer document. Return JSON with one key, "
    '"points": a list of at most 5 short strings, the main points of this part with the '
    "names, numbers, dates and decisions it states. Use only what this part says.\n\n"
    "PART {n} OF {total}:\n\n{content}"
)
LEVERS = False


async def run(text: str, provider: str, mode: str) -> dict:
    from services.llm.clients import LLMClient
    from services.prompts.summarization import get_json_summary_prompt
    from services.shared_types import TaskType

    client = LLMClient()
    client._config_service.get_default_provider = lambda user_id=None: provider
    served_all = []

    if LEVERS:
        from services.llm import config as llm_config

        llm_config.MODEL_CONFIGS[LEVER_MAP_TASK] = dict(LEVER_MAP_CONFIG)

    async def call(prompt: str, task: str = TaskType.SUMMARIZE.value) -> str:
        served: dict = {}
        out = await client.complete(
            task_type=task,
            prompt=prompt,
            response_format={"type": "json_object"},
            served=served,
        )
        served_all.append((served.get("provider"), served.get("model")))
        return out

    json_prompt = get_json_summary_prompt()
    pieces = split_pieces(text)
    t0 = time.monotonic()
    if mode == "single" or len(pieces) == 1:
        summary = await call(json_prompt.format(content=text[:3000] if mode == "single" else text))
        read_chars, used = (min(len(text), 3000) if mode == "single" else len(text)), 1
        digests = []
    else:
        used_pieces = pieces[:MAX_PIECES]
        sem = asyncio.Semaphore(MAP_BOUND)

        async def one(n, piece):
            async with sem:
                if LEVERS:
                    return await call(
                        LEVER_MAP_PROMPT.format(n=n, total=len(used_pieces), content=piece),
                        LEVER_MAP_TASK,
                    )
                return await call(MAP_PROMPT.format(n=n, total=len(used_pieces), content=piece))

        digests = await asyncio.gather(*(one(n, p) for n, p in enumerate(used_pieces, 1)))
        summary = await call(json_prompt.format(content="\n\n".join(digests)))
        read_chars, used = sum(len(p) for p in used_pieces), len(used_pieces)
    return {
        "mode": mode,
        "levers": LEVERS,
        "provider": provider,
        "calls_by_model": sorted(
            f"{m} x{sum(1 for _p, mm in served_all if mm == m)}"
            for m in {m for _p, m in served_all}
        ),
        "models": sorted({f"{p}/{m}" for p, m in served_all}),
        "text_chars": len(text),
        "pieces_in_file": len(pieces),
        "pieces_read": used,
        "chars_read": read_chars,
        "calls": len(served_all),
        "expected_calls": 1
        if (mode == "single" or len(pieces) == 1)
        else min(len(pieces), MAX_PIECES) + 1,
        "digest_chars": sum(len(d) for d in digests),
        "wall_seconds": round(time.monotonic() - t0, 1),
        "summary_chars": len(summary),
        "summary_head": summary[:400],
    }


def main():
    from dev_key_binding import developer_keys_bound

    from services.analysis.document_analyzer import extract_document_text

    ap = argparse.ArgumentParser()
    ap.add_argument("file")
    ap.add_argument("--provider", required=True, choices=["anthropic", "openai"])
    ap.add_argument("--mode", required=True, choices=["single", "pieces"])
    ap.add_argument("--max-usd", type=float, required=True)
    ap.add_argument("--pages", type=int)
    ap.add_argument("--levers", action="store_true", help="price Arch's levers (see LEVER_*)")
    a = ap.parse_args()
    global LEVERS
    LEVERS = a.levers
    path = Path(a.file)
    text = extract_document_text(path.read_bytes(), filename=path.name, max_pages=a.pages)
    planned = 1 if a.mode == "single" else min(math.ceil(len(text) / PIECE_CHARS), MAX_PIECES) + 1
    with developer_keys_bound(
        providers=[a.provider], max_usd=a.max_usd, planned_calls=planned, require=True
    ):
        result = asyncio.run(run(text, a.provider, a.mode))
    result["file"] = f"{path.name}" + (f" (first {a.pages} pages)" if a.pages else "")
    print("RESULT " + json.dumps(result))


if __name__ == "__main__":
    main()
