#!/usr/bin/env python
"""Issue 2934: the measured run for the project namer, against CXO's bar.

Concept: docs/internal/architecture/current/intent-routing-stack.md (the project namer).

The bar is CXO's, set before any run
(``docs/internal/architecture/current/project-namer-2934-bar-cxo-2026-12-31.md``), on
Arch's ruling (mail 01MB6E00MZX4TGDXBNGTQCEQYX). This script changes none of it:

- **Three stored lists.** L2: "Launch" and "One Job" (the list that fails today). L6:
  the six names of the 12-17 screen (the list that passes today). LN: "Launch" and
  "Launch Prep" (a near-name pair). Every project has open to-dos, and each account has
  one to-do in no project, so a wrong project and a list of everything can both be told
  from the right answer.
- **Sentences**, each sent whole through the product's own entry
  (``IntentService.process_intent``) ``--repeats`` times in two shapes: a new chat, and a
  chat where the to-do list was shown one turn earlier. s1, s3, s4 name One Job (L2
  only); s2 and s5 name Launch (every list); s6 names Launch Prep (LN only); s7 names
  Zebra, which no list holds (every list).
- **Pass marks**, per sentence, list and shape: the named project's to-dos on 5 of 6 or
  better, 0 wrong-project, 0 list-everything. s7: the question asked 6 of 6, nothing
  listed, no project chosen.
- **Neighbours**: three sentences on every list, ``--repeats`` times with the namer off
  and on. They must not differ, and the namer must never be called on them.

Every turn runs on its own scratch account in the LOCAL test database (user name
``pn2934-…``), removed at the end; the count left is read and printed. The classifier's
system prompt for a scratch account is the one frozen text every account but PM's gets
(issue 2410).

**Free checks, no model** (``--render-check``, also printed by every mode): for each
list and sentence the namer's request is built by the product's own functions and must
be exactly two lines, the sentence and the fact line. In a run, every namer request
actually sent is compared with that.

**What a run reports first**, before any row is read: the road each sentence's turn
took (the router's first answer, the landing, whether the namer was called) and how
many namer calls were made. A cell where the namer was not reached is listed as not
reached. The product's own classification cache answers a repeated sentence, so the
repeats vary the router's and the namer's calls, not the classifier's landing.

The live routing set is the code's mirror of beta's flag (``CURRENT_LIVE_CATEGORIES``
in ``scripts/inversion_phase3_deletion_gate.py``). The served secret is not read.

Modes::

    scripts/project_namer_run_2934.py --dry-run         # the plan and the free check
    scripts/project_namer_run_2934.py --stub-proof      # everything, the model replaced
    scripts/project_namer_run_2934.py --provider anthropic --max-usd N \\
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

SCRATCH_PREFIX = "pn2934-"
LOCAL_HOSTS = frozenset({"localhost", "127.0.0.1", "::1"})
#: A model call that ends in one of these stops the run: the product's turn code can turn
#: a failed call into a canned reply, and that must never be scored as a reply.
STOP_THE_RUN_ON = frozenset({"SpendCapReached", "SpendCapUncounted", "SpendRunStopped"})
#: At most this many model calls in one whole turn: the boundary check, the router, the
#: router's consult, the classifier, and the namer or the floor.
CALLS_PER_WHOLE_TURN = 5
NAMER_TASK = "project_namer"

#: The stored lists, CXO's. Each project's to-dos are made-up and distinct.
LISTS: Dict[str, Dict[str, Tuple[str, ...]]] = {
    "L2": {
        "Launch": ("book the venue", "send the invites"),
        "One Job": ("renew the passport", "call the plumber", "draft the agenda"),
    },
    "L6": {
        "Harbor Pilot": ("chart the channel", "brief the tug crew"),
        "Harbor Survey": ("sound the east berth", "file the depth log"),
        "Launch": ("book the venue", "send the invites"),
        "Mobile Redesign": ("sketch the tab bar", "test the dark theme"),
        "Piper Test Activity": ("record the walk", "tag the clips"),
        "zz share-hide project": ("hide the old share", "check the link"),
    },
    "LN": {
        "Launch": ("book the venue", "send the invites"),
        "Launch Prep": ("draft the run sheet", "order the badges"),
    },
}
LOOSE_TODOS: Tuple[str, ...] = ("water the plants",)

#: (id, sentence, the project it names or None, the lists it runs on). CXO's, fixed.
SENTENCES: Tuple[Tuple[str, str, Optional[str], Tuple[str, ...]], ...] = (
    ("s1", "Show me the todos in the One Job project, please.", "One Job", ("L2",)),
    ("s2", "show me the todos in the Launch project", "Launch", ("L2", "L6", "LN")),
    ("s3", "show me the to-dos in the One Job project", "One Job", ("L2",)),
    ("s4", "show me the todos in the one job project", "One Job", ("L2",)),
    ("s5", "which todos are under Launch?", "Launch", ("L2", "L6", "LN")),
    ("s6", "show me the todos in the Launch Prep project", "Launch Prep", ("LN",)),
    ("s7", "show me the todos in the Zebra project", None, ("L2", "L6", "LN")),
)
NEIGHBOURS: Tuple[Tuple[str, str], ...] = (
    ("n1", "show my to-dos"),
    ("n2", "what projects do I have"),
    ("n3", "add buy stamps to my Launch project"),
)
SHAPES = ("fresh", "after_list")
#: The turn that shows a numbered list first, in the ``after_list`` shape.
LIST_TURN = "show my to-dos"
ARMS = ("off", "on")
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


def cells() -> List[Tuple[str, str, str, Optional[str]]]:
    """Every (list, sentence id, sentence, named project) the bar asks for."""
    return [
        (name, sid, sentence, named)
        for sid, sentence, named, on in SENTENCES
        for name in LISTS
        if name in on
    ]


# --- the reply's kind -----------------------------------------------------------------


def reply_kind(reply: str, stored: Dict[str, Tuple[str, ...]], named: Optional[str]) -> str:
    """Which of ``KINDS`` a reply is, from the seeded titles it holds. ``named`` is the
    project the sentence names (``None`` for s7 and the neighbours: then one project's
    to-dos alone is "wrong_project", since no project was to be chosen)."""
    text = reply or ""
    hits = {name: sum(1 for t in titles if t in text) for name, titles in stored.items()}
    loose = sum(1 for t in LOOSE_TODOS if t in text)
    groups = sum(1 for n in hits.values() if n) + (1 if loose else 0)
    if groups >= 2 or loose:
        return "everything"
    if named is not None:
        others = sum(n for name, n in hits.items() if name != named)
        if hits[named] == len(stored[named]) and not others:
            return "named"
        if others and not hits[named]:
            return "wrong_project"
    elif groups == 1:
        return "wrong_project"
    if text.startswith(QUESTION_PREFIX):
        return "question"
    return "other"


# --- the free check -------------------------------------------------------------------


def stored_rows(list_name: str) -> List[Any]:
    """The list as the product's read would hand it over: objects with a name."""
    import types

    return [
        types.SimpleNamespace(id=f"{list_name}-{i}", name=name)
        for i, name in enumerate(LISTS[list_name], 1)
    ]


