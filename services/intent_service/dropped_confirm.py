"""The turn that drops a pending one-item write confirm says so (issue 2513).

Served on beta 1804c804d2 (2026-12-04): ``delete the todo call the florist`` armed
``Delete the todo "call the florist"? (yes/no)``; ``show my todos`` dropped the confirm
(a non-answer turn does not re-arm it, Arch's ruling the same day) and the floor's list
ended ``Still want to delete "call the florist"?``; the ``yes`` that answered it was
told nothing was waiting. Two replies in a row that contradict each other.

Arch's lever and CXO's words (mails 01M917RSZC and 01M9180NWT):

* On the turn that drops the confirm, and only that turn, the reply's closing sentence
  is removed when it ends in a question mark, whatever it asks (see
  :func:`without_closing_question` for why the first form, keyed on the item's title,
  was not enough). The turn is identified by code, so there is no word list and no
  dependence on how the model phrases the question. Widening the offer seam's openers
  to "want to" was measured and rejected: 58 ordinary questions would have matched.
* The reply then ends with one true line, on every dropped one-item write confirm,
  whether or not a question was removed::

      I haven't deleted "call the florist".
      I haven't marked "call the florist" as done.

The op and the title are read back from the stored ask through the two functions that
render it, so the wording of the confirm and this module cannot drift apart.

CXO's two additions (mail 01M919A6WA, Arch approved 01M919S28M):

* A dropped BATCH confirm gets the plural, counted from the items the confirm was going
  to change (never the whole list)::

      I haven't deleted those 3.
      I haven't marked those 3 as done.

* When the reply is nothing but the question, the line replaces it. A question followed
  by "I haven't deleted ..." is two sentences that disagree on the page.

Anything that is not a one-item or batch todo or reminder write (a consent check, a
close-issue confirm, a repository question) gets no line.

Issue 2675 (CXO and Arch, 2026-12-13): when the turn that drops a one-item confirm arms
a new ask about something else, the reply opens with one line and the new ask still
ends it::

    I've set aside the earlier question about "urgent task".

    Delete the to-do "renew the domain"? (yes/no)

When the new ask is about the same item, nothing is added (the 2513 rule: the fresh
question is the reply's close and a line about the old one would be noise). A dropped
batch confirm followed by a new ask opens with CXO's line without a title (mails
01M9THPGW1 and 01M9TK4M64): ``I've set aside the earlier question about those to-dos.``
("those reminders" when the batch was reminders).
"""

from __future__ import annotations

from typing import Any, Dict, Optional, Sequence, Tuple

from services.intent_service.floor_write_ask import complete_confirm_question
from services.intent_service.reminder_copy import (
    conversation_noun,
    delete_confirm_question,
    markdown_literal,
    noun_plural,
    plain_text,
)

_SLOT = "\x00"


def not_deleted_line(title: str) -> str:
    """CXO's words (2026-12-04), verbatim; the title as stored."""
    return f'I haven\'t deleted "{markdown_literal(title)}".'


def not_marked_done_line(title: str) -> str:
    """CXO's words (2026-12-04), verbatim; the title as stored."""
    return f'I haven\'t marked "{markdown_literal(title)}" as done.'


def not_deleted_those_line(n: int) -> str:
    """CXO's words (2026-12-04), verbatim; the shape of the existing batch decline."""
    return f"I haven't deleted those {n}."


def not_marked_those_done_line(n: int) -> str:
    """CXO's words (2026-12-04), verbatim."""
    return f"I haven't marked those {n} as done."


def set_aside_line(title: str) -> str:
    """CXO's words (2026-12-13, issue 2675), verbatim; the title as stored."""
    return f'I\'ve set aside the earlier question about "{markdown_literal(title)}".'


def set_aside_batch_line(noun: str = "todo") -> str:
    """CXO's words (2026-12-14, mails 01M9THPGW1 and 01M9TK4M64), verbatim: a dropped
    BATCH confirm on a turn that armed a new ask. No title; "those to-dos", or "those
    reminders" when the dropped batch was reminders. Same placement as the one-item
    line."""
    return f"I've set aside the earlier question about those {noun_plural(noun)}."


class SetAsideNote(str):
    """The line for a dropped one-item confirm on a turn that armed a new ask about
    something else. A ``str`` whose type tells :func:`finish_reply` to put it BEFORE
    the reply, so the new ask stays the reply's close. Nothing is removed from the
    reply."""


