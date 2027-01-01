#!/usr/bin/env python3
"""Issue 2937: replay recorded router arguments through the to-do create path.

Concept: docs/internal/architecture/current/intent-routing-stack.md (2937, a bare day
in the router's due slot).

CXO's bar for issue 2937 (``due-slot-bare-day-2937-ruling-and-bar-cxo-2026-12-31.md``)
is measured "on the router's recorded arguments plus the date step, no new model call",
on a build with and without the change. This script is that measurement. It makes NO
model call and writes nothing to a database: it reads the sample tables that
``scripts/inversion_router_control.py`` wrote (each sample's route and arguments), hands
every ``create_todo`` sample's arguments to the product's own create handler with the
store replaced by a recorder, and writes what would have been stored.

Two steps:

    # one arm: replay the reports on one tree (run it once per tree, the same minute)
    venv/bin/python scripts/due_slot_replay_2937.py --root <tree> --label main \\
        --report a.md --report b.md --out main.json
    # then compare the two arms against the expected title and day
    venv/bin/python scripts/due_slot_replay_2937.py --compare main.json candidate.json

``--root`` is the tree whose code is replayed, so one copy of this script measures both
builds. Expected titles and days come from CXO's committed sample (matched by the
sentence) and, for the sentences outside it, from ``EXTRA_EXPECTED`` below, which
restates her bar file.

LAYER: the create handler with the store replaced; the day is read on the run's clock
in the run's zone. It is not a served turn, and a day-first ask is confirmed with a
question before it is stored (issue 2797); this replays what the yes would store.
"""

from __future__ import annotations

import argparse
import asyncio
import json
import sys
import types
from collections import Counter, defaultdict
from datetime import date, datetime, timedelta
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple
from unittest.mock import AsyncMock, MagicMock, patch
from zoneinfo import ZoneInfo

RUN_ZONE = "America/Los_Angeles"
RUN_USER = "29370000-2937-4937-8937-000000002937"
SAMPLE = "docs/internal/architecture/current/router-choice-4-sample-cxo-2026-12-30.md"
WEEKDAYS = ("mon", "tue", "wed", "thu", "fri", "sat", "sun")

#: Sentences outside CXO's sample, with what her bar file says each should store:
#: (title, day spec). ``onafter:fri`` is the first Friday on or after the run day (her
#: ruling: a weekday said on that weekday is today); ``None`` is no date.
EXTRA_EXPECTED: Dict[str, Tuple[str, Optional[str]]] = {
    "by Friday, add a to-do to send the invoice": ("send the invoice", "onafter:fri"),
    "on Thursday add a to-do to water the fern": ("water the fern", "onafter:thu"),
    "add a to-do to call mom friday": ("call mom", "onafter:fri"),
    "add a todo: friday call mom": ("friday call mom", None),
    "add a to-do to plan the friday meeting": ("plan the friday meeting", None),
}


def _cells(line: str) -> List[str]:
    return [cell.strip() for cell in line.strip().strip("|").split("|")]


def parse_args_cell(cell: str) -> Dict[str, str]:
    """``due=friday; text=send the invoice`` as a dict. An empty cell is no arguments."""
    out: Dict[str, str] = {}
    for part in cell.split(";"):
        key, sep, value = part.strip().partition("=")
        if sep and key:
            out[key.strip()] = value.strip()
    return out


def read_report(path: Path) -> List[Dict[str, Any]]:
    """Every sample row of one control report: sentence, sample number, route, arguments."""
    samples: List[Dict[str, Any]] = []
    in_samples = False
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.startswith("## Samples"):
            in_samples = True
            continue
        if not in_samples or not line.startswith("|"):
            continue
        cells = _cells(line)
        if len(cells) < 5 or not cells[1].isdigit():
            continue
        samples.append(
            {
                "sentence": cells[0],
                "sample": int(cells[1]),
                "route": cells[2].strip("`"),
                "args": parse_args_cell(cells[4]),
                "report": path.name,
            }
        )
    if not samples:
        raise SystemExit(f"{path}: no sample rows found under '## Samples'")
    return samples


