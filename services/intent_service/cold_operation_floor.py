"""Issue 2717: four operations with no usable input hand the turn to the general reply.

prioritize, learn_pattern, generate_content and strategic_planning reach handlers whose
first check reads an intent-context key (``prioritization_type``, ``pattern_type``,
``content_type``, ``planning_type``) that nothing writes: the router's arguments sit under
``inversion_args``. Each first check used to answer with a line the next turn could not act
on. Arch's ruling (mail 01MA67KCNR): log one stable event with the action name only and
return the conversational floor, passing what the other in-module floor sites pass. Nothing
is written and no new context is built; the floor's own formality and trust defaults apply.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Optional

if TYPE_CHECKING:
    from services.domain.models import Intent
    from services.intent.intent_service import IntentProcessingResult, IntentService


async def floor(
    service: IntentService,
    intent: Intent,
    session_id: str,
    user_id: Optional[str],
) -> IntentProcessingResult:
    """Log ``cold_operation_routed_to_floor`` (action name only, never the turn's text) and
    return the conversational floor for this turn."""
    service.logger.info("cold_operation_routed_to_floor", action=intent.action)
    return await service._handle_unknown_intent(intent, None, session_id, user_id)
