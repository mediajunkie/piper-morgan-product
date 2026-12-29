"""Issue 2773, the narrow step (Arch, mail 01MAFYHTZPJNTZKT2DBK0B626W).

The router named ``create_todo`` and gave no title ("create a to-do for tomorrow").
Before this, code took the words left over and stored a to-do titled "for tomorrow".
Now the turn writes nothing and arms nothing: it says so, and asks for the whole
to-do in one message. The next message goes through the ordinary router road as a
create with its own title and date.

No question is armed on purpose. A measured run (2026-12-22, mail
01MAFYBACMWMQXG0B6WSXJAFH2) showed that an armed title question cannot tell a title
from a non-answer on the router's reading alone: "hmm, let me think" was stored as a
to-do 6 of 6. The armed question waits on ADR-078's proposed D4a.
"""

from typing import Any

from services.intent_service.reminder_copy import markdown_literal

# CXO's words (mail 01MAFYSPCVPAH7V3C60S18WXP0). Statements: nothing is armed, so
# neither ends as a question and neither offers a way out. The reply never says a date
# was kept (it was not). The example is pinned to store its title and date.
_LEAD = "I haven't added anything yet. Tell me what it should say in one message"
_EXAMPLE = ", for example: 'add a to-do to call the dentist tomorrow'."
NO_TITLE_LINE = _LEAD + _EXAMPLE
# The router's argument keys that may hold the person's date words (measured 12-22:
# ``when`` 5 of 6, ``due_date`` 1 of 6) are the create path's own list,
# ``TodoIntentHandlers.ROUTER_TODO_DUE_KEYS`` (issue 2788: one list; no copy here).


# Issue 2843 (CXO, mail 01MAQTE1G15ABNCNHGHM1BRM93): date words nothing reads. Saying
# them again would get the same reply, so the line names the forms that do read.
_UNREAD_DATE_LINE = (
    "I haven't added anything yet. I couldn't read \"{date_words}\" as a date. Tell me "
    'what it should say in one message, with the date as a day or like "Dec 28"' + _EXAMPLE
)


# Issue 2843 (CXO, mail 01MAQWKWW4546YNJY5G6PNB6PQ): a bare weekday is not read, and
# "on <weekday>" is. Saying the weekday again would get the same reply, so the line
# gives the form that works, with the person's own word.
_WEEKDAY_LINE = _LEAD + ', and say the date as "on {weekday}" or like "Dec 28"' + _EXAMPLE
_WEEKDAYS = frozenset(
    {"monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday"}
)


def _bare_weekday(date_words: str) -> str:
    """The weekday word, as the person typed it, when the date words are one weekday
    (with "by" or "due" at most), the due-date reader does not take them, and it does
    take "on <weekday>". "" otherwise."""
    import string

    from services.intent_service.temporal_utils import read_due_date

    typed = [w.strip(string.punctuation) for w in date_words.split()]
    core = [w for w in typed if w and w.lower() not in ("by", "due")]
    if len(core) != 1 or core[0].lower() not in _WEEKDAYS:
        return ""
    try:
        if read_due_date(date_words) is not None:
            return ""
        if read_due_date(f"on {core[0]}") is None:
            return ""
    except Exception:  # silent-ok: a reader fault keeps the say-it-again line
        return ""
    return core[0]


def _nothing_reads(date_words: str) -> bool:
    """True when neither the due-date reader nor the core time reader reads the words.
    Words with a clock time ("tomorrow at 3pm") are read by the core and keep the
    say-it-again line. So do words made only of the due vocabulary that still read as
    nothing ("in 5"): the line would tell the person to give "a day", and they did.
    A bare weekday is handled before this, by ``_bare_weekday``."""
    import string

    from services.intent_service.temporal_utils import (
        DUE_DATE_WORDS,
        read_due_date,
        read_time_expression,
    )

    words = [w.strip(string.punctuation).lower() for w in date_words.split()]
    if all(w in DUE_DATE_WORDS or w.isdigit() for w in words if w):
        return False
    try:
        return read_due_date(date_words) is None and read_time_expression(date_words) is None
    except Exception:  # silent-ok: a reader fault keeps the say-it-again line
        return False


def no_title_line(date_words: str = "") -> str:
    """The statement. ``date_words``: the router's date words, the person's own, as
    given and never trimmed. Words a reader takes: say the date again. Words nothing
    reads (issue 2843): say so and name the forms that work. Quoted either way, never
    dropped."""
    if not date_words:
        return NO_TITLE_LINE
    weekday = _bare_weekday(date_words)
    if weekday:
        return _WEEKDAY_LINE.format(weekday=weekday)
    if _nothing_reads(date_words):
        return _UNREAD_DATE_LINE.format(date_words=markdown_literal(date_words))
    return f"{_LEAD}, and say the date ({date_words}) again{_EXAMPLE}"


def date_words_of(handlers: Any, intent: Any, original_message: str) -> str:
    """The first date words among the router's arguments that are the person's own
    (the title's word-set guard, issue 2524). "" when there are none."""
    args = _router_args(intent)
    if not isinstance(args, dict):
        return ""
    # Issue 2788: the create path's one reader (the first key whose words are the
    # person's own), not a second loop here.
    one_key = handlers._due_under_one_key(args, original_message)
    return str(handlers._router_due_phrase(one_key, original_message) or "")


def router_gave_no_title(handlers: Any, intent: Any) -> bool:
    """True only on the router's road with no title among its arguments.

    False when the turn has no router arguments (the classifier's road, unchanged
    here), when a confirmed question already bound the title, and when the router gave
    any title at all, including one the honesty guard then refuses (that case keeps
    today's behaviour; it is not "no title")."""
    from services.intent_service.write_confirm_words import bound_write_values

    args = _router_args(intent)
    if not isinstance(args, dict):
        return False
    if bound_write_values(intent, "create_todo").get("text"):
        return False
    return args_hold_no_title(handlers, args)


def args_hold_no_title(handlers: Any, args: Any) -> bool:
    """True when a dict of router arguments names no title: no text key with words, no
    list of titles, no targets. The ONE test of "no title", for the router's road
    (issue 2773) and for a below-floor answer (issue 2860)."""
    if not isinstance(args, dict):
        return False
    for key in handlers.ROUTER_TODO_TEXT_KEYS:
        value = args.get(key)
        if isinstance(value, str) and value.strip():
            return False
    for key in (handlers.ROUTER_TODO_ITEMS_KEY, "titles", handlers.ROUTER_TODO_TARGETS_KEY):
        if args.get(key):
            return False
    return True


def _router_args(intent: Any) -> Any:
    """The router's arguments this gate may read: the turn's own on the router's road,
    else (issue 2860) the arguments of a below-floor create that named no title. The
    second are read only to choose the statement and to quote the person's own date
    words back; nothing is written from them."""
    args = (getattr(intent, "context", None) or {}).get("inversion_args")
    if isinstance(args, dict):
        return args
    from services.intent_service.below_floor_create import below_floor_no_title_args

    return below_floor_no_title_args()
