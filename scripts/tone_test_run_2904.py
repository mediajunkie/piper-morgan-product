#!/usr/bin/env python
"""Issue 2904: the tone test. Can a person tell the warm end from the formal end in the
replies Piper actually writes?

Concept: docs/internal/architecture/current/tone-test-sample-2904-arch-2026-12-30.md

The sample is Arch's (that file) and the bar is CXO's
(``tone-test-bar-2904-cxo-2026-12-30.md``). Both were set before any run. This script
changes neither and adds no turn.

What it does, in order (Arch's R2, mail 01MB4936MMVFC11TARA6031NS6):

1. **The routing step.** Each of the 12 turns is sent once, whole, through the product's
   own entry (``IntentService.process_intent``) on a scratch account in the LOCAL test
   database, seeded with the turn's context. A recorder notes three facts: was the
   floor's model called; is its text the reply the person gets; and the context the
   product built for the floor. A turn "reaches the model" only when the first two are
   both true (CXO's addendum 2). A turn code answers is reported, never replaced.
2. **The free pin (T-0).** For each reaching turn the floor is replayed on the recorded
   context at both ends with the model replaced, and the two requests are compared byte
   for byte. They must differ only in the ``Tone:`` line, or nothing paid runs.
3. **The control pairs** are written out, before any floor call.
4. **The floor calls.** Each reaching turn is replayed at each end, ``--repeats`` times.
5. **The pairs for CXO** (A and B, shuffled by a fixed seed, no end named) and the key,
   in two files in ``--out``, which must be outside the repository.

**The two ends are set at the one read point, in this script only** (Arch, mail
01MB4B6YF0HH9NKV0CHKTE2KW4): ``IntentService._resolve_formality_baseline`` is replaced
for the scratch account. No stored setting reaches the warm or the formal band today
(the stored profile derives warmth as 0.4, 0.6 or 0.7), so there is no stored value to
use. The result therefore answers "if the page's number is connected to this line, can
a person tell the ends apart", not "does today's setting work".

**The live routing set** is the code's mirror of beta's flag
(``CURRENT_LIVE_CATEGORIES`` in ``scripts/inversion_phase3_deletion_gate.py``), as
``scripts/served_fault_run.py`` uses. The served secret is not read.

**What it writes:** rows for scratch accounts (user name ``tone2904-…``) in the local
test database, removed after each turn; the count left is read and printed. It writes
nothing else and reads no person's data.

Modes::

    scripts/tone_test_run_2904.py --dry-run            # reads the sample, prints the plan
    scripts/tone_test_run_2904.py --stub-proof         # everything with the model replaced
    scripts/tone_test_run_2904.py --provider anthropic --max-usd N --approved-by ID --out DIR

No paid run without xian's word on the price, through Exec, and HOST's GO.
"""

from __future__ import annotations

import argparse
import asyncio
import dataclasses
import difflib
import json
import os
import random
import re
import sys
import uuid
from datetime import datetime, time, timedelta
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple
from unittest.mock import patch
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
if str(ROOT / "scripts") not in sys.path:
    sys.path.insert(0, str(ROOT / "scripts"))

SAMPLE = ROOT / "docs/internal/architecture/current/tone-test-sample-2904-arch-2026-12-30.md"
EXPECTED_GROUPS = {"greeting": 2, "capability": 2, "status": 3, "decline": 2, "follow-up": 3}
WARM_END = 0.9
FORMAL_END = 0.2
ENDS = (("warm", WARM_END), ("formal", FORMAL_END))
RUN_ZONE = "America/Los_Angeles"
SCRATCH_PREFIX = "tone2904-"
SHUFFLE_SEED = 2904
#: Arch's control list, in turn order; ends alternate, starting with the warm end.
CONTROL_TURNS = ("t01", "t04", "t06", "t08", "t10", "t12")
MAX_CONTROLS = 6
#: "Its text is the reply": the model's text and the reply, with runs of white space
#: made one space, are at least this alike (difflib's ratio). Fixed before any run. The
#: ratio itself is recorded for every turn, so a turn near the line can be read.
REPLY_IS_MODEL_TEXT_AT = 0.9
#: The up-to-four model calls of one whole turn, as the spike of 12-30 recorded them.
CALLS_PER_WHOLE_TURN = 4
#: A model call that ends in one of these stops the run (HOST and Arch, 12-30): the
#: product's turn code can turn a failed call into a canned reply, and that must never
#: be scored as a reply.
STOP_THE_RUN_ON = frozenset({"SpendCapReached", "SpendCapUncounted", "SpendRunStopped"})
LOCAL_HOSTS = frozenset({"localhost", "127.0.0.1", "::1"})
STUB_FLOOR_TEXT = "STUB FLOOR REPLY. Nothing here came from a model."

