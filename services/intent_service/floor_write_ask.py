"""#2219 row 3: a write the classifier filed under a floor category asks, never writes.

Served on alpha 0d4938cf23: after "show my todos", "complete the second one" was
classified CONVERSATION/complete_todo. The #911 Action Gate is category-keyed, so
the turn went to the floor, which can't write and said "If you'd like me to mark
"high task" as complete, just tell me directly." Nothing was written.

Arch 11-06 10:48 (decisions.log): the gate's own predicate,
``IntentService._requires_canonical_handler``, now sends an action whose rail
entry declares a non-READ effect to its handler whatever the category. One
binding condition: a write under a floor category is a contradictory emission
(the classifier said "conversation" and named a write), so its meaning is
uncertain. Such a turn is MARKED (``FLOOR_WRITE_MARK_KEY`` in the intent's
context, set on the main path only when the category alone would have sent it
to the floor, and never on a router emission). On a marked turn no op writes:

- the rail's one consent decision is CONFIRM for every non-READ op, so each
  arms its #1190 yes/no (the delete, unlink and close/reopen builders as today;
  any other write the generic carrier), and "yes" re-dispatches the original
  intent unmarked (``run_confirm_pending_action_workflow`` drops the mark);
- complete names the one row it would complete, in CXO's words ('Mark "high
  task" as done? (yes/no)'); when it can't name one, it picks over the numbered
  list just shown (``delete_todo_pick.arm_complete_pick``), or with no list shown
  shows the list and arms the pick over it (#2321). #2304: this is
  complete_todo's ``WorkflowEntry.write_ask`` (``complete_todo_write_ask``), read
  by the rail like every write's words;
- the #1605 clear-family flow, the one passthrough that could write on its
  first turn (a stored "complete" default, or the trust-inferences auto-apply),
  asks instead (``reminder_clear``, its existing always-ask questions).

The target is read with the complete handler's own extractors and matcher; no
new pattern. A positional-only target ("the second one") names nothing, as in
the delete gate (``destructive_confirm._is_positional_only``).
"""

from __future__ import annotations

from contextvars import ContextVar
from typing import Any

import structlog

from services.domain.models import Intent
from services.intent_service.reminder_copy import markdown_literal

logger = structlog.get_logger(__name__)

# The context flag. Set by the main path (IntentService), read by the rail and
# the clear-family flow, dropped by the confirmed "yes".
FLOOR_WRITE_MARK_KEY = "floor_category_write"


# Issue 2746 (Arch 01MAB7WRS21A7V9QAW4WC57YSD): the turn's own record that it was marked,
# for a reader that does not hold the intent (the release line, at the end of the turn).
# A bare fact in a context variable; read and cleared once a turn.
_marked_this_turn: ContextVar[bool] = ContextVar("floor_category_write_this_turn", default=False)


def mark_floor_category_write(intent: Intent) -> None:
    """Mark the turn (copy-on-write: never mutate a context dict others share)."""
    intent.context = dict(intent.context or {})
    intent.context[FLOOR_WRITE_MARK_KEY] = True
    _marked_this_turn.set(True)


def take_marked_this_turn() -> bool:
    """Was this turn marked? Read and clear."""
    marked = _marked_this_turn.get()
    if marked:
        _marked_this_turn.set(False)
    return marked


def is_floor_category_write(intent: Any) -> bool:
    return bool((getattr(intent, "context", None) or {}).get(FLOOR_WRITE_MARK_KEY))


def unmark_floor_category_write(intent: Any) -> None:
    """The confirmed "yes" is the person's own answer: the intent runs unmarked."""
    context = getattr(intent, "context", None)
    if context and FLOOR_WRITE_MARK_KEY in context:
        intent.context = dict(intent.context or {})
        intent.context.pop(FLOOR_WRITE_MARK_KEY, None)


def leads_with_pronoun(name: str) -> bool:
    """Issue 2734: the captured name's first word is a pronoun ("it off for me?",
    "that one for me"). Such a name points at something said elsewhere; it is not a
    title to quote back. The pronoun set is the handler's own (``_PRONOUN_TARGET_HEADS``)."""
    from services.intent_service.todo_handlers import _PRONOUN_TARGET_HEADS

    words = [w.strip(".,!?;:\"'“”‘’") for w in (name or "").lower().split()]
    words = [w for w in words if w]
    return bool(words) and words[0] in _PRONOUN_TARGET_HEADS


