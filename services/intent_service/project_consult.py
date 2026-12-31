"""Issue 2425: a second router call only when the first one CLARIFYs and the person has
stored projects, accepting only ``create_todo`` into one of those projects.

BUILT ON A BRANCH FOR REVIEW. Not landed and not approved: this is a second consult
class beside ADR-083 D5, so it needs xian's explicit word through Exec before main.

The Chief Architect's rule (issue 2425, comment "Arch: the lever for 2425"), binding:

1. **The main call is unchanged**, with no project names in it, so every turn it
   answers today is untouched by construction (D5's rule).
2. **Only when the main call returns CLARIFY** and the person has at least one stored
   project does code make one more ``route()`` call on the same message. Its session
   block adds one fact line: the person's own project names, owner-scoped, as stored,
   capped at 20, sorted for determinism.
3. **Code accepts the second answer only when** it names ``create_todo`` with a
   ``project`` arg that equals one of those stored names exactly, ignoring case, and a
   non-empty todo text. Anything else keeps the CLARIFY byte for byte, and the turn goes
   on as today. The write then runs the existing 2297 attach path, its lookup and its
   bound confirm unchanged. The consult adds no write path.
4. **The new fact line** is router prompt text on the consult only, so rule 7 applies
   to the consult population.
5. **Latency:** on a timeout it keeps the CLARIFY. Arch (2425 part 2, binding) set
   this consult's OWN ceiling at 2.0 s, ``PROJECT_CONSULT_CEILING_S`` (screened consult
   calls were 1.06 to 1.47 s, and on beta the project read sits inside the same
   window). D5's ``D5_CONSULT_CEILING_S`` is untouched.

Arch (2425 part 2, binding) also ruled: **at most ONE consult per turn.** If D5 is in
scope (a numbered list is recorded, so D5 makes its call on a CLARIFY), this consult does
not run, whatever D5 answered: no project read and no second extra call. Only when D5 is
NOT in scope does this consult run. Scope after the re-scope: the "my <name> project"
form; the "the <name> project" form is issue 2461.

How this module holds each item:

- (1) ``inversion_live`` builds the main call's block exactly as before; the fact line
  is added here, to a COPY of that block, for the second call only. The line is never
  part of ``SessionSnapshot`` or ``serialize_for_prompt``, so no other router call
  (live first call, shadow, pre-claim) can carry it.
- (2) ``consult_projects_on_clarify`` returns the first decision unread unless its
  outcome is ``clarify``; with no principal, a failed read, or zero projects it makes
  no call. The names come from 2297's own owner-scoped read
  (``todo_project_attach._active_projects``). ``project_fact_line`` sorts and caps.
- (3) ``accepted_project`` decides on the structured decision only (outcome, operation,
  args), never on reply text. The comparison is against the STORED names from the read,
  with 2297's own comparison (``todo_project_attach.exact_matches``), never against the
  sanitised prompt text. It also requires that the two downstream readers will see what
  was accepted: 2297's ``router_project_name`` (the word-set guard) must return the
  stored name, and the handler's ``_router_todo_text`` (the keys of
  ``ROUTER_TODO_TEXT_KEYS``, in its order) must return a non-empty title. On acceptance the decision is copied with the
  ``project`` arg set to the stored spelling; nothing is written here.
- (5) one deadline of ``PROJECT_CONSULT_CEILING_S`` covers the project read and the
  second call together; a timeout or any error keeps the first decision object itself.

Issue 2426 (ADR-083 D6 amendment, ACCEPTED 2026-12-18 on xian's word, relayed by Exec
01MA529Y22K7GPSRVKJKNA9W9C): the consult may also accept a second answer that names
``list_todos_query`` with a ``project`` arg that equals exactly one shown stored project,
ignoring case. That answer is a READ: it goes to the 2424 handler
(``project_todos_read``), which resolves the name itself with the same reader checked
here and shows that project's open to-dos, or 2413's question. No title is required of
it, and nothing else in D6 changes: when the consult fires, the one extra call, the fact
line, the ceiling, and the first CLARIFY kept byte for byte on anything else.

Issue 2683 (Arch's ruling, 2026-12-30, issue comment 8242004989): the same consult, whole,
has a second trigger, ``consult_projects_on_hidden_landing``. The router's first answer
was NONE, and the legacy chain landed on one of the two router-hidden project-to-do
entries (``project_todos_read.CLASSIFIER_ACTION_NAMES``), which ask "which project?" by
design because no model has supplied a name. Before that question is armed, the handler
makes this one call: the same fact line, the same ceiling, the same ``accepted_project``,
the same warning-level log line (``trigger="hidden_landing"``). It accepts ONLY the read
(``list_todos_query`` with one exact stored project); a write, any other operation, a
timeout, a failed read, no match or two matches all return ``None`` and the handler
asks today's question byte for byte. It runs only when the turn's own provenance says
the router answered NONE (``TRIGGER_NONE_REASON``), so a turn whose CLARIFY already
used D5 or the 2425 consult never makes a second extra call. It writes nothing.

Composition with D5 (``list_consult.consult_on_clarify``): ``inversion_live`` runs D5
first, unchanged, then calls this consult only when ``list_consult.in_scope(snapshot)``
is False. ``in_scope`` is D5's own scope condition, the one ``consult_on_clarify`` now
calls itself, so the two can never disagree about whether D5 fired. A turn makes at most
one extra router call.
"""

