"""#1987 (half 2) — the which-todo ask lists the candidates and ARMS the pick.

CXO's addition on #1987 (Web's alpha run, 651756d520, 2026-10-12): after two
reminders were just set, `delete a reminder` was answered "Which todo should
I remove? Try: 'delete todo [number]'" — the generic prompt. The user has
to leave the chat and find numbers. CXO's bar: when the candidates are known
and few, list them (numbered, with titles) in the question itself.

Arch's condition (the #2000 unarmed-ask census row on
``TodoIntentHandlers.handle_delete_todo``): the numbered pick must ARM via
the #846 pending-offer store, not ride ``last_numbered_list`` alone — the
answer turn ("2", "the first one", "water the plants") binds against the
list the question named (#1665: the rendered candidates ride the record),
never a fresh classification.

The shape is the #1906 pick-target carrier's, with one difference: a
reminder-clear pick re-enters the clear flow's own act path, whereas this
pick re-enters the #1666 title-bound DESTRUCTIVE confirm — delete ALWAYS
confirms (Arch's ruling carried from #1666), so the bound pick arms CXO's
D1 'Delete the reminder "X"? (yes/no)' (issue 2046: the one form on every
leg; "to-do" only when the user said it) with the row bound BY ID into the intent
(``destructive_confirm._armed_todo_delete``), and the confirmed yes deletes
exactly that row through the unchanged #1666 path. Two short questions, each
armed, rather than one unarmed prompt that sends the user to another page.

Binding is the SHARED #1906 binder (``reminder_clear._resolve_pick_target``:
ordinal / unambiguous status word / name match) — not reimplemented, and no
new extraction regex (the #1595 ratchet is untouched; the only text reads
here are word-set checks).

#2219 row 3 (Arch 11-06 10:16 and 10:48): the same record, with ``verb``
"complete", is the pick a floor-category complete asks over the shown list
(``arm_complete_pick``). Its bound answer completes the line at once (a
reversible write on an explicit answer, Gap B), or asks one, or all, for a
grouped line; it never arms the delete confirm and never takes the delete cap.

Candidates: the user's active rows, scoped to reminders (rows carrying a
``reminder_date``) when the ask says "reminder(s)", due-soonest first; at
most ``MAX_LISTED`` are shown and bound (the question names exactly what the
pick can choose from; a longer list says how many more there are and how to
see them). No candidates → an honest "nothing to delete" line, nothing armed
(not a question, so not an unarmed ask).
"""

from __future__ import annotations

from datetime import date, tzinfo
from typing import Any, Dict, List, Optional, Sequence, Tuple
from uuid import UUID

import structlog

from services.domain.models import Intent
from services.intent_service.released_question import note_read_claimed, note_released
from services.shared_types import IntentCategory

logger = structlog.get_logger(__name__)


def _word(noun: str) -> str:
    """The word a person reads for a noun KEY ("todo" reads "to-do"; issue 2655)."""
    from services.intent_service.reminder_copy import noun_word

    return noun_word(noun)


def _words(noun: str) -> str:
    """The plural a person reads for a noun KEY ("todo" reads "to-dos"; issue 2655)."""
    from services.intent_service.reminder_copy import noun_plural

    return noun_plural(noun)


# The #846 record kind (handled kind-specifically at the pop seam, before
# generic accept/decline — the same sanctioned seam the #1605/#1906 turns use).
DELETE_PICK_KIND = "delete_todo_pick_question"
# The registered offer-only workflow (action_triggered=False): the generic
# seam's ACCEPT path lands a bare "yes" here, which re-asks and re-arms.
CLARIFY_DELETE_PICK_WORKFLOW = "clarify_delete_todo_pick"
# The intent_data flag the ARM turn stamps so ``_apply_soft_offer`` never
# clobbers the one-slot store with a soft workflow offer (the #1648 belt).
PICK_PENDING_FLAG = "delete_todo_pick_pending"
# #2219 row 3: the pick's verb. Delete binds to the #1666 confirm; complete
# (reversible) binds to the completion itself, an explicit answer (Gap B).
VERB_DELETE = "delete"
VERB_COMPLETE = "complete"
# #2318 (CXO 11-07 12:47, option (a); Arch 12:43): a clear pick binds the LINE only;
# the verb stays with clear's own verb question, armed on the bound line.
VERB_CLEAR = "clear"
# CXO 11-06 11:28: a complete pick answered with several numbers.
COMPLETE_ONE_AT_A_TIME_QUESTION = (
    "I can take one number at a time here. Which one should I complete?"
)
# "Few" — CXO's word. Above this the question still lists this many (bound)
# and says how many more there are.
MAX_LISTED = 5

_REMINDER_WORDS = frozenset({"reminder", "reminders"})
# The pre-classifier's pleasantry-only claims (its own GREETING / THANKS
# pattern sets; nothing re-declared here) that an armed pick survives, and
# the one-line acknowledgement each gets before the open question (with its
# numbered list) is repeated. CXO's copy (2026-10-13 09:50 ruling, which
# superseded the 09:40 "nothing has been deleted yet" prefix): the plain
# ack — "You're welcome." matches the canned thanks constant, so there is
# one string, not two — and the numbered question directly under it already
# says nothing is done. FAREWELL RELEASES (CXO, both rulings): the user is
# leaving, not answering — the pick drops via the pop and the canned
# "Goodbye for now." serves unchanged.
_PLEASANTRY_ACTIONS = frozenset({"greeting", "thanks"})
_PLEASANTRY_ACK = {
    "thanks": "You're welcome.",
    "greeting": "Hi!",
}


# Issue 2019: answers that point at EVERY shown candidate. A word-set check
# (the _mentions_reminder idiom), not a message-parsing regex.
_ALL_CANDIDATE_WORDS = frozenset({"both", "all", "every", "everything"})


def _multi_pick_indices(
    text: str,
    texts: List[str],
    due_iso: List[Optional[str]],
    labels: Optional[List[int]] = None,
    noun: Optional[str] = None,
    user_today: Optional[date] = None,
    user_zone: Optional[tzinfo] = None,
) -> List[int]:
    """The shown positions an answer names when it names MORE than one
    ("1 and 2", "the first and the last", "both"), in shown order; [] when it
    names one or none (the single-bind path below is unchanged).

    Reuses the shared binder's own ordinal reader one word at a time (no new
    pattern). A quantifier ("both", "all of them") counts only when the
    whole-answer binder does not bind a single candidate, so a title that
    happens to contain "all" still binds by name. With ``labels`` (#2219 Gap A
    follow-up) each word is read the labelled way (``_label_bind``): a number
    names a label, an ordinal word a position."""
    from services.intent_service.reminder_clear import _ordinal_index, _resolve_pick_target

    n = len(texts)
    words = [w.strip(".,!?;:'\"()").lower() for w in (text or "").split()]
    picked: List[int] = []
    for word in words:
        if labels:
            status, found = _label_bind(word, labels) if word else ("unread", None)
            idx = found if status == "bound" else None
        else:
            idx = _ordinal_index(word, n) if word else None
        if idx is not None and idx not in picked:
            picked.append(idx)
    if len(picked) > 1:
        return sorted(picked)
    if n > 1 and set(words) & _ALL_CANDIDATE_WORDS:
        # Issue 2722: today and zone come from the async answer turn, as arguments.
        status, _ = _resolve_pick_target(text, texts, due_iso, noun, user_today, user_zone)
        if status != "bound":
            return list(range(n))
    return []


def _valid_labels(raw: Any, n: int) -> Optional[List[int]]:
    """The record's shown-list labels, or ``None`` (the 1..k pick) when absent or
    not one distinct int per candidate."""
    if not raw or len(raw) != n:
        return None
    try:
        labels = [int(x) for x in raw]
    except (TypeError, ValueError):
        return None
    return labels if len(set(labels)) == len(labels) else None


def _ordinal_word(number: int) -> str:
    """The ordinal word for a number, from the shared binder's own table."""
    from services.intent_service.reminder_clear import _ORDINAL_WORDS

    return next((w for w, i in _ORDINAL_WORDS.items() if i + 1 == number), str(number))


def _collision_question(number: int) -> str:
    """CXO 11-06 18:47, verbatim: an ordinal word whose number is another
    candidate's label is asked about, never bound."""
    return (
        f"Do you mean the line numbered {number}, or the {_ordinal_word(number)} one in "
        "this list? Say the number shown next to it, or the name."
    )


def _label_bind(text: str, labels: List[int]) -> Tuple[str, Optional[int]]:
    """#2219 Gap A follow-up (CXO 11-06 18:47; Arch 18:45): read an answer to a
    LABELLED pick. Returns ``("bound", idx)``; ``("collision", n)`` when an ordinal
    word's number n is the label of a DIFFERENT candidate; ``("not_a_label", None)``
    for a number no candidate carries; ``("unread", None)`` when the answer holds
    neither (names bind by the shared binder as before).

    Words are read only by the shared ``_ordinal_index``: over the answer with its
    digits set aside it finds an ordinal WORD (by position); over the whole answer
    it finds a NUMBER, looked up among the labels. "last" names no number (its
    index moves with the list's length), so it never collides."""
    from services.intent_service.reminder_clear import _ordinal_index

    n = len(labels)
    raw = text or ""
    words_only = "".join(c for c in raw if not c.isdigit())
    word_idx = _ordinal_index(words_only, n)
    if word_idx is not None:
        if _ordinal_index(words_only, n + 1) == word_idx:  # a numbered word, not "last"
            word_number = word_idx + 1
            if word_number in labels and labels.index(word_number) != word_idx:
                return "collision", word_number
        return "bound", word_idx
    if any(c.isdigit() for c in raw):
        idx = _ordinal_index(raw, max(labels))
        number = idx + 1 if idx is not None else None
        # Issue 2758: a number two candidates carry names neither of them.
        if number is not None and labels.count(number) == 1:
            return "bound", labels.index(number)
        return "not_a_label", None
    return "unread", None


# Issue 2758, CXO 12-21 verbatim (mail 01MACTNFM6SEAF02MTAG63ER10): the re-ask for a
# number given to a pick whose lines did not carry one number each. The number is
# not echoed.
REJECTED_LABELS_REASK = (
    "I'm not sure which one you mean by that number. Say the name, or 'never mind' to "
    "leave them alone."
)


def _position_reading(text: str, n: int) -> bool:
    """Issue 2758: whether an answer holds a number or an ordinal word, the two
    readings that would bind a candidate by its position. Read only by the shared
    ``_ordinal_index``; no new pattern."""
    from services.intent_service.reminder_clear import _ordinal_index

    raw = text or ""
    return any(c.isdigit() for c in raw) or _ordinal_index(raw, max(n, 1)) is not None