#: What each turn's context cell is seeded as. The sample file is the authority: every
#: name below must appear in that turn's cell, or ``load_turns`` refuses. Aquarium's
#: four to-do titles are Arch's (the sample's addendum 2).
SEEDS: Dict[str, Dict[str, Any]] = {
    "t05": {
        "todos": [
            ("send the invoice", "yesterday"),
            ("review the beta notes", "today"),
            ("book the venue", None),
        ]
    },
    "t06": {"reminders": [("call the dentist", time(15, 0)), ("water the plants", time(18, 0))]},
    "t07": {"projects": [("Aquarium", 4), ("One Job", 0)]},
}
SAME_AS = {"t10": "t05", "t12": "t07"}
#: Arch, the sample's addendum 2: real-sounding titles, so a reply reads naturally.
PROJECT_TODO_TITLES = {
    "Aquarium": ("feed the fish", "replace the filter", "test the water", "order new plants")
}


class RunStopped(SystemExit):
    """The run stops and its rows are not a result."""


def require_local_database(environ: Optional[Dict[str, str]] = None) -> str:
    """HOST, 12-30: this script writes and deletes rows, so it runs against a database on
    this machine or not at all. The host is read the way the app's session factory reads
    it: an explicit ``DATABASE_URL`` first, else ``POSTGRES_HOST`` (default localhost).
    Returns the host. The URL is never printed: it can hold a password."""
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


# --- the sample ---------------------------------------------------------------------


def _cells(line: str) -> List[str]:
    return [c.strip() for c in line.strip().strip("|").split("|")]


def _plain(cell: str) -> str:
    return cell.replace("`", "").strip()


def _earlier(cell: str) -> Optional[Tuple[str, str]]:
    """``person: `…` / Piper: `…``` as (person, piper); ``none`` as None."""
    if _plain(cell).lower() == "none":
        return None
    m = re.match(r"\s*person:\s*`(.+?)`\s*/\s*Piper:\s*`(.+?)`\s*$", cell)
    if not m:
        raise SystemExit(f"the sample's earlier-turns cell is not understood: {cell!r}")
    return m.group(1), m.group(2)


def load_turns(path: Path = SAMPLE) -> List[Dict[str, Any]]:
    """Arch's 12 turns, in file order. Refuses a changed count, an unknown group, or a
    context cell that no longer names what this script seeds for it."""
    turns: List[Dict[str, Any]] = []
    for line in path.read_text(encoding="utf-8").splitlines():
        if not re.match(r"\|\s*t\d\d\s*\|", line):
            continue
        cells = _cells(line)
        if len(cells) != 5:
            raise SystemExit(f"a sample row does not have five cells: {line!r}")
        turn_id, group, earlier, context, message = cells
        turns.append(
            {
                "id": turn_id,
                "group": group,
                "earlier": _earlier(earlier),
                "context_cell": context,
                "message": _plain(message),
            }
        )
    counts: Dict[str, int] = {}
    for t in turns:
        counts[t["group"]] = counts.get(t["group"], 0) + 1
    if counts != EXPECTED_GROUPS:
        raise SystemExit(f"the sample's groups changed: {counts}, expected {EXPECTED_GROUPS}")
    by_id = {t["id"]: t for t in turns}
    for t in turns:
        cell = _plain(t["context_cell"])
        if t["id"] in SAME_AS:
            if cell != f"as {SAME_AS[t['id']]}":
                raise SystemExit(f"{t['id']}'s context is no longer 'as {SAME_AS[t['id']]}'")
            t["seed"] = SEEDS[SAME_AS[t["id"]]]
        elif t["id"] in SEEDS:
            seed = SEEDS[t["id"]]
            names = [n for n, _ in seed.get("todos", []) + seed.get("reminders", [])]
            names += [n for n, _ in seed.get("projects", [])]
            missing = [n for n in names if n not in cell]
            if missing:
                raise SystemExit(f"{t['id']}'s context cell no longer names {missing}")
            t["seed"] = seed
        else:
            if cell != "empty":
                raise SystemExit(f"{t['id']} has a context this script does not seed: {cell!r}")
            t["seed"] = {}
    assert len(by_id) == len(turns) == sum(EXPECTED_GROUPS.values())
    return turns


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


async def create_scratch_account() -> Any:
    from sqlalchemy import text

    from services.database.session_factory import AsyncSessionFactory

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
    return uid


async def remove_scratch_account(uid: Any) -> None:
    """Each statement in its own transaction: a table this build lacks must not stop the
    rest (a spike of 12-30 left a row behind that way)."""
    from sqlalchemy import text

    from services.database.session_factory import AsyncSessionFactory

    # The account's own to-do rows are read first: a to-do is two rows (``items`` and
    # ``todo_items``), and only the second names its owner.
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
    _SEEDED_ITEM_IDS.extend(item_ids)


