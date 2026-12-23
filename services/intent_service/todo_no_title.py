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

# CXO's words (mail 01MAFYSPCVPAH7V3C60S18WXP0). Statements: nothing is armed, so
# neither ends as a question and neither offers a way out. The reply never says a date
# was kept (it was not). The example is pinned to store its title and date.
_LEAD = "I haven't added anything yet. Tell me what it should say in one message"
_EXAMPLE = ", for example: 'add a to-do to call the dentist tomorrow'."
NO_TITLE_LINE = _LEAD + _EXAMPLE
# The router's argument keys that may hold the person's date words (measured 12-22:
# ``when`` 5 of 6, ``due_date`` 1 of 6). Issue 2788: the list is the create path's own
# (``TodoIntentHandlers.ROUTER_TODO_DUE_KEYS``), one list for both; this name is kept
# for the pins that read it.
DATE_WORD_KEYS = ("due", "when", "due_date")


def no_title_line(date_words: str = "") -> str:
    """The statement. ``date_words``: the router's date words, the person's own, as
    given and never trimmed, so they say the date again. Readable as a date or not:
    quoted either way, never dropped."""
    if not date_words:
        return NO_TITLE_LINE
    return f"{_LEAD}, and say the date ({date_words}) again{_EXAMPLE}"


def date_words_of(handlers: Any, intent: Any, original_message: str) -> str:
    """The first date words among the router's arguments that are the person's own
    (the title's word-set guard, issue 2524). "" when there are none."""
    args = (getattr(intent, "context", None) or {}).get("inversion_args")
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

    args = (getattr(intent, "context", None) or {}).get("inversion_args")
    if not isinstance(args, dict):
        return False
    if bound_write_values(intent, "create_todo").get("text"):
        return False
    for key in handlers.ROUTER_TODO_TEXT_KEYS:
        value = args.get(key)
        if isinstance(value, str) and value.strip():
            return False
    for key in (handlers.ROUTER_TODO_ITEMS_KEY, "titles", handlers.ROUTER_TODO_TARGETS_KEY):
        if args.get(key):
            return False
    return True