def expected_day(spec: Optional[str], today: date) -> Optional[date]:
    """CXO's day specs from the run's day. ``+N``; ``wd:fri`` the next such weekday AFTER
    the run day and ``dom:30`` the next 30th after it (her sample's own rule);
    ``onafter:fri`` the first such weekday on or after the run day; None for no date."""
    if spec is None:
        return None
    if spec.startswith("+") and spec[1:].isdigit():
        return today + timedelta(days=int(spec[1:]))
    kind, _, value = spec.partition(":")
    if kind in ("wd", "onafter") and value.lower() in WEEKDAYS:
        ahead = (WEEKDAYS.index(value.lower()) - today.weekday()) % 7
        return today + timedelta(days=ahead if kind == "onafter" else (ahead or 7))
    if kind == "dom" and value.isdigit():
        day = today
        for _ in range(62):
            day += timedelta(days=1)
            if day.day == int(value):
                return day
    raise SystemExit(f"a day reads {spec!r}, which is none of +N, wd:xxx, onafter:xxx, dom:N")


def sample_expectations(root: Path) -> Dict[str, Tuple[str, str, Optional[str]]]:
    """sentence -> (row id, expected title, day spec) for the dated rows of CXO's sample."""
    out: Dict[str, Tuple[str, str, Optional[str]]] = {}
    for line in (root / SAMPLE).read_text(encoding="utf-8").splitlines():
        cells = _cells(line) if line.startswith("|") else []
        if len(cells) >= 4 and cells[0][:1] == "d" and cells[0][1:].isdigit():
            spec = cells[3].strip("`").strip()
            out.setdefault(
                cells[1].strip("`").strip(),
                (cells[0], cells[2].strip("`").strip(), None if spec in ("", "none") else spec),
            )
    return out


async def replay(root: Path, samples: List[Dict[str, Any]], today: date) -> List[Dict[str, Any]]:
    """What the create handler on ``root`` would store for each ``create_todo`` sample."""
    sys.path.insert(0, str(root))
    import services.utils.user_timezone as tz_mod
    from services.domain.models import Intent
    from services.intent_service import temporal_utils, todo_no_title
    from services.intent_service.todo_handlers import TodoIntentHandlers
    from services.shared_types import IntentCategory

    handlers = TodoIntentHandlers.__new__(TodoIntentHandlers)
    stored: List[Dict[str, Any]] = []

    async def create_todo(user_id, text, priority="medium", **kwargs):
        stored.append({"text": text, **kwargs})
        return types.SimpleNamespace(
            id="not-written", text=text, priority=priority, completed=False
        )

    handlers.todo_service = MagicMock()
    handlers.todo_service.create_todo = AsyncMock(side_effect=create_todo)
    handlers._remember_created_todo = MagicMock()
    noon = datetime(today.year, today.month, today.day, 12, 0, tzinfo=ZoneInfo(RUN_ZONE))
    # Issue 2939 added one read of the person's projects after a plain create, for the
    # not-in-a-project sentence. The replay has no person and must open no database, so
    # on a tree that has that read it is answered with no projects.
    from services.intent_service import todo_project_attach

    no_projects = AsyncMock(return_value=[])
    note_read = (
        patch.object(todo_project_attach, "_projects_for_note", no_projects)
        if hasattr(todo_project_attach, "_projects_for_note")
        else patch.object(todo_project_attach, "_active_projects", no_projects)
    )

    results: List[Dict[str, Any]] = []
    with (
        patch.object(tz_mod, "get_user_timezone", AsyncMock(return_value=RUN_ZONE)),
        patch.object(temporal_utils, "_anchor_now", lambda user_timezone=None: noon),
        note_read,
    ):
        for sample in samples:
            row = {k: sample[k] for k in ("sentence", "sample", "route", "report")}
            row["due_argument"] = next(
                (
                    f"{key}={sample['args'][key]}"
                    for key in TodoIntentHandlers.ROUTER_TODO_DUE_KEYS
                    if key in sample["args"]
                ),
                None,
            )
            if sample["route"] != "create_todo":
                results.append({**row, "stored": None})
                continue
            intent = Intent(
                category=IntentCategory.EXECUTION,
                action="create_todo",
                original_message=sample["sentence"],
                confidence=0.9,
                context={
                    "original_message": sample["sentence"],
                    "inversion_args": dict(sample["args"]),
                },
            )
            if todo_no_title.router_gave_no_title(handlers, intent):
                results.append({**row, "stored": {"wrote": False}})
                continue
            stored.clear()
            await handlers.handle_create_todo(intent, "replay-2937", RUN_USER)
            if len(stored) != 1:
                results.append({**row, "stored": {"wrote": bool(stored), "writes": len(stored)}})
                continue
            due = stored[0].get("due_date")
            results.append(
                {
                    **row,
                    "stored": {
                        "wrote": True,
                        "title": stored[0]["text"],
                        "day": due.date().isoformat() if due else None,
                    },
                }
            )
    return results


