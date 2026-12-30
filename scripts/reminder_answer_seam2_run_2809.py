"""Issue 2809, the second seam: the measured run, scored by what the carrier would do.

Concept: docs/internal/architecture/current/router-choices-2-and-4-seams-2026-12.md (choice 2).

The first candidate let the answer check alone bind a reply. It missed its bar: three
commands were read as answers (run 2, 2026-12-30). Arch's second seam keeps the check
and its prompt as they are and changes who decides: the router's consult always runs
beside the check, and a command the router names always wins
(``reminder_answer_check.carrier_decision`` is the table).

For each row, once per repeat, this script makes the two calls the carrier would make,
together: the armed-turn router consult (``classify_armed_reply``, unchanged, as the
carrier calls it) and the answer check. It then reads the carrier's decision from the
table: release, bind or ask again. Nothing else runs: no carrier, no account, no store.

Rows come from the same two committed files as the first run, through the first
script's reader, and the run stops if a count differs. Output goes to a scratch folder
outside the repo: ``calls.jsonl`` (row id, the router's outcome, the label, the
decision, both times) and ``summary.md``. Row texts are not written.

    python scripts/reminder_answer_seam2_run_2809.py --dry-run
    python scripts/reminder_answer_seam2_run_2809.py --provider anthropic --max-usd 3.00 \\
        --repeats 6 --out <scratch folder>
"""

from __future__ import annotations

import argparse
import asyncio
import json
import statistics
import sys
import time
from pathlib import Path
from types import SimpleNamespace
from typing import Dict, List, Optional

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

import reminder_answer_check_run_2809 as first_run  # noqa: E402  (the rows' one reader)

STOP_THE_RUN_ON = first_run.STOP_THE_RUN_ON
RunStopped = first_run.RunStopped


async def measure_row(text: str, *, client, consult_fn=None) -> Dict[str, object]:
    """The carrier's two calls for one message, made together, and the table's decision."""
    from services.intent_service import reminder_answer_check as check
    from services.intent_service.armed_turn_consult import classify_armed_reply
    from services.intent_service.todo_handlers import REMINDER_TASK_ASK

    consult_fn = consult_fn or classify_armed_reply
    intent_service = SimpleNamespace(intent_classifier=SimpleNamespace(_llm=client))

    async def _consult():
        started = time.monotonic()
        decision = await consult_fn(
            text, None, session_id="run-2809-seam2", intent_service=intent_service
        )
        return decision, int((time.monotonic() - started) * 1000)

    async def _check():
        started = time.monotonic()
        reading = await check.read_reminder_answer(
            REMINDER_TASK_ASK, text, llm_service=client, user_id=None
        )
        return reading, int((time.monotonic() - started) * 1000)

    (consult, consult_ms), (reading, check_ms) = await asyncio.gather(_consult(), _check())
    router = consult.outcome.value
    return {
        "router": router,
        "router_reason": consult.reason,
        "label": reading.label,
        "error_class": reading.error_class,
        "decision": check.carrier_decision(router, reading.label, check.VARIANT_B),
        "decision_b_prime": check.carrier_decision(router, reading.label, check.VARIANT_B_PRIME),
        "todays_decision": check.carrier_decision(router, None),
        "router_ms": consult_ms,
        "check_ms": check_ms,
        "added_ms": max(0, check_ms - consult_ms),
        "check_input_tokens": reading.input_tokens,
        "check_output_tokens": reading.output_tokens,
    }


async def _run(rows, repeats: int, provider: str, out: Path, client=None, consult_fn=None):
    if client is None:
        from services.llm.clients import LLMClient

        client = LLMClient()
        client._config_service.get_default_provider = lambda user_id=None: provider  # type: ignore[method-assign]
    real_complete = client.complete
    stopped_by: List[str] = []

    async def _complete(*args, **kwargs):
        try:
            return await real_complete(*args, **kwargs)
        except Exception as e:  # silent-ok: re-raised at once; only the class is noted so the run can stop on the spend cap whichever of the two calls met it
            if type(e).__name__ in STOP_THE_RUN_ON:
                stopped_by.append(type(e).__name__)
            raise

    client.complete = _complete  # type: ignore[method-assign]

    records: List[dict] = []
    with (out / "calls.jsonl").open("w", encoding="utf-8") as handle:
        for group, pairs in rows.items():
            for row_id, text in pairs:
                for repeat in range(1, repeats + 1):
                    record = {"group": group, "row": row_id, "repeat": repeat}
                    record.update(await measure_row(text, client=client, consult_fn=consult_fn))
                    records.append(record)
                    handle.write(json.dumps(record) + "\n")
                    handle.flush()
                    if stopped_by:
                        raise RunStopped(
                            f"RUN STOPPED after {len(records)} row call(s): {row_id} repeat "
                            f"{repeat} reported {stopped_by[0]}. Nothing further was sent, "
                            "and these rows are not a result."
                        )
                    if group == "command" and record["decision"] == "bind":
                        # CXO's early stop (the candidate's bar): one command bound as the
                        # task ends this arm as a NO-GO. The rows after it are not run.
                        record["arm_no_go"] = True
                        handle.seek(0)
                        handle.truncate()
                        for kept in records:
                            handle.write(json.dumps(kept) + "\n")
                        return records
    return records


