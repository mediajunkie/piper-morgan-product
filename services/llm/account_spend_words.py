"""Issue 2547: the lines a person reads about their spending limit. CXO's words.

Sources: CXO's mails 01M95WCCG4 (lines 1 to 6), 01M95X4Q36 (lines 1 and 3 in two
forms), 01M98GFH7N (the form after a handler replied without a model) and 01M98H67TN
(its count-unreadable variant). Code picks
the line from facts the turn holds; no model writes, picks or sees any of them.

Which form (Arch, mail 01M98GHKM1):
- ``first``: the turn made no model call and nothing else replied. Used by the check
  before the turn starts, where no handler runs.
- ``part_way``: at least one model call in the turn was sent before the refusal.
  Appended after the reply.
- ``after_handler``: the turn's first model call was refused and something replied
  without a model. Appended after that reply, which is never replaced or edited.
"""

from __future__ import annotations

from typing import Any, List, Optional, Sequence, Tuple

from services.llm.spend_cap import ACCOUNT_PERIOD

CAP = "cap"
UNREADABLE = "unreadable"

_PERIOD_PHRASE = {"day": "today", "month": "this month"}
SETTINGS_POINTER = "You can change the limit in Settings, under Spending limit."
TRY_AGAIN = "Please try again in a little while."


def period_phrase() -> str:
    return _PERIOD_PHRASE[ACCOUNT_PERIOD]


def refusal_line(kind: str, form: str) -> str:
    """The line for a refused call. ``kind`` is ``cap`` or ``unreadable``; ``form`` is
    ``first``, ``part_way`` or ``after_handler``."""
    period = period_phrase()
    lines = {
        (CAP, "first"): (
            f"I've stopped for now: this would take you past your spending limit for {period}. "
            f"Nothing was sent. {SETTINGS_POINTER}"
        ),
        (CAP, "part_way"): (
            f"I stopped part way: the rest would take you past your spending limit for {period}. "
            f"What's above is as far as I got. {SETTINGS_POINTER}"
        ),
        (CAP, "after_handler"): (
            "I couldn't use a model for the rest of this: it would take you past your "
            f"spending limit for {period}. What's above was done without one. {SETTINGS_POINTER}"
        ),
        (UNREADABLE, "first"): (
            "I couldn't check your spending count just now, so I haven't made this request. "
            f"Nothing was sent. {TRY_AGAIN}"
        ),
        (UNREADABLE, "part_way"): (
            "I stopped part way because I couldn't check your spending count. "
            f"What's above is as far as I got. {TRY_AGAIN}"
        ),
        # Passed by CXO as drafted (mail 01M98H67TN).
        (UNREADABLE, "after_handler"): (
            "I couldn't use a model for the rest of this: I couldn't check your spending "
            f"count just now. What's above was done without one. {TRY_AGAIN}"
        ),
    }
    return lines[(kind, form)]


def summary_stopped_line(kind: str) -> str:
    """CXO's words (mail 01M98NEH20) for a file summary the limit stopped before it was
    written: the digest calls were sent, and nothing a person can read exists. Said
    alone, as the whole reply: no "above", no other form after it."""
    period = period_phrase()
    if kind == CAP:
        return (
            "I stopped part way through this file: finishing would take you past your "
            f"spending limit for {period}, so I don't have a summary to give you. "
            f"{SETTINGS_POINTER}"
        )
    return (
        "I stopped part way through this file because I couldn't check your spending "
        f"count, so I don't have a summary to give you. {TRY_AGAIN}"
    )