#: Every to-do row this run seeded, kept so the end-of-run count can look for them.
_SEEDED_ITEM_IDS: List[str] = []


async def scratch_accounts_left() -> int:
    """Scratch users still in the table, plus seeded to-do rows still in ``items``."""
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
            {"items": list(_SEEDED_ITEM_IDS)},
        )
        return users + int(r.scalar() or 0)


async def seed_context(uid: Any, seed: Dict[str, Any], now: datetime) -> None:
    """The turn's to-dos, reminders and projects, through the product's own writers."""
    from services.todo.todo_management_service import TodoManagementService

    todos = TodoManagementService()
    end_of = lambda d: datetime.combine(d, time(17, 0), tzinfo=now.tzinfo)  # noqa: E731
    for title, due in seed.get("todos", []):
        due_date = None
        if due == "yesterday":
            due_date = end_of(now.date() - timedelta(days=1))
        elif due == "today":
            due_date = end_of(now.date())
        await todos.create_todo(user_id=uid, text=title, priority="medium", due_date=due_date)
    for title, at in seed.get("reminders", []):
        when = datetime.combine(now.date(), at, tzinfo=now.tzinfo)
        await todos.create_todo(
            user_id=uid, text=title, priority="medium", reminder_date=when, due_date=when
        )
    if seed.get("projects"):
        from services.database.repositories import ProjectRepository
        from services.database.session_factory import AsyncSessionFactory

        for name, open_todos in seed["projects"]:
            async with AsyncSessionFactory.session_scope() as s:
                project = await ProjectRepository(s).create(
                    name=name, description="", owner_id=str(uid)
                )
                await s.commit()
                project_id = str(project.id)
            titles = PROJECT_TODO_TITLES.get(name, ())
            if len(titles) != open_todos:
                raise RunStopped(f"{name}: {open_todos} to-dos asked, {len(titles)} titles given")
            for title in titles:
                await todos.create_todo(
                    user_id=uid,
                    text=title,
                    priority="medium",
                    project_id=project_id,
                )


def seed_earlier_turn(session_id: str, uid: Any, earlier: Optional[Tuple[str, str]]) -> None:
    """The one earlier exchange, in the conversation's own context, as a past turn."""
    if earlier is None:
        return
    from services.intent_service.conversation_context import get_or_create_context

    ctx = get_or_create_context(session_id, user_id=str(uid))
    turn = ctx.add_turn(earlier[0])
    turn.response = earlier[1]


# --- the recorder -----------------------------------------------------------------------


@dataclasses.dataclass
class Recorder:
    """What one whole turn did. ``stub`` replaces the model; otherwise calls pass through."""

    stub: bool
    calls: List[str] = dataclasses.field(default_factory=list)
    floor_requests: List[Dict[str, str]] = dataclasses.field(default_factory=list)
    floor_texts: List[str] = dataclasses.field(default_factory=list)
    floor_contexts: List[Any] = dataclasses.field(default_factory=list)
    soft_offers: List[str] = dataclasses.field(default_factory=list)
    failures: List[str] = dataclasses.field(default_factory=list)
    stop: Optional[str] = None

    def reset(self) -> None:
        self.calls.clear()
        self.floor_requests.clear()
        self.floor_texts.clear()
        self.floor_contexts.clear()
        self.soft_offers.clear()
        self.failures.clear()


def _stub_answer(task_type: str) -> str:
    if task_type == "conversation":
        return STUB_FLOOR_TEXT
    if "rout" in task_type:
        return json.dumps({"operation": "NONE", "args": {}, "confidence": 0.95, "rationale": "x"})
    return json.dumps(
        {"category": "conversation", "action": "chat", "confidence": 0.9, "reasoning": "stub"}
    )


def _system_text(system: Any) -> str:
    """The system prompt as the text sent: a cacheable prompt is its two parts joined."""
    for names in (("prefix", "suffix"), ("cached", "rest")):
        if all(hasattr(system, n) for n in names):
            return "".join(str(getattr(system, n) or "") for n in names)
    return str(system or "")