def _whole_title_hit(text: str, texts: List[str]) -> Optional[int]:
    """#2316 (Arch 11-06 21:54; CXO 21:51): the one candidate whose WHOLE title is
    in the answer — the shared binder's exact-containment form (``_name_index``'s
    first test), never its word-coverage fallback. ``None`` for none or several."""
    lower = (text or "").lower()
    hits = [i for i, t in enumerate(texts) if (t or "").strip() and (t or "").lower() in lower]
    return hits[0] if len(hits) == 1 else None


def _name_reading_conflict(text: str, texts: List[str], bound_idx: Optional[int]) -> Optional[int]:
    """#2316 (Arch 11-06 21:31, narrowed 21:54): the candidate whose whole title is
    in the answer, when that one differs from ``bound_idx`` (the position, label or
    status reading). ``None`` when they agree or no single whole title is in the
    answer (a bare "3"; "the last one" over a pick holding "last call")."""
    idx = _whole_title_hit(text, texts)
    return idx if idx is not None and idx != bound_idx else None


def numbered_pick_lines(numbers: Sequence[int], bodies: Sequence[str]) -> Tuple[List[str], str]:
    """Issue 2736 (CXO's form, mail 01MAA80FFE0QYCSKPVZZCG2SEM; Arch's placement,
    01MAA7K2GGZVYEW92NCDNW3GZV): the pick's lines and the separator between them, so the
    number the person SEES is the label the binder reads, on every surface.

    A reply is rendered as Markdown. Lines written ``1.`` then ``3.`` are an ordered list,
    which a renderer numbers from its first item and counts up: the page showed 1 and 2
    while the binder read 3. So:

    - Numbers that are exactly 1..n: ``1. title`` lines, one newline apart, as always.
      The renderer's own numbering equals them.
    - Any other numbers (a gap, or a start past 1): ``(3) title``, a blank line apart.
      ``(3)`` is not a list marker in Markdown and reads the same in Slack; the blank
      line makes each a paragraph, so a renderer does not join them into one.
    """
    numbers = list(numbers)
    if numbers == list(range(1, len(numbers) + 1)):
        return [f"{n}. {body}" for n, body in zip(numbers, bodies)], "\n"
    return [f"({n}) {body}" for n, body in zip(numbers, bodies)], "\n\n"


def _reading_conflict_question(
    positions: List[int], labels: Optional[List[int]], display: List[str], n: int
) -> str:
    """CXO 11-06 21:32, verbatim: the two lines the answer could mean, in pick
    order, each with the number the person saw (its label, or its 1..k position)
    and its line as the pick shows it."""
    numbers = list(labels) if labels else list(range(1, n + 1))
    lines, sep = numbered_pick_lines(
        [numbers[i] for i in positions], [display[i] for i in positions]
    )
    # Issue 2736: with kept numbers the lines are paragraphs, so the words around
    # them stand a blank line off too; with 1..k the reply is byte for byte as before.
    return (
        "That could mean two different to-dos:"
        + sep
        + sep.join(lines)
        + sep
        + "Which one? Say the number shown next to it, or 'never mind' to leave them alone."
    )


def _mentions_reminder(message: str) -> bool:
    words = {w.strip(".,!?;:'\"").lower() for w in (message or "").split()}
    return bool(words & _REMINDER_WORDS)


# #2294 (Arch 11-06 08:06): a legacy ``delete_item`` emission reaches the delete path
# only when Piper just showed a numbered list; with none, this ask, and nothing is
# deleted. CXO's words (11-06 08:18); a statement, not a question, since nothing is
# armed to bind an answer (the #1730 unarmed-ask ratchet).
DELETE_ITEM_NO_LIST_ASK = (
    "I'm not sure which one you mean, because I haven't shown you a list to count "
    "from. Nothing was deleted. Tell me the name of the to-do or reminder you want "
    "to delete."
)


# #2321 (Arch 11-07 14:41, option (d); CXO 14:44, words): with no recorded list,
# ``delete_item`` keeps the 08:06 rule (no presumption of todos) but ASKS a closed
# choice of kind instead of ending on an instruction, so no answer reaches the floor.
DELETE_ITEM_NO_LIST_LEAD = (
    "I'm not sure which one you mean, because I haven't shown you a list to count "
    "from. Nothing was deleted."
)
KIND_CHOICE_QUESTION = (
    "Do you want to see your to-dos or your reminders? Say which, or 'never mind' to "
    "leave them alone."
)
KIND_CHOICE_SHORT_QUESTION = "To-dos or reminders? Say which, or 'never mind' to leave them alone."
KIND_CHOICE_DECLINE = "Okay — nothing has been deleted."


def arm_delete_kind_choice(
    message: str,
    session_id: Optional[str],
    principal: Optional[str],
    offer_service: Any,
    reasked: bool = False,
) -> Optional[str]:
    """#2321 (d): arm the todos-or-reminders choice on the delete pick's own record
    (``kind_choice``), so the answer reaches :func:`handle_delete_todo_pick_turn`.
    The kinds offered come from code. ``None`` when nothing could pop an answer: the
    caller keeps the 08:06 statement, which asks nothing."""
    if not session_id or offer_service is None:
        return None
    question = (
        KIND_CHOICE_SHORT_QUESTION
        if reasked
        else f"{DELETE_ITEM_NO_LIST_LEAD}\n\n{KIND_CHOICE_QUESTION}"
    )
    record = _pick_offer(
        principal, "todo", [], [], [], message, question, reasked=reasked, verb=VERB_DELETE
    )
    record["pending_action"]["kind_choice"] = True
    record["decline_message"] = KIND_CHOICE_DECLINE
    offer_service.set_pending_offer(session_id, record, user_id=principal)
    logger.info("delete_kind_choice_armed", session_id=session_id, reasked=reasked)
    return question


async def _kind_choice_turn(
    payload: Dict[str, Any],
    text: str,
    session_id: Optional[str],
    user_id: Optional[str],
    intent_service: Any,
) -> Dict[str, Any]:
    """#2321 (d): the answer to the kind choice. A named kind (the existing noun
    detection, ``reminder_copy.said_noun``) gets that kind's #2046 no-list reply
    with the armed delete question; anything else gets the short question once,
    then the decline. Nothing is written."""
    from services.intent_service.chat_helpers import _coerce_todo_principal
    from services.intent_service.reminder_copy import said_noun

    data: Dict[str, Any] = {"category": "execution", "action": CLARIFY_DELETE_PICK_WORKFLOW}
    original_message = payload.get("original_message") or ""
    offer_service = getattr(intent_service, "workflow_offer_service", None)
    kind = said_noun(text)
    if kind:
        handlers = intent_service.todo_handlers
        try:
            todos = await handlers.todo_service.list_todos(
                user_id=_coerce_todo_principal(user_id), include_completed=False
            )
        except (
            Exception
        ) as e:  # silent-ok: logged; the #2151 rule — a failed read says so, never "none"
            logger.warning("delete_kind_choice_list_failed", error=str(e), session_id=session_id)
            scope = "reminders" if kind == "reminder" else "todos"
            return {
                "message": (
                    f"I had trouble loading your {scope} just now, so I haven't touched "
                    "anything. You can try again in a moment."
                ),
                "intent_data": data,
            }
        reply, armed = handlers._no_list_ordinal_pick(
            list(todos or []),
            kind,
            "delete",
            "",
            original_message,
            session_id,
            user_id,
            offer_service,
        )
        logger.info("delete_kind_choice_bound", session_id=session_id, kind=kind)
        return {
            "message": reply,
            "intent_data": {**data, **({PICK_PENDING_FLAG: True} if armed else {})},
            "requires_clarification": armed,
        }
    if payload.get("pick_reasked"):
        logger.info("delete_kind_choice_release_after_reask", session_id=session_id)
        return {"message": KIND_CHOICE_DECLINE, "intent_data": data}
    question = arm_delete_kind_choice(
        original_message, session_id, user_id, offer_service, reasked=True
    )
    if question is None:
        return {"message": KIND_CHOICE_DECLINE, "intent_data": data}
    return {
        "message": question,
        "intent_data": {**data, PICK_PENDING_FLAG: True},
        "requires_clarification": True,
    }


def _last_list_kind(session_id: Optional[str], user_id: Any) -> Optional[str]:
    """The kind of the last numbered list this session showed, or None."""
    shown = last_numbered_list(session_id, user_id)
    return shown.kind if shown is not None else None


def last_numbered_list(session_id: Optional[str], user_id: Any) -> Any:
    """``ConversationContext.last_numbered_list`` for the session; None on any miss."""
    if not session_id:
        return None
    try:
        from services.intent_service.conversation_context import get_or_create_context

        return get_or_create_context(session_id, user_id=user_id).last_numbered_list
    except Exception as e:  # silent-ok: logged; read as "no list shown" (the honest ask)
        logger.warning("delete_pick_list_recall_failed", error=str(e), session_id=session_id)
        return None


def _shown_lines(shown: Any, todos: List[Any]) -> List[List[Any]]:
    """The open copies of each line of the last numbered todo LIST shown (#2219
    Gap A records ``groups`` only for "show my todos"), in shown order; a line
    with no open copy left is dropped. ``[]`` when no such list was shown."""
    groups = getattr(shown, "groups", None) or []
    if not groups:
        return []
    by_id = {str(t.id): t for t in todos or []}
    lines = [[by_id[str(i)] for i in group if str(i) in by_id] for group in groups]
    return [line for line in lines if line]


def _due_tag_of_iso(due_iso: Optional[str]) -> str:
    """Issue 2794: a pick line's due words from the date the pick stored (``_due_iso``),
    in the list's own form (``due_tag``); nothing for no date or an unreadable one."""
    from datetime import datetime
    from types import SimpleNamespace

    from services.consciousness.todo_consciousness import due_tag

    if not due_iso:
        return ""
    try:
        return due_tag(SimpleNamespace(due_date=datetime.fromisoformat(str(due_iso))))
    except ValueError:
        return ""


def _line_display(line: List[Any]) -> str:
    """A pick line as the list showed it (CXO 11-06): the count and the chip.
    Issue 2794 (CXO row 4): and its due date, after the title, as the list says it."""
    from services.consciousness.todo_consciousness import due_tag

    first = line[0]
    text = first.text + due_tag(first) + (f" (×{len(line)})" if len(line) > 1 else "")
    if getattr(first, "priority", None) == "urgent":
        text += " (urgent)"
    elif getattr(first, "priority", None) == "high":
        text += " (high)"
    return text


def _candidates(todos: List[Any], noun: str) -> List[Any]:
    """Reminders (rows with a reminder_date), due-soonest first, when the
    ask said "reminder"; otherwise every active row in list order."""
    if noun != "reminder":
        return list(todos)
    from services.utils.datetime_utils import ensure_utc

    rows = [t for t in todos if getattr(t, "reminder_date", None) is not None]
    return sorted(rows, key=lambda t: ensure_utc(t.reminder_date))


