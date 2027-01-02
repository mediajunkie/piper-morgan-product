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
only. Turning it on is its own reviewed change under xian's ruling R-2027-01-01-e
("Yes, as a sprint 6 goal"), after the reader's fresh measured run meets the bar CXO
wrote before it (``sprint6-todo-dates-piece-bars-cxo-2027-01-01.md``, part A) and the
answer turn meets part B; the two serve together or not at all. (An earlier yes,
R-2026-12-31-b, was withdrawn the day it was given and nothing was served under it.)

When it is on, a provider gate applies: the call is made only when the client's own
first provider for this person is Anthropic, and a reply another provider answered is
dropped. On any other turn no call is made and the create path stores what the router
gave. The three measured runs of 2026-12-31 were on Anthropic only.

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
from collections import Counter
from dataclasses import dataclass
from typing import Any, Dict, List, Optional

import structlog

from services.utils.model_json import without_code_fence

logger = structlog.get_logger()

TASK_TYPE = "todo_detail_read"

# Issue 2810: off. While this is False the create path makes no call and stores what
# the router gave. It is turned on by its own reviewed change (ruling R-2027-01-01-e),
# once the bars in the module docstring are met; the provider gate below applies then.
SERVED = False

#: The one provider the reader is served on. It was measured on Anthropic only (three
#: runs, 2026-12-31); no run has been made on another provider. Arch's condition and
#: HOST's: a turn whose provider is not this one makes NO reader call and stores exactly
#: what it stores without the reader.
SERVED_PROVIDER = "anthropic"
NOT_CALLED_OTHER_PROVIDER = "NotCalledOtherProvider"

READ_TIMEOUT_SECONDS = 4.0

