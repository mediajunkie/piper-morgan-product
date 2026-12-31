"""Issue 2810: read a to-do's title and due words from the request itself.

Concept: docs/internal/architecture/current/router-choices-2-and-4-seams-2026-12.md
(choice 4; Arch's seam ruling, 2026-12-24, on xian's yes to build and test it).

The router still picks the ability. For a to-do create, one small model call gets the
person's message and the names of two blanks, the title and the due words, and nothing
else: no date, no time zone, no earlier messages, nothing stored. It returns words
copied from the message, never values. The due words are turned into a date by the
date code that exists today, on the person's own clock. The model does no date
arithmetic.

Code checks every returned piece before it is used (``checked``): the due words must
stand together in the message; the title must not hold them; and the title must stand
together in the message once the due words are taken out, so the reader cannot leave a
word out of a title. What is kept is the person's own casing and spelling. A piece that
fails is not used, and the router's arguments stand, as today.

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
import unicodedata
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
    "to-do to be added, and leave out the words that say when it is due. "
    # Candidate 2 (CXO's words, router-choice-4-run1-verdict-and-candidate2-bar-cxo-
    # 2026-12-31.md; Arch's two conditions, mail 01MB693SZ0HSB478X4G4QMG4XB).
    "The message may say which project the to-do is for, for example 'to One Job', "
    "'in One Job' or 'to the One Job project'. When a project is given to you below, "
    "those words, and any colon or comma that follows the project's name, are not part "
    "of what is to be done: leave them out of the title. When no project is given to "
    "you below, keep every one of those words in the title.\n"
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


_SENTENCE_END = ".,;:!?"


def _words(text: str) -> List[str]:
    """The text's words, lower-cased, with punctuation taken off each end."""
    cleaned = [w.strip(string.punctuation).lower() for w in (text or "").split()]
    return [w for w in cleaned if w]


def _typed(text: str) -> List[str]:
    """The text's words as typed, for each word that has a letter or digit in it, so the
    list lines up with ``_words``."""
    return [w for w in (text or "").split() if w.strip(string.punctuation)]


def _runs(piece: List[str], words: List[str]) -> List[int]:
    """Every position at which the piece's words stand side by side in ``words``."""
    n = len(piece)
    return [i for i in range(len(words) - n + 1) if words[i : i + n] == piece]


def _as_typed(message: str, model_copy: str, typed_span: List[str]) -> str:
    """The piece in the person's own casing and spelling. The model's copy is kept when
    it is in the message character for character; otherwise the words as typed, with a
    sentence's closing mark taken off the last one."""
    copy = " ".join((model_copy or "").split())
    if copy and copy in " ".join((message or "").split()):
        return copy
    span = list(typed_span)
    if span:
        span[-1] = span[-1].rstrip(_SENTENCE_END) or span[-1]
    return " ".join(span)


def checked(message: str, title: Optional[str], due: Optional[str]) -> TodoDetails:
    """What code lets through, and how many pieces it refused.

    - The due words must stand together in the message.
    - The title must not hold the due words.
    - The title must stand together in the message once the due words are taken out
      once (Arch, mail 01MB414E0P8DER0DAZQTGT2ZMF): the reader may leave the due words
      out of the middle of a title, and may not leave out any other word. Dropping
      "don't" from a title would pass a looser check and reverse its meaning.
    - What is kept is the person's own casing and spelling, not the model's copy.
    A refused piece leaves no details at all, and the router's arguments stand.
    """
    said = _words(message)
    typed = _typed(message)
    details = TodoDetails()
    title_words = _words(title or "")
    due_words = _words(due or "")
    if not title_words:
        return details
    if len(typed) != len(said):  # cannot line the typed words up; nothing is trusted
        details.refused_pieces += 1
        return details

    due_out = None
    candidates = [(said, typed)]
    if due_words:
        due_runs = _runs(due_words, said)
        if not due_runs or _runs(due_words, title_words):
            details.refused_pieces += 1
            return details
        n = len(due_words)
        candidates = [(said[:i] + said[i + n :], typed[:i] + typed[i + n :]) for i in due_runs]
        due_out = _as_typed(message, due or "", typed[due_runs[0] : due_runs[0] + n])

    for words, typed_words in candidates:
        runs = _runs(title_words, words)
        if runs:
            start = runs[0]
            details.title = _as_typed(
                message, title or "", typed_words[start : start + len(title_words)]
            )
            details.due = due_out
            return details
    details.refused_pieces += 1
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


# The stored project's name as one prompt line: at most this many characters.
PROJECT_NAME_CHARS = 60
# The line itself, written the way the project consult writes its fact line: a constant
# and the cleaned name. It goes to the model, not into a reply, so the name is not
# markdown-escaped (issue 2894: prompt text stays raw).
PROJECT_PROMPT_LINE = "Project: {stored}"


def _one_line(name: str) -> str:
    """A stored project name made safe for one prompt line: control and format
    characters dropped, white space (new lines included) made single spaces, clipped."""
    text = "".join(
        ch if not unicodedata.category(ch).startswith("C") else " " for ch in str(name or "")
    )
    return " ".join(text.split())[:PROJECT_NAME_CHARS].rstrip()


def build_prompt(message: str, project: Optional[str] = None) -> str:
    """Everything the call is given besides the system prompt: the message and, only on
    a turn that will store the to-do in a project, that project's stored name (CXO's
    candidate 2: the line is absent, not empty, when no project is stored)."""
    prompt = f"Message: {message.strip()}"
    stored = _one_line(project or "")
    if stored:
        prompt = "\n".join([prompt, PROJECT_PROMPT_LINE.format(stored=stored)])
    return prompt


async def read_todo_details(
    message: str, *, llm_service: Any, user_id: Optional[str], project: Optional[str] = None
) -> TodoDetails:
    """One call, no retry. A failure of any kind returns details that are not usable.

    ``project`` is the stored name of the project this turn will store the to-do in, or
    ``None`` when the turn stores none (it asks which project, or names none). The
    caller decides that; this function never looks a project up."""
    if not (message or "").strip() or llm_service is None:
        return TodoDetails(error_class="NotCalled")
    served: Dict[str, Any] = {}
    started = time.monotonic()
    details = TodoDetails()
    try:
        reply = await asyncio.wait_for(
            llm_service.complete(
                task_type=TASK_TYPE,
                prompt=build_prompt(message, project),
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
        project_given=bool(_one_line(project or "")),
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