def summary_refusal_for_turn() -> Optional[str]:
    """For the file summary's own error path (Arch, mail 01M98N6KAR): if a call in this
    turn was refused for the spending limit or an unreadable count, the line that
    replaces the summary, else None. It reads the turn's mark and catches nothing, so a
    refusal swallowed further down still reaches the line. It marks the line as said,
    so the reply's tail appends no second form.

    With a call already sent in the turn the line is ``summary_stopped_line``. With
    none sent (the summary's own first call was refused) it is the first form, which
    is true there: nothing was sent."""
    from services.llm.request_key import request_turn_spend

    turn = request_turn_spend()
    if turn is None or turn.refused is None:
        return None
    turn.refusal_said = True
    turn.said_line = (
        summary_stopped_line(turn.refused)
        if turn.paid_calls > 0
        else refusal_line(turn.refused, "first")
    )
    return turn.said_line


def no_answer_line(kind: str) -> str:
    """For a turn the limit stopped after a model call was sent and before anything
    could be replied: there is no "above", and "Nothing was sent" would be false.
    Passed by CXO as drafted (mail 01M998TQ1S), for use only when a call was sent in the
    turn and nothing can be replied."""
    period = period_phrase()
    if kind == CAP:
        return (
            "I stopped part way: the rest would take you past your spending limit for "
            f"{period}, so I don't have an answer to give you. {SETTINGS_POINTER}"
        )
    return (
        "I stopped part way because I couldn't check your spending count, so I don't "
        f"have an answer to give you. {TRY_AGAIN}"
    )


def no_reply_line_for_turn(turn=None) -> Optional[str]:  # type: ignore[no-untyped-def]
    """For a turn that ended with NO reply (it raised, or its reply is empty): if a call
    in it was refused for the spending limit or an unreadable count, the line that is
    the whole reply, else None. Reads the turn's mark and catches nothing (Arch, mail
    01M98N6KAR, and for the route's own catch-all 01M998E8N3). With no model call sent in
    the turn it is the first form, which is true
    there; with one sent it is ``no_answer_line``. Marks the line as said, so the
    reply's tail appends no second form."""
    from services.llm.request_key import request_turn_spend

    # ``turn`` is passed by a caller that is already outside the key binding (the chat
    # route's catch-all) and kept a reference to the turn's record from inside it.
    turn = turn if turn is not None else request_turn_spend()
    if turn is None or turn.refused is None:
        return None
    turn.refusal_said = True
    turn.said_line = (
        no_answer_line(turn.refused) if turn.paid_calls > 0 else refusal_line(turn.refused, "first")
    )
    return turn.said_line


def is_summary_refusal_line(text: str) -> bool:
    """True for any line ``summary_refusal_for_turn`` can return."""
    return any(
        text in (summary_stopped_line(kind), refusal_line(kind, "first"))
        for kind in (CAP, UNREADABLE)
    )


def warning_line(percent: int) -> str:
    """CXO's line 6: once a period, on the reply whose call crossed 80%."""
    return f"You've used about {percent}% of your spending limit for {period_phrase()}."


def spend_lines_for_turn() -> List[str]:
    """The lines to append after this turn's reply, read from the turn's own record in
    the key binding. Empty for a turn with no account, no refusal and no warning."""
    from services.llm.request_key import request_turn_spend

    turn = request_turn_spend()
    if turn is None:
        return []
    if turn.refused is not None:
        if turn.refusal_said:
            return []
        form = "part_way" if turn.refused_part_way else "after_handler"
        return [refusal_line(turn.refused, form)]
    if turn.warning_percent is not None:
        return [warning_line(turn.warning_percent)]
    return []


def said_line_for_turn() -> Optional[str]:
    """The line this turn's reply was given as a whole (by ``summary_refusal_for_turn``
    or ``no_reply_line_for_turn``), or None. Read from the turn's record; it marks
    nothing."""
    from services.llm.request_key import request_turn_spend

    turn = request_turn_spend()
    return turn.said_line if turn is not None else None


# The whole-request forms as constants, for an HTTP error's detail (the page-line guard
# takes a literal or an upper-case constant there, never a call).
CAP_FIRST_LINE = refusal_line(CAP, "first")
UNREADABLE_FIRST_LINE = refusal_line(UNREADABLE, "first")