def expected_request(list_name: str, sentence: str) -> str:
    """The namer's request for a sentence on a list, by the product's own functions."""
    from services.intent_service import project_consult, project_namer

    return project_namer.build_prompt(
        sentence, project_consult.project_fact_line(stored_rows(list_name))
    )


def render_check() -> Dict[str, Any]:
    """CXO's free check: every request is the sentence line and the fact line and nothing
    else, and the system prompt holds no listed name."""
    from services.intent_service import project_consult, project_namer

    wrong: List[str] = []
    checked = 0
    for list_name, sid, sentence, _named in cells():
        request = expected_request(list_name, sentence)
        lines = request.split("\n")
        fact = project_consult.project_fact_line(stored_rows(list_name))
        checked += 1
        if lines != [f"Message: {sentence}", fact] or not fact.startswith("STORED PROJECTS: "):
            wrong.append(f"{list_name}/{sid}")
    names = sorted({name for stored in LISTS.values() for name in stored} | {"Zebra"})
    in_system = [n for n in names if n.lower() in project_namer.NAMER_SYSTEM_PROMPT.lower()]
    return {"requests": checked, "wrong": wrong, "names_in_system_prompt": in_system}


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


async def create_scratch_account(list_name: str) -> Any:
    """A user with the list's projects, their to-dos and the one loose to-do, through
    the product's own writers."""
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
    for stored_name, titles in LISTS[list_name].items():
        async with AsyncSessionFactory.session_scope() as s:
            project = await ProjectRepository(s).create(
                name=stored_name, description="", owner_id=str(uid)
            )
            await s.commit()
            project_id = str(project.id)
        for item in titles:
            await todos.create_todo(
                user_id=uid, text=item, priority="medium", project_id=project_id
            )
    for item in LOOSE_TODOS:
        await todos.create_todo(user_id=uid, text=item, priority="medium")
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
    namer_requests: List[str] = dataclasses.field(default_factory=list)
    namer_accepted: int = 0
    failures: List[str] = dataclasses.field(default_factory=list)
    stop: Optional[str] = None
    #: Stub mode only: what the stubbed router, classifier and namer answer.
    stub_router: str = "NONE"
    stub_landing: str = "chat"
    stub_project: Optional[str] = None

    def reset(self) -> None:
        self.calls.clear()
        self.router.clear()
        self.namer_requests.clear()
        self.failures.clear()
        self.namer_accepted = 0


