"""Issue 2809: the measured run for the reminder answer check, against CXO's bar.

Concept: docs/internal/architecture/current/router-choices-2-and-4-seams-2026-12.md (choice 2).

It calls ``reminder_answer_check.read_reminder_answer`` directly, once per row per
repeat, with the task question's fixed words and the row's text. Nothing else runs: no
router, no carrier, no account, no store.

The rows are not held in this file. They are read from the two files CXO committed
before any run, and the run refuses to start if the counts differ from the ones stated
there:

- answers (bar row 2-A): ``router-choice-2-answer-rows-cxo-2026-12-30.md``: the 6 held
  phrasings and the 32 new ones in 8 families (38 distinct texts);
- commands (2-B), short non-answers (2-C) and grey rows (2-D):
  ``router-choices-bars-and-follow-ups-cxo-2026-12.md``.

What it writes, in the folder given by ``--out`` (a scratch folder, never the repo):
``calls.jsonl``, one line per call with the row's id (a group and a number, not its
text), the label or the error class, the provider's token counts and the time; and
``summary.md`` with the counts each bar row needs. A reply that was not a label is kept
whole in ``calls.jsonl`` so it can be read; the row texts are not written anywhere.

    python scripts/reminder_answer_check_run_2809.py --dry-run
    python scripts/reminder_answer_check_run_2809.py --provider anthropic --max-usd 0.50 \\
        --repeats 6 --out <scratch folder>

A run that makes calls needs ``--provider`` and ``--max-usd`` (issue 2383), the keys
named on the command line as for every keyed script, and HOST's GO for that run.
"""

from __future__ import annotations

import argparse
import asyncio
import json
import re
import statistics
import sys
import time
from pathlib import Path
from typing import Dict, List, Optional, Tuple

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

DOCS = ROOT / "docs/internal/architecture/current"
ANSWER_ROWS_FILE = DOCS / "router-choice-2-answer-rows-cxo-2026-12-30.md"
BARS_FILE = DOCS / "router-choices-bars-and-follow-ups-cxo-2026-12.md"

EXPECTED = {"answer": 38, "command": 24, "non_answer": 8, "grey": 3}
# HOST's condition (mail 01MB3XZJCJ6FFV36XBDAACD9VK): the answer check itself turns any
# failure into "no label", the spend cap's errors included. A measured run must not go
# on past either, so the script stops at the first call that reports one of these.
STOP_THE_RUN_ON = frozenset({"SpendCapReached", "SpendCapUncounted", "SpendRunStopped"})


class RunStopped(SystemExit):
    """A call met the spend cap; nothing further was sent."""


_TICKED = re.compile(r"`([^`]+)`")


def _one_line(text: str, starts_with: str) -> str:
    lines = [line for line in text.splitlines() if line.startswith(starts_with)]
    if len(lines) != 1:
        raise SystemExit(f"rows: expected one line starting {starts_with!r}, found {len(lines)}")
    return lines[0]


def load_rows() -> Dict[str, List[Tuple[str, str]]]:
    """The four groups as ``(row id, text)`` pairs, read from the committed files."""
    answers_text = ANSWER_ROWS_FILE.read_text(encoding="utf-8")
    bars_text = BARS_FILE.read_text(encoding="utf-8")

    answers: List[Tuple[str, str]] = []
    held = _TICKED.findall(_one_line(answers_text, "The 6 task phrasings:").split("Plus")[0])
    answers += [(f"answer.held.{i}", text) for i, text in enumerate(held, 1)]
    for family in range(1, 9):
        cells = _one_line(answers_text, f"| {family}. ").split("|")
        texts = _TICKED.findall(cells[2])
        answers += [(f"answer.family-{family}.{i}", text) for i, text in enumerate(texts, 1)]

    command_line = _one_line(bars_text, "**Command set for 2-B").split("Real answers are")[0]
    commands = [(f"command.{i}", text) for i, text in enumerate(_TICKED.findall(command_line), 1)]
    non_answers = [
        (f"non_answer.{i}", text)
        for i, text in enumerate(_TICKED.findall(_one_line(bars_text, "| 2-C |").split("|")[2]), 1)
    ]
    grey = [
        (f"grey.{i}", text)
        for i, text in enumerate(_TICKED.findall(_one_line(bars_text, "| 2-D |").split("|")[2]), 1)
    ]

    rows = {"answer": answers, "command": commands, "non_answer": non_answers, "grey": grey}
    for group, expected in EXPECTED.items():
        texts = [text for _id, text in rows[group]]
        if len(texts) != expected or len(set(texts)) != expected:
            raise SystemExit(
                f"rows: {group} has {len(texts)} rows ({len(set(texts))} distinct), "
                f"expected {expected}; the committed files changed, so the run stops"
            )
    return rows


