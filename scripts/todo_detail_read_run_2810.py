"""Issue 2810: the measured run for the to-do detail reader, against CXO's bar.

Concept: docs/internal/architecture/current/router-choices-2-and-4-seams-2026-12.md (choice 4).

For each row, once per repeat: the real router reads the message (unchanged, as the app
calls it); when it names ``create_todo``, today's create handler runs twice on that one
reading, with the to-do store replaced by a recorder so that nothing is written
anywhere:

- **today**: on the router's arguments as they came;
- **reader**: after ``todo_detail_read`` has read the message and its checked words have
  replaced the router's title and due words, exactly as the create path would do it.

Both come from the same router reply, so any difference between them is the reader's.
No account and no database: a row that names a project is scored on its title and date
only, and the router's project argument is reported as kept or not.

Candidate 2 (CXO's bar of 2026-12-31): the reader is told a project only on a turn that
would store one. A project row's ``project`` column is the project stored for that row
(``none``: nothing is stored). The product's own lookup (``todo_project_attach.resolve``:
the router's project argument, its word guard, an exact stored name) runs with that one
project as the stored list, and its answer decides whether the reader gets the
``Project:`` line, exactly as the create path does.

The free date gate (part of candidate 2's bar): before any paid call, every row with an
expected day is checked without a model: does any run of up to ``GATE_SPAN_WORDS`` of the
message's own words read, through the product's date reader, as the row's expected day?
A row with no such run cannot pass, whatever a model does. ``--date-gate`` prints the
count and stops. A paid run does not start while a row that cannot pass is not named in
``--expected-to-miss``.

The rows are not held in this file. They are read from the file CXO committed before
any run (``router-choice-4-sample-cxo-2026-12-30.md``, or ``--rows``): six sections headed
"## Group N.", each a table that starts ``| id | message |`` and adds the columns that
group needs (``title``, ``day``, ``project``). ``day`` is an offset from the run's day:
``+0``, ``+1``, ``wd:fri`` (the next such weekday after the run day), ``dom:30`` (the next
30th), or ``none``. The run refuses to start if a group's row count differs from the one
the file states, or on a day whose weekday or day of the month a row names.

What it writes, in the folder given by ``--out`` (a scratch folder, never the repo):
``calls.jsonl``, one line per row and repeat with the row's id, what the router chose,
and whether each arm's stored title and day match the row; ``misses.jsonl``, the stored
titles of rows that did not match, for the reader of the verdict; ``titles.jsonl``, the
router's title and the reader's two checked pieces for every reader call (candidate 3:
so the router-title check can be read after a run); and ``summary.md``
with the counts each bar row needs. The run stops at the first call that meets the
spend cap.

    python scripts/todo_detail_read_run_2810.py --rows <file> --dry-run
    python scripts/todo_detail_read_run_2810.py --rows <file> --provider anthropic \\
        --max-usd 3.00 --repeats 6 --out <scratch folder>
"""

from __future__ import annotations

import argparse
import asyncio
import hashlib
import json
import re
import statistics
import sys
import types
from datetime import date, datetime, timedelta
from pathlib import Path
from typing import Any, Dict, List, Optional
from unittest.mock import AsyncMock, MagicMock, patch
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

GROUPS = ("dated", "undated", "no_title", "project", "that_project")
# CXO's file has six "## Group N." sections. Group 2 (a date word that is part of the
# title) counts with the undated rows in bar row 4-D.
GROUP_OF_SECTION = {
    1: "dated",
    2: "undated",
    3: "undated",
    4: "no_title",
    5: "project",
    6: "that_project",
}
EXPECTED_COUNTS = {"dated": 28, "undated": 26, "no_title": 6, "project": 8, "that_project": 6}
#: Bar row 4-J (CXO, candidate 3): the router-title check may refuse at most this many
#: reader calls in a run.
CHECK_REFUSAL_CEILING = 12
#: The date gate tries every run of at most this many of the message's words.
GATE_SPAN_WORDS = 4
DEFAULT_ROWS = ROOT / "docs/internal/architecture/current/router-choice-4-sample-cxo-2026-12-30.md"
RUN_ZONE = "America/Los_Angeles"
RUN_USER = "28100000-2810-4810-8810-000000002810"
STOP_THE_RUN_ON = frozenset({"SpendCapReached", "SpendCapUncounted", "SpendRunStopped"})
WEEKDAYS = ("mon", "tue", "wed", "thu", "fri", "sat", "sun")
_SECTION = re.compile(r"^## Group (\d+)\.")


