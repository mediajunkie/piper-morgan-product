"""#1283 behavioral routing probe — run the corpus through the REAL classifier chain.

Step 2 of the three-step #1283 plan (static audit → behavioral probe → CI
enforcement). Loads ``tests/fixtures/routing_corpus_1283.yaml``, classifies each
phrase with the live ``IntentClassifier`` + ``LLMClient`` (real LLM calls — ~30
calls, cents), and reports where each one would actually route:

- ``action:<name>`` rows PASS when the classifier emits that action AND the
  action is registered on the dispatch rail (``get_action_workflows()``) — i.e.
  it dispatches pre-floor, deterministically.
- ``category:<NAME>`` rows PASS when the classified category matches. If the
  classifier ALSO emits a rail-registered action, that's flagged (routes via the
  action rail before category handling — not a failure, but Arch should see it).
- ``decline:<key>`` rows PASS when the classifier emits that key AND it is a key of
  ``UNWIRED_WRITE_DECLINES`` (a curated decline, issue 2547).
- ``REVIEW`` rows are never pass/fail — the observed routing IS the deliverable.

Run (env-stripped per CLAUDE.md — inherited empty ANTHROPIC_API_KEY shadows .env):

    env -u ANTHROPIC_API_KEY -u ANTHROPIC_BASE_URL -u ANTHROPIC_AUTH_TOKEN \
      -u ANTHROPIC_CUSTOM_HEADERS POSTGRES_PORT=5433 \
      venv/bin/python scripts/routing_probe_1283.py [--out report.md]
"""

from __future__ import annotations

import argparse
import asyncio
import sys
from datetime import datetime
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_ROOT))

import yaml  # noqa: E402

CORPUS_PATH = PROJECT_ROOT / "tests" / "fixtures" / "routing_corpus_1283.yaml"


