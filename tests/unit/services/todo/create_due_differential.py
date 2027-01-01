"""The differential run for a to-do create's due decision (step 0, issue 2945).

Not a test: pytest does not collect it. It puts the same message, router arguments,
zone and clock through the direct create and the consent question on whichever tree
is the working directory, with the store, the person's projects, the zone and the
clock replaced, and prints one JSON line per case: the stored values, the reply, the
question and the bound record. No model, no database, no network.

Run it once on each of two trees and compare the outputs (Arch's condition on step
0, 2027-01-01: the bar is 0 differences):

    cd <tree A> && PYTHONPATH=. python tests/unit/services/todo/create_due_differential.py | grep '^{' > a.jsonl
    cd <tree B> && PYTHONPATH=. python tests/unit/services/todo/create_due_differential.py | grep '^{' > b.jsonl
    cmp a.jsonl b.jsonl

The script is the same file on both trees: copy it to a tree that does not have it.

The cases: every pairing in KEYS with every value in DUES at three places in the
message, the odd shapes in ``cases``, and the corpus's own create rows with the
arguments the corpus asserts; each at every zone in ZONES and every clock in CLOCKS
(3,126 cases on 2027-01-01). The made cases are written by hand, not recorded from a
model. It does not cover the project questions or the answer turns; the route tests
do (``test_create_due_routes.py``). Add cases here for the to-do reader (issue 2810)
and for step 0b when they are built.
"""

import asyncio
import itertools
import json
import sys
import types
from datetime import datetime, timezone
from unittest.mock import AsyncMock, MagicMock, patch
from zoneinfo import ZoneInfo

import yaml

from services.domain.models import Intent
from services.intent_service import temporal_utils, workflow_entries
from services.intent_service import todo_project_attach as attach
from services.intent_service.todo_handlers import TodoIntentHandlers
from services.intent_service.workflow_dispatcher import get_action_workflows
from services.intent_service.write_confirm_words import WriteAskRequest, resolve_write_ask
from services.shared_types import IntentCategory

USER = "11111111-1111-1111-1111-111111111111"
CLOCKS = {
    "fri-dec-18": datetime(2026, 12, 18, 14, 19, tzinfo=timezone.utc),
    "new-years-eve": datetime(2027, 1, 1, 7, 30, tzinfo=timezone.utc),
}
ZONES = ["America/Los_Angeles", None, "Pacific/Auckland"]
TITLE = "call the dentist"
DUES = [
    "tomorrow",
    "today",
    "friday",
    "by friday",
    "on friday",
    "due friday",
    "next friday",
    "this friday",
    "on the 30th",
    "the 30th",
    "30th",
    "Dec 28",
    "due Dec 28",
    "12/28",
    "next week",
    "in 3 days",
    "tomorrow at 3pm",
    "monday",
    "",
    None,
    20261228,
]
KEYS = [
    ("text", "due"),
    ("task", "due"),
    ("title", "due"),
    ("description", "due"),
    ("text", "when"),
    ("text", "due_date"),
    ("text", "time"),
    ("text", "date"),
]


def cases():
    n = 0
    for (tk, dk), due, place in itertools.product(
        KEYS, DUES, ["trailing", "colon-leading", "not-said"]
    ):
        said = due if isinstance(due, str) else ""
        if place == "trailing":
            msg = f"add a to-do to {TITLE} {said}".strip()
        elif place == "colon-leading":
            msg = f"add a todo: {said} {TITLE}".replace("  ", " ")
        else:
            msg = f"add a to-do to {TITLE}"
        n += 1
        yield f"m{n}", msg, {tk: TITLE, dk: due}
    extra = [
        ("add a to-do for tomorrow", {"due": "tomorrow"}),
        (
            "add a to-do to plan the monday party tomorrow",
            {"text": "plan the monday party", "due": "tomorrow"},
        ),
        ("add a to-do to buy the friday paper", {"text": "buy the friday paper"}),
        ("add a to-do to call the dentist tomorrow", {"items": [TITLE], "due": "tomorrow"}),
        (
            "add to-dos: call the dentist, water the plants tomorrow",
            {"items": [TITLE, "water the plants"], "due": "tomorrow"},
        ),
        (
            "add a to-do to call the dentist tomorrow",
            {"text": TITLE, "due": "tomorrow", "when": "friday"},
        ),
        ("add a to-do to call the dentist tomorrow", None),
        ("add todo: call the dentist tomorrow", None),
    ]
    for i, (msg, args) in enumerate(extra, 1):
        yield f"x{i}", msg, args
    rows = yaml.safe_load(open("tests/fixtures/inversion_corpus_phase0.yaml"))["corpus"]
    i = 0
    for r in rows:
        if "create_todo" in str(r.get("expected")):
            i += 1
            yield f"corpus{i}", r["phrase"], r.get("expected_args")


