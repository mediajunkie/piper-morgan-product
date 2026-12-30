"""Issue 2810: read a to-do's title and due words from the request itself.

Concept: docs/internal/architecture/current/router-choices-2-and-4-seams-2026-12.md
(choice 4; Arch's seam ruling, 2026-12-24, on xian's yes to build and test it).

The router still picks the ability. For a to-do create, one small model call gets the
person's message and the names of two blanks, the title and the due words, and nothing
else: no date, no time zone, no earlier messages, nothing stored. It returns words
copied from the message, never values. The due words are turned into a date by the
date code that exists today, on the person's own clock. The model does no date
arithmetic.

Code checks every returned piece before it is used (``checked``): each piece must be
the person's own words, in their order; the due words must stand together in the
message; the title must not hold the due words. A piece that fails is not used, and
the router's arguments stand, as today.

``SERVED`` is False: the create path does not make this call. It is built and tested
only. Turning it on is its own reviewed change, after the measured run meets the bar
CXO set (``router-choices-bars-and-follow-ups-cxo-2026-12.md``, rows 4-A to 4-I) and
the result has come back through Exec. Dropping the idea is deleting this file and the
one call in ``workflow_entries.run_create_todo_workflow``.

Every failure (no key, no quota, the spend cap, a provider error, a timeout, a reply
that is not the expected object, or anything else that raises) gives no details, and
the create path runs on the router's arguments unchanged. There is no retry. The log
lines name an error class and counts, never the message or the reply.
"""

from __future__ import annotations

import asyncio
import json
import string
import time
from dataclasses import dataclass
from typing import Any, Dict, List, Optional

import structlog

from services.utils.model_json import without_code_fence

logger = structlog.get_logger()

TASK_TYPE = "todo_detail_read"

SERVED = False

READ_TIMEOUT_SECONDS = 4.0

TODO_DETAIL_SYSTEM_PROMPT = (
    "A person asked an assistant to add one to-do. You are given their message. Copy "
    "two things out of it, using only words that are in the message, in the same order "
    "and spelling. Do not add, change or translate a word, and do not work out a date.\n"
    '"title": the to-do itself: what is to be done. Leave out the words that ask for a '
    "to-do to be added, and leave out the words that say when it is due.\n"
    '"due": the words that say when the to-do is due, exactly as written, or null when '
    "the message does not say when. A day or date that is part of what the to-do is "
    "about is not when it is due, and stays in the title.\n"
    "Reply with STRICT JSON only, no prose, exactly one object with those two keys: "
    '{"title": "...", "due": "..."} or {"title": "...", "due": null}. When the message '
    'names nothing to do, use null for "title".'
)


@dataclass
class TodoDetails:
    """One call's result. ``title`` and ``due`` are words copied from the message and
    already checked by code; both None when the call failed or nothing passed."""

    title: Optional[str] = None
    due: Optional[str] = None
    error_class: Optional[str] = None
    refused_pieces: int = 0
    input_tokens: Optional[int] = None
    output_tokens: Optional[int] = None
    latency_ms: Optional[int] = None

    @property
    def usable(self) -> bool:
        return bool(self.title)


def parse_reply(reply: str) -> Dict[str, Optional[str]]:
    """Strict reading: one JSON object with exactly ``title`` and ``due``, each a string
    or null. Anything else raises."""
    body = without_code_fence((reply or "").strip())
    parsed = json.loads(body)
    if not isinstance(parsed, dict):
        raise ValueError(f"reply is not an object: {type(parsed).__name__}")
    if set(parsed) != {"title", "due"}:
        raise ValueError("reply does not hold exactly the title and due keys")
    out: Dict[str, Optional[str]] = {}
    for key in ("title", "due"):
        value = parsed[key]
        if value is not None and not isinstance(value, str):
            raise ValueError(f"{key} is neither a string nor null")
        out[key] = " ".join(value.split()) if isinstance(value, str) and value.strip() else None
    return out


def _words(text: str) -> List[str]:
    """The text's words, lower-cased, with punctuation taken off each end."""
    cleaned = [w.strip(string.punctuation).lower() for w in (text or "").split()]
    return [w for w in cleaned if w]


def _in_order(piece: List[str], message: List[str]) -> bool:
    """Every word of the piece is in the message, in the same order (others may sit between)."""
    position = 0
    for word in piece:
        try:
            position = message.index(word, position) + 1
        except ValueError:
            return False
    return True


