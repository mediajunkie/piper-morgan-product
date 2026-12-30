"""Issue 2809: is this message the answer to the reminder's "what is it for?" question.

Concept: docs/internal/architecture/current/router-choices-2-and-4-seams-2026-12.md
(choice 2; Arch's seam ruling, 2026-12-24, on xian's yes to build and test it).

While the reminder's task question is open, one small model call reads two things and
nothing else: the question as Piper asked it (fixed words in code) and the person's
message. It returns one of four labels. It never sees the list of abilities, earlier
messages, the message that started the reminder, or anything stored.

The model decides meaning, and code decides permission (ADR-080). The label only
chooses which existing path the carrier runs, and no path writes on the label alone.

The second seam (Arch, 2026-12-30, after the first candidate missed its bar on three
commands a one-message reader cannot tell from answers): the router's consult always
runs beside this check, and a command the router names always wins. ``carrier_decision``
is the whole table.
The call does not rewrite or shorten the person's words.

``SERVED`` is False: the carrier does not make this call. It is built and tested
only. Turning it on is its own reviewed change, after the measured run meets the bar
CXO set (``router-choices-bars-and-follow-ups-cxo-2026-12.md``, rows 2-A to 2-I) and
the result has come back through Exec. Dropping the idea is deleting this file and the
one call in ``todo_handlers.handle_reminder_task_turn``.

Every failure (no key, no quota, the spend cap, a provider error, a timeout, a reply
that is not exactly one of the four labels, or anything else that raises) gives
``label None``, and the carrier runs today's path unchanged. There is no retry. The log lines name an error class and counts,
never the message, the question or the reply.
"""

from __future__ import annotations

import asyncio
import json
import time
from dataclasses import dataclass
from typing import Any, Dict, Optional

import structlog

from services.utils.model_json import without_code_fence

logger = structlog.get_logger()

TASK_TYPE = "reminder_answer_check"

SERVED = False

LABEL_ANSWER = "ANSWER"
LABEL_OTHER = "OTHER"
LABEL_BOTH = "BOTH"
LABEL_UNCLEAR = "UNCLEAR"
LABELS = (LABEL_ANSWER, LABEL_OTHER, LABEL_BOTH, LABEL_UNCLEAR)

READ_TIMEOUT_SECONDS = 4.0

DECISION_RELEASE = "release"
DECISION_BIND = "bind"
DECISION_REASK = "reask"
ROUTER_RELEASE = "release"
ROUTER_BIND = "bind"
ROUTER_CONFIRM = "confirm"
VARIANT_B = "B"
VARIANT_B_PRIME = "B-prime"
# The variant the carrier follows when ``SERVED`` is on. B is the one built first and the
# narrower; the serve change sets this from the run's result by the order fixed above.
VARIANT = VARIANT_B


def carrier_decision(
    router_outcome: str, label: Optional[str], variant: Optional[str] = None
) -> str:
    """What the reminder's task-question carrier does, from the router's consult and this
    check's label. Arch's table (mail 01MB40YCDDP1BRFKXN7ED9EY22), the second seam:

    - a command the router names (RELEASE) always releases, whatever the label;
    - with no label (the check is off, or it failed) every row is today's path: the
      router's ``none`` binds, and its unsure reading (CONFIRM) asks again;
    - ANSWER binds, also over the router's unsure reading: the one bind the check adds;
    - OTHER, BOTH and UNCLEAR ask again.

    Two variants, declared before any run and scored from the same calls (Arch, mail
    01MB42FFXXBG9B7FR6QYF9PB6G; CXO, 01MB42HHDJEJVDX5XFMEF9B981):

    - ``VARIANT_B``: as above. On the router's ``none`` a label other than ANSWER asks
      again, so the check can take away a bind today's path makes.
    - ``VARIANT_B_PRIME``: on the router's ``none`` the label is not consulted and the
      turn binds, as today. The check then acts only where today asks again (CONFIRM),
      so it can add a bind and cannot take one away.

    Which one serves was fixed before the run: B if both pass on both providers, B-prime
    if only it does, neither otherwise. A command is never bound on the label alone, and
    no cell writes anything."""
    variant = variant or VARIANT
    if router_outcome == ROUTER_RELEASE:
        return DECISION_RELEASE
    if label is None:
        return DECISION_BIND if router_outcome == ROUTER_BIND else DECISION_REASK
    if variant == VARIANT_B_PRIME and router_outcome == ROUTER_BIND:
        return DECISION_BIND
    if label == LABEL_ANSWER:
        return DECISION_BIND
    return DECISION_REASK