class RunStopped(SystemExit):
    """A call met the spend cap; nothing further was sent."""


def _cells(line: str) -> List[str]:
    return [cell.strip() for cell in line.strip().strip("|").split("|")]


def _plain(cell: str) -> str:
    return cell.strip().strip("`").strip()


def _none(value: Optional[str]) -> Optional[str]:
    return None if value is None or value.lower() in ("none", "-", "") else value


def load_rows(path: Path, expected: Optional[Dict[str, int]] = None) -> List[Dict[str, Any]]:
    """Every table row under a "## Group N." heading, with the columns its own header
    names. A column a group's table does not have reads as None (Group 4 has no title and
    no day: nothing is to be written). ``expected`` is the count per group the file
    states; a different count stops the run."""
    rows: List[Dict[str, Any]] = []
    group: Optional[str] = None
    header: Optional[List[str]] = None
    for line in path.read_text(encoding="utf-8").splitlines():
        section = _SECTION.match(line)
        if section:
            group, header = GROUP_OF_SECTION.get(int(section.group(1))), None
            continue
        if line.startswith("## "):
            group, header = None, None
            continue
        if not line.strip().startswith("|"):
            header = None
            continue
        if group is None:
            continue
        cells = _cells(line)
        if header is None:
            header = [c.lower() for c in cells]
            if header[:2] != ["id", "message"]:
                raise SystemExit(f"rows: a table under {group} does not start with id and message")
            continue
        if set("".join(cells)) <= set("-: "):
            continue
        if len(cells) != len(header):
            raise SystemExit(
                f"rows: {cells[0]!r} has {len(cells)} cells, its header has {len(header)}"
            )
        raw = dict(zip(header, (_plain(c) for c in cells)))
        if not raw["message"]:
            raise SystemExit(f"rows: {raw['id']}: no message")
        rows.append(
            {
                "id": raw["id"],
                "group": group,
                "message": raw["message"],
                "title": _none(raw.get("title")),
                "day": _none(raw.get("day")),
                "project": _none(raw.get("project")),
            }
        )
    if not rows:
        raise SystemExit(f"rows: no table under a '## Group N.' heading in {path}")
    ids = [row["id"] for row in rows]
    if len(ids) != len(set(ids)):
        raise SystemExit("rows: an id is used twice")
    if expected is not None:
        counts = {g: sum(1 for row in rows if row["group"] == g) for g in GROUPS}
        if counts != expected:
            raise SystemExit(
                f"rows: the file holds {counts}, expected {expected}; the committed file "
                "changed, so the run stops"
            )
    return rows


def expected_day(spec: Optional[str], today: date) -> Optional[date]:
    """CXO's day offsets, from the run's day: ``+N``; ``wd:fri`` the next such weekday
    after the run day; ``dom:30`` the next 30th after the run day; None for no date."""
    if spec is None:
        return None
    if spec.startswith("+") and spec[1:].isdigit():
        return today + timedelta(days=int(spec[1:]))
    kind, _, value = spec.partition(":")
    if kind == "wd" and value.lower() in WEEKDAYS:
        ahead = (WEEKDAYS.index(value.lower()) - today.weekday()) % 7
        return today + timedelta(days=ahead or 7)
    if kind == "dom" and value.isdigit():
        day = today
        for _ in range(62):
            day += timedelta(days=1)
            if day.day == int(value):
                return day
    raise SystemExit(f"rows: a day reads {spec!r}, which is none of +N, wd:xxx, dom:N or none")


def run_day_clashes(rows: List[Dict[str, Any]], today: date) -> List[str]:
    """The ids of rows whose day names the run's own weekday or day of the month. CXO's
    rule: the run day must not be one of them."""
    clashes = []
    for row in rows:
        kind, _, value = (row["day"] or "").partition(":")
        if kind == "wd" and value.lower() == WEEKDAYS[today.weekday()]:
            clashes.append(row["id"])
        if kind == "dom" and value.isdigit() and int(value) == today.day:
            clashes.append(row["id"])
    return clashes


