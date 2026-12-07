"""Issue 2135, ADR-086: the words of "What Piper may do", written by code.

CXO's words (``docs/internal/design/v1-what-piper-may-do-cxo-2026-12-05.md``). Nothing
here is model text, and nothing here decides anything: it turns a ``Grant`` into what
the person reads. The page, its API and any chat answer about grants render from this
one module so they cannot say different things.

WHICH ROWS A PERSON SEES (CXO and PPM, 2026-12-05; ADR-086 decision 2): a row is shown
only for a capability with behaviour the person can actually meet. No row is ever
shown "Off" for something that cannot happen, and there are no "coming soon" rows.
In the first build that is one row, ``act_without_asking``: it is live today (a
person turns it on by saying so in chat), it is shown with its true state, it can be
turned off here, and it cannot be turned on here. ``unprompted_updates`` and
``hints`` join ``SHOWN`` in the change that gives each a behaviour a person can meet.

WORDS THAT MUST NOT APPEAR (CXO): trust level, trust stage, score, earned, autonomy.

THE DELETE PROMISE says exactly what is pinned and no more (CXO's words, mail
01M94R3WC7; Arch and HOST: a promise that matches its pin can be kept, "anything"
can't). ``DELETE_PROMISE_COVERS`` is the set of chat actions it stands for, and
``tests/unit/services/trust/test_delete_still_asks_2135.py`` pins that each of them
still asks with every capability granted and that they are ALL the removal-named
destructive actions. A new one fails that test until the sentence is reviewed. Not
promised, on purpose: archiving a project (reversible; its own confirm when live) and
forgetting what a word means (an ordinary change that makes Piper ask again).
"""

from dataclasses import dataclass
from typing import List, Optional

from services.trust.grants import ACT_WITHOUT_ASKING, CAPABILITIES, Grant

PAGE_PATH = "/settings/what-piper-may-do"
PAGE_TITLE = "What Piper may do"
DELETE_PROMISE = (
    "Piper will still always ask before deleting or cancelling your to-dos and reminders, "
    "or unlinking a repository."
)
ROW_DELETE_PROMISE = (
    "It will still always ask before deleting or cancelling your to-dos and reminders, "
    "or unlinking a repository."
)
# The chat actions the promise stands for: every one that deletes, removes or cancels a
# to-do or a reminder (``delete_item`` and ``delete_items`` are other names for those),
# and the unlink of a repository.
DELETE_PROMISE_COVERS = frozenset(
    {
        "cancel_reminder",
        "cancel_todo",
        "delete_item",
        "delete_items",
        "delete_reminder",
        "delete_todo",
        "remove_reminder",
        "remove_todo",
        "unlink_repo",
    }
)
PAGE_INTRO = (
    "This is what Piper may do without being asked. Anything not listed, Piper doesn't do. "
    + DELETE_PROMISE
)
CONNECTED_APPS_LINE = (
    "Apps you've connected to Piper, such as Claude, are managed under Connected apps."
)

# Registry name -> (plain name, the one line under it, the phrase for "stop {phrase}").
_WORDS = {
    ACT_WITHOUT_ASKING: (
        "Doing routine things without asking first",
        "Piper may do small routine changes without checking with you each time. "
        + ROW_DELETE_PROMISE,
        "doing small routine changes without asking first",
    ),
}

# The rows a person can meet today, in page order.
SHOWN = (ACT_WITHOUT_ASKING,)

STATE_ON = "On"
STATE_OFF = "Off"
ON_SAID_SO_LINE = "Piper has been doing this since you said so."
CANT_TURN_ON_HERE_LINE = "You can't turn this on from here right now."
TURN_OFF_BUTTON = "Turn off"

TURNED_OFF_LINE = "Turned off. Piper will stop {phrase} from your next message."
# CXO, mail 01M94PRXFX: the thing the person tried to stop is still happening, so the
# line says so first. No sentence about deletes still asking (true, but it would read
# as "so it's fine").
TURN_OFF_FAILED_LINE = "I couldn't turn that off just now. It is still on. Please try again."
# NEW WORDS, for CXO's read (the design gives a line for a failed save, none for a
# failed load): the page must not show a state it could not read.
LOAD_FAILED_LINE = (
    "I couldn't read what Piper may do just now, so nothing is shown here. Nothing has "
    "changed. Please reload the page."
)


@dataclass(frozen=True)
class Row:
    """One capability as the page shows it."""

    capability: str
    name: str
    line: str
    on: bool
    state: str
    how_line: Optional[str]
    can_turn_off: bool
    turn_off_button: Optional[str]


def phrase_for(capability: str) -> str:
    return _WORDS[capability][2]


def turned_off_line(capability: str) -> str:
    return TURNED_OFF_LINE.format(phrase=phrase_for(capability))


def row_for(grant: Grant) -> Row:
    name, line, _phrase = _WORDS[grant.capability]
    if grant.granted:
        return Row(
            capability=grant.capability,
            name=name,
            line=line,
            on=True,
            state=STATE_ON,
            how_line=ON_SAID_SO_LINE,
            can_turn_off=True,
            turn_off_button=TURN_OFF_BUTTON,
        )
    return Row(
        capability=grant.capability,
        name=name,
        line=line,
        on=False,
        state=STATE_OFF,
        how_line=CANT_TURN_ON_HERE_LINE,
        can_turn_off=False,
        turn_off_button=None,
    )


def rows_for(grants: List[Grant]) -> List[Row]:
    """The rows the page shows, in page order: only capabilities in ``SHOWN``."""
    by_name = {g.capability: g for g in grants}
    return [row_for(by_name[c]) for c in SHOWN if c in by_name]


assert set(SHOWN) <= set(CAPABILITIES) and set(SHOWN) <= set(_WORDS)
