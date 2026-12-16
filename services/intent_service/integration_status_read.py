"""Issue 2691: "is GitHub connected?" answered as a status ask, on its own rail entry.

The legacy classifier names ``check_integration_status`` (or, rarely,
``get_integration_status``) for a yes/no ask about whether an integration is connected.
Neither name was registered, so the turn was answered elsewhere: for GitHub, by the
capabilities overview. The answer itself already exists.
``CanonicalHandlers._format_integration_setup_guidance`` reads the account's live state
from ``IntegrationStatusService`` and says it in one sentence for one named integration,
or as the general list when none or more than one is named (issues 1547, 2093, 2151,
2237, 2687).

Arch's ruling (2026-12-16, mail 01M9ZXDD4AYTT6AQMVZS1JBJR3 and 01M9ZY2FQMAWVZ2K9SNHKB82MF):

- one READ entry for both classifier names, calling that same function (no copy, so the
  words stay in one place; they are CXO's);
- called directly, not through ``_handle_guidance_query``: that door first asks for a
  setup verb, which "is github connected?" passes only because "connect" is inside
  "connected", and "is my calendar hooked up?" does not pass at all;
- router-visible, with no flip group and no ``ACTION_REGISTRY`` row, so no live flag can
  sweep it in by group or category. The router may name it; until it is flipped by its
  own name (xian's word), the served turn reaches it through the classifier and the rail.

Nothing is written and nothing leaves the host: the reply carries the connection state
and the Settings path, never a grant or a token.
"""

from __future__ import annotations

from typing import Any, Dict, Optional

import structlog

logger = structlog.get_logger(__name__)

# The legacy classifier's names for this ask (23 and 1 of 24 samples, 2026-12-16). The
# first is the canonical name the derived router grammar shows.
CLASSIFIER_ACTION_NAMES = ("check_integration_status", "get_integration_status")

# CXO's words (W1, mail 01MA03B9GQYFGGC5W02WAB4KG6; the first wording, mail
# 01M9ZXCNS0JA7GT5SYBG3DY4T9, also drew "can you connect to GitHub?" at the router, 6 of
# 6). Catalog text; a change is CXO's and moves the router request, so it goes through
# rule 7's screen.
DESCRIPTION = (
    "Whether an integration is connected right now: "
    "'is GitHub connected?', 'is my calendar connected?'. "
    "'Can you…?' and 'do you support…?' questions are capability questions, not this."
)


async def run_check_integration_status_workflow(
    session_id: str,
    user_id: Optional[str] = None,
    context: Optional[Dict[str, Any]] = None,
) -> Any:
    """Rail entry for both names. Reads the account's integration state through the
    existing status reply and returns it through the canonical rail's own finalize, the
    same one the guidance entry uses. effect: READ."""
    ctx = context or {}
    intent_service = ctx.get("intent_service")
    intent = ctx.get("intent")
    if intent_service is None or intent is None:
        logger.error(
            "integration_status_read_missing_context",
            has_intent_service=intent_service is not None,
            has_intent=intent is not None,
        )
        return None
    # The 1460 idiom: the attribute first, the dict for a writer that set only that.
    message = intent.original_message or (intent.context or {}).get("original_message", "")
    result = await intent_service.canonical_handlers._format_integration_setup_guidance(
        user_id, original_message=message
    )
    from services.intent_service.workflow_entries import _finalize_canonical_rail_result

    return await _finalize_canonical_rail_result(
        intent_service, intent, result, session_id, user_id
    )