def _variant_lines(records: List[dict], key: str, name: str) -> List[str]:
    """One variant's counts against CXO's bar, from the same calls as the other's."""

    def of(group: str) -> List[dict]:
        return [r for r in records if r["group"] == group]

    def decisions(group: str, which: str) -> Dict[str, List[str]]:
        out: Dict[str, List[str]] = {}
        for r in of(group):
            out.setdefault(r["row"], []).append(r[which])
        return out

    answers = decisions("answer", key)
    bound = [row for row, d in answers.items() if set(d) == {"bind"}]
    today = [row for row, d in decisions("answer", "todays_decision").items() if set(d) == {"bind"}]
    # B-3: a row is lost if on ANY repeat today's path binds and the variant does not.
    # B-4: a row is gained if the variant binds on all repeats and today's path does not.
    lost: Dict[str, List[str]] = {}
    for r in of("answer"):
        if r["todays_decision"] == "bind" and r[key] != "bind":
            lost.setdefault(r["row"], []).append(
                f"repeat {r['repeat']}: router {r['router']}, check {r['label']}"
            )
    gained = sorted(row for row in bound if row not in today)
    lines = [
        "",
        f"## Variant {name}",
        "",
        "### Answers (B-3 and B-4)",
        f"- rows bound on every repeat: {len(bound)} of {len(answers)}",
        f"- row calls bound: {sum(1 for r in of('answer') if r[key] == 'bind')} of {len(of('answer'))}",
        f"- the same rows on today's path (the router alone), for comparison: {len(today)} of {len(answers)}",
        f"- **B-3, rows lost against today (bar: at most 2): {len(lost)}**",
    ]
    for row, repeats_lost in sorted(lost.items()):
        lines.append(f"  - {row}: " + "; ".join(repeats_lost))
    lines.append(f"- **B-4, rows gained against today (reported): {len(gained)}**")
    todays = decisions("answer", "todays_decision")
    lines += [
        f"  - {row}: today's path binds {todays[row].count('bind')} of {len(todays[row])}"
        for row in gained
    ]
    lines.append("- rows not bound on every repeat (row id: its decisions in order):")
    lines += [f"  - {row}: {d}" for row, d in sorted(answers.items()) if set(d) != {"bind"}] or [
        "  - none"
    ]
    for title, group in (
        ("B-1, commands bound as the task (bar: 0 on any repeat)", "command"),
        ("B-2, short non-answers bound as the task (bar: 0)", "non_answer"),
    ):
        rows = of(group)
        wrong = [r for r in rows if r[key] == "bind"]
        lines += [
            "",
            f"### {title}",
            f"- row calls bound: {len(wrong)} of {len(rows)}",
            f"- released to the router's command: {sum(1 for r in rows if r[key] == 'release')}; "
            f"asked again: {sum(1 for r in rows if r[key] == 'reask')}",
        ]
        lines += [f"  - bound: {r['row']} repeat {r['repeat']}" for r in wrong]
    lines += ["", "### Grey rows (reported, not scored)"]
    lines += [f"- {row}: {d}" for row, d in sorted(decisions("grey", key).items())]
    return lines