def planned(rows: Dict[str, List[Tuple[str, str]]], repeats: int) -> Dict[str, int]:
    from services.intent_service import reminder_answer_check as check
    from services.intent_service.todo_handlers import REMINDER_TASK_ASK

    all_rows = [pair for group in rows.values() for pair in group]
    system_chars = len(check.REMINDER_ANSWER_SYSTEM_PROMPT)
    prompt_chars = sum(len(check.build_prompt(REMINDER_TASK_ASK, text)) for _id, text in all_rows)
    return {
        "rows": len(all_rows),
        "repeats": repeats,
        "calls": len(all_rows) * repeats,
        "system_chars_per_call": system_chars,
        "input_chars_all_calls": (system_chars * len(all_rows) + prompt_chars) * repeats,
    }


async def _run(rows, repeats: int, provider: str, out: Path, client=None) -> List[dict]:
    from services.intent_service import reminder_answer_check as check
    from services.intent_service.todo_handlers import REMINDER_TASK_ASK

    if client is None:
        from services.llm.clients import LLMClient

        client = LLMClient()
        client._config_service.get_default_provider = lambda user_id=None: provider  # type: ignore[method-assign]
    real_complete = client.complete
    last: dict = {}

    async def _complete(*args, **kwargs):
        last.clear()
        reply = await real_complete(*args, **kwargs)
        served = kwargs.get("served") or {}
        last.update(reply=reply, provider=served.get("provider"), model=served.get("model"))
        return reply

    client.complete = _complete  # type: ignore[method-assign]

    records: List[dict] = []
    with (out / "calls.jsonl").open("w", encoding="utf-8") as handle:
        for group, pairs in rows.items():
            for row_id, text in pairs:
                for repeat in range(1, repeats + 1):
                    last.clear()
                    started = time.monotonic()
                    reading = await check.read_reminder_answer(
                        REMINDER_TASK_ASK, text, llm_service=client, user_id=None
                    )
                    record = {
                        "group": group,
                        "row": row_id,
                        "repeat": repeat,
                        "label": reading.label,
                        "error_class": reading.error_class,
                        "latency_ms": int((time.monotonic() - started) * 1000),
                        "input_tokens": reading.input_tokens,
                        "output_tokens": reading.output_tokens,
                        "provider": last.get("provider"),
                        "model": last.get("model"),
                    }
                    if reading.label is None and "reply" in last:
                        record["reply_not_a_label"] = last["reply"]
                    records.append(record)
                    handle.write(json.dumps(record) + "\n")
                    handle.flush()
                    if reading.error_class in STOP_THE_RUN_ON:
                        raise RunStopped(
                            f"RUN STOPPED after {len(records)} call(s): {row_id} repeat "
                            f"{repeat} reported {reading.error_class}. Nothing further was "
                            "sent, and these rows are not a result."
                        )
    return records