def complete_not_found_statement(name: str) -> str:
    """CXO's words (11-06 11:28), verbatim: a named complete that matches nothing."""
    return (
        f'I couldn\'t find a to-do called "{markdown_literal(name)}", so nothing was changed. '
        'Say "show my to-dos" to see them.'
    )


def complete_confirm_question(text: str) -> str:
    """CXO's words (11-06), verbatim."""
    return f'Mark "{markdown_literal(text)}" as done? (yes/no)'


def one_item_completed_line(text: str) -> str:
    """CXO's words (2026-12-04, mail 01M90V6N7J), verbatim: the line after a ``yes`` to
    the one-item confirm above. The person confirmed one todo by name, so the reply
    says that and nothing else: no count, no list of the todos they did not touch."""
    return f'Marked "{markdown_literal(text)}" as done.'


def one_item_declined_line(text: str) -> str:
    """CXO's words (2026-12-04, mail 01M90PF6W4; ruled for every road in mail
    01MAW1V761CZDYVQ0P6RC6E481, issue 2868), verbatim: the line after a ``no`` to
    the one-item confirm. The title as stored."""
    return f'Okay — I won\'t mark "{markdown_literal(text)}" done. Nothing has been changed.'


def one_item_gone_line(text: str) -> str:
    """CXO's words (2026-12-04, mail 01M90VTD60), verbatim: the todo named in the
    one-item confirm was gone by the time the ``yes`` arrived."""
    return f"I couldn't mark \"{markdown_literal(text)}\" done. It's no longer there, so nothing has been changed."


#: Issue 2862: the opening of the list-and-question reply when a complete named no
#: row and gave no number. CXO's line (mail 01MATRCYTMMEEPST50DGGY6XY6), from clear's
#: own (``clear_todos.NO_TARGETS_OPENING``) with the verb changed; the noun follows
#: the kind ("reminder").
NO_ROW_NAMED_OPENING = "I'm not sure which {noun} you mean to complete. Here they are:"


def _exact_router_row(intent: Any, todos: Any, said: str) -> Any:
    """The ONE open to-do the router's targets name exactly, or None.

    The same resolver the router's road uses (``resolve_router_targets``), names
    only: no list is known to have been shown here, so every position is unresolved.
    "Exactly" is that resolver's own firm binding with the person's message passed
    (issues 2506 and 2513): a partial name, a title the person did not type, several
    rows, or any target left unresolved all give None, and the caller goes on as it
    did before."""
    from services.intent_service.todo_handlers import TodoIntentHandlers, resolve_router_targets

    args = (getattr(intent, "context", None) or {}).get("inversion_args")
    targets = (
        args.get(TodoIntentHandlers.ROUTER_TODO_TARGETS_KEY) if isinstance(args, dict) else None
    )
    if not isinstance(targets, list) or not targets:
        return None
    tokens = [t for t in targets if isinstance(t, str)]
    if len(tokens) != len(targets):
        return None
    loose: set = set()
    picked, unresolved = resolve_router_targets(
        tokens, list(todos), ordinal_candidates=[], loose=loose, said=said
    )
    if unresolved or len(picked) != 1 or picked[0].id in loose:
        return None
    return picked[0]