# Issue 2729 (CXO's words, 01MA9XX0CT7H4YG8NVXGAQJTAG): the head line of the pick
# re-armed over only the overdue rows after "the overdue one" named several.
OVERDUE_SUBSET_PICK_HEAD = "More than one of these is overdue:"


def hidden_rows_paragraph(hidden: int) -> str:
    """Issue 2744 (CXO): "…and N more." as its own paragraph after a pick's capped
    rows (issue 2739's form); empty when nothing is hidden."""
    from services.intent_service.reminder_copy import overflow_line

    return "\n" + overflow_line(hidden) if hidden > 0 else ""


def same_title_tail(titles: Any) -> Optional[str]:
    """Issue 2794 (CXO 2026-12-24, 01MAMTR5S9): when every line in a pick has the same
    title, the name cannot answer it, so the tail offers the number only (2735's
    words). None otherwise: the pick's ordinary tail stands."""
    from services.intent_service.overdue_copy_narrowing import NUMBER_ONLY_TAIL

    titles = list(titles or [])
    return NUMBER_ONLY_TAIL if len(titles) > 1 and len(set(titles)) == 1 else None


def render_pick_question(
    noun: str,
    texts: List[str],
    more: int = 0,
    reasked: bool = False,
    verb: str = VERB_DELETE,
    labels: Optional[List[int]] = None,
    none_overdue: bool = False,
    overdue_subset: bool = False,
    tail: Optional[str] = None,
    hidden: int = 0,
) -> str:
    """The armed ask: the candidates numbered with their titles, then how to
    answer — and the #1920 exit ("never mind") so the user learns they can
    bail before failing once. ``verb`` is "complete" for #2219 row 3's pick
    (CXO: "Which todo should I complete?"). ``labels`` (#2219 Gap A follow-up,
    CXO 11-06 18:32): each line keeps the number the person saw on the list,
    in place of 1..k. ``overdue_subset`` (issue 2729): the pick re-armed over only the
    overdue rows, headed :data:`OVERDUE_SUBSET_PICK_HEAD`, same rows and tail. ``hidden``
    (issue 2744): rows the pick was capped past, said as :func:`hidden_rows_paragraph`."""
    if overdue_subset:
        head = OVERDUE_SUBSET_PICK_HEAD
    elif reasked and none_overdue:
        # Issue 2723 (CXO): "the overdue one" was understood; none of these is.
        head = "None of these is overdue."
    elif reasked:
        head = f"Still not sure which {_word(noun)} you mean — you have:"
    else:
        head = f"Which {_word(noun)} should I {verb}?"
    numbers = list(labels) if labels else list(range(1, len(texts) + 1))
    items, sep = numbered_pick_lines(numbers, texts)  # issue 2736: kept numbers stay visible
    # ``tail`` (issue 2735, CXO): a pick over copies of one title offers the number only.
    tail = tail or "Say the number or the name, or 'never mind' to leave them alone."
    if more:
        tail = f"(+{more} more — say 'show my to-dos' for the full list.) " + tail
    # #2002: the chat page renders replies as Markdown (marked). A line that
    # follows a list item with no blank line is a lazy continuation of that
    # item, so the tail used to render INSIDE the last <li>. The blank line
    # makes it its own paragraph after the list.
    return head + sep + sep.join(items) + hidden_rows_paragraph(hidden) + "\n\n" + tail


def _decline_message(noun: str, verb: str) -> str:
    if verb in (VERB_COMPLETE, VERB_CLEAR):
        return f"Okay — I haven't touched your {_words(noun)}. Nothing has been changed."
    return f"Okay — I haven't touched your {_words(noun)}. Nothing has been deleted."


def _pick_offer(
    principal: Optional[str],
    noun: str,
    ids: List[str],
    texts: List[str],
    due_iso: List[Optional[str]],
    original_message: str,
    question: str,
    reasked: bool = False,
    copies: Optional[List[int]] = None,
    display: Optional[List[str]] = None,
    verb: str = VERB_DELETE,
    line_ids: Optional[List[List[str]]] = None,
    labels: Optional[List[int]] = None,
    overdue_subset: bool = False,
    due_words: Optional[List[str]] = None,
    hidden: int = 0,
) -> Dict[str, Any]:
    """The #846 record: the rendered candidates bound at ARM time (ids +
    texts in the order shown, #1665) plus each one's due timestamp so "the
    overdue one" binds offline on the answer turn (the #1906 idiom).
    #2219 row 3: ``verb`` "complete" binds the answer to a completion, and
    ``line_ids`` holds every copy of each shown line (a grouped line asks
    one, or all). ``labels`` (#2219 Gap A follow-up): the shown-list number of
    each candidate, bound at ask time; ``None`` for the 1..k pick. ``overdue_subset``
    (issue 2729) marks a pick re-armed over only the overdue rows, so "the overdue
    one" there takes the ordinary re-ask instead of re-arming the subset again."""
    record: Dict[str, Any] = {
        "workflow_type": CLARIFY_DELETE_PICK_WORKFLOW,
        "question": question,
        "pending_action": {
            "kind": DELETE_PICK_KIND,
            "action": CLARIFY_DELETE_PICK_WORKFLOW,
            "user_id": principal,
            "noun": noun,
            "pick_ids": list(ids),
            "pick_texts": list(texts),
            "pick_due": list(due_iso),
            "original_message": original_message,
            "pick_reasked": reasked,
            "summary": f"pick which {_word(noun)} to {verb}",
            # #2219 interim (c): the shown list's copy counts and its lines as shown.
            "pick_copies": list(copies) if copies else None,
            "pick_display": list(display) if display else None,
            "verb": verb,
            "pick_line_ids": [list(line) for line in line_ids] if line_ids else None,
            "pick_labels": list(labels) if labels else None,
            # Issue 2744: rows the capped pick did not show; a re-ask says the count again.
            "pick_hidden": int(hidden) if hidden and hidden > 0 else None,
        },
        "decline_message": _decline_message(noun, verb),
    }
    if overdue_subset:
        record["pending_action"]["pick_overdue_subset"] = True
    if due_words:
        # Issue 2735: a pick over the copies of one title. Each candidate's date words
        # stay on the record through every re-arm, so a re-ask keeps the number-only
        # tail and the copy picked after it still gets its dated confirm.
        record["pending_action"]["pick_due_words"] = list(due_words)
    return record


async def arm_delete_pick(
    message: str,
    session_id: Optional[str],
    principal: Optional[str],
    todo_user_id: Any,
    todo_service: Any,
    offer_service: Any,
) -> Optional[str]:
    """The ARM half, called by ``handle_delete_todo`` when the message names
    no number (and the #1666 gate's legs found no name and no referent).

    Returns the turn's message — the armed numbered question, or the honest
    "nothing to delete" line — or ``None`` when the ask cannot be armed here
    (no session, no store, or the list read failed), in which case the
    caller keeps its non-interrogative fallback instruction.
    """
    if not session_id or offer_service is None or todo_service is None:
        return None
    # #2294 (Arch 11-06 08:06, CXO 08:06): the #2219 noun rule, so after a reminders
    # list the pick asks "Which reminder…?" and its candidates are the reminders.
    from services.intent_service.reminder_copy import conversation_noun

    noun = conversation_noun(message, _last_list_kind(session_id, principal or todo_user_id))
    try:
        todos = await todo_service.list_todos(user_id=todo_user_id, include_completed=False)
    except Exception as e:  # silent-ok: warning-logged; the caller falls back to its instruction copy, nothing armed, nothing deleted
        logger.warning("delete_todo_pick_list_failed", error=str(e), user_id=str(todo_user_id))
        return None
    from services.intent_service.reminder_clear import _due_iso

    # #2219 interim (c) (Arch 11-06 09:58; CXO's words 10:11): a delete with no
    # router target, right after the numbered todo list, picks over THAT list's
    # lines, in its order and grouping, so "2" means the line the person saw. Code
    # reads recorded state here, never the message's words.
    lines = _shown_lines(last_numbered_list(session_id, principal or todo_user_id), todos)
    if lines:
        ids = [str(line[0].id) for line in lines]
        texts = [line[0].text for line in lines]
        due = [_due_iso(line[0], noun) for line in lines]
        copies = [len(line) for line in lines]
        display = [_line_display(line) for line in lines]
        question = render_pick_question(noun, display, tail=same_title_tail(texts))
        offer_service.set_pending_offer(
            session_id,
            _pick_offer(
                principal, noun, ids, texts, due, message, question, copies=copies, display=display
            ),
            user_id=principal,
        )
        logger.info(
            "delete_todo_pick_armed_on_shown_lines", session_id=session_id, lines=len(lines)
        )
        return question
    candidates = _candidates(todos or [], noun)
    if not candidates:
        return f"You don't have any {_words(noun)} right now — nothing to delete."
    shown = candidates[:MAX_LISTED]
    more = len(candidates) - len(shown)

    ids = [str(t.id) for t in shown]
    texts = [t.text for t in shown]
    due = [_due_iso(t, noun) for t in shown]
    question = render_pick_question(noun, texts, more)
    offer_service.set_pending_offer(
        session_id,
        _pick_offer(principal, noun, ids, texts, due, message, question),
        user_id=principal,
    )
    logger.info(
        "delete_todo_pick_armed",
        session_id=session_id,
        noun=noun,
        listed=len(shown),
        more=more,
    )
    return question


def arm_complete_pick(
    message: str,
    session_id: Optional[str],
    principal: Optional[str],
    todo_user_id: Any,
    todos: List[Any],
    offer_service: Any,
) -> Optional[str]:
    """#2219 row 3 (Arch 11-06 10:16 and 10:48; CXO's words): a complete that
    names no one row, right after the numbered todo list, picks over THAT
    list's lines in shown order and grouping. Returns the armed question, or
    ``None`` when no grouped list was shown (or nothing can pop an answer), so
    the caller says it can't tell. Reads recorded state, never the words."""
    if not session_id or offer_service is None:
        return None
    lines = _shown_lines(last_numbered_list(session_id, principal or todo_user_id), todos)
    if not lines:
        return None
    question = _arm_line_pick(
        VERB_COMPLETE, message, session_id, principal, todo_user_id, lines, offer_service
    )
    logger.info("complete_todo_pick_armed_on_shown_lines", session_id=session_id, lines=len(lines))
    return question


def match_lines(matches: List[Any], todos: List[Any]) -> List[List[Any]]:
    """#2219 (CXO 11-06 19:22): with no list shown, the todos a name matched, as
    lines in the user's list order, identical copies grouped into one line (the
    list's own grouping, ``group_todo_lines``)."""
    from services.consciousness.todo_consciousness import group_todo_lines

    matched = {str(t.id) for t in matches}
    return group_todo_lines([t for t in todos if str(t.id) in matched])