from __future__ import annotations

import asyncio
import dataclasses
import json
import time
import unicodedata
from typing import Any, Awaitable, Callable, List, Optional, Sequence

import structlog

from services.intent_service import todo_project_attach as _attach
from services.intent_service.list_consult import _repair_preview

logger = structlog.get_logger(__name__)

# Arch 2425 part 2: this consult's own ceiling (read plus second call), not D5's.
PROJECT_CONSULT_CEILING_S = 2.0
# The write this consult may accept (Arch rule 3).
CONSULT_OPERATION = "create_todo"
# Issue 2426 (D6 amendment): the one read it may also accept. Handed to the 2424 handler.
CONSULT_READ_OPERATION = "list_todos_query"
CONSULT_OPERATIONS = frozenset({CONSULT_OPERATION, CONSULT_READ_OPERATION})
# Issue 2683: what the hidden-landing trigger may accept (the read only), the two
# values of the log line's ``trigger`` field, and the one provenance reason it runs on.
HIDDEN_LANDING_OPERATIONS = frozenset({CONSULT_READ_OPERATION})
TRIGGER_CLARIFY = "clarify"
TRIGGER_HIDDEN_LANDING = "hidden_landing"
TRIGGER_NONE_REASON = "router_none"
# Arch rule 2: at most this many names, sorted, in the fact line.
MAX_PROJECT_NAMES = 20
# Each name as shown to the router: whitespace collapsed, control characters dropped,
# clipped to this many characters. Display only; acceptance compares STORED names.
PROJECT_NAME_CHARS = 60
# The fact line (new router prompt text, consult only). Plain and factual: a label and
# the names, each JSON-quoted so a comma, quote or backslash in a name cannot change
# where one name ends. No instruction about what to do with them.
PROJECT_FACT_LABEL = "STORED PROJECTS"
PROJECT_FACT_LINE = PROJECT_FACT_LABEL + ": {names}"

ProjectReader = Callable[[str], Awaitable[Optional[List[Any]]]]


def _display_name(name: Any) -> str:
    """One stored name made safe for one prompt line: control and format characters
    dropped, whitespace (newlines included) collapsed, clipped with an ellipsis."""
    text = "".join(
        ch if not unicodedata.category(ch).startswith("C") else " " for ch in str(name or "")
    )
    text = " ".join(text.split())
    if len(text) > PROJECT_NAME_CHARS:
        text = text[: PROJECT_NAME_CHARS - 1].rstrip() + "…"
    return text


def listed_projects(projects: Sequence[Any]) -> List[Any]:
    """The stored projects the fact line names: sorted by name (case-folded, then as
    stored, so the order is deterministic), first ``MAX_PROJECT_NAMES``."""
    named = [p for p in projects or [] if str(getattr(p, "name", "") or "").strip()]
    named.sort(key=lambda p: (str(p.name).casefold(), str(p.name), str(getattr(p, "id", ""))))
    return named[:MAX_PROJECT_NAMES]


def project_fact_line(projects: Sequence[Any]) -> str:
    """The consult's one fact line, or "" when no project has a name."""
    shown = [_display_name(p.name) for p in listed_projects(projects)]
    shown = [s for s in shown if s]
    if not shown:
        return ""
    return PROJECT_FACT_LINE.format(
        names=", ".join(json.dumps(s, ensure_ascii=False) for s in shown)
    )


def consult_block(main_block: str, fact_line: str) -> str:
    """The second call's session block: the main call's block plus the fact line."""
    return f"{main_block}\n{fact_line}" if main_block else fact_line


