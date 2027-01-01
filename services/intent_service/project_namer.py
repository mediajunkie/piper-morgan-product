"""Issue 2934: name the one stored project a message names, for the hidden project-to-do
entry.

Concept: docs/internal/architecture/current/intent-routing-stack.md (the project consult).

"Show me the todos in the One Job project" can reach the router-hidden project-to-do
entry (``project_todos_read``) with no project named by any model: the router answered
NONE, or it answered CLARIFY and its project consult kept the CLARIFY. That entry then
asks "which project?", although the person said it. The 2026-12-31 diagnosis: the
consult is a second routing call with one fact line attached, and its answer depends on
what else that line holds. With six stored names it named the project 6 of 6; with the
person's own two names it answered NONE 6 of 6.

Arch's ruling (mail 01MB6E00MZX4TGDXBNGTQCEQYX): at the hidden entry, before its
question is armed, one small model call is asked only the thing still missing: which of
the person's stored projects does the message name. A model, the classifier, has
already chosen the operation (a read of one project's to-dos), so nothing here chooses
an operation.

- **Input:** the message and the stored names through the consult's own fact line
  (``project_consult.project_fact_line``: sorted, at most 20, each made one line). No
  session block, no earlier turn, nothing else.
- **Output:** one JSON object with one key, a listed name or null.
- **Code accepts** only an answer that equals exactly one stored name among those the
  fact line listed (``todo_project_attach.exact_matches``, ignoring case). The caller
  then re-checks that project under the turn's principal and shows its to-dos by 2301's
  render. Anything else (a timeout, a failed call, a reply out of shape, null, no match,
  two matches, a name past the ones listed) returns ``None``, and the entry asks today's
  question unchanged. Code never reads the person's words for a name (ADR-080): the
  model names, code checks.
- **Scope:** only a turn whose own routing record says the router answered NONE or
  CLARIFY (``SCOPE_REASONS``). A turn the router never judged (an armed or popped
  question, a split) is out, as is one it routed live.
- **Its own task type** (``project_namer``) on the light tier, its own ceiling
  (``NAMER_CEILING_S``), and no path into the router: this module never calls
  ``route()``.
- **Read only.** It writes nothing and arms nothing. The log line holds counts and
  flags, never the message or a name.

On the NONE road this is the turn's one extra model call. On the CLARIFY road it is a
second extra call, after the consult that kept the CLARIFY; Arch accepted that for this
case (small, bounded, read only). 2426's CLARIFY consult is unchanged.
"""

from __future__ import annotations

import asyncio
import json
import time
from typing import Any, Dict, Optional, Sequence

import structlog

from services.intent_service import project_consult as _consult
from services.intent_service import todo_project_attach as _attach
from services.utils.model_json import without_code_fence

logger = structlog.get_logger(__name__)

TASK_TYPE = "project_namer"
# One deadline for the call, the same length as the project consult's (Arch).
NAMER_CEILING_S = 2.0
# The routing record's reasons this call may follow: the router judged the turn and
# named no operation.
SCOPE_REASONS = frozenset({"router_none", "router_clarify"})

NAMER_SYSTEM_PROMPT = (
    "A person asked an assistant about the to-dos in one of their projects. You are "
    "given their message and the names of the projects they have. Say which one of "
    "those projects the message names.\n"
    "Answer with a project's name exactly as it is listed. Answer null when the message "
    "names none of the listed projects, when it names one that is not listed, or when "
    "you cannot tell which one it means. Do not guess, and do not pick a project "
    "because its name is close to what the message says.\n"
    "Reply with STRICT JSON only, no prose, exactly one object with one key: "
    '{"project": "..."} or {"project": null}.'
)


def in_scope() -> bool:
    """True when this turn's own routing record says the router judged it and named no
    operation (NONE or CLARIFY). Read with a peek, never a take."""
    from services.intent_service.inversion_live import peek_live_route_provenance

    record = peek_live_route_provenance()
    return record is not None and not record.routed_live and record.reason in SCOPE_REASONS