def arm_named_line_pick(
    verb: str,
    message: str,
    session_id: Optional[str],
    principal: Optional[str],
    todo_user_id: Any,
    lines: List[List[Any]],
    labels: Optional[List[int]],
    offer_service: Any,
) -> Optional[str]:
    """#2219 Gap A follow-up (CXO 11-06 18:32 words, 18:47 binding; Arch 18:45): a
    named delete or complete that matches SEVERAL shown lines asks this armed pick
    over exactly those lines, each labelled with the number the person saw. The ids
    are bound now, so "6", "the second one" and "never mind" bind on the answer turn
    (``handle_delete_todo_pick_turn``). ``None`` when nothing could pop an answer
    (no session or store): the caller says so, asking nothing (#1730).

    ``labels`` ``None`` (CXO 11-06 19:22, no list shown): the lines are numbered
    1..k, the pick's ordinary numbering."""
    if not session_id or offer_service is None or not lines:
        return None
    if labels is not None and len(labels) != len(lines):
        return None
    question = _arm_line_pick(
        verb, message, session_id, principal, todo_user_id, lines, offer_service, labels
    )
    logger.info(
        "todo_named_line_pick_armed", session_id=session_id, verb=verb, labels=labels or None
    )
    return question


def _arm_line_pick(
    verb: str,
    message: str,
    session_id: Optional[str],
    principal: Optional[str],
    todo_user_id: Any,
    lines: List[List[Any]],
    offer_service: Any,
    labels: Optional[List[int]] = None,
) -> str:
    """Arm the pick over shown lines (every copy's id rides the record) and return
    the rendered question."""
    from services.intent_service.reminder_clear import _due_iso
    from services.intent_service.reminder_copy import conversation_noun

    noun = conversation_noun(message, _last_list_kind(session_id, principal or todo_user_id))
    display = [_line_display(line) for line in lines]
    question = render_pick_question(
        noun,
        display,
        verb=verb,
        labels=labels,
        tail=same_title_tail([line[0].text for line in lines]),
    )
    offer_service.set_pending_offer(
        session_id,
        _pick_offer(
            principal,
            noun,
            [str(line[0].id) for line in lines],
            [line[0].text for line in lines],
            [_due_iso(line[0], noun) for line in lines],
            message,
            question,
            copies=[len(line) for line in lines],
            display=display,
            verb=verb,
            line_ids=[[str(t.id) for t in line] for line in lines],
            labels=labels,
        ),
        user_id=principal,
    )
    return question


CAPPED_PICK_QUESTION_TAIL = (
    "Which one should I delete first? Say the number or the name, or 'never mind' to "
    "leave them alone."
)


# #2318 (CXO 11-07 12:3x): the armed tail of a reply that shows rows numbered and
# asks which one (the #2046 no-list reply and the unresolved reply), by verb.
SHOWN_ROWS_QUESTION_TAIL = (
    "Which one should I {verb}? Say the number or the name, or 'never mind' to leave " "them alone."
)


# CXO 11-07 (the clear path, option (a)): verb-neutral, since "clear" hasn't chosen.
CLEAR_SHOWN_ROWS_QUESTION = (
    "Which one do you mean? Say the number or the name, or 'never mind' to leave them alone."
)


def shown_rows_question(verb: str) -> str:
    """CXO's armed tail for ``verb`` ("complete", "delete", or "clear")."""
    if verb == VERB_CLEAR:
        return CLEAR_SHOWN_ROWS_QUESTION
    return SHOWN_ROWS_QUESTION_TAIL.format(verb=verb)


def no_reminders_statement(verb: str) -> str:
    """CXO 11-07 16:41: a reminders list asked for when there are none. The reminders
    list's own empty line, then what was (not) done; asks nothing."""
    tail = "Nothing was deleted." if verb == VERB_DELETE else "Nothing was changed."
    return f"I checked your saved reminders and there are none right now. {tail}"


def by_name_statement(verb: str, noun: str) -> str:
    """CXO's floor when nothing can be armed: a true statement, no question."""
    from services.intent_service.reminder_copy import noun_word

    word = noun_word(noun)
    if verb == VERB_CLEAR:
        return f'Ask me by name, like "complete {word} call mom" or "delete {word} call mom".'
    return f'Ask me by name, like "{verb} {word} call mom".'


def arm_shown_rows_pick(
    verb: str,
    reply: str,
    message: str,
    session_id: Optional[str],
    principal: Optional[str],
    noun: str,
    rows: List[Any],
    offer_service: Any,
) -> bool:
    """One row per shown line; see :func:`arm_shown_lines_pick`."""
    return arm_shown_lines_pick(
        verb, reply, message, session_id, principal, noun, [[t] for t in rows], offer_service
    )


def arm_shown_lines_pick(
    verb: str,
    reply: str,
    message: str,
    session_id: Optional[str],
    principal: Optional[str],
    noun: str,
    lines: List[List[Any]],
    offer_service: Any,
) -> bool:
    """#2318 (CXO 11-07; Arch 12:15, mechanism): arm the #1987 pick over exactly the
    rows a reply just showed numbered 1..k, so a bare number, an ordinal or a name
    binds on the next turn (``handle_delete_todo_pick_turn``) to the single-line
    confirm (delete) or the completion (complete). ``reply`` is stored as the pick's
    question. False when nothing could pop an answer (no session or store): the
    caller ends on :func:`by_name_statement` instead, asking nothing."""
    from services.intent_service.reminder_clear import _due_iso

    if not session_id or offer_service is None or not lines:
        return False
    offer_service.set_pending_offer(
        session_id,
        _pick_offer(
            principal,
            noun,
            [str(line[0].id) for line in lines],
            [line[0].text for line in lines],
            [_due_iso(line[0], noun) for line in lines],
            message,
            reply,
            copies=[len(line) for line in lines],
            verb=verb,
            line_ids=[[str(t.id) for t in line] for line in lines],
        ),
        user_id=principal,
    )
    logger.info("shown_rows_pick_armed", session_id=session_id, verb=verb, count=len(lines))
    return True


def capped_pick_question(
    texts: Sequence[str],
    noun: str = "todo",
    copies: Optional[Sequence[int]] = None,
    labels: Optional[Sequence[int]] = None,
    hidden: int = 0,
    dues: Optional[Sequence[str]] = None,
) -> str:
    """#2318, CXO 11-07 verbatim: the cap's armed question. ``dues`` (issue 2794): each
    to-do line's due words as the list says them, after the title. The lines are as
    ``delete_cap.capped_delete_reply`` shows them, numbered with ``labels`` (the numbers
    the person saw; 1..N when ``None``), then CXO's armed tail. Armed by
    :func:`arm_capped_delete_pick` (the #1730 rule: the asking module arms)."""
    counts = list(copies) if copies is not None else [1] * len(texts)
    numbers = list(labels) if labels else list(range(1, len(texts) + 1))
    tags = list(dues) if dues is not None else [""] * len(texts)
    head = f"I can delete one {_word(noun)} at a time for now. You asked about these:"
    items, sep = numbered_pick_lines(  # issue 2736: kept numbers stay visible
        numbers,
        [f'"{text}"{d}' + (f" (×{c})" if c > 1 else "") for text, c, d in zip(texts, counts, tags)],
    )
    # Blank line before the tail (#2002), as in the unarmed form.
    return (
        head
        + sep
        + sep.join(items)
        + hidden_rows_paragraph(hidden)
        + "\n\n"
        + CAPPED_PICK_QUESTION_TAIL
    )


def arm_capped_delete_pick(
    message: str,
    session_id: Optional[str],
    principal: Optional[str],
    noun: str,
    ids: List[str],
    texts: List[str],
    due_iso: List[Optional[str]],
    copies: List[int],
    line_ids: Optional[List[List[str]]],
    labels: Optional[List[int]],
    offer_service: Any,
) -> Optional[str]:
    """#2318 (CXO 11-07; Arch 09:24): the #2019 cap asks an armed question. The
    ordinary delete pick over exactly the capped lines, ids bound now, worded as
    the cap (``delete_cap.capped_pick_question``); the answer binds through
    ``handle_delete_todo_pick_turn`` to the single-line confirm. ``None`` when
    nothing could pop an answer (no session or store): the caller keeps the
    unarmed statement."""
    if not session_id or offer_service is None or not ids:
        return None
    # Issue 2744 (CXO): ten rows at most, as every other list; the pick is armed over
    # exactly the rows shown, and the rest are counted in "…and N more.".
    from services.intent_service.delete_cap import CAPPED_LIST_ROWS as _rows

    hidden = max(0, len(ids) - _rows)
    ids, texts, due_iso, copies = ids[:_rows], texts[:_rows], due_iso[:_rows], copies[:_rows]
    line_ids = line_ids[:_rows] if line_ids else line_ids
    labels = labels[:_rows] if labels else labels
    question = capped_pick_question(
        texts,
        noun,
        copies=copies,
        labels=labels,
        hidden=hidden,
        dues=None if noun == "reminder" else [_due_tag_of_iso(d) for d in due_iso],
    )
    offer_service.set_pending_offer(
        session_id,
        _pick_offer(
            principal,
            noun,
            ids,
            texts,
            due_iso,
            message,
            question,
            copies=copies,
            verb=VERB_DELETE,
            line_ids=line_ids,
            labels=labels,
            hidden=hidden,
        ),
        user_id=principal,
    )
    logger.info("delete_cap_pick_armed", session_id=session_id, count=len(ids))
    return question