def accepted_project(
    decision: Any,
    projects: Sequence[Any],
    message: str,
    operations: frozenset[str] = CONSULT_OPERATIONS,
) -> Optional[str]:
    """The STORED project name when the second answer may replace the CLARIFY, else
    ``None``. Structured fields only; never reply text. ``operations`` is the
    trigger's acceptance set (issue 2683: the hidden landing accepts the read only)."""
    if getattr(decision, "outcome", None) != "operation":
        return None
    operation = getattr(decision, "operation", None)
    if operation not in operations:
        return None
    args = getattr(decision, "args", None)
    if not isinstance(args, dict):
        return None
    raw = args.get(_attach.ROUTER_PROJECT_ARG)
    if not isinstance(raw, str) or not raw.strip():
        return None
    # Equal to a stored name ignoring case (2297's own comparison), against EVERY
    # stored project: two stored names that differ only in case are ambiguous here.
    matches = _attach.exact_matches(list(projects or []), raw)
    if len(matches) != 1:
        return None
    listed_ids = {str(getattr(p, "id", "")) for p in listed_projects(projects)}
    if matches[0].id not in listed_ids:
        return None  # a stored name the fact line did not show
    stored = matches[0].name
    # The downstream readers must see what was accepted, or the write would run
    # without the project (2297's word-set guard) or without the title. The read
    # (issue 2426) has one downstream reader, the same project reader, and no title.
    probe_args = dict(args)
    probe_args[_attach.ROUTER_PROJECT_ARG] = stored
    # A real Intent, the type both readers are written for (the type gate refuses a
    # stand-in here, and a stand-in could drift from what the handler is handed).
    from services.domain.models import Intent
    from services.shared_types import IntentCategory

    # The category is only the type's required field: ``router_project_name`` and
    # ``_router_todo_text`` read ``inversion_args`` and the message, never the category.
    probe = Intent(
        original_message=message,
        category=IntentCategory.EXECUTION,
        action=operation,
        confidence=1.0,
        context={"inversion_args": probe_args, "original_message": message},
    )
    if _attach.router_project_name(probe) != " ".join(stored.split()):
        return None
    if operation == CONSULT_READ_OPERATION:
        return stored
    from services.intent_service.todo_handlers import TodoIntentHandlers

    if not TodoIntentHandlers._router_todo_text(probe, message):
        return None
    return stored


async def read_stored_projects(user_id: str) -> Optional[List[Any]]:
    """The person's own active projects, by 2297's read; ``None`` with no principal.
    A failed read RAISES (the caller keeps the CLARIFY)."""
    from services.intent_service.chat_helpers import _coerce_todo_principal

    todo_user = _coerce_todo_principal(user_id)
    if not todo_user:
        return None
    return list(await _attach._active_projects(str(todo_user)))


async def consult_projects_on_clarify(
    message: str,
    decision: Any,
    main_block: str,
    *,
    route: Any,
    router_snapshot: Any,
    llm_service: Any,
    grammar: Any,
    user_id: Optional[str],
    session_id: Optional[str] = None,
    read_projects: Optional[ProjectReader] = None,
) -> Any:
    """Issue 2425: the first decision, or the second call's answer when it is accepted
    (with the stored project spelling). Never writes."""
    if getattr(decision, "outcome", None) != "clarify" or not user_id:
        return decision
    second = await _second_answer(
        message,
        main_block,
        route=route,
        router_snapshot=router_snapshot,
        llm_service=llm_service,
        grammar=grammar,
        user_id=user_id,
        session_id=session_id,
        read_projects=read_projects,
        trigger=TRIGGER_CLARIFY,
        operations=CONSULT_OPERATIONS,
    )
    return decision if second is None else second


def hidden_landing_in_scope() -> bool:
    """Issue 2683: this turn's router answer was NONE (read from the turn's own
    provenance; peek, never take). Any other turn (the consult never ran, the router
    routed live, or it answered CLARIFY, which D5 or the 2425 consult may already have
    used) is out of scope, so a turn makes at most one extra router call."""
    from services.intent_service.inversion_live import peek_live_route_provenance

    record = peek_live_route_provenance()
    return record is not None and not record.routed_live and record.reason == TRIGGER_NONE_REASON