def build_prompt(message: str, fact_line: str) -> str:
    """Everything the call is given besides the system prompt: the message and the
    fact line."""
    return "\n".join([f"Message: {message.strip()}", fact_line])


def parse_reply(reply: str) -> Optional[str]:
    """Strict reading: one JSON object with exactly the key ``project``, a string or
    null. Returns the name, or ``None`` for null. Anything else raises."""
    body = without_code_fence((reply or "").strip())
    parsed = json.loads(body)
    if not isinstance(parsed, dict):
        raise ValueError(f"reply is not an object: {type(parsed).__name__}")
    if set(parsed) != {"project"}:
        raise ValueError("reply does not hold exactly the project key")
    value = parsed["project"]
    if value is None:
        return None
    if not isinstance(value, str):
        raise ValueError("project is neither a string nor null")
    return " ".join(value.split()) or None


def accepted_name(named: Optional[str], stored: Sequence[Any]) -> Optional[str]:
    """The STORED spelling of the one project the answer names, or ``None``. The answer
    must equal exactly one stored name, ignoring case, and that project must be one the
    fact line listed."""
    if not named:
        return None
    matches = _attach.exact_matches(list(stored or []), named)
    if len(matches) != 1:
        return None
    listed = {str(getattr(p, "id", "")) for p in _consult.listed_projects(stored)}
    if matches[0].id not in listed:
        return None
    return str(matches[0].name)


def _tokens(served: Dict[str, Any], key: str) -> Optional[int]:
    usage = served.get("usage")
    value = usage.get(key) if isinstance(usage, dict) else None
    return value if isinstance(value, int) and not isinstance(value, bool) else None


async def name_project(
    message: str,
    stored: Sequence[Any],
    *,
    llm_service: Any,
    user_id: Optional[str],
    session_id: Optional[str] = None,
) -> Optional[str]:
    """The stored name of the one project the message names, or ``None``. One call, no
    retry, under ``NAMER_CEILING_S``. Out of scope, no message, no projects or no model
    service: no call at all."""
    if not (message or "").strip() or not stored or llm_service is None or not in_scope():
        return None
    fact_line = _consult.project_fact_line(stored)
    if not fact_line:
        return None
    served: Dict[str, Any] = {}
    started = time.monotonic()
    named: Optional[str] = None
    error_class: Optional[str] = None
    try:
        reply = await asyncio.wait_for(
            llm_service.complete(
                task_type=TASK_TYPE,
                prompt=build_prompt(message, fact_line),
                system=NAMER_SYSTEM_PROMPT,
                response_format={"type": "json_object"},
                user_id=user_id,
                served=served,
            ),
            timeout=NAMER_CEILING_S,
        )
        named = parse_reply(reply)
    except Exception as e:  # silent-ok: issue 2934 (Arch, the seam's contract as for issues 2809 and 2810): ANY failure of this one read-only call, a timeout or the spend cap included, names no project, and the entry asks its question as today. The class is logged at WARNING. Cancellation is a BaseException and still passes.
        error_class = type(e).__name__
    accepted = accepted_name(named, stored)
    # Warning, as the project consult's line: beta keeps warning-level events only.
    # Counts and flags; never the message, the answer or a project name.
    logger.warning(
        "project_namer_call",
        outcome="accepted" if accepted is not None else "kept",
        answered=named is not None,
        failed=error_class,
        project_count=len(list(stored)),
        served_provider=served.get("provider"),
        served_model=served.get("model"),
        input_tokens=_tokens(served, "input_tokens"),
        output_tokens=_tokens(served, "output_tokens"),
        elapsed_ms=int((time.monotonic() - started) * 1000),
        session_id=session_id,
    )
    return accepted


__all__ = (
    "NAMER_CEILING_S",
    "NAMER_SYSTEM_PROMPT",
    "SCOPE_REASONS",
    "TASK_TYPE",
    "accepted_name",
    "build_prompt",
    "in_scope",
    "name_project",
    "parse_reply",
)