async def complete_todo_write_ask(request: Any) -> Any:
    """complete_todo's ``WorkflowEntry.write_ask`` (#2304, Arch 11-06 11:38: the
    #2219 builder moved onto the entry; the rail's entry-identity ``elif`` is gone).

    Writes nothing. Exactly one of: the words of the one row it would complete,
    bound by id ('Mark "x" as done? (yes/no)'); an armed pick over the list just
    shown; a statement; or a passthrough to the complete workflow (a clear-family
    shape, whose flow asks on a marked turn, or no principal, which it declines).
    """
    from services.intent_service.chat_helpers import _coerce_todo_principal
    from services.intent_service.delete_todo_pick import PICK_PENDING_FLAG, arm_complete_pick
    from services.intent_service.destructive_confirm import _is_positional_only
    from services.intent_service.reminder_clear import is_clear_family_passthrough
    from services.intent_service.todo_handlers import (
        BATCH_COMPLETE_IDS_KEY,
        BATCH_COMPLETE_LEFT_KEY,
        BATCH_COMPLETE_TEXTS_KEY,
        ONE_ITEM_CONFIRM_KEY,
        _split_completion_clause,
        resolve_named_todo_target,
    )
    from services.intent_service.write_confirm_words import ConfirmWords, WriteAsk

    intent: Intent = request.intent
    message = request.message
    session_id = request.session_id
    principal = request.principal
    todo_handlers = getattr(request.intent_service, "todo_handlers", None)
    offer_service = getattr(request.intent_service, "workflow_offer_service", None)
    todo_user_id = _coerce_todo_principal(principal)
    original = intent.original_message or (intent.context or {}).get("original_message") or ""
    original = original or message or ""
    if todo_user_id is None or todo_handlers is None:
        return WriteAsk(passthrough=True)  # the workflow's auth decline; it writes nothing
    if session_id and is_clear_family_passthrough(original):
        # #1605's own question owns the shape; on a marked turn it only asks. With
        # no session that flow steps aside, so the shape is resolved here instead.
        return WriteAsk(passthrough=True)

    try:
        todos = await todo_handlers.todo_service.list_todos(
            user_id=todo_user_id, include_completed=False
        )
    except (
        Exception
    ) as e:  # silent-ok: error-logged; an honest no-op turn, nothing armed, nothing written
        logger.error("floor_write_complete_lookup_failed", error=str(e))
        return WriteAsk(
            reply=(
                "I couldn't look up your to-dos just now, so I haven't changed anything. "
                "Try again in a moment."
            )
        )
    if not todos:
        return WriteAsk(
            reply=(
                "You don't have any active to-dos to complete. "
                "Add one with 'add to-do: [task]' first."
            )
        )

    # Issue 2864 change A (Arch, mail 01MATWJBW0AD6ECNGKARFNFRZG): a fresh "complete
    # the overdue one" describes a row; it is never matched to a title. None overdue
    # is said, several are asked about in a pick over those lines, and exactly one
    # takes the one-row confirm below, bound by id.
    from services.intent_service.overdue_reference import (
        asks_for_overdue_row,
        resolve_overdue_reference,
        router_name_targets,
    )
    from services.intent_service.todo_handlers import TodoIntentHandlers

    router_args = (intent.context or {}).get("inversion_args")
    router_targets = (
        router_args.get(TodoIntentHandlers.ROUTER_TODO_TARGETS_KEY)
        if isinstance(router_args, dict)
        else None
    )
    overdue_row = None
    if asks_for_overdue_row(
        original, router_name_targets(router_targets if isinstance(router_targets, list) else [])
    ):
        overdue = await resolve_overdue_reference(
            todo_handlers, todos, original, session_id, todo_user_id, principal, offer_service
        )
        if overdue.row is None:
            return WriteAsk(
                reply=overdue.reply,
                armed=overdue.armed,
                intent_data=(
                    {PICK_PENDING_FLAG: True}
                    if overdue.armed and overdue.kind == "several"
                    else None
                ),
            )
        overdue_row = overdue.row

    primary, _ = _split_completion_clause(original)
    missed_name = None  # a name the person said that matches no open todo
    # Issue 2862 (Arch, mail 01MATQQXT7E6XN6JRB001034WW): the router's targets are
    # read before the message's words. "I finished dust the blinds" drew
    # ``name:dust the blinds`` 6 of 6, yet this ask found no row because its own
    # extractor starts from "complete", "finish" and "mark", and it fell to the
    # no-list pick. One row the person named exactly gets the confirm below; nothing
    # is written without the yes. Anything else takes the path as it was.
    row = overdue_row or _exact_router_row(intent, todos, original)
    gave_position = False  # a number or a position: the no-list opener fits only then
    number = todo_handlers._extract_todo_id(primary) if row is None else None
    if row is not None:
        pass
    elif number is not None:
        # Issue 2854's rule on this road (same mail): a number binds only a line on a
        # list the person was shown. It used to take ``todos[n - 1]`` in stored order
        # and ask about a row the person had not seen numbered. With no list shown
        # the turn falls to the no-list pick below.
        gave_position = True
        from services.intent_service.destructive_confirm import _shown_line_numbering

        shown_lines = _shown_line_numbering(session_id, principal or todo_user_id, todos)
        try:
            idx = int(number) - 1
        except ValueError:
            idx = -1
        line = shown_lines[idx] if 0 <= idx < len(shown_lines) else []
        if len(line) == 1:
            row = line[0]
    else:
        named = todo_handlers._extract_completion_text(primary)
        gave_position = bool(named and _is_positional_only(named))
        if named and not _is_positional_only(named):
            matches = resolve_named_todo_target(named, todos)
            if len(matches) == 1:
                row = matches[0]
            elif not matches and not leads_with_pronoun(named):
                # Issue 2734: "…can you finish it off for me?" gave the name "it off for
                # me?", the tail after the verb, and the reply quoted it as a to-do the
                # person never named. A name that opens with a pronoun and matches no
                # open to-do names nothing: no not-found line; the ask below shows the
                # rows and asks which. Plain words on the captured name, no new pattern.
                missed_name = named

    if row is not None:
        # The yes completes exactly this row, by id (the #1943 confirmed re-entry
        # in handle_complete_todo_targets), never a fresh match on the words.
        intent.context = dict(intent.context or {})
        intent.context.pop(FLOOR_WRITE_MARK_KEY, None)
        intent.context[BATCH_COMPLETE_IDS_KEY] = [str(row.id)]
        intent.context[BATCH_COMPLETE_TEXTS_KEY] = [row.text]
        intent.context[BATCH_COMPLETE_LEFT_KEY] = []
        # Issue 2868 (CXO, mail 01MAW1V761CZDYVQ0P6RC6E481): the question names one
        # to-do, so the yes and the no are answered in the one-item lines, as on the
        # handler's roads. Served on beta 9e9895bb84 the yes read "Marked 1 to-do
        # done: • wax the canoe" and the no "…as done." Only this one-row confirm
        # sets the marker; a confirm over several titles keeps the tally.
        intent.context[ONE_ITEM_CONFIRM_KEY] = True
        logger.info("floor_write_complete_confirm_armed", todo_id=str(row.id))
        return WriteAsk(
            words=ConfirmWords(
                question=complete_confirm_question(row.text),
                summary=f'mark "{row.text}" as done',
                decline=one_item_declined_line(row.text),
            )
        )

    pick_question = arm_complete_pick(
        original, session_id, principal, todo_user_id, todos, offer_service
    )
    if pick_question is not None:
        return WriteAsk(reply=pick_question, armed=True, intent_data={PICK_PENDING_FLAG: True})
    if missed_name:
        # CXO 11-06 11:28: the name the person said (the handler's own extractor)
        # matched nothing and no list was shown. A statement; nothing armed.
        return WriteAsk(reply=complete_not_found_statement(missed_name))
    # #2321 (CXO 11-07 14:30): no list shown and nothing named ("complete the second
    # one"): the #2046 no-list reply, the list grouped as "show my todos" groups it,
    # with the armed question, so a number or a name binds. Nothing armable: the
    # by-name statement, no question.
    from services.intent_service.reminder_copy import copy_noun, noun_word

    noun = copy_noun(original)
    reply, armed = todo_handlers._no_list_ordinal_pick(
        todos,
        noun,
        "complete",
        "",
        original,
        session_id,
        principal,
        offer_service,
        # Issue 2862: "I haven't shown you a numbered list yet" is true only for a
        # person who gave a number or a position. Otherwise the opening says what
        # is so: no row was named.
        opening=None if gave_position else NO_ROW_NAMED_OPENING.format(noun=noun_word(noun)),
    )
    if armed:
        return WriteAsk(reply=reply, armed=True, intent_data={PICK_PENDING_FLAG: True})
    return WriteAsk(reply=reply)
