"""ADR-083 D5 (Arch 11-06 17:29, amended 17:52; xian GO 11-07): a second router call only
when the first one CLARIFYs with a numbered list in scope, accepting only the list's own
op with a position.

The main router call stays slot-free, so every turn it answers today is untouched by
construction. Only when it returns CLARIFY and the session snapshot carries the D3a list
fact does code make one more ``route()`` call on the same message, with the D1a slot in
the session block. Its answer is used only if it names the list family's op with a
``targets`` list whose every token is a position within the recorded list (a 1-based line
number, a range of them, "first" or "last"), or, for ``delete_todo`` only, the single
target "all" (issue 2762); anything else keeps the CLARIFY, byte for byte. Meaning stays
with the router; code decides when to ask (on the router's own output and recorded state)
and what it may accept (by op and arg shape), the #1886(b) pattern.

Screened 11-06 (``dev/2026/11/06/controls/adr-083-d5-result-2026-11-06.md``: sentinels 6/6,
1 of 624 rows moved); xian said go 11-07 (decisions.log 11-07 08:04).
"""

from __future__ import annotations

import asyncio
import dataclasses
import time
from typing import Any, Optional

import structlog

logger = structlog.get_logger(__name__)


def _repair_preview(second: Any) -> Any:
    """Issue 2800 (Arch, 2026-12-23): the validator's error for a rejected second
    reply can quote a value the model returned, so the log field goes through the
    helper: a digest by default, the first 200 characters with the knob on. None
    when there was no repair error."""
    from services.utils.utterance_log import utterance_preview

    error = getattr(second, "repair_error", None)
    return utterance_preview(error, 200) if error else None


# The list family's ops by list kind (D5: complete_todo and delete_todo serve both).
D5_FAMILY = {
    "todos": frozenset({"complete_todo", "delete_todo"}),
    "reminders": frozenset({"complete_todo", "delete_todo"}),
}
_WORD_POSITIONS = frozenset({"first", "last"})
# Issue 2762 (Arch 2026-12-21, mail 01MACN0K3S0V87K1EDRD6Z25PD): the one op whose
# second-call answer may name the whole list. A delete whose router target is "all"
# goes through the gate to the numbered-delete hook (issue 2752), which lists capped
# rows and deletes nothing on that turn, so accepting it cannot write. Complete and
# every other op keep the positions-only rule.
D5_WHOLE_LIST_OPS = frozenset({"delete_todo"})
_WHOLE_LIST_TOKEN = "all"

# Arch 11-07 09:24: D5's own ceiling, not the todo selector's. Set by Arch's 11:10
# rule (the highest served second call, rounded up to the next half second, within
# xian's go of "up to 2.5 s"): seven served fast-mode calls, 1,085-1,199 ms, give
# 1.5 s (Arch 16:45). #2320's STRUCTURED profile removed the ~2.2 s slow mode. The
# served check is CXO's bar: at most 1 fallback in the first 10 row 5 runs, else 2.0 s.
D5_CONSULT_CEILING_S = 1.5


def _line_number(token: str, lines: int) -> bool:
    return token.isdigit() and 1 <= int(token) <= lines


def is_position(token: Any, lines: int) -> bool:
    """Arch 17:52: a 1-based line number, a range of them, "first" or "last", each within
    the recorded list's line count. "all" or any other token is not a position."""
    if not isinstance(token, str):
        return False
    t = token.strip().lower()
    if t in _WORD_POSITIONS:
        return True
    if _line_number(t, lines):
        return True
    low, sep, high = t.partition("-")
    return (
        bool(sep)
        and _line_number(low, lines)
        and _line_number(high, lines)
        and int(low) <= int(high)
    )


def names_the_whole_list(operation: Any, targets: Any) -> bool:
    """Issue 2762: ``delete_todo`` with the single target "all", and nothing else: no
    other op, no "all" beside a position, no other word."""
    return (
        operation in D5_WHOLE_LIST_OPS
        and isinstance(targets, list)
        and len(targets) == 1
        and isinstance(targets[0], str)
        and targets[0].strip().lower() == _WHOLE_LIST_TOKEN
    )


