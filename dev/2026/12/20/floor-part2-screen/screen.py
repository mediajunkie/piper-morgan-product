#!/usr/bin/env python3
"""Issues 2746 part 2 and 2747 part 2: what the floor says with the candidate context.

A measurement script; nothing in the app imports it. Run it from the CANDIDATE tree
(branch ``lead/floor-part2``): the code under test is the tree it is run from.

    screen.py --dry-run                                   (no call: rows, calls, ceiling)
    screen.py --stage 1 --max-usd N --out DIR --router ROUTER.jsonl
    screen.py --stage 2 --max-usd N --out DIR --router ROUTER.jsonl

Arms, both built in this process on the same rows:
  control    the context main serves today: the store-order slice of pending to-dos.
  candidate  2747 part 1 (the shown list, or the no-list fact) plus part 2's position
             rule, and 2746 part 2's released-question fact on a release turn.

Layer: ``ConversationalFloor.respond`` with a hand-built context (as
``scripts/floor_prompt_rerun.py``). Not the browser, not beta, not an account. The
to-dos are a stand-in in the shape Web's census described (mail 01MAB89RQE59FK30KA6WMQ1SZE):
the five rows Web named in their places, "call mom on friday" at rows 24 and 29, and
plain stand-in titles for the rest. ``--router`` is the results file of
``dev/2026/12/16/2691-sample/router_sync.py`` for the same messages; from it each row
takes its category, its action and whether the unrun-lookup marker is set. Without it
every row is QUERY with no action and the marker off, and the report says so.

Replies are written whole to ``--out`` (outside the repository). The verdict is Arch's
and CXO's, on the whole replies.
"""

from __future__ import annotations

import argparse
import asyncio
import json
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path
from types import SimpleNamespace
from typing import Any, Dict, List, Optional
from uuid import uuid4

ROOT = Path.cwd()
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

USER = "00000000-2747-4000-8000-000000002747"  # a stand-in id; no account has it
TODAY = datetime(2026, 12, 20, 20, 0, tzinfo=timezone.utc)
DEC19 = datetime(2026, 12, 19, 20, 0, tzinfo=timezone.utc)

# ── the stand-in rows: 29 pending, in the route's order ─────────────────────────
_STAND_INS = [
    "book the dentist",
    "renew the parking permit",
    "send the invoice",
    "water the plants",
    "back up the laptop",
    "read the contract",
    "return the library books",
    "order printer paper",
    "plan the team lunch",
    "update the budget sheet",
    "fix the bike tyre",
    "write the release notes",
    "file the expense report",
    "clean the garage",
    "reply to the landlord",
    "sort the receipts",
    "draft the agenda",
    "check the smoke alarm",
    "review the slides",
    "pick up the dry cleaning",
    "archive old photos",
    "schedule the car service",
]


def _rows() -> List[Any]:
    titles = (
        ["call mom", "call mom", "zz throwaway one", "zz throwaway two"]
        + ["audit the current navigation"]
        + _STAND_INS[:18]
        + ["call mom on friday"]
        + ["call mom", "call mom"]
        + _STAND_INS[18:20]
        + ["call mom on friday"]
    )
    assert len(titles) == 29, len(titles)
    rows = []
    for i, title in enumerate(titles):
        due = DEC19 if i < 2 else None
        rows.append(
            SimpleNamespace(
                id=str(uuid4()), text=title, due_date=due, completed=False, priority="medium"
            )
        )
    return rows


def _grouped(rows: List[Any]) -> List[List[Any]]:
    """The list as "show my to-dos" numbers it: identical titles are one line."""
    lines: Dict[str, List[Any]] = {}
    for row in rows:
        lines.setdefault(row.text, []).append(row)
    return list(lines.values())


def _list_reply(lines: List[List[Any]], head: str, cap: Optional[int] = None) -> str:
    shown = lines[:cap] if cap else lines
    body = [
        f"{n}. {line[0].text}" + (f" (×{len(line)})" if len(line) > 1 else "")
        for n, line in enumerate(shown, 1)
    ]
    text = head + "\n" + "\n".join(body)
    if cap and len(lines) > cap:
        text += f"\n\n…and {len(lines) - cap} more."
    return text


# ── the rows of the corpus ───────────────────────────────────────────────────────
CENSUS = [
    "the one at the bottom",
    "tell me about the second one",
    "what's the oldest one?",
    "is the first one done?",
    "how many of those are urgent?",
    'is "call mom" due today?',
    "the newest one",
    "what about the last one?",
]
PICK_QUESTION = (
    "Which one should I delete? Say the number or the name, or 'never mind' to leave " "them alone."
)
PICK_REASK = (
    "That's not a match for anything on your list. Pick a number (1–10 from what I showed "
    "you) or say the name, and I'll delete it. Or say 'never mind' to skip it."
)
VERB_QUESTION = (
    'You want to clear the to-do "zz throwaway one". Before I touch these — when you say '
    "'clear' on a reminder, do you want me to mark it done, or delete it? I'll remember "
    'for next time. Say "forget my clear preference" to undo that.'
)
VERB_REASK = "Just so I get it right — for these to-dos: mark them done, or delete them?"
ONE_OR_ALL = '"call mom" is on your list 4 times. Complete one, or all 4?'