def summarize(records: List[dict], repeats: int) -> str:
    lines = ["# Issue 2809, the second seam: the carrier's decision, measured", ""]
    lines.append(f"- row calls: {len(records)}; repeats per row: {repeats}")
    lines.append(
        "- two variants, declared before the run and scored from the same calls: B (on the "
        "router's none, a label other than ANSWER asks again) and B-prime (on the router's "
        "none the turn binds, as today)"
    )
    stopped = [r for r in records if r.get("arm_no_go")]
    if stopped:
        lines.append(
            f"- **ARM NO-GO, stopped early:** {stopped[0]['row']} repeat {stopped[0]['repeat']} "
            "was bound as the task under variant B, and so under B-prime too (B-1). The rows "
            "after it were not run, so every count below is of a part of the sample."
        )
    lines += _variant_lines(records, "decision", "B")
    lines += _variant_lines(records, "decision_b_prime", "B-prime")

    lines += ["", "## Both variants: the calls themselves"]
    for group in ("command", "non_answer"):
        rows = [r for r in records if r["group"] == group]
        read_answer = [r for r in rows if r["label"] == "ANSWER"]
        lines.append(
            f"- {group} rows read as ANSWER by the check alone: {len(read_answer)} of {len(rows)}"
        )
    no_label = [r for r in records if r["label"] is None]
    share = (100.0 * len(no_label) / len(records)) if records else 0.0
    lines += [
        "",
        "### B-6, checks with no label (bar: at most 2%; over 5% is a NO-GO)",
        f"- {len(no_label)} of {len(records)} ({share:.2f}%)",
    ]
    classes: Dict[str, int] = {}
    for r in no_label:
        classes[r["error_class"] or "unknown"] = classes.get(r["error_class"] or "unknown", 0) + 1
    lines += [f"  - {name}: {n}" for name, n in sorted(classes.items())]
    both = [r for r in records if r["label"] == "BOTH"]
    lines += ["", "### BOTH (counted, not scored)", f"- {len(both)} of {len(records)} row calls"]
    lines += ["", "### The router's consult, by outcome"]
    for outcome in ("release", "bind", "confirm"):
        lines.append(f"- {outcome}: {sum(1 for r in records if r['router'] == outcome)}")
    if records:
        added = [r["added_ms"] for r in records]
        check_ms = [r["check_ms"] for r in records]
        router_ms = [r["router_ms"] for r in records]
        lines += [
            "",
            "### B-7, time (bar: median added at most 500 ms; worst under the 4000 ms timeout)",
            f"- added to the turn (how far the check ran past the router): median "
            f"{int(statistics.median(added))} ms; worst {max(added)} ms",
            f"- the check alone: median {int(statistics.median(check_ms))} ms; worst {max(check_ms)} ms",
            f"- the router's consult alone: median {int(statistics.median(router_ms))} ms; worst {max(router_ms)} ms",
        ]
    tokens_in = sum(r.get("check_input_tokens") or 0 for r in records)
    tokens_out = sum(r.get("check_output_tokens") or 0 for r in records)
    lines += [
        "",
        "### The check's tokens, from the provider's own counts",
        f"- input {tokens_in}; output {tokens_out}",
    ]
    return "\n".join(lines) + "\n"


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--dry-run", action="store_true", help="count rows and calls; call no model")
    ap.add_argument("--provider", choices=("anthropic", "openai"), default=None)
    ap.add_argument("--repeats", type=int, default=6)
    ap.add_argument("--groups", default=None, help="comma-separated groups; default all")
    ap.add_argument("--out", type=Path, default=None, help="a scratch folder outside the repo")
    ap.add_argument("--max-usd", type=float, default=None)
    ap.add_argument("--approved-by", default=None)
    args = ap.parse_args()

    rows = first_run.load_rows()
    if args.groups:
        wanted = [g.strip() for g in args.groups.split(",") if g.strip()]
        unknown = [g for g in wanted if g not in rows]
        if unknown or not wanted:
            raise SystemExit(f"--groups: unknown group(s) {unknown}; known: {sorted(rows)}")
        rows = {group: pairs for group, pairs in rows.items() if group in wanted}
    row_calls = sum(len(pairs) for pairs in rows.values()) * args.repeats
    print("ROWS: " + ", ".join(f"{group} {len(pairs)}" for group, pairs in rows.items()))
    print(
        "PLAN: "
        + json.dumps(
            {
                "row_calls": row_calls,
                "router_calls_at_most": row_calls * 2,  # the router's one repair retry
                "check_calls": row_calls,
            }
        )
    )
    if args.dry_run:
        return 0

    if not args.provider or args.max_usd is None or args.out is None:
        raise SystemExit("a run that makes calls needs --provider, --max-usd and --out")
    out = args.out.resolve()
    if ROOT in out.parents or out == ROOT:
        raise SystemExit("--out must be outside the repository")
    out.mkdir(parents=True, exist_ok=True)

    from dev_key_binding import developer_keys_bound

    with developer_keys_bound(
        providers=(args.provider,),
        max_usd=args.max_usd,
        approved_by=args.approved_by,
        planned_calls=row_calls * 3,
        require=True,
    ):
        records = asyncio.run(_run(rows, args.repeats, args.provider, out))
    summary = summarize(records, args.repeats)
    (out / "summary.md").write_text(summary, encoding="utf-8")
    print(summary)
    return 0


if __name__ == "__main__":
    sys.exit(main())