async def consult_projects_on_hidden_landing(
    message: str,
    main_block: str,
    *,
    route: Any,
    router_snapshot: Any,
    llm_service: Any,
    grammar: Any,
    user_id: Optional[str],
    session_id: Optional[str] = None,
    read_projects: Optional[ProjectReader] = None,
) -> Optional[str]:
    """Issue 2683: the STORED name of the one project the second call named for a
    ``list_todos_query`` read, or ``None`` (the caller then asks today's question
    unchanged). Runs only when this turn's router answer was NONE. Never writes."""
    if not message or not user_id or not hidden_landing_in_scope():
        return None
    second = await _second_answer(
        message,
        main_block,
        route=route,
        router_snapshot=router_snapshot,
        llm_service=llm_service,
        grammar=grammar,
        user_id=user_id,
        session_id=session_id,
        read_projects=read_projects,
        trigger=TRIGGER_HIDDEN_LANDING,
        operations=HIDDEN_LANDING_OPERATIONS,
    )
    if second is None:
        return None
    stored = second.args.get(_attach.ROUTER_PROJECT_ARG)
    return stored if isinstance(stored, str) and stored else None


async def _second_answer(
    message: str,
    main_block: str,
    *,
    route: Any,
    router_snapshot: Any,
    llm_service: Any,
    grammar: Any,
    user_id: str,
    session_id: Optional[str],
    read_projects: Optional[ProjectReader],
    trigger: str,
    operations: frozenset[str],
) -> Any:
    """The consult itself, shared by both triggers: the project read, the fact line, the
    one extra ``route()`` call under ``PROJECT_CONSULT_CEILING_S``, and acceptance. The
    accepted second decision with the stored project spelling, or ``None`` (kept)."""
    reader = read_projects or read_stored_projects
    started = time.monotonic()

    def _elapsed_ms() -> int:
        return int((time.monotonic() - started) * 1000)

    try:
        projects = await asyncio.wait_for(reader(user_id), timeout=PROJECT_CONSULT_CEILING_S)
    except (
        Exception
    ) as e:  # silent-ok: Arch (2425): a failed read means no consult; the CLARIFY stands, logged
        logger.warning(
            "inversion_live_project_consult",
            trigger=trigger,
            outcome="kept",
            reason=f"project_read_failed:{type(e).__name__}",
            elapsed_ms=_elapsed_ms(),
            session_id=session_id,
        )
        return None
    if not projects:
        return None  # no principal or no projects: no consult, no extra call
    line = project_fact_line(projects)
    if not line:
        return None
    from services.intent_service.session_snapshot import MAX_SERIALIZED_CHARS

    block = consult_block(main_block or "", line)
    if len(block) > MAX_SERIALIZED_CHARS:
        logger.warning(
            "inversion_live_project_consult",
            trigger=trigger,
            outcome="kept",
            reason="block_over_cap",
            elapsed_ms=_elapsed_ms(),
            session_id=session_id,
        )
        return None
    remaining = PROJECT_CONSULT_CEILING_S - (time.monotonic() - started)
    try:
        if remaining <= 0:
            raise asyncio.TimeoutError()
        second = await asyncio.wait_for(
            route(
                message,
                router_snapshot(state_block=block),
                llm_service=llm_service,
                grammar=grammar,
                user_id=user_id,
            ),
            timeout=remaining,
        )
    except (
        Exception
    ) as e:  # silent-ok: Arch (2425) rule 5: a timeout or failure keeps the CLARIFY, logged
        logger.warning(
            "inversion_live_project_consult",
            trigger=trigger,
            outcome="kept",
            reason=type(e).__name__,
            project_count=len(projects),
            elapsed_ms=_elapsed_ms(),
            session_id=session_id,
        )
        return None
    stored = accepted_project(second, projects, message, operations)
    # Warning, as D5's line: alpha keeps warning-level events only. No message text
    # and no project names are logged.
    logger.warning(
        "inversion_live_project_consult",
        trigger=trigger,
        outcome="accepted" if stored is not None else "kept",
        operation=getattr(second, "operation", None),
        second_outcome=getattr(second, "outcome", None),
        project_count=len(projects),
        project_arg_present=isinstance(
            (getattr(second, "args", None) or {}).get(_attach.ROUTER_PROJECT_ARG), str
        ),
        llm_calls=getattr(second, "llm_calls", None),
        repair_attempted=getattr(second, "repair_attempted", None),
        repair_error=_repair_preview(second),
        served_provider=getattr(second, "served_provider", None),
        served_model=getattr(second, "served_model", None),
        output_tokens=(getattr(second, "usage", None) or {}).get("output_tokens"),
        llm_latency_ms=getattr(second, "llm_latency_ms", None),
        elapsed_ms=_elapsed_ms(),
        session_id=session_id,
    )
    if stored is None:
        return None
    args = dict(second.args)
    args[_attach.ROUTER_PROJECT_ARG] = stored
    return dataclasses.replace(second, args=args)