def set_aside_note(
    dropped: "DroppedConfirmNote", armed_offer: Optional[Dict[str, Any]]
) -> Optional[SetAsideNote]:
    """The set-aside line for ``dropped`` given the ask this turn armed, or None when
    the new ask is a confirm about the same item or items. A dropped batch confirm gets
    CXO's line without a title."""
    titles = tuple(getattr(dropped, "titles", ()) or ())
    if not titles:
        return None
    new = dropped_confirm_note(armed_offer)
    if new is not None and tuple(new.titles) == titles:
        return None
    if len(titles) > 1:
        return SetAsideNote(set_aside_batch_line(getattr(dropped, "noun", "todo")))
    return SetAsideNote(set_aside_line(titles[0]))


class DroppedConfirmNote(str):
    """The line for a dropped confirm. A ``str``, so it rides the reply's existing
    suffix rail unchanged; its type tells :func:`finish_reply` to remove the reply's
    closing question first. ``titles`` holds what the confirm was going to change;
    ``noun`` is the kind its question named ("todo" or "reminder")."""

    titles: Tuple[str, ...]
    noun: str

    def __new__(cls, line: str, titles: Sequence[str], noun: str = "todo") -> "DroppedConfirmNote":
        note = super().__new__(cls, line)
        note.titles = tuple(t for t in titles if t and t.strip())
        note.noun = noun
        return note


def _frame(rendered: str) -> Tuple[str, str]:
    before, _, after = rendered.partition(_SLOT)
    return before, after


def _title_between(ask: str, before: str, after: str) -> Optional[str]:
    if ask.startswith(before) and ask.endswith(after) and len(ask) > len(before) + len(after):
        # Issue 2896: the stored ask is as the page shows it. The title sliced out of
        # it is handed on as the person typed it; the line that names it escapes once.
        return plain_text(ask[len(before) : len(ask) - len(after)])
    return None


def note_from_ask(stored_ask: Optional[str]) -> Optional[DroppedConfirmNote]:
    """The note for a stored ONE-ITEM confirm, read back from its wording, or None when
    the ask is not one of the two one-item write confirms."""
    ask = (stored_ask or "").strip()
    if not ask:
        return None
    title = _title_between(ask, *_frame(complete_confirm_question(_SLOT)))
    if title:
        return DroppedConfirmNote(not_marked_done_line(title), [title])
    for noun in ("todo", "reminder"):
        title = _title_between(ask, *_frame(delete_confirm_question(_SLOT, noun)))
        if title:
            return DroppedConfirmNote(not_deleted_line(title), [title])
    return None


def _batch_texts(pending_action: Dict[str, Any]) -> Tuple[Optional[str], Tuple[str, ...]]:
    """(op, the titles the batch confirm was going to change) for the two router-armed
    batch kinds, from the bound intent's own context; (None, ()) for anything else."""
    from services.intent_service.todo_handlers import (
        BATCH_COMPLETE_TEXTS_KEY,
        BATCH_DELETE_TEXTS_KEY,
    )

    keys = {
        "todo_batch_complete": ("complete", BATCH_COMPLETE_TEXTS_KEY),
        "todo_batch_delete": ("delete", BATCH_DELETE_TEXTS_KEY),
    }
    found = keys.get(str(pending_action.get("kind")))
    if found is None:
        return None, ()
    op, key = found
    context = getattr(pending_action.get("intent"), "context", None) or {}
    texts = context.get(key) or ()
    return op, tuple(str(t) for t in texts if str(t).strip())


def dropped_confirm_note(pending_offer: Optional[Dict[str, Any]]) -> Optional[DroppedConfirmNote]:
    """The note for the pending offer a turn is dropping, or None.

    The two router-armed batch kinds carry the titles they were going to change: one
    title gives the one-item line, several give the plural with their count. Every
    other arm site of a one-item todo or reminder confirm is recognised by its stored
    ask (:func:`note_from_ask`). Anything else gets no line."""
    offer = pending_offer or {}
    op, texts = _batch_texts(offer.get("pending_action") or {})
    if op is not None and len(texts) == 1:
        line = not_deleted_line(texts[0]) if op == "delete" else not_marked_done_line(texts[0])
        return DroppedConfirmNote(line, texts)
    if op is not None and len(texts) > 1:
        n = len(texts)
        line = not_deleted_those_line(n) if op == "delete" else not_marked_those_done_line(n)
        # The kind is read from the batch question's own words (it names its noun).
        return DroppedConfirmNote(line, texts, conversation_noun(offer.get("question"), None))
    return note_from_ask(offer.get("question"))