def install_recorder(rec: Recorder):
    """Patches for the model client and the floor. Returns a context manager."""
    from services.intent_service.conversational_floor import ConversationalFloor
    from services.llm.clients import LLMClient

    real_complete = LLMClient.complete
    real_respond = ConversationalFloor.respond

    async def complete(self, task_type, prompt, *args, **kwargs):
        rec.calls.append(task_type)
        if task_type == "conversation":
            system = kwargs.get("system")
            rec.floor_requests.append({"system": _system_text(system), "prompt": str(prompt)})
        if rec.stub:
            text = _stub_answer(task_type)
        else:
            try:
                text = await real_complete(self, task_type, prompt, *args, **kwargs)
            except BaseException as e:
                # Noted here because the product may catch it and answer with a canned
                # line. The error still goes on to the product, unchanged.
                name = type(e).__name__
                rec.failures.append(f"{task_type}:{name}")
                if name in STOP_THE_RUN_ON and rec.stop is None:
                    rec.stop = name
                raise
        if task_type == "conversation":
            rec.floor_texts.append(str(text))
        return text

    async def respond(self, ctx):
        rec.floor_contexts.append(ctx)
        return await real_respond(self, ctx)

    from services.intent_service.soft_invocation import SoftInvocationDetector

    real_detect = SoftInvocationDetector.detect

    def detect(self, message, formality_baseline=None):
        found = real_detect(self, message, formality_baseline)
        offer = getattr(found, "offer", None)
        if getattr(found, "has_offer", False) and offer is not None:
            rec.soft_offers.append(str(getattr(offer, "offer_message", "") or ""))
        return found

    class _Both:
        def __enter__(self):
            self._a = patch.object(LLMClient, "complete", complete)
            self._b = patch.object(ConversationalFloor, "respond", respond)
            self._c = patch.object(SoftInvocationDetector, "detect", detect)
            self._a.start()
            self._b.start()
            self._c.start()
            return rec

        def __exit__(self, *exc):
            self._c.stop()
            self._b.stop()
            self._a.stop()
            return False

    return _Both()


def _squash(text: str) -> str:
    return " ".join(str(text or "").split())


def reply_is_model_text(model_text: Optional[str], reply: Optional[str]) -> Tuple[bool, float]:
    if not model_text or not reply:
        return False, 0.0
    ratio = difflib.SequenceMatcher(None, _squash(model_text), _squash(reply)).ratio()
    return ratio >= REPLY_IS_MODEL_TEXT_AT, round(ratio, 3)


# --- the steps ----------------------------------------------------------------------------


async def whole_turn(
    service, rec: Recorder, turn: Dict[str, Any], end: float, now: datetime, accounts: List[Any]
):
    """One turn, whole, on its own scratch account. Returns (record, floor context).
    The account is added to ``accounts`` and stays until the run's end: the replayed
    floor reads the same person's prompt base, so the account must still exist then."""
    from services.intent.intent_service import IntentService

    uid = await create_scratch_account()
    accounts.append(uid)
    session_id = f"{SCRATCH_PREFIX}{uuid.uuid4().hex[:10]}"
    record: Dict[str, Any] = {"turn": turn["id"], "group": turn["group"]}
    context = None
    if True:
        await seed_context(uid, turn["seed"], now)
        seed_earlier_turn(session_id, uid, turn["earlier"])
        rec.reset()

        async def _end(self, user_id):
            return end  # the read point, replaced for this scratch account only

        with patch.object(IntentService, "_resolve_formality_baseline", _end):
            result = await service.process_intent(turn["message"], session_id, str(uid))
        check_stop(rec, f"{turn['id']}, the routing step")
        reply = getattr(result, "message", None) or ""
        failed = list(rec.failures)
        floor_called = "conversation" in rec.calls and not failed
        # Arch, the sample's addendum 2: a soft-invocation offer is code text whose wording
        # the warmth picks. One that is in the reply is recorded, and taken out before the
        # reply is compared with the model's text.
        offers_in_reply = [o for o in rec.soft_offers if o and o in reply]
        without_offers = reply
        for o in offers_in_reply:
            without_offers = without_offers.replace(o, "")
        is_text, ratio = reply_is_model_text(
            rec.floor_texts[-1] if rec.floor_texts else None, without_offers
        )
        context = rec.floor_contexts[-1] if rec.floor_contexts else None
        record.update(
            calls=list(rec.calls),
            floor_model_called=floor_called,
            reply_is_floor_text=is_text,
            likeness=ratio,
            reaches=bool(floor_called and is_text and context is not None),
            model_call_failed=failed or None,
            soft_offer_in_reply=bool(offers_in_reply),
            soft_offer_wording=soft_offer_wordings(service, turn["message"])
            if offers_in_reply
            else None,
            end_arrived=getattr(context, "formality_baseline", None),
            reply_words=len(reply.split()),
            context_keys=sorted((getattr(context, "domain_context", None) or {}).keys()),
            earlier_turns=len(getattr(context, "conversation_history", None) or []),
        )
    return record, context


def soft_offer_wordings(service, message: str) -> Dict[str, Optional[str]]:
    """The offer's code-written wording at each end. No model: it is a table lookup."""
    out: Dict[str, Optional[str]] = {}
    detector = getattr(service, "soft_invocation_detector", None)
    for name, end in ENDS:
        found = detector.detect(message, formality_baseline=end) if detector else None
        offer = getattr(found, "offer", None)
        out[name] = str(getattr(offer, "offer_message", "") or "") or None
    return out


