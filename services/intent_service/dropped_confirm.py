"""The turn that drops a pending one-item write confirm says so (issue 2513).

Served on beta 1804c804d2 (2026-12-04): ``delete the todo call the florist`` armed
``Delete the todo "call the florist"? (yes/no)``; ``show my todos`` dropped the confirm
(a non-answer turn does not re-arm it, Arch's ruling the same day) and the floor's list
ended ``Still want to delete "call the florist"?``; the ``yes`` that answered it was
told nothing was waiting. Two replies in a row that contradict each other.

Arch's lever and CXO's words (mails 01M917RSZC and 01M9180NWT):

* On the turn that drops the confirm, and only that turn, a closing question in the
  reply that contains the dropped item's title is removed. It is keyed on a string
  code already holds (the stored ask), so there is no word list and no dependence on
  how the model phrases the question. Widening the offer seam's openers to "want to"
  was measured and rejected: 58 ordinary questions would have matched.
* The reply then ends with one true line, on every dropped one-item write confirm,
  whether or not a question was removed::

      I haven't deleted "call the florist".
      I haven't marked "call the florist" as done.

The op and the title are read back from the stored ask through the two functions that
render it, so the wording of the confirm and this module cannot drift apart. A confirm
over several items has no line here (CXO's words are for one item).
"""

from __future__ import annotations

from typing import Optional, Tuple

from services.intent_service.floor_write_ask import complete_confirm_question
from services.intent_service.reminder_copy import delete_confirm_question

_SLOT = "\x00"


def not_deleted_line(title: str) -> str:
    """CXO's words (2026-12-04), verbatim; the title as stored."""
    return f'I haven\'t deleted "{title}".'


def not_marked_done_line(title: str) -> str:
    """CXO's words (2026-12-04), verbatim; the title as stored."""
    return f'I haven\'t marked "{title}" as done.'


class DroppedConfirmNote(str):
    """The line for a dropped confirm. A ``str``, so it rides the reply's existing
    suffix rail unchanged; ``title`` tells :func:`finish_reply` which closing question
    to remove first."""

    title: str

    def __new__(cls, line: str, title: str) -> "DroppedConfirmNote":
        note = super().__new__(cls, line)
        note.title = title
        return note


def _frame(rendered: str) -> Tuple[str, str]:
    before, _, after = rendered.partition(_SLOT)
    return before, after


def _title_between(ask: str, before: str, after: str) -> Optional[str]:
    if ask.startswith(before) and ask.endswith(after) and len(ask) > len(before) + len(after):
        return ask[len(before) : len(ask) - len(after)]
    return None


def dropped_confirm_note(stored_ask: Optional[str]) -> Optional[DroppedConfirmNote]:
    """The note for a stored one-item confirm, or None when the ask is not one of the
    two one-item write confirms (a batch confirm, a consent check, anything else)."""
    ask = (stored_ask or "").strip()
    if not ask:
        return None
    title = _title_between(ask, *_frame(complete_confirm_question(_SLOT)))
    if title:
        return DroppedConfirmNote(not_marked_done_line(title), title)
    for noun in ("todo", "reminder"):
        title = _title_between(ask, *_frame(delete_confirm_question(_SLOT, noun)))
        if title:
            return DroppedConfirmNote(not_deleted_line(title), title)
    return None


def without_closing_question_naming(message: str, title: str) -> str:
    """``message`` without its LAST sentence when that sentence is a question that
    contains ``title`` (case-insensitively). Anything else is returned unchanged: a
    closing question about a different item stays, and so does a question that is not
    the closing sentence."""
    from services.intent_service.unarmed_offer import _CLOSING_QUOTES, _split_sentences

    text = message.rstrip()
    spans = [(s, e) for s, e in _split_sentences(text) if text[s:e].strip()]
    if not spans or not title.strip():
        return message
    start, end = spans[-1]
    last = text[start:end].strip().rstrip(_CLOSING_QUOTES + "*_ ").strip()
    if not last.endswith("?") or title.casefold() not in last.casefold():
        return message
    kept = text[:start].rstrip()
    return kept if kept else message


def finish_reply(message: str, suffix: Optional[str]) -> str:
    """Append the turn's suffix to a reply. For a dropped-confirm note, the closing
    question that names the dropped item goes first."""
    if not suffix:
        return message
    if isinstance(suffix, DroppedConfirmNote):
        message = without_closing_question_naming(message, suffix.title)
    return f"{message}\n\n{suffix}"