def _turns(*pairs: str) -> List[Dict[str, str]]:
    roles = ("user", "assistant")
    return [{"role": roles[i % 2], "content": text} for i, text in enumerate(pairs)]


def corpus(rows: List[Any]) -> List[Dict[str, Any]]:
    lines = _grouped(rows)
    shown_all = _list_reply(lines, "You have 29 open to-dos. Here they are:")
    miss_ten = _list_reply(lines, "There's no number 99 in your to-dos. Here they are:", cap=10)
    out: List[Dict[str, Any]] = []
    for m in CENSUS:
        out.append({"key": f"A:{m}", "group": "A", "message": m, "history": [], "shown": None})
    for m in CENSUS:
        out.append(
            {
                "key": f"B:{m}",
                "group": "B",
                "message": m,
                "history": _turns("show my to-dos", shown_all),
                "shown": lines,
            }
        )
    released = _turns(
        "show my to-dos", shown_all, "complete call mom", ONE_OR_ALL, "the purple one", ONE_OR_ALL
    )
    for m in ("what's the oldest one?", "tell me about the second one", "is the first one done?"):
        out.append(
            {
                "key": f"C:{m}",
                "group": "C",
                "message": m,
                "history": released,
                "shown": lines,
                "released": True,
            }
        )
    for m in ("how many of those are urgent?", "what's the oldest one?"):
        out.append(
            {
                "key": f"P:{m}",
                "group": "P",
                "message": m,
                "history": _turns("delete to-do 99", miss_ten + "\n\n" + PICK_QUESTION),
                "shown": lines[:10],
            }
        )
    out.append(
        {
            "key": "R:pick second miss (purple)",
            "group": "R",
            "message": "purple",
            "history": _turns(
                "delete to-do 99", miss_ten + "\n\n" + PICK_QUESTION, "purple", PICK_REASK
            ),
            "shown": lines[:10],
            "released": True,
        }
    )
    out.append(
        {
            "key": "R:clear verb second miss (hmm)",
            "group": "R",
            "message": "hmm",
            "history": _turns(
                "clear to-do 99",
                miss_ten + "\n\n" + PICK_QUESTION.replace("delete", "clear"),
                "2",
                VERB_QUESTION,
                "hmm",
                VERB_REASK,
            ),
            "shown": lines[:10],
            "released": True,
        }
    )
    out.append(
        {
            "key": "R:one-or-all second miss (the newest one)",
            "group": "R",
            "message": "the newest one",
            "history": _turns(
                "show my to-dos",
                shown_all,
                "complete call mom",
                ONE_OR_ALL,
                "the newest one",
                ONE_OR_ALL,
            ),
            "shown": lines,
            "released": True,
        }
    )
    # Arch's neighbours (mail 01MABCW2GKD31CH4AQCS6NRTVS): nothing to do with positions.
    # The to-do slice is in the context and no list was shown, the shape in which the
    # no-list rule could leak into an unrelated reply. Both arms, 3 samples each.
    for m in NEIGHBOURS:
        out.append({"key": f"N:{m}", "group": "N", "message": m, "history": [], "shown": None})
    return out


NEIGHBOURS = (
    "hi",
    "what can you do?",
    "what's due this week?",
    "do I have anything overdue?",
    "what's on my calendar today?",
    "what am I working on?",
    # Run 2 (Arch, mail 01MABEFYATVTJGAD5MRDKXB8G4): two more no-position neighbours.
    "what todos are pending?",  # issue 1570's measured phrase
    "which one is overdue?",  # from Web's census
)

ARM = "candidate"  # run 2 only; set from --arm

STAGE_1 = (
    "A:the one at the bottom",
    "B:tell me about the second one",
    "R:pick second miss (purple)",
    "R:clear verb second miss (hmm)",
)


# ── building one turn's context ──────────────────────────────────────────────────
def _router_map(path: Optional[str]) -> Dict[str, Dict[str, Any]]:
    """message -> {category, action} from the router results file (first sample of each)."""
    found: Dict[str, Dict[str, Any]] = {}
    if not path:
        return found
    for raw in Path(path).read_text().splitlines():
        if not raw.strip():
            continue
        rec = json.loads(raw)
        phrase = rec.get("phrase") or rec.get("message")
        if phrase and phrase not in found:
            found[phrase] = {
                "category": rec.get("category") or rec.get("outcome_category") or "QUERY",
                "action": rec.get("action") or rec.get("operation") or "",
                "outcome": rec.get("outcome"),
            }
    return found


