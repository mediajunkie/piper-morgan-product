"""Issues 2835 and 2841: a write verb with no noun never reaches the conversation model.

Concept: docs/internal/architecture/current/intent-routing-stack.md

Served on beta (2026-12-25): ``clear buff the aurora`` was answered "cleared" by the
conversation model while the stored row was untouched, and ``delete <title>`` got a
different reply each time. The trace (issue 2835) named the path: the router answers
"clarify" for a write verb followed by a title and no noun, and the classifier's own
free-form action name then picks who replies. When that is the conversation model, a
model writes prose about a write that no handler ran (the ADR-080 break).

Arch's ruling (decisions.log, 2026-12-25 13:29): a guard where NO handler owns the
turn, which is the conversation-model entry (``ConversationalFloor.respond``) and the
generic unwired decline, and not on every router "clarify", so ``delete_item`` and
``delete_todo`` keep their handler replies. Shape: the first word is one of a closed
set of write verbs; the message names no domain noun; a fixed line of CXO's; no model;
no write.

What this module reads of the message: its first word, compared with a closed set, and
whether any word is in a closed set of nouns. Nothing is captured and no title is read;
the only substitution in the line is the verb, taken from the closed set (CXO, mail
01MAQH49K0HCQXTWZHA63JXVFS). No pattern is written here.
"""

from __future__ import annotations

import string
from typing import Optional

import structlog

logger = structlog.get_logger(__name__)

# CXO's line (mails 01MAQH49K0HCQXTWZHA63JXVFS, 01MAQH5KZW48RND6WKYE7XHGZA and
# 01MAQHWRS13PBHW792K9P2S6EZ). "I haven't changed anything" is true by construction: no
# model, no handler and no write run on this path. The to-do example only, until a
# reminder form is read on the router.
WRITE_VERB_NO_NOUN_LINE = (
    'I haven\'t changed anything. Say what to {verb}, like "{verb} the dentist to-do".'
)

# The closed verb set. ``remove`` is accepted by Arch but its example is not measured
# on the router yet, and CXO keeps a verb out of the line until it is; it joins after
# that read. ``complete`` stays out: it was routed in Web's served reads.
WRITE_VERBS = frozenset({"clear", "delete"})

# Things Piper holds, in the spellings a person types. A message that names one is not
# this guard's: it has a handler, a pick or a decline of its own, or today's behaviour.
# Wider is the safe side here, since a noun only ever stops the guard from answering.
DOMAIN_NOUNS = frozenset(
    {
        "to-do",
        "to-dos",
        "todo",
        "todos",
        "task",
        "tasks",
        "reminder",
        "reminders",
        "list",
        "lists",
        "item",
        "items",
        "project",
        "projects",
        "document",
        "documents",
        "doc",
        "docs",
        "file",
        "files",
        "conversation",
        "conversations",
        "chat",
        "chats",
        "issue",
        "issues",
        "milestone",
        "milestones",
        "account",
        "key",
        "keys",
        "event",
        "events",
        "meeting",
        "meetings",
        "note",
        "notes",
        "memory",
        "memories",
    }
)

# Punctuation stripped from a word's ends. The hyphen stays inside "to-do".
_EDGE = string.punctuation


def _words(message: Optional[str]) -> list:
    words = [w.strip(_EDGE) for w in (message or "").lower().split()]
    return [w for w in words if w]


def write_verb_without_noun(message: Optional[str]) -> Optional[str]:
    """The verb when the message opens with one of the closed write verbs, says
    something after it, and names no domain noun; else ``None``. A decision function:
    reads no routing state and never raises."""
    words = _words(message)
    if len(words) < 2 or words[0] not in WRITE_VERBS:
        return None
    if any(w in DOMAIN_NOUNS for w in words[1:]):
        return None
    return words[0]


def _router_answered_clarify() -> bool:
    """Did the live router answer "clarify" for this turn's message? A peek at the
    turn's own routing record, never a take. No record, a routed turn or any other
    outcome: False, and the guard stands down."""
    try:
        from services.intent_service.inversion_live import peek_live_route_provenance

        record = peek_live_route_provenance()
        return bool(
            record is not None and not record.routed_live and record.reason == "router_clarify"
        )
    except Exception as e:  # silent-ok: logged; the turn is answered as it would have been
        logger.warning("write_verb_guard_router_read_failed", error=type(e).__name__)
        return False


def write_verb_guard_line(message: Optional[str]) -> Optional[str]:
    """CXO's fixed line when this turn is the guard's, else ``None``.

    Both must hold: the router answered "clarify" for this turn (so it named no
    operation and no handler was dispatched on its word), and the message has the
    shape :func:`write_verb_without_noun` reads. Called only where no handler owns the
    turn. Never raises."""
    verb = write_verb_without_noun(message)
    if verb is None or not _router_answered_clarify():
        return None
    logger.info("write_verb_guard_answered", verb=verb)
    return WRITE_VERB_NO_NOUN_LINE.format(verb=verb)