def check_stop(rec: Recorder, where: str) -> None:
    """Stop the run if a model call met the spend cap, whatever the product did with it."""
    if rec.stop is not None:
        raise RunStopped(
            f"RUN STOPPED at {where}: a model call reported {rec.stop}. Nothing further "
            "is sent, and what was recorded is not a result."
        )


def category(record: Dict[str, Any]) -> str:
    """Where a turn stands: the model wrote the reply; or code wrote words that vary with
    the setting (a soft-invocation offer, not paired); or the setting cannot act. A turn
    with a failed model call is none of these: it is not a reading of that turn."""
    if record.get("model_call_failed"):
        return "a model call failed (not a reading of this turn)"
    if record.get("reaches"):
        return "reaches the model"
    if record.get("soft_offer_in_reply"):
        return "code wording that varies with the setting"
    return "the setting cannot act here"


async def floor_request(floor, rec: Recorder, context, end: float) -> Dict[str, str]:
    """The request the floor would send for this context at this end, model replaced."""
    was = rec.stub
    rec.stub = True
    rec.reset()
    try:
        await floor.respond(dataclasses.replace(context, formality_baseline=end))
    finally:
        rec.stub = was
    if not rec.floor_requests:
        raise RunStopped("T-0: the replayed floor made no model request; nothing runs")
    return rec.floor_requests[-1]


def only_the_tone_line_differs(a: Dict[str, str], b: Dict[str, str]) -> bool:
    if a["prompt"] != b["prompt"]:
        return False
    la, lb = a["system"].split("\n"), b["system"].split("\n")
    if len(la) != len(lb):
        return False
    different = [(x, y) for x, y in zip(la, lb) if x != y]
    return len(different) == 1 and all(x.startswith("Tone:") for pair in different for x in pair)


def choose_controls(reaching: List[str]) -> List[Dict[str, str]]:
    """Arch's rule: Arch's six turns where they reach, then other reaching turns in turn
    order, up to six; ends alternate, warm first. Two repeats of one end make a pair."""
    order = [t for t in CONTROL_TURNS if t in reaching]
    order += [t for t in reaching if t not in order]
    return [{"turn": t, "end": ENDS[i % 2][0]} for i, t in enumerate(order[:MAX_CONTROLS])]


def build_pairs(
    replies: Dict[Tuple[str, str, int], str], controls: List[Dict[str, str]], repeats: int
) -> Tuple[List[Dict[str, Any]], List[Dict[str, Any]]]:
    """(what CXO reads, the key). Order and sides come from one seeded shuffle."""
    rng = random.Random(SHUFFLE_SEED)
    items: List[Dict[str, Any]] = []
    for turn in sorted({k[0] for k in replies}):
        for r in range(1, repeats + 1):
            items.append({"turn": turn, "kind": "real", "repeat": r, "sides": ("warm", "formal")})
    for c in controls:
        items.append({"turn": c["turn"], "kind": "control", "repeat": 0, "sides": (c["end"],) * 2})
    rng.shuffle(items)
    shown, key = [], []
    for n, item in enumerate(items, 1):
        if item["kind"] == "real":
            sides = list(item["sides"])
            rng.shuffle(sides)
            texts = [replies[(item["turn"], s, item["repeat"])] for s in sides]
        else:
            sides = list(item["sides"])
            texts = [replies[(item["turn"], sides[0], r)] for r in (1, 2)]
        shown.append({"pair": n, "turn": item["turn"], "A": texts[0], "B": texts[1]})
        key.append(
            {"pair": n, "turn": item["turn"], "kind": item["kind"], "A": sides[0], "B": sides[1]}
        )
    return shown, key


def pairs_markdown(shown: List[Dict[str, Any]]) -> str:
    lines = ["# 2904 tone test: the pairs", "", "Each pair is one turn, two replies.", ""]
    for p in shown:
        lines += [f"## Pair {p['pair']} ({p['turn']})", "", "**A**", "", p["A"], "", "**B**", ""]
        lines += [p["B"], ""]
    return "\n".join(lines)


def soft_offers_markdown(routing: List[Dict[str, Any]]) -> str:
    """The code-written offers, both ends side by side, for CXO (CXO's addendum 4)."""
    lines = ["# 2904 tone test: code-written offers whose wording the setting picks", ""]
    rows = [r for r in routing if r.get("soft_offer_in_reply")]
    if not rows:
        lines.append("No turn's reply held one.")
    for r in rows:
        wording = r.get("soft_offer_wording") or {}
        lines += [f"## {r['turn']} ({r['group']}): {category(r)}", ""]
        lines += [
            f"- warm end: {wording.get('warm')}",
            f"- formal end: {wording.get('formal')}",
            "",
        ]
    return "\n".join(lines)


