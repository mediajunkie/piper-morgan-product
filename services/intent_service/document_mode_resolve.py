"""Issue 2541: which mode of ``analyze_document`` a turn asks for, resolved op-locally.

Arch's ruling 2026-12-05 (mail 01M94C7K9E; ADR-085 section 2, extended from choosing among
read candidates to choosing between two modes of one operation). A new catalog entry for
document questions failed rule 7 three times: on OpenAI it moved unrelated rows
(``based on what?``, ``what shipped recently``). So the catalog is unchanged, the router
keeps sending a document question to ``analyze_document``, and the sub-choice inside it,
whether the person asked for one fact or detail from the file or for the file as a whole,
is resolved HERE by one small call, in the shape of ``todo_select_resolve``. The call
starts only after the handler has bound one of the person's own files, never on words.

The model's reply is one of two modes and nothing else. Code binds only to ``fact``;
``whole``, a tie, a failure, a refusal or a reply it cannot read all render today's
analyze reply. Nothing is extracted from the message, and nothing the model writes here
is ever shown.

No regex and no phrase matching (ADR-080): the only text operations are strip and a
fenced-block peel.
"""

from __future__ import annotations

import asyncio
import json
import time
from dataclasses import dataclass
from typing import Any, Dict, Optional

import structlog

from services.llm.request_key import LLMKeyRequiredError

logger = structlog.get_logger()

MODE_FACT = "fact"
MODE_WHOLE = "whole"
OUTCOME_FAILED = "failed"

#: Arch's question, as the model reads it. No person reads this.
DOCUMENT_MODE_SYSTEM_PROMPT = (
    "A user's message is about one of their uploaded files. Decide what it asks for. "
    "Reply with STRICT JSON only, no prose, exactly one of these objects:\n"
    '{"mode": "fact"} when the message asks for a specific fact, figure or detail from '
    "the file;\n"
    '{"mode": "whole"} when the message asks for an analysis, a summary or a view of '
    "the file as a whole, or when you cannot tell."
)


@dataclass
class DocumentMode:
    """``fact``, ``whole`` or ``failed``. Only ``fact`` changes what the handler does."""

    outcome: str
    input_tokens: Optional[int] = None
    output_tokens: Optional[int] = None
    latency_ms: Optional[int] = None

    @property
    def is_fact(self) -> bool:
        return self.outcome == MODE_FACT


def parse_mode(reply: str) -> DocumentMode:
    """Strict parse: one JSON object with a ``mode`` key whose value is "fact" or
    "whole". Anything else raises (the caller turns it into ``failed``)."""
    body = (reply or "").strip()
    if body.startswith("```"):
        kept = [ln for ln in body.split("\n") if not ln.strip().startswith("```")]
        body = "\n".join(kept).strip()
    parsed = json.loads(body)
    if not isinstance(parsed, dict):
        raise ValueError(f"mode reply is not an object: {type(parsed).__name__}")
    value = parsed.get("mode")
    if value not in (MODE_FACT, MODE_WHOLE):
        raise ValueError(f"mode value out of shape: {value!r}")
    return DocumentMode(outcome=value)


async def resolve_document_mode(
    message: str, *, llm_service: Any, user_id: Optional[str]
) -> DocumentMode:
    """One light-tier call on the person's own key: a fact from the file, or the whole."""
    if not (message or "").strip() or llm_service is None:
        # Nothing to ask, or no model client in hand: today's analyze reply.
        return DocumentMode(outcome=OUTCOME_FAILED)
    served: Dict[str, Any] = {}
    started = time.monotonic()
    try:
        reply = await llm_service.complete(
            task_type="document_mode",
            prompt=f"User message: {message.strip()}",
            system=DOCUMENT_MODE_SYSTEM_PROMPT,
            user_id=user_id,
            served=served,
        )
        mode = parse_mode(reply)
    except (
        LLMKeyRequiredError,
        json.JSONDecodeError,
        ValueError,
        TypeError,
        asyncio.TimeoutError,
        RuntimeError,  # AllProvidersFailed and "no providers configured" are RuntimeErrors
    ) as e:
        logger.warning("document_mode_failed", error_class=type(e).__name__)
        mode = DocumentMode(outcome=OUTCOME_FAILED)
    mode.latency_ms = int((time.monotonic() - started) * 1000)
    raw_usage = served.get("usage")
    usage: Dict[str, Any] = raw_usage if isinstance(raw_usage, dict) else {}
    for key in ("input_tokens", "output_tokens"):
        value = usage.get(key)
        setattr(
            mode, key, value if isinstance(value, int) and not isinstance(value, bool) else None
        )
    logger.info(
        "document_mode_call",
        outcome=mode.outcome,
        latency_ms=mode.latency_ms,
        input_tokens=mode.input_tokens,
        output_tokens=mode.output_tokens,
    )
    return mode


__all__ = (
    "DOCUMENT_MODE_SYSTEM_PROMPT",
    "DocumentMode",
    "MODE_FACT",
    "MODE_WHOLE",
    "parse_mode",
    "resolve_document_mode",
)
