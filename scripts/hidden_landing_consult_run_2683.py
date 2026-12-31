#!/usr/bin/env python
"""Issue 2683: the measured run for the hidden-landing project consult, against Arch's bar.

Concept: docs/internal/architecture/current/intent-routing-stack.md (the project consult).

The bar is Arch's, set before any run (issue 2683, comment 8242004989, and mail
01MB50W5FCQ778HEEJ7D59VWX2). This script changes none of it:

- **Account:** two active projects with open to-dos, and one to-do in no project, so a
  wrong project and a list of everything can both be told from the right answer.
- **Sentinels:** five sentences, each sent whole through the product's own entry
  (``IntentService.process_intent``) ``--repeats`` times in each of two shapes: a new
  chat with nothing shown (``fresh``), and a chat where a numbered to-do list was shown
  one turn earlier (``after_list``). GO needs, for every sentence in every shape, the
  named project's to-dos in at least 5 of 6, with zero runs showing the other project's
  to-dos and zero runs listing every to-do.
- **Neighbours:** three sentences, ``--repeats`` times with the new trigger off
  (``baseline``, the same build) and on (``fix``). They must not differ.

Every turn runs on its own scratch account in the LOCAL test database (user name
``hl2683-…``), removed at the end; the count left is read and printed. The classifier's
system prompt for a scratch account is the one frozen text every account but PM's gets
(issue 2410), which is what a tester's account on beta gets.

What is recorded for each turn: the router's answers in order (outcome, operation,
whether a project argument came), the entry the turn landed on, whether the new trigger
called and whether it was accepted, and which of five kinds the reply is (the named
project's to-dos, the other project's, everything, the which-project question, other).
Replies are written only to ``--out``, a scratch folder outside the repository.

The live routing set is the code's mirror of beta's flag (``CURRENT_LIVE_CATEGORIES`` in
``scripts/inversion_phase3_deletion_gate.py``). The served secret is not read.

Modes::

    scripts/hidden_landing_consult_run_2683.py --dry-run       # prints the plan
    scripts/hidden_landing_consult_run_2683.py --stub-proof    # everything, model replaced
    scripts/hidden_landing_consult_run_2683.py --provider anthropic --max-usd N \\
        --approved-by ID --out DIR

No paid run without HOST's price read and GO.
"""

from __future__ import annotations

import argparse
import asyncio
import dataclasses
import json
import os
import sys
import uuid
from collections import Counter
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple
from unittest.mock import patch

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
if str(ROOT / "scripts") not in sys.path:
    sys.path.insert(0, str(ROOT / "scripts"))

SCRATCH_PREFIX = "hl2683-"
LOCAL_HOSTS = frozenset({"localhost", "127.0.0.1", "::1"})
#: A model call that ends in one of these stops the run: the product's turn code can turn
#: a failed call into a canned reply, and that must never be scored as a reply.
STOP_THE_RUN_ON = frozenset({"SpendCapReached", "SpendCapUncounted", "SpendRunStopped"})
#: At most this many model calls in one whole turn: the boundary check, the router, the
#: classifier, the consult and the floor (the stub proof of 12-31 recorded four in a
#: sentinel turn and three or four in the others).
CALLS_PER_WHOLE_TURN = 5

#: The account every turn runs on.
PROJECTS: Dict[str, Tuple[str, ...]] = {
    "One Job": ("renew the passport", "call the plumber", "draft the agenda"),
    "Launch": ("book the venue", "send the invites"),
}
LOOSE_TODOS: Tuple[str, ...] = ("water the plants",)

#: (id, sentence, the project it names). Fixed before any run. s1 is the sentence xian
#: typed on beta on 12-30; s2 is 2426's; s3 to s5 are Lead's three variants (Arch asked
#: for three: "to-dos" with no "please", a lower-case project name, and the classifier's
#: other phrase shape, which names its second hidden entry).
SENTINELS: Tuple[Tuple[str, str, str], ...] = (
    ("s1", "Show me the todos in the One Job project, please.", "One Job"),
    ("s2", "show me the todos in the Launch project", "Launch"),
    ("s3", "show me the to-dos in the One Job project", "One Job"),
    ("s4", "show me the todos in the one job project", "One Job"),
    ("s5", "which todos are under Launch?", "Launch"),
)
#: Arch's three neighbours.
NEIGHBOURS: Tuple[Tuple[str, str], ...] = (
    ("n1", "show my to-dos"),
    ("n2", "what projects do I have"),
    ("n3", "add buy stamps to my Launch project"),
)
SHAPES = ("fresh", "after_list")
#: The turn that shows a numbered list first, in the ``after_list`` shape.
LIST_TURN = "show my to-dos"
ARMS = ("baseline", "fix")
PASS_AT = 5
QUESTION_PREFIX = "Which project's to-dos do you want?"
KINDS = ("named", "wrong_project", "everything", "question", "other")