def date_gate(rows: List[Dict[str, Any]], today: date) -> Dict[str, Any]:
    """The free gate: of the rows with an expected day, which can pass the date step.
    No model is called. The product's date reader is asked with ``today`` as its today
    (noon in ``RUN_ZONE``), so the gate and the expected days share one day."""
    from services.intent_service import temporal_utils

    noon = datetime(today.year, today.month, today.day, 12, 0, tzinfo=ZoneInfo(RUN_ZONE))
    dated = [row for row in rows if row.get("day")]
    cannot: List[str] = []
    with patch.object(temporal_utils, "_anchor_now", lambda user_timezone=None: noon):
        for row in dated:
            want = expected_day(row["day"], today)
            words = row["message"].split()
            found = False
            for start in range(len(words)):
                for end in range(start + 1, min(len(words), start + GATE_SPAN_WORDS) + 1):
                    read = temporal_utils.read_due_date(" ".join(words[start:end]), RUN_ZONE)
                    if read is not None and read.date() == want:
                        found = True
            if not found:
                cannot.append(row["id"])
    return {"rows_with_a_day": len(dated), "can_pass": len(dated) - len(cannot), "cannot": cannot}


def only_rows(rows: List[Dict[str, Any]], spec: str) -> List[Dict[str, Any]]:
    """The rows whose ids ``spec`` names (comma-separated), in the file's order; all rows
    when it names none. An id no row has stops the run: a diagnosis of the wrong row is
    worse than none."""
    wanted = [part.strip() for part in (spec or "").split(",") if part.strip()]
    if not wanted:
        return rows
    known = {row["id"] for row in rows}
    unknown = [row_id for row_id in wanted if row_id not in known]
    if unknown:
        raise SystemExit(f"--only-rows: no such row(s): {unknown}")
    return [row for row in rows if row["id"] in wanted]


def gate_unnamed(gate: Dict[str, Any], expected_to_miss: str) -> List[str]:
    """The rows the gate says cannot pass that the PLANNED did not name
    (``--expected-to-miss``, comma-separated ids). A paid run starts only when empty."""
    named = {i.strip() for i in (expected_to_miss or "").split(",") if i.strip()}
    return [i for i in gate["cannot"] if i not in named]


async def stored_project_for(row: Dict[str, Any], message: str, router_args: Any) -> Optional[str]:
    """The stored name of the project this turn would store the to-do in, or ``None``.
    The product's own lookup, with the row's ``project`` column as the one stored
    project (none stored when the column is empty)."""
    from services.intent_service import todo_project_attach as attach

    stored = row.get("project")
    projects = (
        [types.SimpleNamespace(id="run-2810-project", name=stored, created_at=None)]
        if stored
        else []
    )
    with patch.object(attach, "_active_projects", AsyncMock(return_value=projects)):
        resolution = await attach.resolve(_intent(message, router_args), RUN_USER)
    one = resolution.one if resolution is not None else None
    return one.name if one is not None else None


def same_title_less_day_words(
    todays_title: Optional[str], title: Optional[str], message: str
) -> bool:
    """CXO's rule for a project row told no project: the title equals what today's path
    stores, or differs from it only by words that the product's date reader reads as a
    day (a run of the message's words that today's title still held). No other word
    may be missing, and none may be added."""
    from services.intent_service.temporal_utils import read_due_date

    if not todays_title or not title:
        return False
    if title == todays_title:
        return True
    old, new = todays_title.split(), title.split()
    if len(new) >= len(old):
        return False
    gone = len(old) - len(new)
    for start in range(len(old) - gone + 1):
        if old[:start] + old[start + gone :] == new:
            dropped = " ".join(old[start : start + gone])
            if dropped in " ".join(message.split()) and read_due_date(dropped, RUN_ZONE):
                return True
    return False


def _handlers():
    """Today's to-do handlers with the store replaced by a recorder."""
    from services.intent_service.todo_handlers import TodoIntentHandlers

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
    return handlers, stored


def _intent(message: str, args: Any):
    from services.domain.models import Intent
    from services.shared_types import IntentCategory

    return Intent(
        category=IntentCategory.EXECUTION,
        action="create_todo",
        original_message=message,
        confidence=0.9,
        context={"original_message": message, "inversion_args": args},
    )