async def handle_delete_todo_pick_turn(
    pending_offer: Dict[str, Any],
    message: str,
    session_id: Optional[str],
    user_id: Optional[str],
    intent_service: Any,
) -> Optional[Dict[str, Any]]:
    """The ANSWER half, at the pop seam (before generic accept/decline).

    A bound pick arms the #1666 title-bound confirm with the row bound by
    id; the confirmed yes deletes exactly that row. Returns ``None`` to fall
    through to the generic seam for a state question (LOW_CEREMONY: the
    seam re-arms silently and normal processing answers), a decline (the
    honest ``decline_message``), a bare accept (the registered landing
    re-asks), or a released command (routes normally). A pure pleasantry
    (thanks / greeting) SURVIVES: the record is re-armed here and the reply
    acknowledges, then repeats the question with its list (Arch's condition
    3; CXO's copy). A farewell releases (CXO's ruling).
    """
    payload = pending_offer.get("pending_action") or {}
    if payload.get("kind") != DELETE_PICK_KIND:
        return None
    text = (message or "").strip()
    if not text:
        return None

    from services.intent_service.reminder_clear import (
        _principal_mismatch,
        _quoted_name,
        _resolve_pick_target,
    )

    if _principal_mismatch(payload, user_id):
        logger.warning(
            "delete_todo_pick_principal_mismatch",
            offer_user=payload.get("user_id"),
            turn_user=user_id,
        )
        return {
            "message": "Let's hold off on that — nothing has been changed.",
            "intent_data": {
                "category": "execution",
                "action": CLARIFY_DELETE_PICK_WORKFLOW,
                "principal_mismatch": True,
            },
        }

    from services.intent_service.acceptance import (
        AcceptanceVerdict,
        declared_axes_for_workflow,
        evaluate_acceptance,
    )

    axes = declared_axes_for_workflow(CLARIFY_DELETE_PICK_WORKFLOW)
    verdict = evaluate_acceptance(
        text,
        effect=axes[0] if axes else None,
        outwardness=axes[1] if axes else None,
        armed_question=pending_offer.get("question"),  # #1665: threaded from the record
    )
    if verdict is AcceptanceVerdict.STATE_QUESTION:
        logger.info("delete_todo_pick_state_question_falls_through", session_id=session_id)
        return None
    if verdict is AcceptanceVerdict.DECLINE:
        logger.info("delete_todo_pick_declined", session_id=session_id)
        return None
    if payload.get("kind_choice"):
        # #2321 (d): a bare "yes" names no kind either, so it is a stray answer here.
        return await _kind_choice_turn(payload, text, session_id, user_id, intent_service)
    if verdict is AcceptanceVerdict.ACCEPT:
        logger.info("delete_todo_pick_bare_accept", session_id=session_id)
        return None  # names nothing — the registered landing re-asks + re-arms

    ids = payload.get("pick_ids") or []
    texts = payload.get("pick_texts") or []
    shown_texts = payload.get("pick_display") or texts
    due_iso = payload.get("pick_due") or []
    noun = payload.get("noun") or "todo"
    original_message = payload.get("original_message") or ""
    verb = payload.get("verb") or VERB_DELETE
    labels = _valid_labels(payload.get("pick_labels"), len(ids))
    # Issue 2758 (Arch 01MACTF7TXDT25A1RG659PT8AW): a record that carries labels
    # which fail validation (two lines sharing a number) showed the person numbers
    # that are not positions. A number or ordinal answer to it binds nothing by
    # position: a whole title still binds by name, anything else gets CXO's re-ask
    # once, on the same record, and a second such answer releases the pick.
    position_blocked = (
        bool(payload.get("pick_labels")) and labels is None and _position_reading(text, len(ids))
    )
    # Issue 2729: this record is already the overdue-subset pick (carried by every re-arm).
    subset_pick = bool(payload.get("pick_overdue_subset"))
    hidden = int(payload.get("pick_hidden") or 0)  # issue 2744

    # Arch's condition 3 on #1987 (2026-10-12 ruling; 2026-10-13 ask): the
    # pick must SURVIVE a pleasantry. "thanks" reads PASS at the acceptance
    # seam, binds nothing, and surface-1 pre_classify CLAIMS it — so without
    # this branch the release discriminator below dropped the armed pick and
    # the user's next "2" bound nothing (the turn-9 drop CXO raised, on an
    # armed slot). A pure pleasantry (greeting / thanks / farewell, the
    # pre-classifier's own pleasantry-only claim — no new pattern) re-arms
    # the SAME record and answers with a short acknowledgement plus the
    # open question and its list (CXO's copy, 2026-10-13). Farewell is NOT
    # in the set: CXO ruled it releases (the user is leaving, not
    # answering) — it falls through to the discriminator like any claimed
    # turn and the canned "Goodbye for now." serves.
    # Beside STATE_QUESTION in spirit; handled here rather than at the
    # generic seam because the pop already cleared the slot.
    from services.intent_service.pre_classifier import PreClassifier

    claimed = PreClassifier.pre_classify(text)
    if claimed is not None and claimed.action in _PLEASANTRY_ACTIONS:
        _tail = same_title_tail(texts)  # issue 2794 (CXO): one title, so the number only
        question = pending_offer.get("question") or render_pick_question(
            noun, shown_texts, 0, verb=verb, labels=labels, hidden=hidden, tail=_tail
        )
        intent_service.workflow_offer_service.set_pending_offer(
            session_id,
            {
                "workflow_type": CLARIFY_DELETE_PICK_WORKFLOW,
                "question": question,
                "pending_action": dict(payload),
                "decline_message": _decline_message(noun, verb),
            },
            user_id=user_id,
        )
        logger.info(
            "delete_todo_pick_survives_pleasantry",
            session_id=session_id,
            pleasantry=claimed.action,
        )
        return {
            "message": f"{_PLEASANTRY_ACK[claimed.action]}\n{question}",
            "intent_data": {
                "category": "execution",
                "action": CLARIFY_DELETE_PICK_WORKFLOW,
                PICK_PENDING_FLAG: True,
                "pick_survived_pleasantry": claimed.action,
            },
            "requires_clarification": True,
        }

    # Issue 2019 (xian 2026-10-14, interim until soft delete): an answer that
    # names several candidates arms NO delete and deletes nothing; #2318 re-arms
    # the cap's pick over them (below). The cap is delete's; a complete pick binds
    # one line (several re-ask below); a clear pick asks clear's verb question over
    # the named lines (its delete leg meets the cap where it resolves).
    # Issue 2722: the person's today and zone for "the overdue one", read once here
    # on the answer turn (nothing is bound at arm time).
    from services.intent_service.reminder_clear import answer_day

    user_today, user_zone = await answer_day(user_id or payload.get("user_id"), noun)
    # Issue 2735: "the overdue one" on a delete pick with grouped lines is resolved over
    # every copy, by id (overdue_copy_narrowing). None: this turn goes on as before.
    from services.intent_service.overdue_copy_narrowing import (
        NUMBER_ONLY_TAIL,
        PICK_DUE_WORDS_KEY,
        narrow_overdue_copies,
    )
    from services.intent_service.reminder_clear import _asks_for_overdue as _asks_overdue

    kept_due_words = payload.get(PICK_DUE_WORDS_KEY) or None
    kept_tail = NUMBER_ONLY_TAIL if kept_due_words else same_title_tail(texts)

    if _asks_overdue(text):
        narrowed = await narrow_overdue_copies(
            payload,
            ids=ids,
            texts=texts,
            labels=labels,
            session_id=session_id,
            user_id=user_id,
            intent_service=intent_service,
            user_today=user_today,
            user_zone=user_zone,
        )
        if narrowed is not None:
            return narrowed
    multi = (
        []
        if position_blocked
        else [
            i
            for i in _multi_pick_indices(text, texts, due_iso, labels, noun, user_today, user_zone)
            if i < len(ids)
        ]
    )
    if verb == VERB_CLEAR and len(multi) > 1:
        return await _clear_bound(
            [ids[i] for i in multi],
            [texts[i] for i in multi],
            original_message,
            session_id,
            user_id,
            payload,
            intent_service,
        )
    if verb == VERB_COMPLETE and len(multi) > 1:
        # CXO 11-06 11:28: a complete pick binds one line. Several numbers never
        # complete the first and drop the rest: re-ask once on the same record; a
        # second unresolved answer releases (the pick's convention below).
        if payload.get("pick_reasked"):
            logger.info("complete_todo_pick_multi_release_after_reask", session_id=session_id)
            note_released()  # issue 2746
            return None
        intent_service.workflow_offer_service.set_pending_offer(
            session_id,
            _pick_offer(
                payload.get("user_id"),
                noun,
                ids,
                texts,
                due_iso,
                original_message,
                COMPLETE_ONE_AT_A_TIME_QUESTION,
                reasked=True,
                copies=payload.get("pick_copies"),
                display=payload.get("pick_display"),
                verb=verb,
                line_ids=payload.get("pick_line_ids"),
                labels=payload.get("pick_labels"),
                overdue_subset=subset_pick,
                hidden=hidden,
                due_words=kept_due_words,
            ),
            user_id=user_id,
        )
        logger.info("complete_todo_pick_multi_reasked", session_id=session_id, count=len(multi))
        return {
            "message": COMPLETE_ONE_AT_A_TIME_QUESTION,
            "intent_data": {
                "category": "execution",
                "action": CLARIFY_DELETE_PICK_WORKFLOW,
                PICK_PENDING_FLAG: True,
            },
            "requires_clarification": True,
        }
    if verb == VERB_DELETE and len(multi) > 1:
        from services.intent_service.delete_cap import (
            DELETE_CAPPED_FLAG,
            capped_delete_reply,
            remember_capped_list,
        )

        multi_texts = [texts[i] for i in multi]
        logger.info("delete_todo_pick_capped", session_id=session_id, count=len(multi))
        # #2318 (CXO 11-07): the cap asks an armed pick over the lines the answer
        # named, each keeping the number the person saw in this pick.
        rec_copies = payload.get("pick_copies") or []
        rec_lines = payload.get("pick_line_ids") or []
        rec_due = payload.get("pick_due") or []
        question = arm_capped_delete_pick(
            original_message,
            session_id,
            user_id,
            noun,
            [ids[i] for i in multi],
            multi_texts,
            [rec_due[i] if i < len(rec_due) else None for i in multi],
            [int(rec_copies[i]) if i < len(rec_copies) else 1 for i in multi],
            [list(rec_lines[i]) for i in multi] if len(rec_lines) == len(ids) else None,
            [labels[i] for i in multi] if labels else [i + 1 for i in multi],
            getattr(intent_service, "workflow_offer_service", None),
        )
        if question is not None:
            return {
                "message": question,
                "intent_data": {
                    "category": "execution",
                    "action": CLARIFY_DELETE_PICK_WORKFLOW,
                    DELETE_CAPPED_FLAG: True,
                    PICK_PENDING_FLAG: True,
                },
                "requires_clarification": True,
            }
        remember_capped_list(session_id, user_id, [ids[i] for i in multi], multi_texts, f"{noun}s")
        return {
            "message": capped_delete_reply(multi_texts, noun),
            "intent_data": {
                "category": "execution",
                "action": CLARIFY_DELETE_PICK_WORKFLOW,
                DELETE_CAPPED_FLAG: True,
            },
        }

    if position_blocked and _whole_title_hit(text, texts) is None:
        if payload.get("pick_reasked"):
            logger.info("delete_todo_pick_rejected_labels_release", session_id=session_id)
            note_released()  # issue 2746
            return None
        intent_service.workflow_offer_service.set_pending_offer(
            session_id,
            _pick_offer(
                payload.get("user_id"),
                noun,
                ids,
                texts,
                due_iso,
                original_message,
                REJECTED_LABELS_REASK,
                reasked=True,
                copies=payload.get("pick_copies"),
                display=payload.get("pick_display"),
                verb=verb,
                line_ids=payload.get("pick_line_ids"),
                labels=payload.get("pick_labels"),
                overdue_subset=subset_pick,
                hidden=hidden,
                due_words=kept_due_words,
            ),
            user_id=user_id,
        )
        logger.info("delete_todo_pick_rejected_labels_reask", session_id=session_id)
        return {
            "message": REJECTED_LABELS_REASK,
            "intent_data": {
                "category": "execution",
                "action": CLARIFY_DELETE_PICK_WORKFLOW,
                PICK_PENDING_FLAG: True,
                "pick_labels_rejected": True,
            },
            "requires_clarification": True,
        }

    # #2219 Gap A follow-up (CXO 11-06 18:47; Arch 18:45): a labelled pick binds a
    # NUMBER by label and an ordinal WORD by position, unless that ordinal's number
    # is another candidate's label (then one re-ask). A comparison of recorded
    # state; the words are read only by the shared ``_ordinal_index``.
    label_status, label_idx = _label_bind(text, labels) if labels else ("unread", None)
    if label_status == "collision":
        if payload.get("pick_reasked"):
            logger.info("delete_todo_pick_collision_release_after_reask", session_id=session_id)
            note_released()  # issue 2746
            return None
        question = _collision_question(label_idx or 0)
        intent_service.workflow_offer_service.set_pending_offer(
            session_id,
            _pick_offer(
                payload.get("user_id"),
                noun,
                ids,
                texts,
                due_iso,
                original_message,
                question,
                reasked=True,
                copies=payload.get("pick_copies"),
                display=payload.get("pick_display"),
                verb=verb,
                line_ids=payload.get("pick_line_ids"),
                labels=labels,
                overdue_subset=subset_pick,
                hidden=hidden,
                due_words=kept_due_words,
            ),
            user_id=user_id,
        )
        logger.info("delete_todo_pick_label_collision", session_id=session_id)
        return {
            "message": question,
            "intent_data": {
                "category": "execution",
                "action": CLARIFY_DELETE_PICK_WORKFLOW,
                PICK_PENDING_FLAG: True,
                "pick_label_collision": True,
            },
            "requires_clarification": True,
        }
    if label_status == "bound":
        status, idx = "bound", label_idx
    elif label_status == "not_a_label":
        # #2316 (Arch 11-06 21:54; CXO 21:51): a number that is no label re-asks
        # (CXO 18:47), unless one candidate's whole title is in the answer ("call 3
        # vendors" on line 4 of labels 2 and 4): that line binds by name.
        title_idx = _whole_title_hit(text, texts)
        status, idx = ("bound", title_idx) if title_idx is not None else ("none", None)
    elif position_blocked:
        # Issue 2758: the one whole title in the answer (checked above), by name.
        status, idx = "bound", _whole_title_hit(text, texts)
    else:
        status, idx = _resolve_pick_target(text, texts, due_iso, noun, user_today, user_zone)
    # #2316 (Arch 11-06 21:31; CXO 21:32): an answer whose NAME reading binds a
    # different candidate from its number reading ("call 3 vendors" where 3 points
    # elsewhere) binds neither; ask once on the same record. Both readings are the
    # shared binder's own, compared over the recorded candidates.
    name_idx = _name_reading_conflict(text, texts, idx) if status == "bound" else None
    if name_idx is not None and idx is not None:
        if payload.get("pick_reasked"):
            logger.info("delete_todo_pick_reading_conflict_release", session_id=session_id)
            return None
        question = _reading_conflict_question(
            sorted({idx, name_idx}), labels, shown_texts, len(ids)
        )
        intent_service.workflow_offer_service.set_pending_offer(
            session_id,
            _pick_offer(
                payload.get("user_id"),
                noun,
                ids,
                texts,
                due_iso,
                original_message,
                question,
                reasked=True,
                copies=payload.get("pick_copies"),
                display=payload.get("pick_display"),
                verb=verb,
                line_ids=payload.get("pick_line_ids"),
                labels=labels,
                overdue_subset=subset_pick,
                hidden=hidden,
                due_words=kept_due_words,
            ),
            user_id=user_id,
        )
        logger.info("delete_todo_pick_reading_conflict", session_id=session_id)
        return {
            "message": question,
            "intent_data": {
                "category": "execution",
                "action": CLARIFY_DELETE_PICK_WORKFLOW,
                PICK_PENDING_FLAG: True,
                "pick_reading_conflict": True,
            },
            "requires_clarification": True,
        }
    if status == "bound" and idx is not None and 0 <= idx < len(ids):
        copies = payload.get("pick_copies") or []
        if verb == VERB_CLEAR:
            if subset_pick:
                # Issue 2735: as for complete and delete, a grouped line picked from
                # the overdue subset is narrowed to its overdue copies first.
                narrowed = await narrow_overdue_copies(
                    payload,
                    ids=ids,
                    texts=texts,
                    labels=labels,
                    session_id=session_id,
                    user_id=user_id,
                    intent_service=intent_service,
                    user_today=user_today,
                    user_zone=user_zone,
                    only_line=idx,
                )
                if narrowed is not None:
                    return narrowed
            if kept_due_words and idx < len(kept_due_words):
                # The pick over copies: clear's three branches on that one copy.
                from services.intent_service.overdue_copy_clear import clear_copy_bound

                return await clear_copy_bound(
                    ids[idx],
                    texts[idx],
                    kept_due_words[idx],
                    session_id=session_id,
                    user_id=user_id,
                    payload=payload,
                    intent_service=intent_service,
                )
            return await _clear_bound(
                [ids[idx]],
                [texts[idx]],
                original_message,
                session_id,
                user_id,
                payload,
                intent_service,
            )
        if verb == VERB_COMPLETE:
            line_ids = payload.get("pick_line_ids") or []
            if subset_pick:
                # Issue 2735: a grouped line picked from the overdue subset is narrowed
                # to its overdue copies before the one-or-all question could ask.
                narrowed = await narrow_overdue_copies(
                    payload,
                    ids=ids,
                    texts=texts,
                    labels=labels,
                    session_id=session_id,
                    user_id=user_id,
                    intent_service=intent_service,
                    user_today=user_today,
                    user_zone=user_zone,
                    only_line=idx,
                )
                if narrowed is not None:
                    return narrowed
            if kept_due_words and idx < len(kept_due_words):
                # The pick over copies: the number completes that copy at once, and
                # the completed line says which copy (CXO).
                from services.intent_service.overdue_copy_complete import complete_copy_now

                return await complete_copy_now(
                    ids[idx],
                    texts[idx],
                    kept_due_words[idx],
                    session_id=session_id,
                    user_id=user_id,
                    payload=payload,
                    intent_service=intent_service,
                )
            return await _complete_bound(
                line_ids[idx] if idx < len(line_ids) else [ids[idx]],
                texts[idx],
                noun,
                original_message,
                session_id,
                user_id,
                payload,
                intent_service,
            )
        if subset_pick:
            # Issue 2735 (CXO): a grouped line picked from the overdue subset is
            # narrowed to its overdue copies; a single row binds below as before.
            narrowed = await narrow_overdue_copies(
                payload,
                ids=ids,
                texts=texts,
                labels=labels,
                session_id=session_id,
                user_id=user_id,
                intent_service=intent_service,
                user_today=user_today,
                user_zone=user_zone,
                only_line=idx,
            )
            if narrowed is not None:
                return narrowed
        due_words = payload.get(PICK_DUE_WORDS_KEY) or []
        return await _arm_bound_delete(
            ids[idx],
            texts[idx],
            noun,
            original_message,
            session_id,
            user_id,
            payload,
            intent_service,
            copies=copies[idx] if idx < len(copies) else 1,
            copy_ids=_line_copy_ids(payload, idx, len(ids)),
            due=due_words[idx] if idx < len(due_words) else "",
        )

    # Issue 2729 (Arch 01MA9XTTWMPW5Z1RP9YK6PP17T; CXO 01MA9XX0CT7H4YG8NVXGAQJTAG):
    # "the overdue one" with SEVERAL rows overdue. Here, after the multi, label,
    # reading-conflict and bound branches, ``status`` is ambiguous only from the
    # shared binder; with a whole-answer overdue ask that is ambiguous-by-overdue.
    # Re-arm a FRESH pick over only the overdue rows, bound by id, each line keeping
    # the number the person saw. One line still binds per answer (a several-line
    # answer meets the cap above). On a pick that is already that subset the phrase
    # takes the ordinary re-ask below, so the pick cannot loop.
    if status == "ambiguous" and not subset_pick:
        from services.intent_service.reminder_clear import _asks_for_overdue, overdue_indices

        subset = (
            [i for i in overdue_indices(due_iso, noun, user_today, user_zone) if i < len(ids)]
            if _asks_for_overdue(text)
            else []
        )
        if len(subset) > 1:
            return _arm_overdue_subset_pick(
                subset, payload, ids, texts, labels, session_id, user_id, intent_service
            )

    # #2003 (served on alpha b713b91cb5, 2026-10-13): a QUOTED name that
    # matches no candidate is a named miss, not a bare unresolved turn —
    # say so, re-show the same list, stay armed with the record unchanged,
    # guess nothing. (The binder no longer fuzzy-matches a quoted name at
    # all, and an unquoted sibling title — "…alpha one" against "…alpha
    # two" — is 'none' too; that one takes the ordinary re-ask below.)
    quoted = _quoted_name(text)
    if status == "none" and quoted:
        question = render_pick_question(
            noun, shown_texts, 0, verb=verb, labels=labels, tail=kept_tail, hidden=hidden
        )
        intent_service.workflow_offer_service.set_pending_offer(
            session_id,
            _pick_offer(
                payload.get("user_id"),
                noun,
                ids,
                texts,
                due_iso,
                original_message,
                question,
                reasked=bool(payload.get("pick_reasked")),
                copies=payload.get("pick_copies"),
                display=payload.get("pick_display"),
                verb=verb,
                line_ids=payload.get("pick_line_ids"),
                labels=payload.get("pick_labels"),
                overdue_subset=subset_pick,
                hidden=hidden,
                due_words=kept_due_words,
            ),
            user_id=user_id,
        )
        logger.info("delete_todo_pick_named_miss", session_id=session_id)
        return {
            "message": f'I don\'t see a {_word(noun)} called "{quoted}".\n\n{question}',
            "intent_data": {
                "category": "execution",
                "action": CLARIFY_DELETE_PICK_WORKFLOW,
                PICK_PENDING_FLAG: True,
                "pick_named_miss": True,
            },
            "requires_clarification": True,
        }

    # Unresolved. A command-shaped turn releases (the #1906 discriminator:
    # surface-1 pre_classify first, then the router-read oracle for a
    # cross-family write) — an unrelated command is never swallowed as a
    # failed pick.
    from services.intent_service.pre_classifier import PreClassifier

    claimed = PreClassifier.pre_classify(text)
    if claimed is not None:
        logger.info(
            "delete_todo_pick_command_released",
            session_id=session_id,
            claimed_action=claimed.action,
        )
        return None

    from services.intent_service.inversion_live import (
        read_op_claims_turn,
        registry_category_for,
    )

    read_op = await read_op_claims_turn(
        text,
        session_id=session_id,
        user_id=user_id,
        intent_service=intent_service,
        carrier_category=registry_category_for("delete_todo"),
    )
    if read_op is not None:
        logger.info(
            "delete_todo_pick_command_released", session_id=session_id, claimed_action=read_op
        )
        note_read_claimed(read_op)  # issue 2755
        return None

    if payload.get("pick_reasked"):
        logger.info("delete_todo_pick_release_after_reask", session_id=session_id)
        note_released()  # issue 2746
        return None  # second unresolved turn in a row — release, no loop

    from services.intent_service.reminder_clear import none_overdue as _none_overdue

    question = render_pick_question(
        noun,
        shown_texts,
        0,
        reasked=True,
        verb=verb,
        labels=labels,
        none_overdue=_none_overdue(text, due_iso, noun, user_today, user_zone),
        tail=kept_tail,
        hidden=hidden,
    )
    intent_service.workflow_offer_service.set_pending_offer(
        session_id,
        _pick_offer(
            payload.get("user_id"),
            noun,
            ids,
            texts,
            due_iso,
            original_message,
            question,
            reasked=True,
            copies=payload.get("pick_copies"),
            display=payload.get("pick_display"),
            verb=verb,
            line_ids=payload.get("pick_line_ids"),
            # Issue 2758: the re-ask above numbered the lines 1..k when the
            # record's labels failed validation, so the record drops them too.
            labels=labels,
            overdue_subset=subset_pick,
            hidden=hidden,
            due_words=kept_due_words,
        ),
        user_id=user_id,
    )
    logger.info("delete_todo_pick_reasked", session_id=session_id)
    return {
        "message": question,
        "intent_data": {
            "category": "execution",
            "action": CLARIFY_DELETE_PICK_WORKFLOW,
            PICK_PENDING_FLAG: True,
        },
        "requires_clarification": True,
    }