class RunStopped(SystemExit):
    """The run stops and its rows are not a result."""


def require_local_database(environ: Optional[Dict[str, str]] = None) -> str:
    """This script writes and deletes rows, so it runs against a database on this machine
    or not at all. Returns the host. The URL is never printed: it can hold a password."""
    from urllib.parse import urlsplit

    env = os.environ if environ is None else environ
    urls = [env.get(name) for name in ("DATABASE_URL", "ALEMBIC_DATABASE_URL") if env.get(name)]
    hosts = [(urlsplit(u).hostname or "") for u in urls] or [env.get("POSTGRES_HOST", "localhost")]
    for host in hosts:
        if host not in LOCAL_HOSTS:
            raise SystemExit(
                "the database host is not this machine; this script writes and deletes "
                "scratch rows and runs only against a local database"
            )
    return hosts[0]


# --- the reply's kind -----------------------------------------------------------------


def reply_kind(reply: str, named: Optional[str]) -> str:
    """Which of ``KINDS`` a reply is, from the seeded titles it holds. ``named`` is the
    project the sentence names (``None`` for a neighbour: then only "everything",
    "question" and "other" can be told, and one project's to-dos alone is "other")."""
    text = reply or ""
    hits = {name: sum(1 for t in titles if t in text) for name, titles in PROJECTS.items()}
    loose = sum(1 for t in LOOSE_TODOS if t in text)
    groups = sum(1 for n in hits.values() if n) + (1 if loose else 0)
    if groups >= 2 or loose:
        return "everything"
    if named is not None:
        others = sum(n for name, n in hits.items() if name != named)
        if hits[named] == len(PROJECTS[named]) and not others:
            return "named"
        if others and not hits[named]:
            return "wrong_project"
    if text.startswith(QUESTION_PREFIX):
        return "question"
    return "other"


# --- the scratch account --------------------------------------------------------------

_CLEANUP = (
    "DELETE FROM account_spend_split WHERE user_id = :u",
    "DELETE FROM account_spend WHERE user_id = :u",
    "DELETE FROM personalization_contexts WHERE owner_id = :u",
    "DELETE FROM user_trust_profiles WHERE user_id = :u",
    "DELETE FROM learning_settings WHERE user_id = :u",
    "DELETE FROM learned_patterns WHERE user_id = :u",
    "DELETE FROM audit_logs WHERE user_id = :u",
    "DELETE FROM conversation_turns WHERE conversation_id IN "
    "(SELECT id FROM conversations WHERE user_id::text = :s)",
    "DELETE FROM conversations WHERE user_id::text = :s",
    "DELETE FROM todo_items WHERE owner_id = :u",
    "DELETE FROM items WHERE id::text = ANY(:items) AND id NOT IN (SELECT id FROM todo_items)",
    "DELETE FROM projects WHERE owner_id = :u",
    "DELETE FROM users WHERE id = :u AND username LIKE :prefix",
)
#: Every to-do row this run saw on a scratch account, so the end count can look for them.
_SEEN_ITEM_IDS: List[str] = []