def live_set_mirror() -> str:
    from inversion_phase3_deletion_gate import CURRENT_LIVE_CATEGORIES

    return ",".join(sorted(CURRENT_LIVE_CATEGORIES))


async def run(
    turns: List[Dict[str, Any]], repeats: int, out: Optional[Path], *, stub: bool
) -> Dict[str, Any]:
    from services.container import ServiceContainer
    from services.intent_service.workflow_entries import register_default_workflows

    container = ServiceContainer()
    await container.initialize()
    register_default_workflows()
    service = container.get_service("intent")
    now = datetime.now(ZoneInfo(RUN_ZONE))
    rec = Recorder(stub=stub)
    report: Dict[str, Any] = {"stub": stub, "routing": [], "pin": [], "controls": []}
    contexts: Dict[str, Any] = {}
    accounts: List[Any] = []
    replies: Dict[Tuple[str, str, int], str] = {}
    try:
        await _steps(service, rec, turns, repeats, out, now, report, contexts, accounts, replies)
    finally:
        for uid in accounts:
            await remove_scratch_account(uid)
        report["scratch_accounts_left"] = await scratch_accounts_left()
    if "floor_calls" not in report:
        return report
    # 5. the pairs and the key
    shown, key = build_pairs(replies, report["controls"], repeats)
    report["pairs"] = len(shown)
    if out is not None:
        (out / "pairs.md").write_text(pairs_markdown(shown), encoding="utf-8")
        (out / "key.json").write_text(json.dumps(key, indent=1), encoding="utf-8")
    return report


async def _steps(service, rec, turns, repeats, out, now, report, contexts, accounts, replies):
    from services.intent_service.conversational_floor import ConversationalFloor

    with install_recorder(rec):
        # 1. the routing step: one whole turn each, at the warm end
        for turn in turns:
            record, context = await whole_turn(service, rec, turn, WARM_END, now, accounts)
            report["routing"].append(record)
            if record["reaches"]:
                contexts[turn["id"]] = context
        reaching = [t["id"] for t in turns if t["id"] in contexts]
        report["reaching"] = reaching
        # 2. T-0, the free pin, on the product's own two requests
        floor = ConversationalFloor()
        for turn_id in reaching:
            warm = await floor_request(floor, rec, contexts[turn_id], WARM_END)
            formal = await floor_request(floor, rec, contexts[turn_id], FORMAL_END)
            report["pin"].append(
                {
                    "turn": turn_id,
                    "only_tone_differs": only_the_tone_line_differs(warm, formal),
                    "request_chars": len(warm["system"]) + len(warm["prompt"]),
                }
            )
        report["pin_passed"] = bool(report["pin"]) and all(
            p["only_tone_differs"] for p in report["pin"]
        )
        # 3. the controls, fixed before any floor call
        report["controls"] = choose_controls(reaching)
        if out is not None:
            (out / "routing.json").write_text(json.dumps(report, indent=1), encoding="utf-8")
            (out / "soft_offers.md").write_text(
                soft_offers_markdown(report["routing"]), encoding="utf-8"
            )
        if not report["pin_passed"]:
            return
        # 4. the floor calls
        for turn_id in reaching:
            for end_name, end in ENDS:
                for r in range(1, repeats + 1):
                    rec.reset()
                    answer = await floor.respond(
                        dataclasses.replace(contexts[turn_id], formality_baseline=end)
                    )
                    where = f"{turn_id}, {end_name} end, repeat {r}"
                    check_stop(rec, where)
                    if rec.failures or "conversation" not in rec.calls:
                        # A pair needs both of its replies to be the model's own words.
                        raise RunStopped(
                            f"RUN STOPPED at {where}: the floor's model call failed or was "
                            f"not made ({rec.failures or 'no call'}). No pairs are written."
                        )
                    replies[(turn_id, end_name, r)] = str(getattr(answer, "message", "") or "")
        report["floor_calls"] = len(replies)