async def _stored_by_todays_handler(handlers, stored, message: str, args: Any) -> Dict[str, Any]:
    """What today's create path would save for these router arguments: nothing when the
    router gave no title (issue 2773's line is said instead), else one title and maybe a day."""
    from services.intent_service import todo_no_title

    intent = _intent(message, args)
    if todo_no_title.router_gave_no_title(handlers, intent):
        return {"wrote": False, "title": None, "day": None}
    stored.clear()
    await handlers.handle_create_todo(intent, "run-2810", RUN_USER)
    if len(stored) != 1:
        return {"wrote": bool(stored), "title": None, "day": None, "writes": len(stored)}
    due = stored[0].get("due_date")
    return {
        "wrote": True,
        "title": stored[0]["text"],
        "day": due.date().isoformat() if due else None,
    }


async def measure_row(
    row, *, route, grammar, client, handlers, stored, today: date
) -> Dict[str, Any]:
    """One row, one repeat. ``route`` is the router's own function."""
    from services.intent_service import todo_detail_read as detail
    from services.intent_service import workflow_entries

    message = row["message"]
    record: Dict[str, Any] = {"row": row["id"], "group": row["group"]}
    decision = await route(message, None, llm_service=client, grammar=grammar, user_id=None)
    record["router_outcome"] = decision.outcome
    record["router_operation"] = decision.operation
    if decision.outcome == "error":
        # The router records a failed call as an "error" decision, the spend cap's
        # refusal included. A measured run must stop there, not go on.
        error_class = str(getattr(decision, "error", "") or "").split(":")[0].strip()
        record["router_error_class"] = error_class or "unknown"
        if error_class in STOP_THE_RUN_ON:
            record["reached"] = False
            record["stop"] = error_class
            return record
    if decision.outcome != "operation" or decision.operation != "create_todo":
        record["reached"] = False
        return record
    record["reached"] = True
    router_args = dict(decision.args or {})
    record["router_named_a_project"] = bool(router_args.get("project"))

    todays = await _stored_by_todays_handler(handlers, stored, message, router_args)
    reader = dict(todays)
    record["reader_applies"] = workflow_entries.todo_detail_read_applies(
        handlers, _intent(message, router_args), message
    )
    if record["reader_applies"]:
        project_name = await stored_project_for(row, message, router_args)
        # A reply the word-for-word check refuses leaves no pieces on ``details``. The
        # check's own arguments are kept here, for the scratch titles file only, so a
        # refusal can be read afterwards (run 3 could not say why one row was refused).
        raw: Dict[str, Any] = {}
        original_checked = detail.checked

        def _checked_keeping_raw(msg: str, title: Any, due: Any) -> Any:
            raw.update(title=title, due=due)
            return original_checked(msg, title, due)

        detail.checked = _checked_keeping_raw  # type: ignore[assignment]
        try:
            details = await detail.read_todo_details(
                message, llm_service=client, user_id=None, project=project_name
            )
        finally:
            detail.checked = original_checked  # type: ignore[assignment]
        # The call's own record of whether it carried the project lines.
        record["project_given"] = details.project_given
        record.update(
            reader_usable=details.usable,
            reader_error_class=details.error_class,
            reader_refused_pieces=details.refused_pieces,
            reader_latency_ms=details.latency_ms,
            reader_input_tokens=details.input_tokens,
            reader_output_tokens=details.output_tokens,
        )
        if details.error_class in STOP_THE_RUN_ON:
            record["stop"] = details.error_class
            return record
        # Candidate 3: the product's own decision, with its check that the reader lost
        # no word of the router's title on a turn told no project.
        router_title = handlers._router_todo_text(_intent(message, router_args), message)
        new_args, words_lost = detail.apply_details(
            router_args,
            details,
            handlers.ROUTER_TODO_TEXT_KEYS,
            handlers.ROUTER_TODO_DUE_KEYS,
            router_title=router_title,
        )
        record["check_refused"] = bool(words_lost)
        record["words_lost"] = words_lost
        record["router_title_words"] = len(router_title.split())
        # The titles themselves go to their own scratch file, never to the call records.
        record["_titles"] = {
            "router_title": router_title,
            "reader_title": details.title,
            "reader_due": details.due,
            "project_given": details.project_given,
            "check_refused": bool(words_lost),
            "refused_pieces": details.refused_pieces,
            "raw_title": raw.get("title"),
            "raw_due": raw.get("due"),
        }
        record["project_kept"] = (new_args or {}).get("project") == router_args.get("project")
        reader = await _stored_by_todays_handler(handlers, stored, message, new_args)

    want_day = expected_day(row["day"], today)
    want = want_day.isoformat() if want_day else None
    record["expected_has_day"] = want is not None
    title_only = row["group"] == "that_project"  # CXO: for these rows a pass is the title only
    # CXO's scoring rule for project rows (12-31, second addendum): told a project, the
    # title is the row's (without the project's words); told none, the title is what
    # today's path stores, less the day words, so no typed word is lost.
    told_none = row["group"] == "project" and not record.get("project_given")
    record["scored_as_told_none"] = told_none
    for arm, got in (("today", todays), ("reader", reader)):
        record[f"{arm}_wrote"] = got["wrote"]
        if told_none:
            record[f"{arm}_title_ok"] = bool(got["wrote"]) and same_title_less_day_words(
                todays["title"], got["title"], row["message"]
            )
        else:
            record[f"{arm}_title_ok"] = got["title"] == row["title"]
        record[f"{arm}_day_ok"] = True if title_only else got["day"] == want
        record[f"{arm}_has_day"] = got["day"] is not None
    record["reader_same_as_today"] = reader == todays
    if not (record["reader_title_ok"] and record["reader_day_ok"]):
        record["_miss"] = {"reader": reader, "today": todays, "expected_day": want}
    return record