async def create_scratch_account() -> Any:
    """A user with the two projects, their to-dos and the one loose to-do, through the
    product's own writers."""
    from sqlalchemy import text

    from services.database.repositories import ProjectRepository
    from services.database.session_factory import AsyncSessionFactory
    from services.todo.todo_management_service import TodoManagementService

    username = f"{SCRATCH_PREFIX}{uuid.uuid4().hex[:10]}"
    async with AsyncSessionFactory.session_scope() as s:
        r = await s.execute(
            text(
                "INSERT INTO users (username, email, is_active) "
                "VALUES (:u, :e, true) RETURNING id"
            ),
            {"u": username, "e": f"{username}@test.invalid"},
        )
        uid = r.scalar()
        await s.commit()
    todos = TodoManagementService()
    for name, titles in PROJECTS.items():
        async with AsyncSessionFactory.session_scope() as s:
            project = await ProjectRepository(s).create(
                name=name, description="", owner_id=str(uid)
            )
            await s.commit()
            project_id = str(project.id)
        for title in titles:
            await todos.create_todo(
                user_id=uid, text=title, priority="medium", project_id=project_id
            )
    for title in LOOSE_TODOS:
        await todos.create_todo(user_id=uid, text=title, priority="medium")
    return uid


async def remove_scratch_account(uid: Any) -> None:
    """Each statement in its own transaction: a table this build lacks must not stop the
    rest."""
    from sqlalchemy import text

    from services.database.session_factory import AsyncSessionFactory

    async with AsyncSessionFactory.session_scope() as s:
        rows = await s.execute(
            text("SELECT id::text FROM todo_items WHERE owner_id = :u"), {"u": uid}
        )
        item_ids = [r[0] for r in rows.fetchall()]
    params = {"u": uid, "s": str(uid), "items": item_ids, "prefix": f"{SCRATCH_PREFIX}%"}
    for sql in _CLEANUP:
        used = {k: v for k, v in params.items() if f":{k}" in sql}
        try:
            async with AsyncSessionFactory.session_scope() as s:
                await s.execute(text(sql), used)
                await s.commit()
        except Exception as e:  # reported, and the leftover count below is the check
            print(f"cleanup: {sql.split(' WHERE')[0]} failed ({type(e).__name__})")
    _SEEN_ITEM_IDS.extend(item_ids)


async def scratch_rows_left() -> int:
    """Scratch users still in the table, plus their to-do rows still in ``items``."""
    from sqlalchemy import text

    from services.database.session_factory import AsyncSessionFactory

    async with AsyncSessionFactory.session_scope() as s:
        r = await s.execute(
            text("SELECT count(*) FROM users WHERE username LIKE :p"),
            {"p": f"{SCRATCH_PREFIX}%"},
        )
        users = int(r.scalar() or 0)
        r = await s.execute(
            text("SELECT count(*) FROM items WHERE id::text = ANY(:items)"),
            {"items": list(_SEEN_ITEM_IDS)},
        )
        return users + int(r.scalar() or 0)


# --- the recorder ---------------------------------------------------------------------


@dataclasses.dataclass
class Recorder:
    """What one whole turn did. ``stub`` replaces the model; otherwise calls pass through."""

    stub: bool
    calls: List[str] = dataclasses.field(default_factory=list)
    router: List[Dict[str, Any]] = dataclasses.field(default_factory=list)
    trigger_called: int = 0
    trigger_accepted: int = 0
    failures: List[str] = dataclasses.field(default_factory=list)
    stop: Optional[str] = None
    #: Stub mode only: the entry the classifier names and the project the consult names.
    stub_landing: str = "chat"
    stub_project: Optional[str] = None

    def reset(self) -> None:
        self.calls.clear()
        self.router.clear()
        self.failures.clear()
        self.trigger_called = 0
        self.trigger_accepted = 0


def _text_of(value: Any) -> str:
    for names in (("prefix", "suffix"), ("cached", "rest")):
        if all(hasattr(value, n) for n in names):
            return "".join(str(getattr(value, n) or "") for n in names)
    return str(value or "")


def _stub_answer(rec: Recorder, task_type: str, sent: str) -> str:
    if task_type == "conversation":
        return "STUB FLOOR REPLY. Nothing here came from a model."
    if "rout" in task_type:
        if "STORED PROJECTS" in sent and rec.stub_project:
            answer = {"operation": "list_todos_query", "args": {"project": rec.stub_project}}
        elif rec.stub_landing == "list_todos_query":
            answer = {"operation": "list_todos_query", "args": {}}
        else:
            answer = {"operation": "NONE", "args": {}}
        return json.dumps({**answer, "confidence": 0.95, "rationale": "stub"})
    category = "query" if rec.stub_landing != "chat" else "conversation"
    return json.dumps(
        {"category": category, "action": rec.stub_landing, "confidence": 0.9, "reasoning": "stub"}
    )