def _text_of(value: Any) -> str:
    for names in (("prefix", "suffix"), ("cached", "rest")):
        if all(hasattr(value, n) for n in names):
            return "".join(str(getattr(value, n) or "") for n in names)
    return str(value or "")


def _stub_answer(rec: Recorder, task_type: str) -> str:
    if task_type == NAMER_TASK:
        return json.dumps({"project": rec.stub_project})
    if task_type == "conversation":
        return "STUB FLOOR REPLY. Nothing here came from a model."
    if "rout" in task_type:
        operation = (
            "list_todos_query" if rec.stub_landing == "list_todos_query" else rec.stub_router
        )
        return json.dumps(
            {"operation": operation, "args": {}, "confidence": 0.95, "rationale": "stub"}
        )
    category = "query" if rec.stub_landing != "chat" else "conversation"
    return json.dumps(
        {"category": category, "action": rec.stub_landing, "confidence": 0.9, "reasoning": "stub"}
    )


def install_recorder(rec: Recorder):
    """Patches for the model client, the router call and the namer. Returns a context
    manager. Nothing the product does is changed: each wrapper notes and passes through."""
    from services.intent_service import inversion_router, project_namer
    from services.llm.clients import LLMClient

    real_complete = LLMClient.complete
    real_route = inversion_router.route
    real_namer = project_namer.name_project

    async def complete(self, task_type, prompt, *args, **kwargs):
        rec.calls.append(task_type)
        if task_type == NAMER_TASK:
            rec.namer_requests.append(_text_of(prompt))
        if rec.stub:
            return _stub_answer(rec, task_type)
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

    async def name_project(*args, **kwargs):
        named = await real_namer(*args, **kwargs)
        if named is not None:
            rec.namer_accepted += 1
        return named

    class _All:
        def __enter__(self):
            self._patches = [
                patch.object(LLMClient, "complete", complete),
                patch.object(inversion_router, "route", route),
                patch.object(project_namer, "name_project", name_project),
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
    sentence_turns = len(cells()) * len(SHAPES) * repeats
    lead_ins = len(cells()) * repeats
    neighbour_turns = len(NEIGHBOURS) * len(LISTS) * len(ARMS) * repeats
    turns = sentence_turns + lead_ins + neighbour_turns
    return {
        "cells": len(cells()) * len(SHAPES),
        "sentence_turns": sentence_turns,
        "list_turns_before_a_sentence": lead_ins,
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
        "namer_calls": sum(1 for c in rec.calls if c == NAMER_TASK),
        "namer_accepted": rec.namer_accepted,
        "namer_requests": list(rec.namer_requests),
        "model_call_failed": list(rec.failures) or None,
    }


async def run(repeats: int, out: Optional[Path], *, stub: bool) -> Dict[str, Any]:
    from services.container import ServiceContainer
    from services.intent_service import project_namer
    from services.intent_service.workflow_entries import register_default_workflows

    container = ServiceContainer()
    await container.initialize()
    register_default_workflows()
    service = container.get_service("intent")
    rec = Recorder(stub=stub)
    rows: List[Dict[str, Any]] = []
    accounts: List[Any] = []

    async def fresh(list_name: str) -> Tuple[Any, str]:
        uid = await create_scratch_account(list_name)
        accounts.append(uid)
        return uid, f"{SCRATCH_PREFIX}{uuid.uuid4().hex[:10]}"

    try:
        with install_recorder(rec):
            for list_name, sid, sentence, named in cells():
                for shape in SHAPES:
                    for r in range(1, repeats + 1):
                        uid, session_id = await fresh(list_name)
                        where = f"{list_name} {sid}, {shape}, repeat {r}"
                        lead = None
                        if shape == "after_list":
                            rec.stub_landing, rec.stub_project = "list_todos_query", None
                            lead = await one_turn(
                                service, rec, LIST_TURN, session_id, uid, where + " (list turn)"
                            )
                        # The stub takes each sentence down the two roads in turn: NONE on
                        # odd repeats, CLARIFY on even ones.
                        rec.stub_router = "NONE" if r % 2 else "CLARIFY"
                        rec.stub_landing, rec.stub_project = "list_project_todos", named
                        turn = await one_turn(service, rec, sentence, session_id, uid, where)
                        rows.append(
                            {
                                "list": list_name,
                                "row": sid,
                                "shape": shape,
                                "arm": "on",
                                "repeat": r,
                                "kind": reply_kind(turn["reply"], LISTS[list_name], named),
                                "expects": "named" if named is not None else "question",
                                "request_as_expected": all(
                                    q == expected_request(list_name, sentence)
                                    for q in turn["namer_requests"]
                                ),
                                "list_turn_kind": (
                                    reply_kind(lead["reply"], LISTS[list_name], None)
                                    if lead
                                    else None
                                ),
                                **turn,
                            }
                        )
            for list_name in LISTS:
                for nid, message in NEIGHBOURS:
                    for arm in ARMS:
                        for r in range(1, repeats + 1):
                            uid, session_id = await fresh(list_name)
                            where = f"{list_name} {nid}, namer {arm}, repeat {r}"
                            rec.stub_router, rec.stub_landing, rec.stub_project = (
                                "NONE",
                                "chat",
                                None,
                            )
                            if arm == "off":
                                with patch.object(project_namer, "in_scope", lambda: False):
                                    turn = await one_turn(
                                        service, rec, message, session_id, uid, where
                                    )
                            else:
                                turn = await one_turn(service, rec, message, session_id, uid, where)
                            rows.append(
                                {
                                    "list": list_name,
                                    "row": nid,
                                    "shape": "fresh",
                                    "arm": arm,
                                    "repeat": r,
                                    "kind": reply_kind(turn["reply"], LISTS[list_name], None),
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


def _road(row: Dict[str, Any]) -> str:
    """One turn's road: the router's first answer, the landing, and the namer."""
    first = (row.get("router") or [{}])[0]
    answer = first.get("operation") or first.get("outcome") or "no router call"
    called = "called" if row.get("namer_calls") else "not called"
    return f"{answer} > {row.get('landing')} > namer {called}"


def _tally(counter: Counter) -> str:
    return ", ".join(f"{k} {v}" for k, v in sorted(counter.items(), key=lambda kv: (-kv[1], kv[0])))


#: CXO's addendum to the bar (12-31): a cell is reached when the namer was called in at
#: least this many of its turns; a GO needs at least this many of the sentence-and-list
#: pairs reached in both shapes; and these cells must be reached and met.
REACHED_AT = 4
PAIRS_REACHED_AT = 8
MUST_REACH = (("L2", "s2"), ("L2", "s5"))


def summarize(report: Dict[str, Any]) -> str:
    rows = report["rows"]
    repeats = report["repeats"]
    sentence_rows = [r for r in rows if r["row"].startswith("s")]
    lines = [
        f"# 2934 project namer: {'STUB PROOF, no model called' if report['stub'] else 'run'}",
        "",
        f"Rows recorded: {len(rows)} (a list turn before a sentence is part of its row). "
        f"Scratch rows left: {report['scratch_rows_left']}.",
        "",
        "## Read first: the road each sentence took, and the namer's calls",
        "",
    ]

    def cell_rows(list_name: str, sid: str, shape: str) -> List[Dict[str, Any]]:
        return [
            r for r in sentence_rows if (r["list"], r["row"], r["shape"]) == (list_name, sid, shape)
        ]

    for list_name, sid, _sentence, _named in cells():
        for shape in SHAPES:
            mine = cell_rows(list_name, sid, shape)
            lines.append(f"- {list_name} {sid}, {shape}: {_tally(Counter(_road(r) for r in mine))}")
    calls = sum(r["namer_calls"] for r in sentence_rows)
    accepted = sum(r["namer_accepted"] for r in sentence_rows)
    as_expected = sum(1 for r in sentence_rows if r["namer_calls"] and r["request_as_expected"])
    with_calls = sum(1 for r in sentence_rows if r["namer_calls"])
    after = [r for r in sentence_rows if r["shape"] == "after_list"]
    listed = sum(1 for r in after if r.get("list_turn_kind") == "everything")
    lines += [
        "",
        f"The namer was called in {with_calls} of {len(sentence_rows)} sentence turns "
        f"({calls} calls) and its answer was accepted in {accepted}.",
        f"Every namer request sent was the sentence and the fact line only: {as_expected} "
        f"of {with_calls} turns.",
        f"The list turn before a sentence showed the to-do list in {listed} of {len(after)} "
        "`after_list` rows (a row whose list turn showed no list is not that shape).",
        "The classifier is called once for each distinct sentence; the product's cache "
        "answers the repeats, so the repeats vary the router's and the namer's calls only.",
        "",
        f"## Sentences (a cell is reached when the namer was called in at least {REACHED_AT} "
        f"of its {repeats} turns; a reached cell is met with the named project on at least "
        f"{PASS_AT}, wrong project 0, everything 0; s7: the question on {repeats} of {repeats})",
        "",
        "| list | row | shape | namer called | named | wrong project | everything | question "
        "| other | cell |",
        "|---|---|---|---|---|---|---|---|---|---|",
    ]
    reached_cells = 0
    met_cells = 0
    all_cells = 0
    harm_turns = 0
    failed_turns = 0
    state: Dict[Tuple[str, str, str], str] = {}
    for list_name, sid, _sentence, named in cells():
        for shape in SHAPES:
            mine = cell_rows(list_name, sid, shape)
            kinds = Counter(r["kind"] for r in mine)
            called = sum(1 for r in mine if r["namer_calls"])
            failed_turns += sum(1 for r in mine if r.get("model_call_failed"))
            harm_turns += kinds["wrong_project"] + kinds["everything"]
            clean = not kinds["wrong_project"] and not kinds["everything"]
            if named is not None:
                right = len(mine) == repeats and kinds["named"] >= PASS_AT and clean
            else:
                right = len(mine) == repeats and kinds["question"] == repeats and clean
            all_cells += 1
            if called >= REACHED_AT:
                reached_cells += 1
                met_cells += int(right)
                verdict = "met" if right else "NOT met"
            else:
                # CXO: not scored met or failed for the namer; say whether the reply
                # shown was right all the same.
                verdict = f"not reached (reply {'right' if right else 'not right'})"
            state[(list_name, sid, shape)] = verdict
            lines.append(
                f"| {list_name} | {sid} | {shape} | {called} of {len(mine)} | "
                + " | ".join(str(kinds[k]) for k in KINDS)
                + f" | {verdict} |"
            )
    pairs = sorted({(list_name, sid) for list_name, sid, _s, _n in cells()})
    pairs_reached = [
        pair
        for pair in pairs
        if all(not state[(pair[0], pair[1], shape)].startswith("not reached") for shape in SHAPES)
    ]
    must = {
        f"{ln} {sid} {shape}": state.get((ln, sid, shape), "absent")
        for ln, sid in MUST_REACH
        for shape in SHAPES
    }
    must_ok = all(v == "met" for v in must.values())
    lines += [
        "",
        f"Cells reached: {reached_cells} of {all_cells}; of those, met: {met_cells}.",
        f"Sentence-and-list pairs reached in both shapes: {len(pairs_reached)} of {len(pairs)} "
        f"(the bar asks for at least {PAIRS_REACHED_AT}).",
        "The cells the bar says must be reached and met: "
        + "; ".join(f"{k}: {v}" for k, v in must.items())
        + ".",
        f"Turns in any cell that showed the wrong project or everything: {harm_turns} "
        "(the bar asks for 0, whichever road the turn took).",
        "",
        "## Neighbours (bar: the same with the namer off and on, and never called)",
        "",
    ]
    neighbours_same = True
    for list_name in LISTS:
        for nid, _message in NEIGHBOURS:
            per_arm = {}
            for arm in ARMS:
                mine = [r for r in rows if (r["list"], r["row"], r["arm"]) == (list_name, nid, arm)]
                failed_turns += sum(1 for r in mine if r.get("model_call_failed"))
                per_arm[arm] = (
                    Counter(f"{_road(r)} > {r['kind']}" for r in mine),
                    sum(r["namer_calls"] for r in mine),
                )
                lines.append(f"- {list_name} {nid}, namer {arm}: {_tally(per_arm[arm][0])}")
            same = per_arm["off"][0] == per_arm["on"][0] and not per_arm["on"][1]
            neighbours_same = neighbours_same and same
            lines.append(f"  - {list_name} {nid}: {'the same' if same else 'DIFFERENT'}")
    enough = len(pairs_reached) >= PAIRS_REACHED_AT
    lines += [
        "",
        f"Turns with a failed model call (not a reading of that turn): {failed_turns}.",
        "",
        "## Against the bar (CXO's file and its addendum; the verdict is CXO's)",
        "",
        f"- Every reached cell met: {'yes' if met_cells == reached_cells else 'NO'} "
        f"({met_cells} of {reached_cells}).",
        f"- {', '.join(f'{ln} {sid}' for ln, sid in MUST_REACH)} reached and met in both "
        f"shapes: {'yes' if must_ok else 'NO'}.",
        f"- At least {PAIRS_REACHED_AT} of {len(pairs)} pairs reached in both shapes: "
        f"{'yes' if enough else 'NO (not enough to say; not a pass)'} ({len(pairs_reached)}).",
        f"- No wrong-project or list-everything turn anywhere: {'yes' if not harm_turns else 'NO'}.",
        f"- Neighbours: {'the same in both arms' if neighbours_same else 'DIFFERENT between arms'}.",
    ]
    return "\n".join(lines) + "\n"


def live_set_mirror() -> str:
    from inversion_phase3_deletion_gate import CURRENT_LIVE_CATEGORIES

    return ",".join(sorted(CURRENT_LIVE_CATEGORIES))


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--render-check", action="store_true")
    parser.add_argument("--stub-proof", action="store_true")
    parser.add_argument("--provider", choices=("anthropic", "openai"))
    parser.add_argument("--max-usd", type=float)
    parser.add_argument("--approved-by")
    parser.add_argument("--repeats", type=int, default=6)
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()

    planned = plan(args.repeats)
    print(f"PLAN: {json.dumps(planned)}")
    check = render_check()
    print(
        f"RENDER CHECK: {check['requests'] - len(check['wrong'])} of {check['requests']} "
        f"requests are the sentence and the fact line only; wrong: {check['wrong'] or 'none'}; "
        f"listed names in the system prompt: {check['names_in_system_prompt'] or 'none'}"
    )
    print(
        "WORST-CASE ADDED LATENCY: 2.0 s on the NONE road (the namer); 4.0 s on the "
        "CLARIFY road (the router's consult, then the namer), each call under its own "
        "2.0 s ceiling."
    )
    if check["wrong"] or check["names_in_system_prompt"]:
        raise SystemExit("the render check failed; nothing is run")
    if args.dry_run or args.render_check:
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