def _arm_overdue_subset_pick(
    subset: List[int],
    payload: Dict[str, Any],
    ids: List[str],
    texts: List[str],
    labels: Optional[List[int]],
    session_id: Optional[str],
    user_id: Optional[str],
    intent_service: Any,
    due_by_index: Optional[Dict[int, Optional[str]]] = None,
) -> Dict[str, Any]:
    """Issue 2729: re-arm the pick over the ``subset`` positions (the overdue rows),
    every field of the record carried by index (as the #2318 capped pick does), each
    line keeping the number the person saw (its label, or its 1-based position)."""
    noun = payload.get("noun") or "todo"
    verb = payload.get("verb") or VERB_DELETE
    rec_due = payload.get("pick_due") or []
    rec_copies = payload.get("pick_copies") or []
    rec_display = payload.get("pick_display") or []
    rec_lines = payload.get("pick_line_ids") or []
    sub_texts = [texts[i] if i < len(texts) else "" for i in subset]
    sub_display = [rec_display[i] for i in subset] if len(rec_display) == len(ids) else None
    sub_labels = [labels[i] for i in subset] if labels else [i + 1 for i in subset]
    question = render_pick_question(
        noun,
        sub_display or sub_texts,
        0,
        verb=verb,
        labels=sub_labels,
        overdue_subset=True,
        tail=same_title_tail(sub_texts),
    )
    intent_service.workflow_offer_service.set_pending_offer(
        session_id,
        _pick_offer(
            payload.get("user_id"),
            noun,
            [ids[i] for i in subset],
            sub_texts,
            # Issue 2735: a grouped line's overdue copy may not be its first; the subset
            # record carries that copy's due date, so the line still reads as overdue.
            [(due_by_index or {}).get(i, rec_due[i] if i < len(rec_due) else None) for i in subset],
            payload.get("original_message") or "",
            question,
            reasked=False,  # a fresh pick for the release rule
            copies=(
                [int(rec_copies[i]) if i < len(rec_copies) else 1 for i in subset]
                if rec_copies
                else None
            ),
            display=sub_display,
            verb=verb,
            line_ids=[list(rec_lines[i]) for i in subset] if len(rec_lines) == len(ids) else None,
            labels=sub_labels,
            overdue_subset=True,
        ),
        user_id=user_id,
    )
    logger.info(
        "delete_todo_pick_overdue_subset_armed", session_id=session_id, verb=verb, count=len(subset)
    )
    return {
        "message": question,
        "intent_data": {
            "category": "execution",
            "action": CLARIFY_DELETE_PICK_WORKFLOW,
            PICK_PENDING_FLAG: True,
            "pick_overdue_subset": True,
        },
        "requires_clarification": True,
    }