async def run_probe(out_path: Path | None) -> int:
    import re as _re

    from services.intent_service.action_registry import ACTION_REGISTRY
    from services.intent_service.classifier import IntentClassifier
    from services.intent_service.workflow_dispatcher import get_action_workflows
    from services.intent_service.workflow_entries import register_default_workflows
    from services.llm.clients import LLMClient

    register_default_workflows()
    workflows = get_action_workflows()
    rail = set(workflows.keys())
    canon = {a for (_c, a) in ACTION_REGISTRY}
    # 4-surface reachability (Arch-ratified 2026-07-08): rail ∪ pre_classifier
    # emissions ∪ registry-canonical (category/floor-surface handled per the lint's
    # accounting in test_routing_vocabulary_1283.py).
    _pre_src = (PROJECT_ROOT / "services" / "intent_service" / "pre_classifier.py").read_text()
    pre_surface = set(_re.findall(r'action="([a-z_]+)"', _pre_src)) | set(
        _re.findall(r'IntentCategory\.\w+,\s*"([a-z_]+)"', _pre_src)
    )
    reachable = rail | pre_surface | canon

    def _same_handler(a: str, b: str) -> bool:
        """Alias-equivalence: two rail keys dispatching to the same entry are the
        same destination — emitting a sibling alias of the expected canonical IS
        correct routing (probe run-2 row 19: analyze_productivity vs
        productivity_query, both -> _handle_productivity_query)."""
        ea, eb = workflows.get(a), workflows.get(b)
        return ea is not None and ea is eb

    corpus = yaml.safe_load(CORPUS_PATH.read_text())["corpus"]
    classifier = IntentClassifier(llm_service=LLMClient())

    rows = []
    for i, row in enumerate(corpus, 1):
        phrase, expected = row["phrase"], row["expected"]
        try:
            intent = await classifier.classify(phrase, use_cache=False)
            action = intent.action or ""
            category = intent.category.name if intent.category else ""
            on_rail = action in rail
            if expected.startswith("action:"):
                want = expected.split(":", 1)[1]
                if action == want:
                    verdict = (
                        "PASS"
                        if want in reachable
                        else "FAIL(mode-2: canonical reachable through NO surface)"
                    )
                    if want in reachable and not on_rail:
                        verdict = "PASS(surface: pre-classifier/floor)"
                elif _same_handler(action, want):
                    verdict = f"PASS(alias-equivalent: {action} -> same handler)"
                else:
                    verdict = "FAIL"
                if row.get("seam") == "pre_classifier" and verdict == "FAIL":
                    verdict = (
                        "SEAM(pre_classifier owns this phrase in production; "
                        "classifier-only result is informational)"
                    )
            elif expected.startswith("category:"):
                want = expected.split(":", 1)[1]
                verdict = "PASS" if category == want else "FAIL"
                if verdict == "PASS" and on_rail:
                    verdict = "PASS(note: action-rail dispatch precedes)"
            elif expected.startswith("decline:"):
                from services.intent_service.unwired_writes import UNWIRED_WRITE_DECLINES

                want = expected.split(":", 1)[1]
                verdict = "PASS" if action == want and want in UNWIRED_WRITE_DECLINES else "FAIL"
            else:  # REVIEW
                verdict = "REVIEW"
            rows.append(
                (phrase, expected, action, category, round(intent.confidence, 2), on_rail, verdict)
            )
            print(
                f"[{i}/{len(corpus)}] {verdict:<40} {phrase!r} -> action={action!r} category={category}"
            )
        except Exception as e:  # a crash on one row shouldn't kill the run
            rows.append((phrase, expected, "<ERROR>", type(e).__name__, 0.0, False, f"ERROR: {e}"))
            print(f"[{i}/{len(corpus)}] ERROR {phrase!r}: {e}")

    passed = sum(1 for r in rows if r[6].startswith("PASS"))
    failed = sum(1 for r in rows if r[6].startswith("FAIL") or r[6].startswith("ERROR"))
    review = sum(1 for r in rows if r[6] == "REVIEW")
    print(f"\n== {passed} PASS / {failed} FAIL / {review} REVIEW of {len(rows)} ==")

    if out_path:
        lines = [
            f"# #1283 behavioral routing probe — {datetime.now():%Y-%m-%d %H:%M} PT",
            "",
            f"Corpus: `{CORPUS_PATH.relative_to(PROJECT_ROOT)}` ({len(rows)} rows). "
            f"Rail size at probe time: {len(rail)} registered actions.",
            f"**Result: {passed} PASS / {failed} FAIL / {review} REVIEW**",
            "",
            "| phrase | expected | got action | got category | conf | on rail | verdict |",
            "|---|---|---|---|---|---|---|",
        ]
        for p, e, a, c, conf, r, v in rows:
            lines.append(
                f"| {p} | `{e}` | `{a or '—'}` | {c} | {conf} | {'✓' if r else '✗'} | {v} |"
            )
        out_path.write_text("\n".join(lines) + "\n")
        print(f"report -> {out_path}")

    return 0 if failed == 0 else 1


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", type=Path, default=None)
    ap.add_argument(
        "--provider",
        default=None,
        choices=("anthropic", "openai"),
        help="the one provider this run binds a key for and spends on (#2340)",
    )
    ap.add_argument(
        "--max-usd",
        type=float,
        default=None,
        help="the most this run may spend, in dollars; required for a run that makes calls (#2383)",
    )
    ap.add_argument(
        "--approved-by",
        default=None,
        help="for a cap above $10: the mail id of Exec's relay of xian's approval (ADR-084 D2)",
    )
    args = ap.parse_args()
    # #1812 aftermath: scripts must bind the developer's own keys — the
    # server-key fallback this instrument silently relied on is gone.
    sys.path.insert(0, str(PROJECT_ROOT / "scripts"))
    from dev_key_binding import developer_keys_bound, providers_from_flag

    with developer_keys_bound(
        providers=providers_from_flag(args.provider),
        max_usd=args.max_usd,
        approved_by=args.approved_by,
        require=True,
    ):
        sys.exit(asyncio.run(run_probe(args.out)))