def give_no_reply_line(result: Any) -> None:
    """``process_intent``'s step for a turn that ended with no reply at all: if the
    turn was refused for the spending limit, its whole reply becomes the line. The first
    form only when no model call was sent in the turn (CXO, mail 01M98PN7ZC); otherwise
    the line that claims no "above". The line is recorded on the result."""
    line = no_reply_line_for_turn()
    if line is not None:
        result.message = line
        result.spend_lines = [line]
        result.spend_lines_whole = True


def append_lines_for_turn(result: Any) -> None:
    """``process_intent``'s last step before the turn is stored: append this turn's
    spending-limit lines to the reply, each after a blank line, and record on the result
    exactly what was put there (Arch 01MA8ETT3B8RA9XKQ9WJ6TBXR6).

    ``result.message`` reads as it always did, so the web reply and the stored turn are
    unchanged. ``result.spend_lines`` is for a surface that must send the lines apart
    from the reply (Slack, outside a direct message: to the sender only); it reads them
    there and never has to recognise them in finished text. ``spend_lines_whole`` is True
    when the one line IS the whole reply.

    A handler that answered with a line this module handed it whole (the file summary's
    refusal) appended nothing, so that line is recorded here when it is in the reply. It
    is the whole reply by its pins; if a handler ever wraps it, it is still recorded, and
    the surface sees that it is not a suffix."""
    recorded = list(getattr(result, "spend_lines", None) or [])
    for line in spend_lines_for_turn():
        result.message = f"{result.message}\n\n{line}"
        recorded.append(line)
    said = said_line_for_turn()
    if not recorded and said and said in result.message:
        recorded = [said]
        result.spend_lines_whole = result.message == said
    result.spend_lines = recorded


def precheck_line(kind: Optional[str]) -> Optional[str]:
    """The whole reply for a turn stopped before it started, or None to let it run."""
    return refusal_line(kind, "first") if kind else None


# --- the Settings page (CXO's body v3, mail 01M98H67TN) ---------------------------------

PAGE_TITLE = "Spending limit"
PAGE_PATH = "/settings/spending-limit"
PAGE_BODY = (
    "Piper counts what its requests cost on your own keys and stops at about this limit. "
    "The limit is one total for everything Piper runs on your keys. "
    "This is Piper's count of its own requests, not your provider's bill, and two requests "
    "at once can run slightly over. "
    "Checking a key when you save it isn't counted, and the limit never stops it. "
    "The limit covers requests made while you're signed in. "
    "Check the bill with your provider."
)
_PERIOD_NOUN = {"day": "day", "month": "month"}
FIELD_LABEL = f"Limit for each {_PERIOD_NOUN[ACCOUNT_PERIOD]}"
SAVE_BUTTON = "Save limit"
SAVED_LINE = "Limit saved. It applies from your next message."
# CXO's mail 01M98HWGWR: the load-failed line passed as drafted, the card's description
# is hers, and "today" stands where her template gave "this day".
LOAD_FAILED_LINE = (
    "I couldn't read your spending limit just now. Please try again in a little while."
)
CARD_DESCRIPTION = "See Piper's count of what your requests have cost, and change your limit"
# CXO, mail 01M98KARY1: for a save whose answer never arrived or couldn't be understood.
# The request may have reached the server, so the line claims neither "saved" nor
# "it is still $X".
SAVE_UNCONFIRMED_LINE = (
    "I couldn't confirm that your limit was saved. Reload this page to see the limit in force."
)
_USED_PERIOD = {"day": "today", "month": "this month"}


def dollars(amount: float) -> str:
    return f"${amount:,.2f}"


def used_line(used_usd: float) -> str:
    """Beside the field. "About", always: it is Piper's count, not a bill."""
    return f"Used so far {_USED_PERIOD[ACCOUNT_PERIOD]}: about {dollars(used_usd)}"