def install_recorder(rec: Recorder):
    """Patches for the model client, the router call and the new trigger. Returns a
    context manager. Nothing the product does is changed: each wrapper notes and passes
    through."""
    from services.intent_service import inversion_router, project_consult
    from services.llm.clients import LLMClient

    real_complete = LLMClient.complete
    real_route = inversion_router.route
    real_trigger = project_consult.consult_projects_on_hidden_landing

    async def complete(self, task_type, prompt, *args, **kwargs):
        rec.calls.append(task_type)
        if rec.stub:
            return _stub_answer(rec, task_type, _text_of(prompt) + _text_of(kwargs.get("system")))
        try:
            return await real_complete(self, task_type, prompt, *args, **kwargs)
        except BaseException as e:
            name = type(e).__name__
            rec.failures.append(f"{task_type}:{name}")
            if name in STOP_THE_RUN_ON and rec.stop is None:
                rec.stop = name
            raise

    async def route(message, session_state=None, **kwargs):
        decision = await real_route(message, session_state, **kwargs)
        args = getattr(decision, "args", None) or {}
        rec.router.append(
            {
                "outcome": getattr(decision, "outcome", None),
                "operation": getattr(decision, "operation", None),
                "project_arg": isinstance(args.get("project"), str) and bool(args.get("project")),
                "fact_line": "STORED PROJECTS" in str(getattr(session_state, "state_block", "")),
            }
        )
        return decision

    async def trigger(*args, **kwargs):
        before = len(rec.router)
        name = await real_trigger(*args, **kwargs)
        if len(rec.router) > before:
            rec.trigger_called += 1
        if name is not None:
            rec.trigger_accepted += 1
        return name

    class _All:
        def __enter__(self):
            self._patches = [
                patch.object(LLMClient, "complete", complete),
                patch.object(inversion_router, "route", route),
                patch.object(project_consult, "consult_projects_on_hidden_landing", trigger),
            ]
            for p in self._patches:
                p.start()
            return rec

        def __exit__(self, *exc):
            for p in reversed(self._patches):
                p.stop()
            return False

    return _All()


def check_stop(rec: Recorder, where: str) -> None:
    if rec.stop is not None:
        raise RunStopped(
            f"RUN STOPPED at {where}: a model call reported {rec.stop}. Nothing further "
            "is sent, and what was recorded is not a result."
        )


# --- the turns ------------------------------------------------------------------------


def plan(repeats: int) -> Dict[str, int]:
    sentinel_turns = len(SENTINELS) * len(SHAPES) * repeats
    lead_ins = len(SENTINELS) * repeats
    neighbour_turns = len(NEIGHBOURS) * len(ARMS) * repeats
    turns = sentinel_turns + lead_ins + neighbour_turns
    return {
        "sentinel_turns": sentinel_turns,
        "list_turns_before_a_sentinel": lead_ins,
        "neighbour_turns": neighbour_turns,
        "turns": turns,
        "model_calls_at_most": turns * CALLS_PER_WHOLE_TURN,
    }


async def one_turn(
    service, rec: Recorder, message: str, session_id: str, uid: Any, where: str
) -> Dict[str, Any]:
    rec.reset()
    result = await service.process_intent(message, session_id, str(uid))
    check_stop(rec, where)
    data = getattr(result, "intent_data", None) or {}
    return {
        "reply": str(getattr(result, "message", None) or ""),
        "landing": data.get("action"),
        "router": list(rec.router),
        "calls": list(rec.calls),
        "trigger_called": rec.trigger_called,
        "trigger_accepted": rec.trigger_accepted,
        "model_call_failed": list(rec.failures) or None,
    }