def intent_of(msg, args):
    ctx = {"original_message": msg, "user_id": USER}
    if args is not None:
        ctx["inversion_args"] = dict(args)
    return Intent(
        original_message=msg,
        category=IntentCategory.EXECUTION,
        action="create_todo",
        confidence=0.95,
        context=ctx,
    )


async def one(msg, args, zone, now):
    stored = []

    async def _create(**kw):
        stored.append(
            {
                k: (v.isoformat() if hasattr(v, "isoformat") else v)
                for k, v in kw.items()
                if k != "user_id"
            }
        )
        return types.SimpleNamespace(
            id="t", text=kw["text"], priority=kw.get("priority", "medium"), completed=False
        )

    h = TodoIntentHandlers.__new__(TodoIntentHandlers)
    h.todo_service = MagicMock()
    h.todo_service.create_todo = AsyncMock(side_effect=_create)
    svc = types.SimpleNamespace(todo_handlers=h)

    async def _zone(uid):
        return zone

    async def _active(uid):
        return []

    def _anchor(user_timezone=None):
        try:
            z = ZoneInfo(user_timezone) if user_timezone else timezone.utc
        except Exception:
            z = timezone.utc
        return now.astimezone(z)

    out = {}
    import sys as _s

    real = temporal_utils._anchor_now
    patched = []
    for name, mod in list(_s.modules.items()):
        if name.startswith("services") and mod is not None:
            for a, v in list(vars(mod).items()):
                if v is real:
                    patched.append((mod, a))
                    setattr(mod, a, _anchor)
    try:
        with (
            patch("services.utils.user_timezone.get_user_timezone", _zone),
            patch.object(attach, "_active_projects", _active),
        ):
            try:
                out["reply"] = await h.handle_create_todo(intent_of(msg, args), "s1", USER)
            except Exception as e:
                out["reply"] = f"EXC {type(e).__name__}: {e}"
            out["stored"] = stored[:]
            try:
                it = intent_of(msg, args)
                ask = await resolve_write_ask(
                    get_action_workflows()["create_todo"],
                    WriteAskRequest(
                        intent=it,
                        message=msg,
                        intent_service=svc,
                        principal=USER,
                        session_id="s1",
                        user_id=USER,
                    ),
                )
                w = getattr(ask, "words", None)
                out["question"] = getattr(w, "question", None)
                out["passthrough"] = getattr(ask, "passthrough", None)
                b = (it.context or {}).get("write_ask_bound") or {
                    k: v for k, v in (it.context or {}).items() if "bound" in k
                }
                out["bound"] = json.loads(json.dumps(b, default=str))
            except Exception as e:
                out["question"] = f"EXC {type(e).__name__}: {e}"
    finally:
        for mod, a in patched:
            setattr(mod, a, real)
    return out


async def main():
    workflow_entries.register_default_workflows()
    for cid, msg, args in cases():
        for zone in ZONES:
            for cname, now in CLOCKS.items():
                r = await one(msg, args, zone, now)
                print(
                    json.dumps(
                        {"id": f"{cid}|{zone}|{cname}", "message": msg, "args": args, **r},
                        sort_keys=True,
                        default=str,
                    )
                )


asyncio.run(main())