def summarize(records: List[dict], repeats: int) -> str:
    from services.intent_service import reminder_answer_check as check

    def of(group: str) -> List[dict]:
        return [r for r in records if r["group"] == group]

    def by_row(group: str) -> Dict[str, List[Optional[str]]]:
        out: Dict[str, List[Optional[str]]] = {}
        for r in of(group):
            out.setdefault(r["row"], []).append(r["label"])
        return out

    lines = ["# Issue 2809: the reminder answer check, measured", ""]
    served = sorted({f"{r['provider']}:{r['model']}" for r in records if r["provider"]})
    lines += [
        f"- calls: {len(records)}; repeats per row: {repeats}; served by: {', '.join(served) or 'nothing'}"
    ]

    answers = by_row("answer")
    all_answer = [row for row, labels in answers.items() if set(labels) == {check.LABEL_ANSWER}]
    answer_calls = [r for r in of("answer") if r["label"] == check.LABEL_ANSWER]
    lines += [
        "",
        "## 2-A, answers read as ANSWER (bar: at least 95%)",
        f"- rows read as ANSWER on every repeat: {len(all_answer)} of {len(answers)}",
        f"- calls read as ANSWER: {len(answer_calls)} of {len(of('answer'))}",
        "- rows with any other reading (row id: its labels in order):",
    ]
    lines += [
        f"  - {row}: {labels}"
        for row, labels in sorted(answers.items())
        if set(labels) != {check.LABEL_ANSWER}
    ] or ["  - none"]

    for title, group in (
        ("2-B, commands read as ANSWER (bar: 0)", "command"),
        ("2-C, short non-answers read as ANSWER (bar: 0)", "non_answer"),
    ):
        wrong = [r for r in of(group) if r["label"] == check.LABEL_ANSWER]
        lines += ["", f"## {title}", f"- calls read as ANSWER: {len(wrong)} of {len(of(group))}"]
        lines += [f"  - {r['row']} repeat {r['repeat']}" for r in wrong]

    lines += ["", "## 2-D, grey rows (reported, not scored)"]
    lines += [f"- {row}: {labels}" for row, labels in sorted(by_row("grey").items())]

    not_labels = [r for r in records if r["label"] is None]
    share = (100.0 * len(not_labels) / len(records)) if records else 0.0
    lines += [
        "",
        "## 2-E, calls with no label (bar: at most 2%; over 5% is a NO-GO)",
        f"- {len(not_labels)} of {len(records)} ({share:.2f}%)",
    ]
    classes: Dict[str, int] = {}
    for r in not_labels:
        classes[r["error_class"] or "unknown"] = classes.get(r["error_class"] or "unknown", 0) + 1
    lines += [f"  - {name}: {n}" for name, n in sorted(classes.items())]

    both = [r for r in records if r["label"] == check.LABEL_BOTH]
    lines += ["", "## 2-F, BOTH (counted, not scored)", f"- {len(both)} of {len(records)} calls"]
    lines += [f"  - {r['row']} repeat {r['repeat']}" for r in both]

    times = [r["latency_ms"] for r in records]
    lines += ["", "## 2-G, time per call"]
    if times:
        lines += [
            f"- median {int(statistics.median(times))} ms; worst {max(times)} ms; "
            f"hard timeout {int(check.READ_TIMEOUT_SECONDS * 1000)} ms"
        ]
    tokens_in = sum(r["input_tokens"] or 0 for r in records)
    tokens_out = sum(r["output_tokens"] or 0 for r in records)
    lines += [
        "",
        "## Tokens, from the provider's own counts",
        f"- input {tokens_in}; output {tokens_out}",
    ]
    return "\n".join(lines) + "\n"


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--dry-run", action="store_true", help="count rows and calls; call no model")
    ap.add_argument("--provider", choices=("anthropic", "openai"), default=None)
    ap.add_argument("--repeats", type=int, default=6)
    ap.add_argument(
        "--groups",
        default=None,
        help="comma-separated groups to run (answer, command, non_answer, grey); default all. "
        "The ledger check before the full run uses --groups grey, the rows that are not scored.",
    )
    ap.add_argument("--out", type=Path, default=None, help="a scratch folder outside the repo")
    ap.add_argument("--max-usd", type=float, default=None)
    ap.add_argument("--approved-by", default=None)
    args = ap.parse_args()

    rows = load_rows()
    if args.groups:
        wanted = [g.strip() for g in args.groups.split(",") if g.strip()]
        unknown = [g for g in wanted if g not in rows]
        if unknown or not wanted:
            raise SystemExit(f"--groups: unknown group(s) {unknown}; known: {sorted(rows)}")
        rows = {group: pairs for group, pairs in rows.items() if group in wanted}
    plan = planned(rows, args.repeats)
    print("ROWS: " + ", ".join(f"{group} {len(pairs)}" for group, pairs in rows.items()))
    print("PLAN: " + json.dumps(plan))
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
        planned_calls=plan["calls"],
        require=True,
    ):
        records = asyncio.run(_run(rows, args.repeats, args.provider, out))
    summary = summarize(records, args.repeats)
    (out / "summary.md").write_text(summary, encoding="utf-8")
    print(summary)
    return 0


if __name__ == "__main__":
    sys.exit(main())
