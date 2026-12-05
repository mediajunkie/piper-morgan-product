"""Issue 2510: the whole rule-7 corpus through the live router on OpenAI's router model.

Each row of ``tests/fixtures/inversion_corpus_phase0.yaml`` (and each extra phrase in
``--extra``) goes through ``inversion_router.route`` with no session state, the
provider forced to OpenAI, ``--samples`` times. Every decision is appended whole to a
JSONL file as it arrives, so a stopped run resumes where it left off and scoring is
done offline (``score.py``). Layer: the router's model call. Not a served turn.

Usage (env-stripped, PIPER_CREDENTIAL_STORE=db):
    screen_openai.py --max-usd 3.00 --samples 6 --out results.jsonl [--extra extra.txt] [--limit N]
"""

import argparse
import asyncio
import json
import sys
from pathlib import Path

ROOT = Path.cwd()
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

PROVIDER = __import__("os").environ.get("SCREEN_PROVIDER", "openai")
CONCURRENCY = 6


def _jobs(samples, extra, limit, done):
    import inversion_phase0_baseline as p0

    rows = p0.load_corpus()
    if limit:
        rows = rows[:limit]
    items = [("corpus", i, r["phrase"], r["expected"], r.get("category")) for i, r in enumerate(rows)]
    if extra:
        phrases = [l.strip() for l in Path(extra).read_text().splitlines() if l.strip()]
        items += [("extra", i, p, None, None) for i, p in enumerate(phrases)]
    return [
        (kind, i, phrase, expected, cat, s)
        for (kind, i, phrase, expected, cat) in items
        for s in range(1, samples + 1)
        if (kind, i, s) not in done
    ]


async def _run(jobs, out):
    from services.intent_service.inversion_router import derive_routing_grammar, route
    from services.llm.clients import LLMClient

    client = LLMClient()
    client._config_service.get_default_provider = lambda user_id=None: PROVIDER
    grammar = derive_routing_grammar()
    sem = asyncio.Semaphore(CONCURRENCY)
    lock = asyncio.Lock()
    stop = asyncio.Event()
    n = 0

    async def one(job):
        nonlocal n
        kind, i, phrase, expected, cat, s = job
        if stop.is_set():
            return
        async with sem:
            if stop.is_set():
                return
            rec = {"kind": kind, "row": i, "sample": s, "phrase": phrase, "expected": expected, "category": cat}
            try:
                d = await route(phrase, None, llm_service=client, grammar=grammar, user_id=None)
                rec.update(
                    outcome=d.outcome,
                    operation=d.operation,
                    confidence=d.confidence,
                    args=d.args,
                    operations=d.operations,
                    llm_calls=d.llm_calls,
                    repair_attempted=d.repair_attempted,
                    error=d.error,
                    rationale=d.rationale,
                )
            except Exception as e:  # recorded, never faked; a cap refusal stops the run
                rec.update(outcome="error", error=f"{type(e).__name__}: {e}"[:400])
                if "cap" in type(e).__name__.lower() or "Unbound" in type(e).__name__:
                    stop.set()
            if rec.get("outcome") == "error" and "cap" in str(rec.get("error", "")).lower():
                stop.set()
            async with lock:
                with open(out, "a") as f:
                    f.write(json.dumps(rec, default=str) + "\n")
                n += 1
                if n % 100 == 0:
                    print(f"[{n}/{len(jobs)}]", flush=True)

    await asyncio.gather(*(one(j) for j in jobs))
    print(f"wrote {n} records to {out}; stopped early: {stop.is_set()}")


def main():
    from dev_key_binding import developer_keys_bound

    p = argparse.ArgumentParser()
    p.add_argument("--max-usd", type=float, required=True)
    p.add_argument("--samples", type=int, default=6)
    p.add_argument("--out", required=True)
    p.add_argument("--extra")
    p.add_argument("--limit", type=int)
    a = p.parse_args()
    done = set()
    if Path(a.out).exists():
        for line in Path(a.out).read_text().splitlines():
            r = json.loads(line)
            if r.get("outcome") != "error":
                done.add((r["kind"], r["row"], r["sample"]))
    jobs = _jobs(a.samples, a.extra, a.limit, done)
    print(f"jobs to run: {len(jobs)} (already recorded: {len(done)})")
    if not jobs:
        return
    with developer_keys_bound(providers=[PROVIDER], max_usd=a.max_usd, planned_calls=len(jobs), require=True):
        asyncio.run(_run(jobs, a.out))


if __name__ == "__main__":
    main()