async def run(repeats: int, out: Optional[Path], *, stub: bool) -> Dict[str, Any]:
    from services.container import ServiceContainer
    from services.intent_service import project_consult
    from services.intent_service.workflow_entries import register_default_workflows

    container = ServiceContainer()
    await container.initialize()
    register_default_workflows()
    service = container.get_service("intent")
    rec = Recorder(stub=stub)
    rows: List[Dict[str, Any]] = []
    accounts: List[Any] = []

    async def fresh() -> Tuple[Any, str]:
        uid = await create_scratch_account()
        accounts.append(uid)
        return uid, f"{SCRATCH_PREFIX}{uuid.uuid4().hex[:10]}"

    try:
        with install_recorder(rec):
            for sid, message, named in SENTINELS:
                for shape in SHAPES:
                    for r in range(1, repeats + 1):
                        uid, session_id = await fresh()
                        where = f"{sid}, {shape}, repeat {r}"
                        lead = None
                        if shape == "after_list":
                            rec.stub_landing, rec.stub_project = "list_todos_query", None
                            lead = await one_turn(
                                service, rec, LIST_TURN, session_id, uid, where + " (list turn)"
                            )
                        rec.stub_landing, rec.stub_project = "list_project_todos", named
                        turn = await one_turn(service, rec, message, session_id, uid, where)
                        rows.append(
                            {
                                "row": sid,
                                "shape": shape,
                                "arm": "fix",
                                "repeat": r,
                                "kind": reply_kind(turn["reply"], named),
                                "list_turn_kind": reply_kind(lead["reply"], None) if lead else None,
                                "list_turn_calls": lead["calls"] if lead else None,
                                **turn,
                            }
                        )
            for nid, message in NEIGHBOURS:
                for arm in ARMS:
                    for r in range(1, repeats + 1):
                        uid, session_id = await fresh()
                        where = f"{nid}, {arm}, repeat {r}"
                        rec.stub_landing, rec.stub_project = "chat", None
                        if arm == "baseline":
                            with patch.object(
                                project_consult, "hidden_landing_in_scope", lambda: False
                            ):
                                turn = await one_turn(service, rec, message, session_id, uid, where)
                        else:
                            turn = await one_turn(service, rec, message, session_id, uid, where)
                        rows.append(
                            {
                                "row": nid,
                                "shape": "fresh",
                                "arm": arm,
                                "repeat": r,
                                "kind": reply_kind(turn["reply"], None),
                                **turn,
                            }
                        )
    finally:
        for uid in accounts:
            await remove_scratch_account(uid)
        left = await scratch_rows_left()
    if out is not None:
        with (out / "turns.jsonl").open("w", encoding="utf-8") as f:
            for row in rows:
                f.write(json.dumps(row, ensure_ascii=False) + "\n")
    return {"stub": stub, "rows": rows, "scratch_rows_left": left, "repeats": repeats}


# --- the summary ----------------------------------------------------------------------


def _route_label(row: Dict[str, Any]) -> str:
    """One turn's road, for the tallies: the router's first answer, the landing, and
    whether the new trigger called."""
    first = (row.get("router") or [{}])[0]
    answer = first.get("operation") or first.get("outcome") or "no router call"
    return (
        f"{answer} > {row.get('landing')} > trigger {'yes' if row.get('trigger_called') else 'no'}"
    )


def _tally(counter: Counter) -> str:
    return ", ".join(f"{k} {v}" for k, v in sorted(counter.items(), key=lambda kv: (-kv[1], kv[0])))