def _words(text: str) -> List[str]:
    return [w.strip(".,!?;:\"'").lower() for w in (text or "").split() if w.strip(".,!?;:\"'")]


def compare(base: Dict[str, Any], cand: Dict[str, Any], root: Path) -> str:
    """The two arms against the expected title and day, by CXO's five bar rows."""
    today = date.fromisoformat(base["today"])
    if cand["today"] != base["today"]:
        raise SystemExit("the two arms were replayed on different days")
    from_sample = sample_expectations(root)

    def expect(sentence: str) -> Tuple[str, Optional[str], Optional[date]]:
        if sentence in from_sample:
            row_id, title, spec = from_sample[sentence]
            return row_id, title, expected_day(spec, today)
        if sentence in EXTRA_EXPECTED:
            title, spec = EXTRA_EXPECTED[sentence]
            return "extra", title, expected_day(spec, today)
        return "?", None, None

    by: Dict[str, Dict[str, List[Dict[str, Any]]]] = defaultdict(lambda: {"base": [], "cand": []})
    for arm, data in (("base", base), ("cand", cand)):
        for r in data["results"]:
            by[r["sentence"]][arm].append(r)

    def right(r: Dict[str, Any], title: Optional[str], day: Optional[date]) -> bool:
        s = r.get("stored") or {}
        return bool(
            s.get("wrote")
            and title is not None
            and s.get("title") == title
            and s.get("day") == (day.isoformat() if day else None)
        )

    lines = [
        "# 2937 replay: recorded router arguments through the create path, no model call",
        "",
        f"Run day {today.isoformat()} ({WEEKDAYS[today.weekday()]}), zone {RUN_ZONE}. "
        f"Arms: `{base['label']}` and `{cand['label']}`. Samples replayed: "
        f"{len(base['results'])} and {len(cand['results'])}.",
        "",
        "| row | sentence | samples | to-do samples | due argument (count) "
        f"| right on `{base['label']}` | right on `{cand['label']}` | wrong day, cand "
        "| a word lost, cand |",
        "|---|---|---|---|---|---|---|---|---|",
    ]
    totals = Counter()
    row_right = {"base": [], "cand": []}
    moved: List[str] = []
    for sentence in sorted(by, key=lambda s: (expect(s)[0], s)):
        row_id, title, day = expect(sentence)
        b, c = by[sentence]["base"], by[sentence]["cand"]
        todo_c = [r for r in c if r["route"] == "create_todo"]
        dues = Counter(r["due_argument"] or "none" for r in todo_c)
        rb = sum(right(r, title, day) for r in b)
        rc = sum(right(r, title, day) for r in c)
        wrong_day = 0
        lost = 0
        base_by_n = {(r["report"], r["sample"]): r for r in b}
        for r in todo_c:
            s = r.get("stored") or {}
            if s.get("day") and s["day"] != (day.isoformat() if day else None):
                wrong_day += 1
            twin = (base_by_n.get((r["report"], r["sample"])) or {}).get("stored") or {}
            if s.get("wrote") and twin.get("wrote") and twin.get("title") != s.get("title"):
                due_words = set(_words((r["due_argument"] or "=").split("=", 1)[1]))
                gone = set(_words(twin["title"])) - set(_words(s["title"]))
                if gone - due_words:
                    lost += 1
            if json.dumps(s, sort_keys=True) != json.dumps(twin, sort_keys=True):
                totals["samples_changed"] += 1
        totals["wrong_day"] += wrong_day
        totals["lost"] += lost
        totals["samples"] += len(c)
        if row_id.startswith("d"):
            row_right["base"].append((row_id, bool(b) and rb == len(b)))
            row_right["cand"].append((row_id, bool(c) and rc == len(c)))
        changed = any(
            json.dumps((r.get("stored") or {}), sort_keys=True)
            != json.dumps(
                ((base_by_n.get((r["report"], r["sample"])) or {}).get("stored") or {}),
                sort_keys=True,
            )
            for r in todo_c
        )
        if changed:
            moved.append(row_id if row_id != "extra" else sentence)
        lines.append(
            f"| {row_id} | {sentence} | {len(c)} | {len(todo_c)} | "
            + ", ".join(f"`{k}` {v}" for k, v in dues.most_common())
            + f" | {rb} of {len(b)} | {rc} of {len(c)} | {wrong_day} | {lost} |"
        )

    def count(arm: str) -> str:
        rows = row_right[arm]
        return f"{sum(ok for _, ok in rows)} of {len(rows)}"

    gained = sorted(
        rid
        for (rid, ok_c), (_, ok_b) in zip(row_right["cand"], row_right["base"])
        if ok_c and not ok_b
    )
    dropped = sorted(
        rid
        for (rid, ok_c), (_, ok_b) in zip(row_right["cand"], row_right["base"])
        if ok_b and not ok_c
    )
    lines += [
        "",
        "## Against the bar (the reading is CXO's)",
        "",
        f"1. Wrong days stored on `{cand['label']}`: {totals['wrong_day']} of "
        f"{totals['samples']} samples (bar: 0).",
        f"2. Dated rows of the sample right on every sample: `{base['label']}` "
        f"{count('base')}; `{cand['label']}` {count('cand')}. Gained: "
        f"{', '.join(gained) or 'none'}. No longer right: {', '.join(dropped) or 'none'}.",
        f"3. Sentences where any sample stores something different on `{cand['label']}`: "
        f"{', '.join(moved) or 'none'} (the neighbours must not be among them, except "
        "the one CXO's decision names).",
        f"4. Samples where a word other than the due phrase left the title: {totals['lost']} "
        "(bar: 0).",
        f"5. Both arms replayed the same samples on the same day: "
        f"{'yes' if len(base['results']) == len(cand['results']) else 'NO'}.",
    ]
    return "\n".join(lines) + "\n"


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--root", type=Path, default=Path(__file__).resolve().parent.parent)
    ap.add_argument("--label", default="arm")
    ap.add_argument("--report", type=Path, action="append", default=[])
    ap.add_argument("--out", type=Path, default=None)
    ap.add_argument("--today", default=None, help="YYYY-MM-DD; default the run zone's today")
    ap.add_argument("--compare", nargs=2, metavar=("BASE.json", "CANDIDATE.json"))
    args = ap.parse_args()
    root = args.root.resolve()
    if args.compare:
        base, cand = (json.loads(Path(p).read_text(encoding="utf-8")) for p in args.compare)
        print(compare(base, cand, root), end="")
        return 0
    if not args.report or args.out is None:
        raise SystemExit("a replay needs --report (one or more) and --out")
    today = (
        date.fromisoformat(args.today) if args.today else datetime.now(ZoneInfo(RUN_ZONE)).date()
    )
    samples = [s for path in args.report for s in read_report(path)]
    results = asyncio.run(replay(root, samples, today))
    args.out.write_text(
        json.dumps(
            {"label": args.label, "root": str(root), "today": today.isoformat(), "results": results}
        ),
        encoding="utf-8",
    )
    todo = sum(1 for r in results if r["route"] == "create_todo")
    print(
        f"REPLAY {args.label}: {len(results)} samples from {len(args.report)} report(s); "
        f"{todo} chose the to-do create; no model call"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
