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

# CXO's words (mail 01MAFT78N68KYRB8DPMFEJ0KGS). A statement: nothing is armed, so it
# must not end as a question. The example is pinned to work as written.
NO_TITLE_LINE = (
    "I haven't added anything yet. Tell me what it should say in one message, "
    "for example: 'add to-do: call the dentist'."
)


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
