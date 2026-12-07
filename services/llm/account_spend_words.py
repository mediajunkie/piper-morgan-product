"""Issue 2547: the lines a person reads about their spending limit. CXO's words.

Sources: CXO's mails 01M95WCCG4 (lines 1 to 6), 01M95X4Q36 (lines 1 and 3 in two
forms) and 01M98GFH7N (the form after a handler replied without a model). Code picks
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

from typing import List, Optional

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
        # Lead's draft on CXO's pattern, sent for CXO's read (she said she would send
        # this variant once the carrier shape was confirmed).
        (UNREADABLE, "after_handler"): (
            "I couldn't use a model for the rest of this: I couldn't check your spending "
            f"count just now. What's above was done without one. {TRY_AGAIN}"
        ),
    }
    return lines[(kind, form)]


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
        form = "part_way" if turn.refused_part_way else "after_handler"
        return [refusal_line(turn.refused, form)]
    if turn.warning_percent is not None:
        return [warning_line(turn.warning_percent)]
    return []


# The whole-request forms as constants, for an HTTP error's detail (the page-line guard
# takes a literal or an upper-case constant there, never a call).
CAP_FIRST_LINE = refusal_line(CAP, "first")
UNREADABLE_FIRST_LINE = refusal_line(UNREADABLE, "first")


def precheck_line(kind: Optional[str]) -> Optional[str]:
    """The whole reply for a turn stopped before it started, or None to let it run."""
    return refusal_line(kind, "first") if kind else None