async def _clear_bound(
    ids: List[str],
    texts: List[str],
    original_message: str,
    session_id: Optional[str],
    user_id: Optional[str],
    payload: Dict[str, Any],
    intent_service: Any,
) -> Dict[str, Any]:
    """#2318 (CXO 11-07, option (a); Arch 12:43): a clear pick bound the line(s).
    Nothing is written here beyond what ``run_clear_todos`` does after a resolved
    target, branch for branch:

    - a stored 'clear' = done: the line completes, with clear's disclosure clause
      (a grouped line asks its one-or-both question instead, unchanged);
    - a stored 'clear' = delete: the line's delete confirm, worded as clear's
      variant 3 (the delete leg's cap and confirm are the ordinary ones);
    - no stored default: clear's existing verb question over exactly these ids,
      with the resolver marker.

    PA's served run (14:12) found the no-default case is asked the verb first, so
    the stored branches are the ones a person meets."""
    from services.intent_service.clear_todos import (
        _CLEAR_VERB_LITERAL,
        CLEAR_TODOS_RESOLVER_MARKER,
        _clear_disclosure_clause,
        _clear_variant_one_with_set,
        _clear_variant_three_question,
    )
    from services.intent_service.reminder_clear import (
        VALUE_COMPLETE,
        VALUE_DELETE,
        _verb_question_offer,
        inference_key,
    )
    from services.intent_service.reminder_copy import copy_noun
    from services.intent_service.verified_inference import get_verified_inference

    noun = copy_noun(original_message)
    stored = None
    if len(ids) == 1:
        stored = await get_verified_inference(user_id, inference_key(_CLEAR_VERB_LITERAL))
    stored_value = (stored or {}).get("value")
    line_ids = payload.get("pick_line_ids") or []
    pick_ids = payload.get("pick_ids") or []
    if stored_value == VALUE_COMPLETE:
        idx = pick_ids.index(ids[0]) if ids[0] in pick_ids else -1
        out = await _complete_bound(
            line_ids[idx] if 0 <= idx < len(line_ids) else [ids[0]],
            texts[0],
            noun,
            original_message,
            session_id,
            user_id,
            payload,
            intent_service,
        )
        if out.get("requires_clarification") or (out.get("intent_data") or {}).get(
            "complete_failed"
        ):
            return out  # the one-or-both question, or an honest failure: no disclosure
        return {
            **out,
            "message": f"{out['message']}\n\n{_clear_disclosure_clause()}",
            "intent_data": {**(out.get("intent_data") or {}), "reminder_clear_disclosure": True},
        }
    if stored_value == VALUE_DELETE:
        out = await _arm_bound_delete(
            ids[0],
            texts[0],
            noun,
            original_message,
            session_id,
            user_id,
            payload,
            intent_service,
            clear_resolved=True,
        )
        if not out.get("requires_clarification"):
            return out
        question = _clear_variant_three_question([texts[0]], [], noun)
        armed = intent_service.workflow_offer_service.peek_pending_offer(
            session_id, user_id=user_id
        )
        if armed is not None:
            armed = dict(armed)
            armed["question"] = question
            intent_service.workflow_offer_service.set_pending_offer(
                session_id, armed, user_id=user_id
            )
        return {
            **out,
            "message": question,
            "intent_data": {**(out.get("intent_data") or {}), "verb_default_applied": VALUE_DELETE},
        }

    question = _clear_variant_one_with_set(list(texts), [], noun)
    offer = _verb_question_offer(
        user_id,
        _CLEAR_VERB_LITERAL,
        "reminder",
        list(ids),
        list(texts),
        original_message,
        question=question,
    )
    offer["pending_action"][CLEAR_TODOS_RESOLVER_MARKER] = True
    intent_service.workflow_offer_service.set_pending_offer(session_id, offer, user_id=user_id)
    logger.info("clear_pick_bound_verb_question", session_id=session_id, count=len(ids))
    return {
        "message": question,
        "intent_data": {
            "category": "execution",
            "action": CLARIFY_DELETE_PICK_WORKFLOW,
            "verb_disambiguation_pending": True,
        },
        "requires_clarification": True,
    }


def _line_copy_ids(payload: Dict[str, Any], idx: int, n: int) -> Optional[List[str]]:
    """Issue 2735: the ids of line ``idx``'s copies, from the pick's ``pick_line_ids``
    (one list per candidate). None when the record carries no such list."""
    lines = payload.get("pick_line_ids") or []
    if len(lines) != n or not 0 <= idx < n:
        return None
    return [str(i) for i in lines[idx]]