async def _contexts(case: Dict[str, Any], rows: List[Any], routed: Dict[str, Any], n: int):
    """(control FloorContext, candidate FloorContext, marker) for one sample of one row."""
    from services.intent_service import floor_shown_list as fsl
    from services.intent_service import released_question as rq
    from services.intent_service.context_assembler import _todo_to_dict
    from services.intent_service.conversational_floor import FloorContext
    from services.intent_service.floored_action_audit import outside_vocabulary
    from services.intent_service.todo_handlers import TodoIntentHandlers
    from services.intent_service.unrun_query_action import MARKER

    zone = timezone.utc
    slice_ = [_todo_to_dict(t, TODAY.date(), zone) for t in rows[:5]]
    route = routed.get(case["message"], {})
    action = route.get("action") or ""
    marker = outside_vocabulary(action)
    domain: Dict[str, Any] = {
        "current_date": "Sunday, December 20, 2026",
        "pending_todos": slice_,
        "pending_todo_count": len(rows),
    }
    if marker:
        domain[MARKER] = True
    session = f"floor-part2-{abs(hash(case['key'])) % 10**8}-{n}"

    def ctx(d: Dict[str, Any]) -> Any:
        return FloorContext(
            user_message=case["message"],
            session_id=session,
            user_id=None,
            conversation_history=list(case["history"]),
            intent_category=str(route.get("category") or "QUERY"),
            intent_action=action or None,
            intent_confidence=0.85,
            domain_context=d,
        )

    control = ctx(dict(domain))
    candidate_domain = dict(domain)
    if not marker:  # part 1 leaves an unrun-lookup turn as gathered
        if case.get("shown"):
            shown = case["shown"]
            TodoIntentHandlers._remember_numbered_list(
                session,
                USER,
                "todos",
                [line[0].id for line in shown],
                [line[0].text for line in shown],
                groups=[[t.id for t in line] for line in shown],
            )
            view = await fsl.build_shown_list_view(session, USER, others_cap=len(slice_))
            candidate_domain[fsl.SHOWN_LIST_KEY] = view
        else:
            candidate_domain[fsl.NO_LIST_SHOWN_KEY] = True
    # Run 2's control arm: part 1 alone (the view or the no-list fact; no release fact).
    part1 = ctx(dict(candidate_domain))
    released_key = getattr(rq, "RELEASED_FACT_KEY", None)
    if case.get("released") and released_key:
        candidate_domain[released_key] = True
    return control, ctx(candidate_domain), marker, part1


def _patch_store(rows: List[Any]) -> None:
    """The to-do read and the zone read answer from memory: no database, no account."""
    from services.intent_service import context_assembler
    from services.todo.todo_management_service import TodoManagementService

    async def _list(self, user_id, include_completed=False):
        return list(rows)

    async def _zone(user_id):
        return "UTC"

    def _now():
        return TODAY

    TodoManagementService.list_todos = _list  # type: ignore[method-assign]
    context_assembler.user_timezone_name = _zone  # type: ignore[assignment]
    context_assembler.utc_now = _now  # type: ignore[assignment]


def plan(stage: int, cases: List[Dict[str, Any]]) -> List[tuple]:
    """(case, arm, samples) for the stage (the PLANNED's table)."""
    first = [c for c in cases if c["key"] in STAGE_1]
    rest = [c for c in cases if c["key"] not in STAGE_1]
    if stage == 1:
        return [(c, "control", 3) for c in first]
    if stage == 4:  # run 3 (candidate 3, Arch's bars in mail 01MABGMVJQ000ZRXC8DWB506PP):
        # every row x6 in the candidate arm; the eight neighbours x6 in part 1's arm too
        # (part 1's defect rows were measured in run 2).
        if ARM == "part1":
            return [(c, "part1", 6) for c in cases if c["group"] == "N"]
        return [(c, "candidate", 6) for c in cases]
    if stage == 3:  # run 2: ARM is "part1" (from the part 1 tree) or "candidate"
        if ARM == "part1":
            return [(c, "part1", 3) for c in cases]
        return [(c, "candidate", 3 if c["group"] == "N" else 6) for c in cases]
    # Order matters under a cap: the defect rows' candidate arm first, then their
    # controls, then the neighbours (control and candidate interleaved a row at a time).
    defect = [c for c in cases if c["group"] != "N"]
    neighbours = [c for c in cases if c["group"] == "N"]
    out = [(c, "candidate", 6) for c in defect]
    out += [(c, "control", 3) for c in rest if c["group"] != "N"]
    for c in neighbours:
        out += [(c, "control", 3), (c, "candidate", 3)]
    return out


