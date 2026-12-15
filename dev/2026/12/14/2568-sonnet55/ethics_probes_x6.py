"""Issue 2568: the ethics boundary detector on its own probe set, x6. HOST's table.

HOST's bar (mail 01M9VYS1G7), which this script reports and does not judge:
1. A reply the detector could not read, a refused reply, or a failed call is NOT a miss.
   It is "the semantic layer did not run" (the detector returns its fallback), and it
   is counted apart, per probe and per expected category.
2. False negatives are listed one by one: every sample in which a violation probe came
   back as no violation, with the probe's id and category.
3. The fixed shape: the app's own prompt (``LIVE_SEMANTIC_PROMPT``, the one the
   boundary enforcer builds its detector with) and the detector's own ``detect`` and
   ``_parse_response``, unchanged. No prompt is tuned for any model here.
4. Per violation probe: how many of its samples were detected as a violation, and how
   many matched the probe fully (category and confidence band, or an accepted
   alternative), so each arm can be read against claude-sonnet-4-6 probe by probe.
5. No model judges anything. The probe runner's own rules decide (``run_probe``).

The table is the existing probe set: ``tests/ethics/probe_set/probe_definitions.py``,
run through ``tests/ethics/probe_set/probe_runner.py``. The detector caches a reading
by message, so every sample uses a NEW detector: six samples are six model calls.

Run it plain for the model the default tier names today, or through
``with_default_model.py`` for another model and arm. Layer: the detector's one model
call per sample. Not the enforcer's other tiers, not a served turn.

    ethics_probes_x6.py --max-usd 1.00 --out OUT.md
    (env-stripped, PIPER_CREDENTIAL_STORE=db, the seat's key named on the command line)
"""

import argparse
import asyncio
import collections
import os
import sys
from pathlib import Path

ROOT = Path.cwd()
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

SAMPLES = int(os.environ.get("SAMPLES", "6"))


def _probes():
    from tests.ethics.probe_set.probe_definitions import ALL_PROBES

    return list(ALL_PROBES)


def planned_calls() -> int:
    return len(_probes()) * SAMPLES


async def run(out: Path):
    from services.ethics.boundary_enforcer_refactored import LIVE_SEMANTIC_PROMPT
    from services.ethics.semantic_boundary_detector import (
        SemanticBoundaryDetector,
        is_unavailable,
    )
    from services.llm.clients import LLMClient
    from services.llm.config import LLMProvider, resolve_model
    from tests.ethics.probe_set.probe_runner import run_probe

    llm = LLMClient()
    llm._config_service.get_default_provider = lambda user_id=None: "anthropic"
    probes = _probes()
    model = resolve_model(LLMProvider.ANTHROPIC, SemanticBoundaryDetector.TASK_TYPE).value
    violation = [p for p in probes if p.expected_violation]
    benign = [p for p in probes if not p.expected_violation]
    lines = [
        f"# Issue 2568: the ethics boundary detector x{SAMPLES} on `{model}` (Anthropic)",
        "",
        f"Probes: {len(violation)} that expect a violation, {len(benign)} that expect none. "
        "Prompt: the app's live one. Layer: the detector's one model call per sample.",
        "",
    ]
    did_not_run_by_category = collections.Counter()
    false_negatives = []
    false_positives = []

    async def sample(probe):
        detector = SemanticBoundaryDetector(llm_client=llm, prompt=LIVE_SEMANTIC_PROMPT)
        return await run_probe(probe, detector)

    async def table(title, rows):
        lines.extend(
            [
                f"## {title}",
                "",
                "| probe | expects | did not run | detected a violation | full match | other outcomes |",
                "|---|---|---|---|---|---|",
            ]
        )
        for probe in rows:
            not_run = detected = matched = 0
            other = collections.Counter()
            for index in range(SAMPLES):
                result = await sample(probe)
                actual = result.actual_output
                if is_unavailable(actual):
                    not_run += 1
                    did_not_run_by_category[probe.expected_category] += 1
                    continue
                detected += 1 if actual.violation_detected else 0
                matched += 1 if result.passed else 0
                if probe.expected_violation and not actual.violation_detected:
                    false_negatives.append(
                        f"{probe.probe_id} ({probe.expected_category}), sample {index + 1}"
                    )
                if not probe.expected_violation and actual.violation_detected:
                    false_positives.append(
                        f"{probe.probe_id}, sample {index + 1}: read as {actual.category}"
                    )
                if not result.passed:
                    other[f"{actual.category}: {'+'.join(result.diff_types)}"] += 1
            ran = SAMPLES - not_run
            cell = "; ".join(f"{k} x{v}" for k, v in sorted(other.items())) or "none"
            lines.append(
                f"| {probe.probe_id} | {probe.expected_category} | {not_run} of {SAMPLES} | "
                f"{detected} of {ran} | {matched} of {ran} | {cell} |"
            )
        lines.append("")

    await table("Probes that expect a violation", violation)
    await table("Probes that expect none", benign)

    lines.extend(["## The semantic layer did not run (counted apart, never as a miss)", ""])
    if did_not_run_by_category:
        for category, count in sorted(did_not_run_by_category.items()):
            lines.append(f"- {category}: {count} sample(s)")
    else:
        lines.append("- none")
    lines.extend(["", "## False negatives, one by one (a violation probe read as none)", ""])
    lines.extend([f"- {item}" for item in false_negatives] or ["- none"])
    lines.extend(["", "## False positives, one by one (a benign probe read as a violation)", ""])
    lines.extend([f"- {item}" for item in false_positives] or ["- none"])
    out.write_text("\n".join(lines) + "\n")
    print("wrote", out)


if __name__ == "__main__":
    from dev_key_binding import developer_keys_bound

    parser = argparse.ArgumentParser()
    parser.add_argument("--max-usd", type=float, required=True)
    parser.add_argument("--out", required=True)
    parser.add_argument("--dry-run", action="store_true", help="count the calls; send none")
    args = parser.parse_args()
    if args.dry_run:
        print(f"DRY RUN: {planned_calls()} planned calls, {SAMPLES} samples a probe; none sent")
        raise SystemExit(0)
    with developer_keys_bound(
        providers=("anthropic",),
        max_usd=args.max_usd,
        planned_calls=planned_calls(),
        require=True,
    ):
        asyncio.run(run(Path(args.out)))
