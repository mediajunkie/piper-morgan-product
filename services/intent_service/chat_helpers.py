"""Helpers the chat module and several handlers families read (issue 2580, step 3).

Arch's sorting note (issue comment 7841696996), group F: a function that serves several families
goes to a shared module, and here when no module already owns its concept. Each function here was a
module-level function of ``services/intent/intent_service.py`` and moved without a change to its
body. This module imports nothing from the chat module, so the chat module can import it at the top.

For a test: a module that imports a name from here binds it at import. To replace one for a
reader, patch it on the reader's module, not here and not on the chat module (Arch, 2026-12-14).
"""

from __future__ import annotations

from typing import Optional
from uuid import UUID


def _principal_from_intent(intent) -> Optional[str]:
    """The single sanctioned read of the request principal from an intent.

    The principal (a ``users.id`` string) is stamped onto ``intent.context``
    at the host boundary in ``IntentService.process_intent`` (when a ``user_id``
    is supplied). Downstream handlers read it through THIS accessor rather than
    re-deriving ``_principal_from_intent(intent)`` at
    each site — that scattered ternary was the ADR-071 D5 degradation
    anti-pattern (the principal silently becoming ``None`` → unscoped reads),
    now consolidated to one place and enforced by
    ``scripts/principal_threading_lint.py``.

    Returns ``None`` for genuinely principal-less calls (system/internal
    invocations that ``process_intent`` received without a ``user_id``).
    Tightening this to a *required* principal threaded end-to-end is the deeper
    ADR-071 D4 follow-on; this consolidation is the first, behaviour-preserving
    step (#1252). NOTE: keep this accessor free of the ``... if ... else None``
    ternary so the D5 lint stays satisfied — it is the sanctioned path.
    """
    context = intent.context or {}
    return context.get("user_id")


def _coerce_todo_principal(user_id: Optional[str]) -> Optional[UUID]:
    """#1466: safe UUID coercion for the todo/reminder rail.

    A non-UUID user_id (historically a raw Slack ``U…`` id reaching this rail
    through the Slack response handler) previously RAISED at ``UUID(user_id)``
    — a stack trace where an honest decline belonged. The Slack path now
    resolves principals before dispatch (response_handler, #1466), so this is
    defense in depth: an unmappable id degrades to None, which every call
    site already answers with the honest AuthenticationRequired copy.
    Never a default owner (fail-closed, ADR-070 identity boundary).
    """
    if not user_id:
        return None
    try:
        return UUID(user_id)
    except (ValueError, AttributeError, TypeError):
        return None


def _clarification_truncation_tail(total: int, shown: int) -> str:
    """#1880 residue 2: the honest line a truncated clarification-turn render
    owes the user.

    A clarification turn's whole purpose is the user picking one out of a
    matched set. Capping the DISPLAY at ``shown`` is fine — but silently
    capping it, with no signal that more exist, means the user cannot pick
    what they were never shown. Returns "" when nothing was hidden.
    """
    if total <= shown:
        return ""
    hidden = total - shown
    # CXO ruling 2026-10-05: "add more of the title" is the one narrowing
    # move true at all three call sites (each re-runs a search on the
    # user's words); the old "(a number, a keyword, or a date)" claimed
    # two the issue lists could not honor.
    return f"\n\n…and {hidden} more not shown. Add more of the title to narrow it down."