def accepts(decision: Any, kind: Optional[str], lines: Optional[int]) -> bool:
    """Whether the second call's answer may replace the CLARIFY."""
    family = D5_FAMILY.get(kind or "")
    if not family or not lines or getattr(decision, "outcome", None) != "operation":
        return False
    if getattr(decision, "operation", None) not in family:
        return False
    targets = (getattr(decision, "args", None) or {}).get("targets")
    if names_the_whole_list(getattr(decision, "operation", None), targets):
        return True
    return (
        isinstance(targets, list) and bool(targets) and all(is_position(t, lines) for t in targets)
    )


def in_scope(snapshot: Any) -> bool:
    """D5's own scope condition: a recorded numbered list (kind and line count). On a
    CLARIFY, D5 makes its call exactly when this is True. Issue 2425 reads it too, so a
    turn makes at most one consult (Arch, 2425 part 2)."""
    return bool(
        getattr(snapshot, "last_list_kind", None) and getattr(snapshot, "last_list_lines", None)
    )


def without_list_fact(snapshot: Any) -> Any:
    """The main call's snapshot: the D1a fields dropped, so its block is main's bytes."""
    return dataclasses.replace(snapshot, last_list_kind=None, last_list_lines=None)


async def consult_on_clarify(
    message: str,
    decision: Any,
    snapshot: Any,
    *,
    route: Any,
    router_snapshot: Any,
    llm_service: Any,
    grammar: Any,
    user_id: Optional[str],
    session_id: Optional[str] = None,
) -> Any:
    """D5: the first decision, or the second call's answer when it is accepted."""
    kind = getattr(snapshot, "last_list_kind", None)
    lines = getattr(snapshot, "last_list_lines", None)
    if getattr(decision, "outcome", None) != "clarify" or not in_scope(snapshot):
        return decision
    # The router and its snapshot type come from the caller (inversion_live, the one
    # allowed referrer of the router: TestInversionShadowNoExecutionBoundary).
    from services.intent_service.session_snapshot import serialize_for_prompt

    started = time.monotonic()
    try:
        second = await asyncio.wait_for(
            route(
                message,
                router_snapshot(state_block=serialize_for_prompt(snapshot)),
                llm_service=llm_service,
                grammar=grammar,
                user_id=user_id,
            ),
            timeout=D5_CONSULT_CEILING_S,
        )
    except Exception as e:  # silent-ok: Arch 17:52, a timeout or failure keeps the CLARIFY, logged
        logger.warning(
            "inversion_live_d5_consult",
            outcome="kept",
            reason=type(e).__name__,
            elapsed_ms=int((time.monotonic() - started) * 1000),
            session_id=session_id,
        )
        return decision
    ok = accepts(second, kind, lines)
    targets = (getattr(second, "args", None) or {}).get("targets")
    # Warning, not info: alpha keeps warning-level events only, and these turns are
    # rare (a CLARIFY right after a numbered list). #2318 needed them served.
    logger.warning(
        "inversion_live_d5_consult",
        outcome="accepted" if ok else "kept",
        operation=getattr(second, "operation", None),
        target_count=len(targets) if isinstance(targets, list) else 0,
        # #2318 (Arch 11-07 11:10): whether the second call needed the router's
        # repair retry, and what served it. No message text.
        llm_calls=getattr(second, "llm_calls", None),
        repair_attempted=getattr(second, "repair_attempted", None),
        repair_error=_repair_preview(second),
        served_provider=getattr(second, "served_provider", None),
        served_model=getattr(second, "served_model", None),
        output_tokens=(getattr(second, "usage", None) or {}).get("output_tokens"),
        # #2318: the router's own time around the provider call, beside elapsed_ms.
        llm_latency_ms=getattr(second, "llm_latency_ms", None),
        # Arch 11-07 09:24: how long the second call took, kept or accepted.
        elapsed_ms=int((time.monotonic() - started) * 1000),
        session_id=session_id,
    )
    return second if ok else decision