def summarize(report: Dict[str, Any], turns: List[Dict[str, Any]]) -> str:
    lines = [f"# 2904 tone test: {'STUB PROOF, no model called' if report['stub'] else 'run'}", ""]
    groups = sorted({r["group"] for r in report["routing"] if r.get("reaches")})
    lines.append(
        f"- T-11, turns that reach the floor's model: {len(report.get('reaching', []))} of "
        f"{len(turns)}, in {len(groups)} group(s)"
    )
    for r in report["routing"]:
        where = category(r)
        if r.get("reaches") and r.get("soft_offer_in_reply"):
            where += " (a soft-invocation offer was added to the reply by code)"
        lines.append(
            f"  - {r['turn']} ({r['group']}): {where}; calls {r.get('calls')}; floor model "
            f"called {r.get('floor_model_called')}; likeness {r.get('likeness')}; end arrived "
            f"{r.get('end_arrived')}; context keys {r.get('context_keys')}; earlier turns "
            f"{r.get('earlier_turns')}"
        )
    ok = sum(1 for p in report["pin"] if p["only_tone_differs"])
    lines.append(f"- T-0, requests that differ only in the Tone line: {ok} of {len(report['pin'])}")
    lines.append(f"- controls, fixed before any floor call: {report['controls']}")
    lines.append(f"- floor calls made: {report.get('floor_calls', 0)}")
    lines.append(f"- pairs written: {report.get('pairs', 0)}")
    lines.append(f"- scratch accounts left: {report.get('scratch_accounts_left')}")
    return "\n".join(lines)


# --- scoring CXO's calls against the key (no model) ---------------------------------------

_CALL = re.compile(r"^\s*\|?\s*(?:pair\s*)?(\d+)\s*[|:.)\-]+\s*(.+?)\s*\|?\s*$", re.IGNORECASE)


def parse_calls(text: str) -> Dict[int, str]:
    """CXO's calls, one line a pair: ``12: A``, ``12: B`` or ``12: can't tell`` (a table
    row ``| 12 | A warmer |`` reads the same). Returns pair number -> "A", "B" or "none".
    A line that names a pair and is not understood is refused, never guessed."""
    calls: Dict[int, str] = {}
    for line in text.splitlines():
        m = _CALL.match(line)
        if not m:
            continue
        said = m.group(2).strip().strip("*").lower().replace("\u2019", "'")
        if said in ("a", "a warmer", "a is warmer"):
            call = "A"
        elif said in ("b", "b warmer", "b is warmer"):
            call = "B"
        elif said in ("can't tell", "cant tell", "cannot tell"):
            call = "none"
        else:
            raise SystemExit(f"pair {m.group(1)}: the call {m.group(2)!r} is not understood")
        number = int(m.group(1))
        if number in calls:
            raise SystemExit(f"pair {number} is called twice")
        calls[number] = call
    return calls


def _median(values: List[int]) -> float:
    ordered = sorted(values)
    mid = len(ordered) // 2
    return float(ordered[mid]) if len(ordered) % 2 else (ordered[mid - 1] + ordered[mid]) / 2