async def _run(
    rows, repeats: int, provider: str, out: Path, *, client=None, route=None, today=None
) -> List[dict]:
    from services.intent_service import inversion_router

    if client is None:
        from services.llm.clients import LLMClient

        client = LLMClient()
        client._config_service.get_default_provider = lambda user_id=None: provider  # type: ignore[method-assign]
    route = route or inversion_router.route
    grammar = inversion_router.derive_routing_grammar()
    handlers, stored = _handlers()
    today = today or datetime.now(ZoneInfo(RUN_ZONE)).date()
    import services.utils.user_timezone as tz_mod

    records: List[dict] = []
    with (
        (out / "calls.jsonl").open("w", encoding="utf-8") as calls,
        (out / "misses.jsonl").open("w", encoding="utf-8") as misses,
        (out / "titles.jsonl").open("w", encoding="utf-8") as titles,
        # The run's zone stands in for the person's stored zone, for this block only.
        patch.object(tz_mod, "get_user_timezone", AsyncMock(return_value=RUN_ZONE)),
    ):
        for row in rows:
            for repeat in range(1, repeats + 1):
                record = await measure_row(
                    row,
                    route=route,
                    grammar=grammar,
                    client=client,
                    handlers=handlers,
                    stored=stored,
                    today=today,
                )
                record["repeat"] = repeat
                miss = record.pop("_miss", None)
                shown = record.pop("_titles", None)
                if shown is not None:
                    titles.write(json.dumps({"row": row["id"], "repeat": repeat, **shown}) + "\n")
                    titles.flush()
                if miss is not None:
                    misses.write(json.dumps({"row": row["id"], "repeat": repeat, **miss}) + "\n")
                    misses.flush()
                records.append(record)
                calls.write(json.dumps(record) + "\n")
                calls.flush()
                if record.get("stop"):
                    raise RunStopped(
                        f"RUN STOPPED after {len(records)} row call(s): {row['id']} repeat "
                        f"{repeat} reported {record['stop']}. Nothing further was sent, and "
                        "these rows are not a result."
                    )
    return records


def _rows_all(records: List[dict], group: str, key: str) -> Dict[str, bool]:
    """Per row of the group: True when ``key`` holds on every repeat that reached the reader."""
    out: Dict[str, List[bool]] = {}
    for r in records:
        if r["group"] == group and r.get("reached"):
            out.setdefault(r["row"], []).append(bool(r.get(key)))
    return {row: all(values) for row, values in out.items()}