async def _arm_bound_delete(
    todo_id: str,
    text: str,
    noun: str,
    original_message: str,
    session_id: Optional[str],
    user_id: Optional[str],
    payload: Dict[str, Any],
    intent_service: Any,
    copies: int = 1,
    copy_ids: Optional[Sequence[str]] = None,
    due: str = "",
    question: Optional[str] = None,
    clear_resolved: bool = False,
    decline: Optional[str] = None,
) -> Dict[str, Any]:
    """A bound pick → the #1666 title-bound confirm, row bound BY ID. The
    row is re-read first: a pick that names a row gone since the ask gets
    the #1987 didn't-find line, nothing armed.

    Issue 2735: ``copy_ids`` are the copies an ordinal answer to a grouped confirm
    may name, in list order (the whole group, or its overdue copies after "the overdue
    one"), stored on the record; ``due`` is the one-row confirm's date words;
    ``question`` replaces the grouped confirm's words (CXO's "one of your 2 overdue …"),
    and ``decline`` is the "no" that goes with a question passed in (issue 2761).

    Issue 2740 (Arch): ``clear_resolved`` marks a confirm armed from a CLEAR pick, so
    the clear gate passes the yes to the bound id whatever the first message said."""
    from services.intent_service.destructive_confirm import _armed_todo_delete
    from services.intent_service.todo_handlers import _delete_confirm_question

    principal = str(user_id) if user_id else payload.get("user_id")
    try:
        todo_user_id = UUID(str(principal))
    except (ValueError, TypeError):
        return {
            "message": "I need you to be logged in to delete to-dos. Nothing has been changed.",
            "intent_data": {
                "category": "execution",
                "action": CLARIFY_DELETE_PICK_WORKFLOW,
                "error_type": "AuthenticationRequired",
            },
        }
    todo_service = intent_service.todo_handlers.todo_service
    try:
        todos = await todo_service.list_todos(user_id=todo_user_id, include_completed=False)
    except Exception as e:  # silent-ok: error-logged with exc_info; honest no-op copy, nothing armed, nothing deleted
        logger.error("delete_todo_pick_list_failed", error=str(e), exc_info=True)
        return {
            "message": (
                "I couldn't look up your to-dos just now, so I haven't deleted anything. "
                "Try again in a moment."
            ),
            "intent_data": {"category": "execution", "action": CLARIFY_DELETE_PICK_WORKFLOW},
        }
    row = next((t for t in todos or [] if str(t.id) == str(todo_id)), None)
    if row is None:
        return {
            "message": (
                f'I can\'t find "{text}" anymore — it may already have been removed. '
                "Say 'show my to-dos' to see the list — nothing has been deleted."
            ),
            "intent_data": {
                "category": "execution",
                "action": CLARIFY_DELETE_PICK_WORKFLOW,
                "pick_target_gone": True,
            },
        }
    position = next(i + 1 for i, t in enumerate(todos) if str(t.id) == str(row.id))
    intent = Intent(
        category=IntentCategory.EXECUTION,
        action="delete_todo",
        original_message=original_message,
        confidence=1.0,
        context={"original_message": original_message},
    )
    if clear_resolved:
        from services.intent_service.reminder_clear import CLEAR_FAMILY_RESOLVED_KEY

        intent.context[CLEAR_FAMILY_RESOLVED_KEY] = True
    # Issue 2046: one confirm form on every leg. ``noun`` here scopes the
    # CANDIDATES ("todo" = every active row); the COPY noun is the user's
    # own word — "reminder" unless they said "to-do".
    from services.intent_service.reminder_copy import (
        copy_noun,
        delete_confirm_question,
        delete_summary_phrase,
    )

    copy = "reminder" if noun == "reminder" else copy_noun(original_message)
    one_row_tag = ""  # issue 2821: "no due date", for the undated line of a shared title
    if copies > 1:
        # #2219 (CXO 11-06 08:30): one copy of a grouped line says the count; the
        # #2019 cap holds, so the confirm deletes exactly this one row.
        # Issue 2794 (CXO): the plain grouped question says the line's date when
        # another open row has this title on another line. A question passed in (the
        # overdue form) already says its date; the result line needs it either way.
        from services.intent_service.todo_handlers import (
            grouped_delete_confirm_question,
            grouped_delete_decline_line,
            shared_title_due,
        )

        line_due = shared_title_due(row, todos, copy_ids)
        if decline is None:
            # Issue 2761: every grouped question carries its own decline. The plain
            # question's is built here (with the question's date, issue 2794); the
            # overdue form's comes in with its question.
            decline = grouped_delete_decline_line(row.text, copies, copy, line_due)
        question = question or grouped_delete_confirm_question(row.text, copies, copy, line_due)
    else:
        if not due and noun != "reminder":
            # Issue 2794: a single dated row whose title another line shares says its
            # date, however it was named (a number here; "the overdue one" in 2735).
            from services.intent_service.todo_handlers import shared_title_one_row_due

            due = shared_title_one_row_due(row, todos)
            if not due:
                # Issue 2821 (CXO): the undated line of a title a dated line shares.
                from services.intent_service.todo_handlers import (
                    shared_title_one_row_undated_tag,
                )

                one_row_tag = shared_title_one_row_undated_tag(row, todos)
        question = (
            delete_confirm_question(row.text, copy, due=due, tag=one_row_tag)
            if due or one_row_tag
            else _delete_confirm_question([row.text], [], copy)
        )
        if decline is None and (due or one_row_tag):
            # Issue 2821 (CXO): the "no" names the line the question named.
            from services.intent_service.todo_handlers import one_row_delete_decline_line

            decline = one_row_delete_decline_line(row.text, copy, due or one_row_tag)
    summary = delete_summary_phrase(row.text, copy)
    gate = _armed_todo_delete(
        intent, row, position, question=question, summary=summary, noun=copy, decline=decline
    )
    if copies > 1:
        from services.intent_service.destructive_confirm import (
            GROUP_COPY_IDS_KEY,
            RESOLVED_TODO_CONTEXT_KEY,
        )

        intent.context[RESOLVED_TODO_CONTEXT_KEY]["copies"] = copies
        if line_due:
            intent.context[RESOLVED_TODO_CONTEXT_KEY]["line_due"] = line_due
        if copy_ids and len(copy_ids) > 1:
            intent.context[RESOLVED_TODO_CONTEXT_KEY][GROUP_COPY_IDS_KEY] = [
                str(i) for i in copy_ids
            ]
    elif due or one_row_tag:
        # Issue 2821: the one-row question said its date (or "no due date"); the result
        # says it too.
        from services.intent_service.destructive_confirm import ONE_ROW_DUE_KEY
        from services.intent_service.destructive_confirm import (
            RESOLVED_TODO_CONTEXT_KEY as _RESOLVED_KEY,
        )

        intent.context[_RESOLVED_KEY][ONE_ROW_DUE_KEY] = due or one_row_tag
    confirmation = gate.offer
    assert confirmation is not None  # _armed_todo_delete always arms (the offer leg)
    intent_service.workflow_offer_service.set_pending_offer(
        session_id, confirmation.offer, user_id=user_id
    )
    logger.info("delete_todo_pick_bound", session_id=session_id, todo_id=str(row.id))
    return {
        "message": question,
        "intent_data": {
            "category": "execution",
            "action": "delete_todo",
            "delete_todo_pick_bound": True,
            "destructive_confirmation_pending": True,
        },
        "requires_clarification": True,
    }


async def _complete_bound(
    line_ids: List[str],
    text: str,
    noun: str,
    original_message: str,
    session_id: Optional[str],
    user_id: Optional[str],
    payload: Dict[str, Any],
    intent_service: Any,
) -> Dict[str, Any]:
    """#2219 row 3: a bound complete pick. The person chose the line from the
    list Piper asked over, so the answer completes it (reversible; Gap B on an
    explicit answer). A line with more than one open copy asks the built
    one-or-all question instead (``todo_line_pick``). Rows are re-read first; a
    line gone since the ask is said, never replaced by another row."""

    data = {"category": "execution", "action": "complete_todo", "complete_todo_pick_bound": True}
    principal = str(user_id) if user_id else payload.get("user_id")
    try:
        todo_user_id = UUID(str(principal))
    except (ValueError, TypeError):
        return {
            "message": "I need you to be logged in to complete to-dos. Nothing has been changed.",
            "intent_data": {**data, "error_type": "AuthenticationRequired"},
        }
    todo_service = intent_service.todo_handlers.todo_service
    try:
        todos = await todo_service.list_todos(user_id=todo_user_id, include_completed=False)
    except (
        Exception
    ) as e:  # silent-ok: error-logged with exc_info; honest no-op copy, nothing changed
        logger.error("complete_todo_pick_list_failed", error=str(e), exc_info=True)
        return {
            "message": (
                "I couldn't look up your to-dos just now, so I haven't changed anything. "
                "Try again in a moment."
            ),
            "intent_data": data,
        }
    by_id = {str(t.id): t for t in todos or []}
    rows = [by_id[str(i)] for i in line_ids if str(i) in by_id]
    if not rows:
        return {
            "message": (
                f'I can\'t find "{text}" on your list anymore. '
                "Say 'show my to-dos' to see the list — nothing has been changed."
            ),
            "intent_data": {**data, "pick_target_gone": True},
        }
    if len(rows) > 1:
        from services.intent_service.todo_handlers import shared_title_line_tag
        from services.intent_service.todo_line_pick import (
            GROUP_LINE_PENDING_FLAG,
            arm_group_line_question,
        )

        question = arm_group_line_question(
            VERB_COMPLETE,
            rows,
            noun,
            original_message,
            session_id,
            intent_service.workflow_offer_service,
            principal,
            # Issue 2794: name the line when another open row has this title elsewhere.
            tag=shared_title_line_tag(rows[0], todos, [t.id for t in rows]),
        )
        if question is None:  # nothing could pop an answer: change nothing (todo_handlers' words)
            return {
                "message": (
                    f'"{rows[0].text}" is on your list {len(rows)} times, and I need a '
                    "session to ask which you mean. Nothing has been changed."
                ),
                "intent_data": data,
            }
        return {
            "message": question,
            "intent_data": {**data, GROUP_LINE_PENDING_FLAG: True},
            "requires_clarification": True,
        }
    completed = await todo_service.complete_todo(
        todo_id=UUID(str(rows[0].id)), user_id=todo_user_id
    )
    if not completed:
        return {
            "message": "I couldn't complete that to-do. It might have been deleted.",
            # #2318: a caller adding to a success (clear's disclosure) reads this.
            "intent_data": {**data, "complete_failed": True},
        }
    logger.info("complete_todo_pick_bound", session_id=session_id, todo_id=str(rows[0].id))
    # Issue 2821: say which line it was when another open line shares the title. The
    # tag is read from the list as it stood before this row was completed.
    from services.intent_service.todo_handlers import (
        completed_line_naming_its_line,
        shared_title_line_tag,
    )

    tag = shared_title_line_tag(rows[0], todos, [rows[0].id])
    return {"message": completed_line_naming_its_line(completed, tag), "intent_data": data}


async def run_clarify_delete_todo_pick_workflow(
    session_id: str,
    user_id: Optional[str] = None,
    context: Optional[Dict[str, Any]] = None,
) -> Any:
    """Generic-accept landing for the pick (registered
    ``clarify_delete_todo_pick``, action_triggered=False): a bare "yes"
    names no candidate — re-ask and re-arm. effect: READ (nothing written;
    the bind happens on an ANSWERED turn at the pop seam)."""
    ctx = context or {}
    payload = ctx.get("pending_action") or {}
    intent_service = ctx.get("intent_service")
    if payload.get("kind") != DELETE_PICK_KIND or intent_service is None:
        logger.error(
            "delete_todo_pick_missing_or_foreign_payload",
            kind=payload.get("kind"),
            has_intent_service=intent_service is not None,
        )
        return None
    noun = payload.get("noun") or "todo"
    verb = payload.get("verb") or VERB_DELETE
    texts = payload.get("pick_display") or payload.get("pick_texts") or []
    from services.intent_service.overdue_copy_narrowing import NUMBER_ONLY_TAIL

    question = "Just so I get it right:\n" + render_pick_question(
        noun,
        texts,
        0,
        verb=verb,
        labels=payload.get("pick_labels"),
        tail=(
            NUMBER_ONLY_TAIL
            if payload.get("pick_due_words")
            else same_title_tail(payload.get("pick_texts"))
        ),
        hidden=int(payload.get("pick_hidden") or 0),  # issue 2744
    )
    intent_service.workflow_offer_service.set_pending_offer(
        session_id,
        {
            "workflow_type": CLARIFY_DELETE_PICK_WORKFLOW,
            "question": question,
            "pending_action": dict(payload),
            "decline_message": _decline_message(noun, verb),
        },
        user_id=user_id,
    )
    return {
        "message": question,
        "intent_data": {
            "category": "execution",
            "action": CLARIFY_DELETE_PICK_WORKFLOW,
            PICK_PENDING_FLAG: True,
        },
        "requires_clarification": True,
    }