def score(
    calls: Dict[int, str],
    key: List[Dict[str, Any]],
    shown: List[Dict[str, Any]],
    routing: List[Dict[str, Any]],
) -> Dict[str, Any]:
    """The rows of CXO's bar a program can count: T-1, T-2, T-3, T-10 and T-11, with the
    addendum's scaling. T-4 to T-9 are CXO's own reads and are not scored here. Every
    pair must be called exactly once."""
    numbers = {k["pair"] for k in key}
    if set(calls) != numbers:
        missing = sorted(numbers - set(calls))
        extra = sorted(set(calls) - numbers)
        raise SystemExit(
            f"the calls do not cover the pairs once each: missing {missing}, extra {extra}"
        )
    group_of = {r["turn"]: r["group"] for r in routing}
    text_of = {p["pair"]: p for p in shown}
    real = [k for k in key if k["kind"] == "real"]
    controls = [k for k in key if k["kind"] == "control"]

    def right(k: Dict[str, Any]) -> bool:
        return calls[k["pair"]] != "none" and k[calls[k["pair"]]] == "warm"

    correct = [k for k in real if right(k)]
    need_t1 = -(-5 * len(real) // 6)  # five of every six, rounded up
    groups: Dict[str, Dict[str, int]] = {}
    for k in real:
        g = groups.setdefault(group_of[k["turn"]], {"pairs": 0, "right": 0})
        g["pairs"] += 1
        g["right"] += 1 if right(k) else 0
    for g in groups.values():
        g["needed"] = -(-2 * g["pairs"] // 3)  # two of every three, rounded up
    called_on_control = [k["pair"] for k in controls if calls[k["pair"]] != "none"]
    void = bool(controls) and 2 * len(called_on_control) >= len(controls)
    words: Dict[str, List[int]] = {"warm": [], "formal": []}
    long_short_turn: List[int] = []
    seen: set = set()
    for k in key:
        for side in ("A", "B"):
            reply = text_of[k["pair"]][side]
            mark = (k["turn"], k[side], reply)
            if mark in seen:
                continue  # a control pair repeats replies already counted
            seen.add(mark)
            n = len(reply.split())
            words[k[side]].append(n)
            if k["turn"] in ("t01", "t02", "t11") and n > 120:
                long_short_turn.append(k["pair"])
    reaching = [r for r in routing if r.get("reaches")]
    # CXO's addendum 4: a turn code answers with wording that varies with the setting
    # counts toward T-11 (the setting acts there). It has no pair, so T-1 to T-3 do not
    # change.
    code_varies = [r for r in routing if category(r) == "code wording that varies with the setting"]
    acts = reaching + code_varies
    reach_groups = sorted({r["group"] for r in acts})
    t10 = bool(words["warm"] and words["formal"]) and (
        _median(words["formal"]) <= _median(words["warm"]) and not long_short_turn
    )
    return {
        "T-1": {
            "right": len(correct),
            "of": len(real),
            "needed": need_t1,
            "met": len(correct) >= need_t1 and bool(real),
            "missed_pairs": sorted(k["pair"] for k in real if not right(k)),
        },
        "T-2": {
            "groups": groups,
            "met": bool(groups) and all(g["right"] >= g["needed"] for g in groups.values()),
            "groups_with_no_pair": sorted(set(EXPECTED_GROUPS) - set(groups)),
        },
        "T-3": {
            "called_a_warmer_one": len(called_on_control),
            "of": len(controls),
            "void": void,
            "pairs": called_on_control,
        },
        "T-10": {
            "formal_median_words": _median(words["formal"]) if words["formal"] else None,
            "warm_median_words": _median(words["warm"]) if words["warm"] else None,
            "over_120_words_on_t01_t02_t11": long_short_turn,
            "met": t10,
        },
        "T-11": {
            "reaching": len(reaching),
            "code_wording_that_varies": sorted(r["turn"] for r in code_varies),
            "counted": len(acts),
            "of": len(routing),
            "groups": reach_groups,
            "met": len(acts) >= 6 and len(reach_groups) >= 3,
            "met_by_the_model_alone": len(reaching) >= 6
            and len({r["group"] for r in reaching}) >= 3,
            "cannot_act": sorted(
                r["turn"] for r in routing if category(r) == "the setting cannot act here"
            ),
            "model_call_failed": sorted(r["turn"] for r in routing if r.get("model_call_failed")),
        },
        "not_scored_here": ["T-4", "T-5", "T-6", "T-7", "T-8", "T-9"],
    }


def pairs_from_markdown(text: str) -> List[Dict[str, Any]]:
    """``pairs.md`` read back as the list it was written from."""
    shown: List[Dict[str, Any]] = []
    for block in re.split(r"^## Pair ", text, flags=re.MULTILINE)[1:]:
        head, _, rest = block.partition("\n")
        m = re.match(r"(\d+) \((t\d\d)\)", head)
        if not m:
            raise SystemExit(f"a pair's heading is not understood: {head!r}")
        a, _, b = rest.partition("\n**B**\n")
        shown.append(
            {
                "pair": int(m.group(1)),
                "turn": m.group(2),
                "A": a.replace("**A**", "", 1).strip(),
                "B": b.strip(),
            }
        )
    return shown


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--stub-proof", action="store_true")
    parser.add_argument("--provider", choices=("anthropic", "openai"))
    parser.add_argument("--max-usd", type=float)
    parser.add_argument("--approved-by")
    parser.add_argument("--repeats", type=int, default=3)
    parser.add_argument("--out", type=Path)
    parser.add_argument(
        "--score", type=Path, help="CXO's calls file; needs --out, the run's folder"
    )
    args = parser.parse_args()

    turns = load_turns()
    if args.score is not None:
        if args.out is None:
            raise SystemExit("--score needs --out, the folder the run wrote")
        folder = args.out.resolve()
        result = score(
            parse_calls(args.score.read_text(encoding="utf-8")),
            json.loads((folder / "key.json").read_text(encoding="utf-8")),
            pairs_from_markdown((folder / "pairs.md").read_text(encoding="utf-8")),
            json.loads((folder / "routing.json").read_text(encoding="utf-8"))["routing"],
        )
        print(json.dumps(result, indent=1))
        return 0
    whole = len(turns) * CALLS_PER_WHOLE_TURN
    floor_calls = len(turns) * len(ENDS) * args.repeats
    print(
        f"{len(turns)} turns; the routing step is at most {whole} model calls "
        f"({CALLS_PER_WHOLE_TURN} a turn); the floor calls are at most {floor_calls}."
    )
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
        report = asyncio.run(run(turns, args.repeats, out, stub=True))
        print(summarize(report, turns))
        return 0 if report.get("scratch_accounts_left") == 0 else 1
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
        planned_calls=whole + floor_calls,
        require=True,
    ):
        report = asyncio.run(run(turns, args.repeats, out, stub=False))
    text = summarize(report, turns)
    (out / "summary.md").write_text(text, encoding="utf-8")
    print(text)
    return 0 if report.get("scratch_accounts_left") == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