REMINDER_ANSWER_SYSTEM_PROMPT = (
    "An assistant asked a person what they want to be reminded about. You are given "
    "the assistant's question and the person's next message. Decide what the message "
    "is. Reply with STRICT JSON only, no prose, exactly one of these objects:\n"
    '{"label": "ANSWER"} when the message is the thing the person wants to be '
    "reminded about: something they will do or think about later, however it is "
    'phrased ("feed the cat", "the insurance form", "to return the library '
    'books"). A hesitation or a polite lead-in before it does not change that;\n'
    '{"label": "OTHER"} when the message is anything else: a question, a request for '
    "the assistant itself to do or show something now, a greeting, thanks, a yes or "
    "no, or a change of mind;\n"
    '{"label": "BOTH"} when the message gives the thing to be reminded about and '
    "also asks the assistant for something else;\n"
    '{"label": "UNCLEAR"} when you cannot tell which of these it is.'
)


@dataclass
class ReminderAnswerReading:
    """One call's result. ``label`` is one of ``LABELS``, or None when the call failed."""

    label: Optional[str]
    error_class: Optional[str] = None
    input_tokens: Optional[int] = None
    output_tokens: Optional[int] = None
    latency_ms: Optional[int] = None


def parse_label(reply: str) -> str:
    """Strict reading. The reply is one JSON object with exactly one key, ``label``,
    whose value is exactly one of the four labels. Anything else raises."""
    body = without_code_fence((reply or "").strip())
    parsed = json.loads(body)
    if not isinstance(parsed, dict):
        raise ValueError(f"reply is not an object: {type(parsed).__name__}")
    if set(parsed) != {"label"}:
        raise ValueError("reply does not hold exactly the label key")
    value = parsed["label"]
    if not isinstance(value, str) or value not in LABELS:
        raise ValueError("label out of shape")
    return value


def _usage(served: Dict[str, Any]) -> Dict[str, Optional[int]]:
    usage = served.get("usage")
    if not isinstance(usage, dict):
        return {"input_tokens": None, "output_tokens": None}
    out: Dict[str, Optional[int]] = {}
    for key in ("input_tokens", "output_tokens"):
        value = usage.get(key)
        out[key] = value if isinstance(value, int) and not isinstance(value, bool) else None
    return out


def build_prompt(question: str, message: str) -> str:
    """Everything the call is given besides the system prompt: the two texts."""
    return f"Assistant's question: {question.strip()}\nPerson's message: {message.strip()}"


async def read_reminder_answer(
    question: str, message: str, *, llm_service: Any, user_id: Optional[str]
) -> ReminderAnswerReading:
    """One call, no retry. A failure of any kind returns ``label None``."""
    if not (message or "").strip() or not (question or "").strip() or llm_service is None:
        return ReminderAnswerReading(label=None, error_class="NotCalled")
    served: Dict[str, Any] = {}
    started = time.monotonic()
    reading = ReminderAnswerReading(label=None)
    try:
        reply = await asyncio.wait_for(
            llm_service.complete(
                task_type=TASK_TYPE,
                prompt=build_prompt(question, message),
                system=REMINDER_ANSWER_SYSTEM_PROMPT,
                response_format={"type": "json_object"},
                user_id=user_id,
                served=served,
            ),
            timeout=READ_TIMEOUT_SECONDS,
        )
        reading.label = parse_label(reply)
    except Exception as e:  # silent-ok: issue 2809 (Arch, mail 01MB3XSYD29JD9HZ272CBN04P7): the seam's contract is that ANY failure gives no label and the carrier runs today's path; that includes the spend cap's own errors, which are plain Exceptions. Cancellation is a BaseException and still passes. The class is logged at WARNING.
        reading.error_class = type(e).__name__
        logger.warning("reminder_answer_check_failed", error_class=reading.error_class)
    reading.latency_ms = int((time.monotonic() - started) * 1000)
    usage = _usage(served)
    reading.input_tokens = usage["input_tokens"]
    reading.output_tokens = usage["output_tokens"]
    logger.info(
        "reminder_answer_check_call",
        label=reading.label,
        failed=reading.label is None,
        latency_ms=reading.latency_ms,
        input_tokens=reading.input_tokens,
        output_tokens=reading.output_tokens,
    )
    return reading


__all__ = (
    "DECISION_BIND",
    "DECISION_REASK",
    "DECISION_RELEASE",
    "LABELS",
    "LABEL_ANSWER",
    "LABEL_BOTH",
    "LABEL_OTHER",
    "LABEL_UNCLEAR",
    "READ_TIMEOUT_SECONDS",
    "REMINDER_ANSWER_SYSTEM_PROMPT",
    "ReminderAnswerReading",
    "SERVED",
    "TASK_TYPE",
    "VARIANT",
    "VARIANT_B",
    "VARIANT_B_PRIME",
    "build_prompt",
    "carrier_decision",
    "parse_label",
    "read_reminder_answer",
)
