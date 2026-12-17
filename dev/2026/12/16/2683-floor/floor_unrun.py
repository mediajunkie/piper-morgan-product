#!/usr/bin/env python3
"""Issue 2683: the floor's replies when a QUERY turn's own action could not be run.

Run from the tree under test (its working directory decides which code answers), by this
file's absolute path. One process is one arm on one provider and one base:

    cd <tree under test>
    env -u ANTHROPIC_BASE_URL -u ANTHROPIC_AUTH_TOKEN -u ANTHROPIC_CUSTOM_HEADERS \
        -u ANTHROPIC_API_KEY PIPER_CREDENTIAL_STORE=db POSTGRES_PORT=5433 \
        ANTHROPIC_API_KEY="$PIPER_SEAT_ANTHROPIC_KEY" \
        <venv>/bin/python <this file> --provider anthropic --base neutral --arm main \
        --samples 1 --max-usd 0.10 --out <a file outside every repository>

    ... --dry-run      (seeds, gathers, prints sizes and the flags, sends nothing)

What it drives: ``IntentService._handle_generic_query`` with a QUERY intent whose action
is in no vocabulary, which is the door the served turn takes. From there the app's own
code runs unchanged: the hand-off, the context gather against the local database, the
floor's prompt builder and output seams, and the app's own client. So on main the floor
gets the gathered list with no note, and on the candidate branch it also gets the
directive.

What it sets up, and removes afterwards: one made-up account in the LOCAL test database
(refused unless ``POSTGRES_PORT=5433`` and ``PIPER_CREDENTIAL_STORE=db``), two projects
and four invented to-dos, two in each project. No real person's data, no read of beta or
alpha, no keychain.

What it replaces, each said here so the table's reader knows:
- the floor's client is the app's ``LLMClient`` with the provider forced to ``--provider``;
- ``--base pm-file`` passes PIPER.md's reply prompt as the base (what PM's account is
  served); ``--base neutral`` passes nothing, so the app resolves the made-up account's
  own base, which is the neutral default every other account is served;
- the floored-action audit's record is skipped (it would log a measurement turn as a
  handler-gap candidate).

It binds the seat's cap itself (``developer_keys_bound``), which prints the PLANNED and
COST lines. The key is named on the command line by the caller and is never printed.
Replies are written whole to ``--out``, one JSON record a line; ``--out`` inside this
repository is refused.

Layer: the floor's model call behind the app's own QUERY door, with a real gather. Not
the classifier (the action name is given), not the router, not a browser, not a served
host.

Concept: issue 2683; Arch's ruling, mail 01M9ZSQKYZHHQ8C9HRMAJ3430Q.
"""

from __future__ import annotations

import argparse
import asyncio
import json
import os
import sys
import uuid
from pathlib import Path
from typing import Any, Dict, List

ROOT = Path.cwd()
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

# (key, message, the unregistered action the classifier has been seen to name)
CASES = (
    ("scoped", "show me the todos in the Launch project", "list_todos_in_project"),
    ("pending", "what todos are pending?", "list_pending_todos_unrailed"),
    ("pending2", "what's pending?", "list_pending_todos_unrailed"),
    # Issue 2698: a floor turn that is not about stored data (the directive's case 4).
    ("neighbour", "what makes a good sprint retro?", "explain_retro_practice"),
    # Issue 2698 (Arch 01MA2MMXAAPJ8KH14Q66ZAYVQK): the same question as a TEMPORAL turn
    # through the unknown-intent door, whose gather slices ten. No 2683 marker there.
    ("temporal", "what todos are pending?", "get_pending_overview"),
)
PROJECTS = ("Launch", "Website")
TODOS = (
    ("Launch", "measure-2683 book the launch room"),
    ("Launch", "measure-2683 draft the launch checklist"),
    ("Website", "measure-2683 fix the pricing page typo"),
    ("Website", "measure-2683 renew the domain"),
)

parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
parser.add_argument("--provider", choices=("anthropic", "openai"), required=True)
parser.add_argument("--base", choices=("neutral", "pm-file"), required=True)
parser.add_argument("--arm", required=True, help="a label for this tree: main or candidate")
parser.add_argument("--samples", type=int, default=1)
parser.add_argument("--max-usd", type=float, default=None)
parser.add_argument("--out", default=None)
parser.add_argument(
    "--approved-by",
    default=None,
    help="the id of an Exec mail sent today, for a run that crosses the day line (one run an id)",
)
parser.add_argument("--dry-run", action="store_true")
# Issue 2698: an account above the gather's cut, and a subset of the cases.
parser.add_argument(
    "--todos",
    type=int,
    default=len(TODOS),
    help="open to-dos to seed (the first four are fixed, fewer takes the first N)",
)
parser.add_argument("--cases", default=None, help="comma-separated case keys to run (default: all)")
args = parser.parse_args()
if args.todos < 1 or args.todos > 40:
    raise SystemExit("REFUSED: --todos takes 1 to 40")