def _together(piece: List[str], message: List[str]) -> bool:
    """The piece's words stand side by side in the message."""
    n = len(piece)
    return any(message[i : i + n] == piece for i in range(len(message) - n + 1))


def checked(message: str, title: Optional[str], due: Optional[str]) -> TodoDetails:
    """What code lets through, and how many pieces it refused.

    - The title's words must all be the person's own, in their order.
    - The due words must stand together in the message.
    - The title must not hold the due words.
    A refused due leaves no details at all: a title read alongside a due that code
    cannot trust is not used either, and the router's arguments stand.
    """
    said = _words(message)
    details = TodoDetails()
    title_words = _words(title or "")
    due_words = _words(due or "")
    if not title_words:
        return details
    if not _in_order(title_words, said):
        details.refused_pieces += 1
        return details
    if due_words:
        if not _together(due_words, said) or _together(due_words, title_words):
            details.refused_pieces += 1
            return details
        details.due = " ".join((due or "").split())
    details.title = " ".join((title or "").split())
    return details


def _usage(served: Dict[str, Any]) -> Dict[str, Optional[int]]:
    usage = served.get("usage")
    if not isinstance(usage, dict):
        return {"input_tokens": None, "output_tokens": None}
    out: Dict[str, Optional[int]] = {}
    for key in ("input_tokens", "output_tokens"):
        value = usage.get(key)
        out[key] = value if isinstance(value, int) and not isinstance(value, bool) else None
    return out


def build_prompt(message: str) -> str:
    """Everything the call is given besides the system prompt: the message."""
    return f"Message: {message.strip()}"


async def read_todo_details(
    message: str, *, llm_service: Any, user_id: Optional[str]
) -> TodoDetails:
    """One call, no retry. A failure of any kind returns details that are not usable."""
    if not (message or "").strip() or llm_service is None:
        return TodoDetails(error_class="NotCalled")
    served: Dict[str, Any] = {}
    started = time.monotonic()
    details = TodoDetails()
    try:
        reply = await asyncio.wait_for(
            llm_service.complete(
                task_type=TASK_TYPE,
                prompt=build_prompt(message),
                system=TODO_DETAIL_SYSTEM_PROMPT,
                response_format={"type": "json_object"},
                user_id=user_id,
                served=served,
            ),
            timeout=READ_TIMEOUT_SECONDS,
        )
        pieces = parse_reply(reply)
        details = checked(message, pieces["title"], pieces["due"])
    except Exception as e:  # silent-ok: issue 2810 (the seam's contract, as for issue 2809): ANY failure gives no details and the create path runs on the router's arguments; that includes the spend cap's own errors, which are plain Exceptions. Cancellation is a BaseException and still passes. The class is logged at WARNING.
        details = TodoDetails(error_class=type(e).__name__)
        logger.warning("todo_detail_read_failed", error_class=details.error_class)
    details.latency_ms = int((time.monotonic() - started) * 1000)
    usage = _usage(served)
    details.input_tokens = usage["input_tokens"]
    details.output_tokens = usage["output_tokens"]
    logger.info(
        "todo_detail_read_call",
        usable=details.usable,
        has_due=details.due is not None,
        refused_pieces=details.refused_pieces,
        failed=details.error_class is not None,
        latency_ms=details.latency_ms,
        input_tokens=details.input_tokens,
        output_tokens=details.output_tokens,
    )
    return details


def with_details(router_args: Any, details: TodoDetails, text_keys, due_keys) -> Any:
    """The router's arguments with its title and due words replaced by the checked ones.

    Every other argument the router gave (a project, a priority) is kept as it was.
    Details that are not usable change nothing: the router's arguments are returned.
    """
    if not details.usable or not isinstance(router_args, dict):
        return router_args
    out = {k: v for k, v in router_args.items() if k not in text_keys and k not in due_keys}
    out[text_keys[0]] = details.title
    if details.due:
        out[due_keys[0]] = details.due
    return out


__all__ = (
    "READ_TIMEOUT_SECONDS",
    "SERVED",
    "TASK_TYPE",
    "TODO_DETAIL_SYSTEM_PROMPT",
    "TodoDetails",
    "build_prompt",
    "checked",
    "parse_reply",
    "read_todo_details",
    "with_details",
)