def live_turn_suffix(
    offer_service: Any, suffix: Optional[str], session_id: Optional[str], user_id: Optional[str]
) -> Optional[str]:
    """What a turn's suffix becomes once the turn's own arming is known.

    Issue 2513: a dropped-confirm line is said only when the turn ends with nothing
    armed. If this turn armed a new ask about the same item (the person asked for the
    same write again), that ask is the reply's close, and "I haven't deleted X" before a
    fresh "Delete X? (yes/no)" would be noise; removing a closing question that names
    the item would also take the new confirm itself. Issue 2675: when the new ask is
    about a different item, the set-aside line is returned in its place (it goes before
    the reply). Any other suffix is returned as it came."""
    if not isinstance(suffix, DroppedConfirmNote) or not session_id:
        return suffix
    try:
        armed = offer_service.peek_pending_offer(session_id, user_id=user_id)
    except Exception:  # silent-ok: a failed peek keeps the line, which is true
        armed = None
    if not armed:
        return suffix
    return set_aside_note(suffix, armed)


def with_set_aside_line(result: Any, note: Optional[str]) -> Any:
    """Issue 2675: a rail result that armed its own ask (the #1190 confirm gate's
    question) is returned without the soft-offer step, so the suffix rail never reaches
    it. ``note`` is the turn's live suffix: when it is a set-aside note, the reply opens
    with it. Nothing else is added on that path; the 2513 line is for turns that armed
    nothing, and those take the other branch."""
    from dataclasses import replace

    if not isinstance(note, SetAsideNote) or not getattr(result, "message", None):
        return result
    return replace(result, message=finish_reply(result.message, note))


def without_closing_question(message: str) -> str:
    """``message`` without its LAST sentence when that sentence ends in ``?``.

    Arch's ruling of 2026-12-04 (mail 01M91FJH1C), after the first form of this rule was
    served: it removed a closing question only when the question contained the dropped
    item's title, and on beta 9d06e0f654 the model closed with "Still want to delete
    that last one?", which names nothing. The model can point at the item any way it
    likes, so nothing here reads what the question says. On the one turn that dropped a
    write confirm the reply's closing question goes, whatever it asks: it would sit
    right above "I haven't deleted ...", as a contradiction or as noise. An unrelated
    closing offer on that turn goes too; that cost is accepted.

    A question that is not the last sentence stays. A reply with no closing question is
    returned unchanged. A bracketed last paragraph that ends in a statement stays. A reply that is nothing but the question comes back empty, and
    :func:`finish_reply` then says the line alone."""
    from services.intent_service.unarmed_offer import _CLOSING_QUOTES, _split_sentences

    text = message.rstrip()
    # A last paragraph in brackets that ends in a question goes WHOLE (Arch and CXO,
    # 2026-12-04, issue 2521). Served on beta f832e61f51: "(I see 5 here — the earlier
    # view showed 7, so it looks like a couple may have shifted since then. Want me to
    # go ahead and delete "X" as we discussed?)". The question ended "?)" and so was
    # not seen; and the aside around it held a claim the model made up. Removing only
    # the question would have left that claim beside the true line. Bounded: the last
    # paragraph only, only when it opens with a bracket and ends in a question mark and
    # a closing bracket. Nothing reads what it says.
    head, _blank, last_paragraph = text.rpartition("\n\n")
    bare = last_paragraph.strip().strip("*_ ")
    if bare.startswith("(") and bare.rstrip(_CLOSING_QUOTES + "*_ ").endswith("?)"):
        return head.rstrip()
    spans = [(s, e) for s, e in _split_sentences(text) if text[s:e].strip()]
    if not spans:
        return message
    start, end = spans[-1]
    last = text[start:end].strip().rstrip(_CLOSING_QUOTES + "*_ ").strip()
    if not last.endswith("?"):
        return message
    return text[:start].rstrip()


def finish_reply(message: str, suffix: Optional[str]) -> str:
    """Append the turn's suffix to a reply. For a dropped-confirm note, the reply's
    closing question goes first; if that was the whole reply, the line replaces it. A
    set-aside note (issue 2675) goes before the reply instead."""
    if not suffix:
        return message
    if isinstance(suffix, SetAsideNote):
        # Issue 2675: the line opens the reply and the new ask closes it.
        return f"{suffix}\n\n{message}" if message.strip() else str(suffix)
    if isinstance(suffix, DroppedConfirmNote):
        # The reply's own trailing blank lines go too: served on beta 92a075f889 the list
        # was followed by three blank lines and then the line, because a reply that
        # ended in newlines (its question already gone) was appended to as it stood.
        message = without_closing_question(message).rstrip()
        if not message:
            return str(suffix)
    return f"{message}\n\n{suffix}"