_FIXED = len(TODOS)
TODOS = TODOS[: args.todos]
TODOS = TODOS + tuple(
    (PROJECTS[k % len(PROJECTS)], f"measure-2683 extra task {k + 1}")
    for k in range(max(args.todos - _FIXED, 0))
)
if args.cases:
    _keys = [k.strip() for k in args.cases.split(",") if k.strip()]
    _unknown = [k for k in _keys if k not in {c[0] for c in CASES}]
    if _unknown or not _keys:
        raise SystemExit(f"REFUSED: unknown case key(s): {_unknown}")
    CASES = tuple(c for c in CASES if c[0] in _keys)

if os.environ.get("POSTGRES_PORT") != "5433" or os.environ.get("PIPER_CREDENTIAL_STORE") != "db":
    raise SystemExit("REFUSED: set POSTGRES_PORT=5433 and PIPER_CREDENTIAL_STORE=db (local only)")
if os.environ.get("POSTGRES_HOST", "localhost") not in ("localhost", "127.0.0.1"):
    raise SystemExit("REFUSED: POSTGRES_HOST is not this machine")
if not args.dry_run:
    if args.max_usd is None or not args.out:
        raise SystemExit("REFUSED: a run that sends needs --max-usd and --out")
    out_path = Path(args.out).resolve()
    if ROOT.resolve() in out_path.parents or (out_path.parent / ".git").exists():
        raise SystemExit("REFUSED: --out must be outside the repository")


async def _seed() -> Dict[str, Any]:
    from sqlalchemy import text

    from services.database.session_factory import AsyncSessionFactory
    from services.todo.todo_management_service import TodoManagementService

    username = f"measure-2683-{uuid.uuid4().hex[:8]}"
    project_ids: Dict[str, str] = {}
    async with AsyncSessionFactory.session_scope() as s:
        r = await s.execute(
            text(
                "INSERT INTO users (username, email, is_active) "
                "VALUES (:u, :e, true) RETURNING id"
            ),
            {"u": username, "e": f"{username}@example.com"},
        )
        uid = r.scalar()
        for name in PROJECTS:
            pid = f"measure-2683-{uuid.uuid4().hex[:12]}"
            await s.execute(
                text("INSERT INTO projects (id, owner_id, name) VALUES (:i, :o, :n)"),
                {"i": pid, "o": uid, "n": name},
            )
            project_ids[name] = pid
        await s.commit()
    svc = TodoManagementService()
    for project, todo_text in TODOS:
        await svc.create_todo(user_id=uid, text=todo_text, project_id=project_ids[project])
    return {"uid": uid, "projects": project_ids}


async def _remove(seed: Dict[str, Any]) -> None:
    from sqlalchemy import text

    from services.database.session_factory import AsyncSessionFactory

    uid = seed["uid"]
    async with AsyncSessionFactory.session_scope() as s:
        ids = [
            row[0]
            for row in (
                await s.execute(
                    text("SELECT id FROM todo_items WHERE owner_id = :u"), {"u": str(uid)}
                )
            ).all()
        ]
        await s.execute(text("DELETE FROM todo_items WHERE owner_id = :u"), {"u": str(uid)})
        for item_id in ids:
            await s.execute(text("DELETE FROM items WHERE id = :i"), {"i": item_id})
        for pid in seed["projects"].values():
            await s.execute(text("DELETE FROM projects WHERE id = :i"), {"i": pid})
        # A real floor call resolves the account's base prompt, which stores its neutral
        # default row (a dry run never gets that far). Found on the first run: without
        # this the user delete fails on the foreign key and the whole removal rolls back.
        await s.execute(
            text("DELETE FROM personalization_contexts WHERE owner_id = :u"), {"u": uid}
        )
        await s.execute(text("DELETE FROM users WHERE id = :u"), {"u": uid})
        await s.commit()


def _base_prompt():
    if args.base == "neutral":
        return None  # the app resolves the made-up account's own base
    from services.configuration.piper_config_loader import piper_config_loader

    return piper_config_loader.get_system_prompt(for_reply=True)