# ── Issue 2651: where today's count went (CXO's words, mail 01M9P9KRXN) ─────────────
SPLIT_HEADING = "Where today's count went"
SPLIT_EMPTY_LINE = "Nothing counted yet today."
SPLIT_FAILED_LINE = "I couldn't read which provider answered. The total above is still right."

# The provider legs' own names, as a person reads them. An unknown label is shown as
# stored: it is Piper's own string, never a person's text.
_PROVIDER_NAMES = {"anthropic": "Anthropic", "openai": "OpenAI"}

# Arch (mail 01M9PDCF24): a remainder of half a cent or less shows no row.
_UNSPLIT_FLOOR_USD = 0.005


def split_row_line(provider: str, model: str, usd: float) -> str:
    return f"{_PROVIDER_NAMES.get(provider, provider)}, {model}: about {dollars(usd)}"


def unsplit_line(usd: float) -> str:
    return f"Not split by model: about {dollars(usd)}"


def split_exceeds_total(total_usd: float, rows: Sequence[Tuple[str, str, float]]) -> bool:
    """True when the split rows add up to more than the total, which should never
    happen. The caller logs it once; the page shows the rows and no "not split" line."""
    return round(sum(usd for _, _, usd in rows) - total_usd, 6) > _UNSPLIT_FLOOR_USD


def _shown_cents(usd: float) -> int:
    """The cents ``dollars`` shows for an amount."""
    return int(round(float(f"{usd:.2f}") * 100))


def _cents_that_add_up(total_usd: float, amounts: Sequence[float]) -> Optional[List[int]]:
    """Each amount in whole cents, so that they add up to the total as the page shows it
    (CXO, mail 01M9SBC9AS: a person who adds the rows must get the total). Each amount
    is rounded down to the cent, and the cents still missing go one each to the amounts
    with the largest part left over; ties go to the earlier line.

    None when that cannot be done by moving each line less than a cent: the amounts are
    more than the shown total, or fall short of it by more than a cent a line. The
    caller then shows each amount rounded on its own, as before."""
    target = _shown_cents(total_usd)
    exact = [max(round(usd * 100, 4), 0.0) for usd in amounts]
    floors = [int(c) for c in exact]
    missing = target - sum(floors)
    if missing < 0 or missing > len(floors):
        return None
    by_left_over = sorted(range(len(exact)), key=lambda i: (-(exact[i] - floors[i]), i))
    for i in by_left_over[:missing]:
        floors[i] += 1
    return floors


def split_lines(total_usd: float, rows: Sequence[Tuple[str, str, float]]) -> List[str]:
    """The lines under the heading, from the day's total and its split rows
    ``(provider, model, usd)``. The total is the headline and the limit's source; these
    lines only say where it went. "Not split by model" is the total minus the rows, at
    no less than zero, and is left out at half a cent or under. With no row and nothing
    left over, the one line says nothing was counted.

    The shown amounts add up to the shown total (``_cents_that_add_up``), whenever each
    line can get there by less than a cent."""
    # Rounded to the stored precision first, so 0.425 - 0.42 is half a cent and not a hair over.
    remainder = max(round(total_usd - sum(usd for _, _, usd in rows), 6), 0.0)
    show_unsplit = remainder > _UNSPLIT_FLOOR_USD
    amounts = [usd for _, _, usd in rows] + ([remainder] if show_unsplit else [])
    cents = _cents_that_add_up(total_usd, amounts)
    shown = [c / 100 for c in cents] if cents is not None else amounts
    lines = [split_row_line(provider, model, usd) for (provider, model, _), usd in zip(rows, shown)]
    if show_unsplit:
        lines.append(unsplit_line(shown[-1]))
    return lines or [SPLIT_EMPTY_LINE]


def save_failed_line(current_cap_usd: float) -> str:
    """For a save that failed and for a value that can't be a limit: both leave the
    limit where it was, which is what the line says."""
    return f"I couldn't save that limit. It is still {dollars(current_cap_usd)}. Please try again."