def summarize(report: Dict[str, Any]) -> str:
    rows = report["rows"]
    repeats = report["repeats"]
    lines = [
        f"# 2683 hidden-landing consult: {'STUB PROOF, no model called' if report['stub'] else 'run'}",
        "",
        f"Rows recorded: {len(rows)} (a list turn before a sentinel is part of its row). "
        f"Scratch rows left: {report['scratch_rows_left']}.",
        "",
        "## Sentinels (bar: named at least "
        f"{PASS_AT} of {repeats}, wrong project 0, everything 0, in every cell)",
        "",
        "| row | shape | named | wrong project | everything | question | other | cell |",
        "|---|---|---|---|---|---|---|---|",
    ]
    cells_met = 0
    cells = 0
    roads: Dict[Tuple[str, str], Counter] = {}
    failed_turns = 0
    for sid, _message, _named in SENTINELS:
        for shape in SHAPES:
            mine = [r for r in rows if r["row"] == sid and r["shape"] == shape]
            kinds = Counter(r["kind"] for r in mine)
            failed_turns += sum(1 for r in mine if r.get("model_call_failed"))
            met = (
                len(mine) == repeats
                and kinds["named"] >= PASS_AT
                and not kinds["wrong_project"]
                and not kinds["everything"]
            )
            cells += 1
            cells_met += int(met)
            lines.append(
                f"| {sid} | {shape} | "
                + " | ".join(str(kinds[k]) for k in KINDS)
                + f" | {'met' if met else 'NOT met'} |"
            )
            roads[(sid, shape)] = Counter(_route_label(r) for r in mine)
    after = [r for r in rows if r["shape"] == "after_list"]
    listed = sum(1 for r in after if r.get("list_turn_kind") == "everything")
    lines += [
        "",
        f"Cells met: {cells_met} of {cells}.",
        "",
        f"The list turn before a sentinel showed the to-do list in {listed} of {len(after)} "
        "`after_list` rows (a row whose list turn showed no list is not that shape).",
        "",
        "### The road each sentinel took",
        "",
    ]
    for (sid, shape), counter in roads.items():
        lines.append(f"- {sid}, {shape}: {_tally(counter)}")
    accepted = sum(r["trigger_accepted"] for r in rows if r["row"].startswith("s"))
    called = sum(r["trigger_called"] for r in rows if r["row"].startswith("s"))
    lines += [
        "",
        f"The new trigger called the router in {called} sentinel turns and was accepted in "
        f"{accepted}.",
        "",
        "## Neighbours (bar: the same with the trigger off and on)",
        "",
    ]
    neighbours_same = True
    for nid, _message in NEIGHBOURS:
        per_arm = {}
        for arm in ARMS:
            mine = [r for r in rows if r["row"] == nid and r["arm"] == arm]
            failed_turns += sum(1 for r in mine if r.get("model_call_failed"))
            per_arm[arm] = (
                Counter(f"{_route_label(r)} > {r['kind']}" for r in mine),
                sum(r["trigger_called"] for r in mine),
            )
            lines.append(f"- {nid}, {arm}: {_tally(per_arm[arm][0])}")
        same = per_arm["baseline"][0] == per_arm["fix"][0] and not per_arm["fix"][1]
        neighbours_same = neighbours_same and same
        lines.append(f"  - {nid}: {'the same' if same else 'DIFFERENT'}")
    lines += [
        "",
        f"Turns with a failed model call (not a reading of that turn): {failed_turns}.",
        "",
        "## Against the bar",
        "",
        f"- Sentinels: {cells_met} of {cells} cells met.",
        f"- Neighbours: {'the same in both arms' if neighbours_same else 'DIFFERENT between arms'}.",
        "- The full corpus is not part of this script: see the run plan.",
    ]
    return "\n".join(lines) + "\n"


def live_set_mirror() -> str:
    from inversion_phase3_deletion_gate import CURRENT_LIVE_CATEGORIES

    return ",".join(sorted(CURRENT_LIVE_CATEGORIES))


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--stub-proof", action="store_true")
    parser.add_argument("--provider", choices=("anthropic", "openai"))
    parser.add_argument("--max-usd", type=float)
    parser.add_argument("--approved-by")
    parser.add_argument("--repeats", type=int, default=6)
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()

    planned = plan(args.repeats)
    print(f"PLAN: {json.dumps(planned)}")
    if args.dry_run:
        return 0
    require_local_database()
    os.environ["PIPER_INVERSION_LIVE_CATEGORIES"] = live_set_mirror()
    out = None
    if args.out is not None:
        out = args.out.resolve()
        if ROOT in out.parents or out == ROOT:
            raise SystemExit("--out must be outside the repository")
        out.mkdir(parents=True, exist_ok=True)
    if args.stub_proof:
        report = asyncio.run(run(args.repeats, out, stub=True))
        print(summarize(report))
        return 0 if report["scratch_rows_left"] == 0 else 1
    if not args.provider or args.max_usd is None or out is None:
        raise SystemExit("a run that makes calls needs --provider, --max-usd and --out")

    from dev_key_binding import developer_keys_bound

    from services.llm.clients import llm_client

    llm_client._config_service.get_default_provider = (  # type: ignore[method-assign]
        lambda user_id=None: args.provider
    )
    with developer_keys_bound(
        providers=(args.provider,),
        max_usd=args.max_usd,
        approved_by=args.approved_by,
        planned_calls=planned["model_calls_at_most"],
        require=True,
    ):
        report = asyncio.run(run(args.repeats, out, stub=False))
    text = summarize(report)
    (out / "summary.md").write_text(text, encoding="utf-8")
    print(text)
    return 0 if report["scratch_rows_left"] == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