TODO_DETAIL_SYSTEM_PROMPT = (
    "A person asked an assistant to add one to-do. You are given their message. Copy "
    "two things out of it, using only words that are in the message, in the same order "
    "and spelling. Do not add, change or translate a word, and do not work out a date.\n"
    # Candidate 3 (CXO's words, router-choice-4-run2-verdict-and-candidate3-cxo-
    # 2026-12-31.md): the due words include the word before the day; and this prompt
    # says nothing about projects (candidate 2's paragraph, whose example named a
    # project, is gone; see ``PROJECT_PROMPT_LINES``).
    '"title": the to-do itself: what is to be done. Leave out the words that ask for a '
    "to-do to be added, and leave out the words that say when it is due, including a "
    "word like 'by', 'due' or 'on' that comes right before the day.\n"
    '"due": the words that say when the to-do is due, exactly as written, with a word '
    "like 'by', 'due' or 'on' that comes right before the day (for example 'by "
    "thursday' or 'due the 12th'), or null when the message does not say when. A day "
    "or date that is part of what the to-do is about is not when it is due, and stays "
    "in the title.\n"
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
    #: True when the call carried the project lines: the ONE fact both the prompt and
    #: the router-title check go by (Arch, mail 01MB6H5BCGCK6BBKAH3C5V3B5N). A stored
    #: name that cleans to nothing sends no lines, so this is False and the check runs.
    project_given: bool = False
    error_class: Optional[str] = None
    #: The name of the acceptance refusal that emptied this reading, or None. A name
    #: only, for the count (``read_for_create``); never a word of the message.
    refused_reason: Optional[str] = None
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
# The lines added to the call only when a project is given (candidate 3, CXO's words):
# the stored name, then the instruction, with that name written into its examples.
# Written the way the project consult writes its fact line: a constant and the cleaned
# name. They go to the model, not into a reply, so the name is not markdown-escaped
# (issue 2894: prompt text stays raw). With no project given, nothing in the call or
# the system prompt speaks of projects.
PROJECT_PROMPT_LINES = (
    "Project: {stored}\n"
    "The to-do is being saved in the project above. The words that name it, for example "
    "'to {stored}', 'in {stored}' or 'to the {stored} project', and any colon or comma "
    "that follows its name, are not part of what is to be done: leave them out of the "
    "title."
)


class ServedByOtherProvider(Exception):
    """The call was answered by a provider other than ``SERVED_PROVIDER``; its reply is
    dropped by the one failure path below, and the router's arguments stand."""


def _one_line(name: str) -> str:
    """A stored project name made safe for one prompt line: control and format
    characters dropped, white space (new lines included) made single spaces, clipped."""
    text = "".join(
        ch if not unicodedata.category(ch).startswith("C") else " " for ch in str(name or "")
    )
    return " ".join(text.split())[:PROJECT_NAME_CHARS].rstrip()


def build_prompt(message: str, project: Optional[str] = None) -> str:
    """Everything the call is given besides the system prompt: the message and, only on
    a turn that will store the to-do in a project, that project's stored name with the
    instruction about its words (absent, not empty, when no project is stored)."""
    prompt = f"Message: {message.strip()}"
    stored = _one_line(project or "")
    if stored:
        prompt = "\n".join([prompt, PROJECT_PROMPT_LINES.format(stored=stored)])
    return prompt


async def read_todo_details(
    message: str, *, llm_service: Any, user_id: Optional[str], project: Optional[str] = None
) -> TodoDetails:
    """One call, no retry. A failure of any kind returns details that are not usable.

    ``project`` is the stored name of the project this turn will store the to-do in, or
    ``None`` when the turn stores none (it asks which project, or names none). The
    caller decides that; this function never looks a project up."""
    # HOST's condition for landing A: with the switch off no call is reachable, whoever
    # calls this function. The provider is not even asked.
    if not SERVED or not (message or "").strip() or llm_service is None:
        return TodoDetails(error_class="NotCalled")
    served: Dict[str, Any] = {}
    started = time.monotonic()
    details = TodoDetails()
    try:
        # The provider gate. The client's own first read for this person, the same one
        # its call makes; not a second guess. A failure of that read is caught below
        # like any other, so the call is not made and the router's arguments stand.
        provider = llm_service.primary_provider_for(user_id)
        if provider != SERVED_PROVIDER:
            logger.info(
                "todo_detail_read_not_called",
                reason=NOT_CALLED_OTHER_PROVIDER,
                provider=str(provider),
            )
            return TodoDetails(error_class=NOT_CALLED_OTHER_PROVIDER)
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
        if served.get("provider") != SERVED_PROVIDER:
            # The client fell back to another provider after the gate passed (its own
            # cross-provider fallback, for a person who holds more than one key). The
            # reply is not read: only the measured provider's answer is used.
            raise ServedByOtherProvider(str(served.get("provider")))
        pieces = parse_reply(reply)
        details = checked(message, pieces["title"], pieces["due"])
    except Exception as e:  # silent-ok: issue 2810 (the seam's contract, as for issue 2809): ANY failure gives no details and the create path runs on the router's arguments; that includes the spend cap's own errors, which are plain Exceptions. Cancellation is a BaseException and still passes. The class is logged at WARNING.
        details = TodoDetails(error_class=type(e).__name__)
        logger.warning("todo_detail_read_failed", error_class=details.error_class)
    # Set after the call, on whichever details object came back, from the same cleaned
    # name ``build_prompt`` used.
    details.project_given = bool(_one_line(project or ""))
    details.latency_ms = int((time.monotonic() - started) * 1000)
    usage = _usage(served)
    details.input_tokens = usage["input_tokens"]
    details.output_tokens = usage["output_tokens"]
    logger.info(
        "todo_detail_read_call",
        usable=details.usable,
        has_due=details.due is not None,
        project_given=details.project_given,
        refused_pieces=details.refused_pieces,
        failed=details.error_class is not None,
        latency_ms=details.latency_ms,
        input_tokens=details.input_tokens,
        output_tokens=details.output_tokens,
    )
    return details


# The log's name for the refusal below (counts only; never a word).
REFUSED_ROUTER_TITLE_WORDS = "router_title_words_lost"


def router_title_words_lost(router_title: Optional[str], details: TodoDetails) -> int:
    """How many words of the router's own title are in neither the reader's title nor
    its checked due words. Words are compared as the word-for-word check compares them
    (lower case, punctuation off each end), and a word said twice counts twice.

    Candidate 3 (Arch's ruling, mail 01MB6FMNJHQCMFEKPYK0M9M5DM, after candidate 2's
    run lost "about One Job" from a title 6 of 6 with no project stored): on a turn
    where the reader is told NO project, its reading is refused whole when this is
    not zero. It is issue 2524's rule applied to the reader: no typed word is lost on
    a turn that stores no project. Code compares two outputs that are both the
    person's own words; it never decides which words name a project. On a turn where
    the reader IS told a project there is no such check: the prompt carries that case
    (``TodoDetails.project_given`` says which turn it was)."""
    kept = Counter(_words(details.title or "")) + Counter(_words(details.due or ""))
    lost = Counter(_words(router_title or "")) - kept
    return sum(lost.values())


# The log's name for the refusal below (counts only; never a word).
REFUSED_ROUTER_DUE_WORDS = "router_due_words_lost"


def router_due_words_lost(router_due: Optional[str], details: TodoDetails) -> int:
    """How many words of the router's due phrase the reading would leave in neither a
    stored title nor a stored date (Arch's ruling on the reader's breaking tests,
    2027-01-01, R1; issue 2524's rule: when no date is stored from them, the person's
    date words are not lost).

    The reader's title keeps a word it holds. Its due words keep one only when they
    read as a date, because words that do not read are stored nowhere. That reading is
    this acceptance step's own, with no zone, and it decides no date: which date is
    stored is ``services/todo/create_due.py``'s alone.

    It is asked before the one decision, by words alone, so it cannot know whether the
    router's own words read. A reading that differs from a router date that did read
    is therefore refused here too; the stored result is the same (the router's), and
    the decision counts it as refused."""
    from services.intent_service.temporal_utils import read_due_date

    kept = Counter(_words(details.title or ""))
    if details.due and read_due_date(details.due) is not None:
        kept += Counter(_words(details.due))
    lost = Counter(_words(router_due or "")) - kept
    return sum(lost.values())


async def read_for_create(
    intent_service: Any,
    intent: Any,
    message: str,
    user_id: Any,
    project_name: Optional[str] = None,
) -> Optional[TodoDetails]:
    """The ONE calling rule (Addendum 2 of the create-due design note, ruling 2, as
    ruled on the breaking tests: one helper, two call sites: the create entry and the
    consent question). At most one call a turn.

    Returns ``None`` when the reader was NOT ASKED: the switch is off, the turn has no
    router arguments, a question already bound the title or the project (a yes, or an
    answer), the router gave several titles or none that passes today's guard, no
    client is found, or the call failed in any way (a timeout, an error, another
    provider, a reply out of shape). Today's path then runs unchanged.

    Otherwise the reader was asked and answered, and the details come back. They are
    usable only when the reading passed ``checked`` and both refusals; a refused
    reading comes back empty, so the decision sees an answer with no due words."""
    if not SERVED:
        return None
    from services.intent_service.write_confirm_words import bound_write_values

    handlers = getattr(intent_service, "todo_handlers", None)
    args = (getattr(intent, "context", None) or {}).get("inversion_args")
    if handlers is None or not isinstance(args, dict):
        return None
    bound = bound_write_values(intent, "create_todo")
    if bound.get("text") or bound.get("project_id"):
        return None
    if handlers._router_todo_items(intent, message):
        return None
    # Today's title with the due words left in (``consume_due=False`` asks for no due
    # decision): every word of the router's that the person typed.
    router_title = handlers._router_todo_text(intent, message, consume_due=False)
    if not router_title:
        return None
    llm_service = getattr(getattr(intent_service, "intent_classifier", None), "_llm", None)
    if llm_service is None:
        return None
    details = await read_todo_details(
        message, llm_service=llm_service, user_id=user_id, project=project_name
    )
    if details.error_class is not None:
        return None
    if not details.usable:
        return details
    one_key = handlers._due_under_one_key(args, message)
    due_lost = router_due_words_lost(handlers._router_due_phrase(one_key, message), details)
    title_lost = 0 if details.project_given else router_title_words_lost(router_title, details)
    if due_lost or title_lost:
        reason = REFUSED_ROUTER_DUE_WORDS if due_lost else REFUSED_ROUTER_TITLE_WORDS
        logger.info("todo_detail_read_refused", reason=reason, words_lost=due_lost or title_lost)
        return TodoDetails(
            project_given=details.project_given, refused_pieces=1, refused_reason=reason
        )
    return details


__all__ = (
    "READ_TIMEOUT_SECONDS",
    "REFUSED_ROUTER_DUE_WORDS",
    "REFUSED_ROUTER_TITLE_WORDS",
    "NOT_CALLED_OTHER_PROVIDER",
    "SERVED",
    "SERVED_PROVIDER",
    "ServedByOtherProvider",
    "TASK_TYPE",
    "TODO_DETAIL_SYSTEM_PROMPT",
    "TodoDetails",
    "build_prompt",
    "checked",
    "parse_reply",
    "read_for_create",
    "read_todo_details",
    "router_due_words_lost",
    "router_title_words_lost",
)