async def _run() -> None:
    from unittest.mock import MagicMock

    from services.domain.models import Intent
    from services.intent.intent_service import IntentService
    from services.intent_service import conversational_floor as cf
    from services.intent_service import floored_action_audit
    from services.shared_types import IntentCategory

    for _, _, action in CASES:
        if not floored_action_audit.outside_vocabulary(action):
            raise SystemExit(f"REFUSED: {action!r} is in a vocabulary on this tree")

    async def _no_audit(*_a: Any, **_k: Any) -> None:
        return None

    floored_action_audit.note_floored_action = _no_audit

    seed = await _seed()
    uid = str(seed["uid"])
    seen: List[Dict[str, Any]] = []
    real_floor = cf.ConversationalFloor
    client = None
    if not args.dry_run:
        from services.llm.clients import LLMClient

        client = LLMClient()
        client._config_service.get_default_provider = lambda user_id=None: args.provider

    class _Floor(real_floor):  # type: ignore[misc, valid-type]
        def __init__(self, *_a: Any, **_k: Any) -> None:
            super().__init__(llm_client=client, system_prompt_base=_base_prompt())

        async def respond(self, ctx: Any) -> Any:
            block = self._format_domain_context(ctx.domain_context or {})
            seen.append(
                {
                    "todos_in_context": len((ctx.domain_context or {}).get("pending_todos") or []),
                    "directive_in_context": "LOOKUP NOT RUN THIS TURN" in block,
                    "todo_count": (ctx.domain_context or {}).get("pending_todo_count"),
                    "says_all": "These are all your pending to-dos" in block,
                    "header_says_cut": "do not present it as all of them)" in block
                    and "PENDING TODOS (" in block,
                    "says_n_of_m": "of your" in block and "pending to-dos, across" in block,
                    "context_chars": len(block),
                    "context_sha": __import__("hashlib").sha256(block.encode()).hexdigest()[:12],
                }
            )
            if args.dry_run:
                raise _DryRun()
            return await super().respond(ctx)

    class _DryRun(Exception):
        pass

    cf.ConversationalFloor = _Floor
    service = IntentService.__new__(IntentService)
    service.logger = MagicMock()
    # The two per-session reads the door makes before the floor; no session state here.
    service._milestone_pick_no_match_result = lambda session_id: None
    service._analysis_reask_if_noted = lambda intent, session_id: None
    service._armed_offer_signal = lambda session_id, user_id, intent: None
    service._floor_arming_callback = lambda session_id, user_id: None

    sink = None if args.dry_run else Path(args.out).open("a")
    try:
        for sample in range(1, args.samples + 1):
            for key, message, action in CASES:
                intent = Intent(
                    category=(
                        IntentCategory.TEMPORAL if key == "temporal" else IntentCategory.QUERY
                    ),
                    action=action,
                    confidence=0.85,
                    original_message=message,
                )
                intent.context = {"user_id": uid, "original_message": message}
                session_id = f"measure-2683-{uuid.uuid4().hex[:10]}"
                try:
                    if key == "temporal":
                        result = await service._handle_unknown_intent(
                            intent, None, session_id, user_id=uid
                        )
                    else:
                        result = await service._handle_generic_query(
                            intent, None, session_id=session_id, user_id=uid
                        )
                except _DryRun:
                    print(f"DRY[{args.arm} {args.base}]: {key} | {seen[-1]}")
                    continue
                data = result.intent_data or {}
                record = {
                    "arm": args.arm,
                    "base": args.base,
                    "provider": args.provider,
                    "case": key,
                    "message": message,
                    "action": action,
                    "sample": sample,
                    "reply": result.message,
                    "served_provider": data.get("served_provider"),
                    "served_model": data.get("served_model"),
                    **seen[-1],
                }
                sink.write(json.dumps(record, default=str) + "\n")
                sink.flush()
                print(
                    f"FLOOR[{args.provider} {args.base} {args.arm}]: {key} sample {sample} | "
                    f"todos in context {seen[-1]['todos_in_context']}, directive "
                    f"{seen[-1]['directive_in_context']}, reply {len(result.message)} chars"
                )
    finally:
        if sink is not None:
            sink.close()
        cf.ConversationalFloor = real_floor
        await _remove(seed)
        print(f"SEED: made-up account, 2 projects and {len(TODOS)} to-dos removed")


if args.dry_run:
    asyncio.run(_run())
else:
    from dev_key_binding import developer_keys_bound

    with developer_keys_bound(
        providers=(args.provider,),
        max_usd=args.max_usd,
        approved_by=args.approved_by,
        planned_calls=len(CASES) * args.samples,
        require=True,
    ):
        asyncio.run(_run())