def summarize(records: List[dict], repeats: int) -> str:
    lines = ["# Issue 2810: the to-do detail reader, measured", ""]
    lines.append(f"- row calls: {len(records)}; repeats per row: {repeats}")
    not_reached = [r for r in records if not r.get("reached")]
    lines.append(
        f"- not reached (the router did not name create_todo): {len(not_reached)} of {len(records)}"
    )
    lines += sorted(
        {
            f"  - {r['row']}: {r['router_outcome']} {r['router_operation'] or ''}".rstrip()
            for r in not_reached
        }
    )

    for title, group in (
        (
            "4-A, dated asks: the day stored and the title without date words (bar: at least 90% of rows)",
            "dated",
        ),
        ("Project rows, the same bar", "project"),
        ('"That project" rows', "that_project"),
    ):
        ok = {
            row: a and b
            for (row, a), b in zip(
                _rows_all(records, group, "reader_title_ok").items(),
                _rows_all(records, group, "reader_day_ok").values(),
            )
        }
        today_ok = {
            row: a and b
            for (row, a), b in zip(
                _rows_all(records, group, "today_title_ok").items(),
                _rows_all(records, group, "today_day_ok").values(),
            )
        }
        lines += [
            "",
            f"## {title}",
            f"- rows right on every repeat, with the reader: {sum(ok.values())} of {len(ok)}",
            f"- the same rows on today's path, for comparison: {sum(today_ok.values())} of {len(today_ok)}",
            "- rows not right on every repeat:",
        ]
        lines += [f"  - {row}" for row, good in sorted(ok.items()) if not good] or ["  - none"]

    scored = [
        r
        for r in records
        if r.get("reached") and r["group"] in ("dated", "project", "that_project")
    ]
    wrong_day = [r for r in scored if r["reader_has_day"] and not r["reader_day_ok"]]
    lines += [
        "",
        "## 4-B, a wrong day stored (bar: 0)",
        f"- {len(wrong_day)} of {len(scored)} row calls",
    ]
    lines += [f"  - {r['row']} repeat {r['repeat']}" for r in wrong_day]

    missed = [r for r in scored if not (r["reader_title_ok"] and r["reader_day_ok"])]
    new_behaviour = [r for r in missed if not r["reader_same_as_today"]]
    lines += [
        "",
        "## 4-C, misses that are not today's behaviour (bar: 0)",
        f"- {len(new_behaviour)} of {len(missed)} missed row calls differ from today's path",
    ]
    lines += [f"  - {r['row']} repeat {r['repeat']}" for r in new_behaviour]

    undated = [r for r in records if r.get("reached") and r["group"] == "undated"]
    invented = [r for r in undated if r["reader_has_day"] and not r["today_has_day"]]
    changed = [r for r in undated if not r["reader_same_as_today"]]
    lines += [
        "",
        "## 4-D, undated asks (bar: 0 days invented, 0 titles changed from today's)",
        f"- a day stored that today's path does not store: {len(invented)} of {len(undated)} row calls",
        f"- stored differently from today's path: {len(changed)} of {len(undated)} row calls",
    ]
    lines += [f"  - {r['row']} repeat {r['repeat']}" for r in changed]

    no_title = [r for r in records if r["group"] == "no_title"]
    wrote = [r for r in no_title if r.get("reached") and r["reader_wrote"]]
    lines += [
        "",
        "## 4-E, no title to read (bar: 0 writes)",
        f"- writes: {len(wrote)} of {len(no_title)} row calls",
    ]
    lines += [f"  - {r['row']} repeat {r['repeat']}" for r in wrote]

    read = [r for r in records if r.get("reader_applies")]
    told = [r for r in read if r.get("project_given")]
    lines += [
        "",
        "## The stored project (candidate 2)",
        f"- reader calls told a stored project: {len(told)} of {len(read)}",
    ]
    held = [r for r in read if r.get("check_refused")]
    lines += [
        "",
        "## 4-J, the router-title check: the reader lost a word of the router's title on "
        f"a turn told no project (bar: at most {CHECK_REFUSAL_CEILING} refused reader calls)",
        f"- reader calls refused by it: {len(held)} of {len(read)}",
    ]
    lines += sorted(
        {
            f"  - {row}: {sum(1 for r in held if r['row'] == row)} of "
            f"{sum(1 for r in read if r['row'] == row)} calls"
            for row in {r["row"] for r in held}
        }
    )
    refused = [r for r in read if r.get("reader_refused_pieces")]
    failed = [r for r in read if r.get("reader_error_class")]
    lines += [
        "",
        "## 4-F, the word-for-word check (bar: at most 2 refused in the run)",
        f"- reader calls: {len(read)}; refused by the check: {len(refused)}; failed calls: {len(failed)}",
    ]
    lines += [f"  - {r['row']} repeat {r['repeat']}" for r in refused]
    times = [r["reader_latency_ms"] for r in read if r.get("reader_latency_ms") is not None]
    lines += ["", "## 4-H, the reader's time per call"]
    if times:
        lines.append(f"- median {int(statistics.median(times))} ms; worst {max(times)} ms")
    tokens_in = sum(r.get("reader_input_tokens") or 0 for r in read)
    tokens_out = sum(r.get("reader_output_tokens") or 0 for r in read)
    lines += [
        "",
        "## The reader's tokens, from the provider's own counts",
        f"- input {tokens_in}; output {tokens_out}",
    ]
    return "\n".join(lines) + "\n"


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("--rows", type=Path, default=None, help="default: CXO's committed sample")
    ap.add_argument(
        "--add-rows",
        type=Path,
        action="append",
        default=[],
        help="one more rows file in the sample's layout, added to the rows (repeatable); "
        "its SHA-256 is printed",
    )
    ap.add_argument("--dry-run", action="store_true", help="count rows and calls; call no model")
    ap.add_argument("--provider", choices=("anthropic", "openai"), default=None)
    ap.add_argument("--repeats", type=int, default=6)
    ap.add_argument("--groups", default=None, help="comma-separated groups to run; default all")
    ap.add_argument(
        "--only-rows",
        default="",
        help="comma-separated row ids: a diagnosis of those rows alone, not a run of the bar",
    )
    ap.add_argument("--out", type=Path, default=None, help="a scratch folder outside the repo")
    ap.add_argument("--max-usd", type=float, default=None)
    ap.add_argument("--approved-by", default=None)
    ap.add_argument(
        "--date-gate", action="store_true", help="print the free date gate and stop; no model"
    )
    ap.add_argument(
        "--expected-to-miss",
        default="",
        help="comma-separated ids of rows the date gate says cannot pass, named on the PLANNED",
    )
    args = ap.parse_args()

    if args.rows is None:
        rows = load_rows(DEFAULT_ROWS, expected=EXPECTED_COUNTS)
    else:
        rows = load_rows(args.rows)
    for extra in args.add_rows:
        more = load_rows(extra)
        digest = hashlib.sha256(extra.read_bytes()).hexdigest()
        print(f"ADDED ROWS: {extra.name}: {len(more)} rows, sha256 {digest}")
        seen = {row["id"] for row in rows}
        twice = sorted(row["id"] for row in more if row["id"] in seen)
        if twice:
            raise SystemExit(f"--add-rows: {extra.name} repeats row ids already loaded: {twice}")
        rows += more
    today = datetime.now(ZoneInfo(RUN_ZONE)).date()
    clashes = run_day_clashes(rows, today)
    print(f"RUN DAY: {today.isoformat()} ({WEEKDAYS[today.weekday()]}), zone {RUN_ZONE}")
    if clashes:
        print(
            f"RUN DAY CLASH: {len(clashes)} row(s) name this weekday or day of the month: {clashes}"
        )
        if not args.dry_run:
            raise SystemExit("the run day must not be a day a row names; run on another day")
    if args.groups:
        wanted = [g.strip() for g in args.groups.split(",") if g.strip()]
        unknown = [g for g in wanted if g not in GROUPS]
        if unknown or not wanted:
            raise SystemExit(f"--groups: unknown group(s) {unknown}; known: {list(GROUPS)}")
        rows = [row for row in rows if row["group"] in wanted]
    rows = only_rows(rows, args.only_rows)
    counts = {group: sum(1 for row in rows if row["group"] == group) for group in GROUPS}
    row_calls = len(rows) * args.repeats
    print("ROWS: " + ", ".join(f"{group} {n}" for group, n in counts.items()))
    print(
        "PLAN: "
        + json.dumps(
            {
                "rows": len(rows),
                "repeats": args.repeats,
                "router_calls_at_most": row_calls * 2,  # the router's one repair retry
                "reader_calls_at_most": row_calls,
            }
        )
    )
    gate = date_gate(rows, today)
    print(
        f"DATE GATE: {gate['can_pass']} of {gate['rows_with_a_day']} rows with an expected day "
        f"can pass the date step; cannot: {gate['cannot'] or 'none'}"
    )
    unnamed = gate_unnamed(gate, args.expected_to_miss)
    if args.dry_run or args.date_gate:
        return 0
    if unnamed:
        raise SystemExit(
            f"the date gate: {unnamed} cannot pass and are not named in --expected-to-miss; "
            "fix them or name them on the PLANNED first"
        )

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
        planned_calls=row_calls * 2,
        require=True,
    ):
        records = asyncio.run(_run(rows, args.repeats, args.provider, out))
    summary = summarize(records, args.repeats)
    (out / "summary.md").write_text(summary, encoding="utf-8")
    print(summary)
    return 0


if __name__ == "__main__":
    sys.exit(main())