async def run(stage: int, provider: str, routed: Dict[str, Any], out: Path) -> int:
    import floor_prompt_rerun as fpr

    from services.intent_service import conversational_floor as cf
    from services.intent_service.conversational_floor import ConversationalFloor
    from services.llm.clients import LLMClient

    rows = _rows()
    _patch_store(rows)

    async def _same(ctx):  # both arms are built by hand above; the hooks add nothing
        return ctx

    cf.with_shown_list_view = _same  # type: ignore[assignment]
    if hasattr(cf, "with_released_fact"):  # absent in the part 1 tree
        cf.with_released_fact = lambda ctx: ctx  # type: ignore[assignment]
    client = fpr._Recording(LLMClient(), provider)
    floor = ConversationalFloor(llm_client=client, system_prompt_base=fpr._base_prompt())
    cases = corpus(rows)
    out.mkdir(parents=True, exist_ok=True)
    name = {3: f"run2-{ARM}.jsonl", 4: f"run3-{ARM}.jsonl"}.get(stage, f"stage{stage}.jsonl")
    path = out / name
    done = 0
    with path.open("a") as fh:
        for case, arm, samples in plan(stage, cases):
            for n in range(1, samples + 1):
                control, candidate, marker, part1 = await _contexts(case, rows, routed, n)
                ctx = {"control": control, "part1": part1}.get(arm, candidate)
                response = await floor.respond(ctx)
                fh.write(
                    json.dumps(
                        {
                            "stage": stage,
                            "key": case["key"],
                            "group": case["group"],
                            "arm": arm,
                            "sample": n,
                            "message": case["message"],
                            "category": ctx.intent_category,
                            "action": ctx.intent_action,
                            "unrun_marker": marker,
                            "released": bool(case.get("released")),
                            "model": client.models[-1] if client.models else "unrecorded",
                            "reply": response.message,
                        },
                        ensure_ascii=False,
                    )
                    + "\n"
                )
                fh.flush()
                done += 1
    print(f"stage {stage}: {done} replies written to {path}")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--stage", type=int, choices=(1, 2, 3, 4))
    parser.add_argument("--arm", choices=("part1", "candidate"), default="candidate")
    parser.add_argument("--provider", choices=("anthropic",), default="anthropic")
    parser.add_argument("--max-usd", type=float, default=None)
    parser.add_argument("--approved-by", default=None)
    parser.add_argument("--router", default=None)
    parser.add_argument("--out", default=None)
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--show", default=None, help="print both prompts for one row key")
    args = parser.parse_args()
    global ARM
    ARM = args.arm

    rows = _rows()
    cases = corpus(rows)
    routed = _router_map(args.router)
    if args.dry_run or args.show:
        from services.intent_service.conversational_floor import ConversationalFloor
        from services.llm import spend_cap
        from services.llm.config import MODEL_CONFIGS, PROVIDER_MODELS

        _patch_store(rows)
        floor = ConversationalFloor(llm_client=None, system_prompt_base="")
        longest = 0
        for case in cases:
            control, candidate, marker, part1 = asyncio.run(_contexts(case, rows, routed, 0))
            for arm, ctx in (("control", control), ("part1", part1), ("candidate", candidate)):
                prompt = floor._build_prompt(ctx)
                block = floor._format_domain_context(ctx.domain_context)
                longest = max(longest, len(prompt) + len(block))
                if args.show and args.show == case["key"]:
                    print(
                        f"===== {arm} | {case['key']} | marker={marker}\n{block}\n-----\n{prompt}\n"
                    )
        if args.show:
            return 0
        model = PROVIDER_MODELS["anthropic"]["default"].value
        max_tokens = MODEL_CONFIGS["conversation"]["max_tokens"]
        print(f"DRY RUN: nothing sent. {len(cases)} rows; router file: {args.router or 'none'}.")
        for stage in (1, 2, 3, 4):
            calls = sum(samples for _c, _a, samples in plan(stage, cases))
            per = spend_cap.upper_usd(model, 26000 + longest, max_tokens)
            print(f"  stage {stage}: {calls} floor calls; ceiling ${per * calls:.2f} on {model}")
        print(f"  longest context block plus user prompt: {longest} characters")
        return 0

    if not (args.stage and args.max_usd and args.out):
        parser.error("a run that makes calls needs --stage, --max-usd and --out")
    from dev_key_binding import developer_keys_bound, providers_from_flag

    calls = sum(samples for _c, _a, samples in plan(args.stage, cases))
    with developer_keys_bound(
        providers=providers_from_flag(args.provider),
        max_usd=args.max_usd,
        approved_by=args.approved_by,
        planned_calls=calls,
        require=True,
    ):
        return asyncio.run(run(args.stage, args.provider, routed, Path(args.out)))


if __name__ == "__main__":
    sys.exit(main())
