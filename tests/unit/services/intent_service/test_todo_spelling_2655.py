"""Issue 2655 (CXO 2026-12-12, mail 01M9PFH5AA): one spelling, "to-do", with the hyphen,
everywhere a person reads it. This reverses #2219's "todo, no hyphen", which was fixed
while the product had no public word; the Terms and the pages now say "to-do".

Two things are pinned here:

1. The display spelling (``noun_word``, ``noun_plural``, ``kind_words``) says "to-do", and
   the noun and kind VALUES, which are keys, are not respelled.
2. A reply may only quote a phrase that is taken. The handler's own number pattern
   (``_extract_todo_id``) reads "to-do 1" as well as "todo 1" (Arch, mail 01M9PGZ78N: one
   token, ``todo`` to ``to-?do``, in the first pattern only), and does not read "to do 3".
"""

import pytest

from services.intent_service.reminder_copy import (
    conversation_noun,
    delete_confirm_question,
    kind_words,
    noun_plural,
    noun_word,
    one_item_deleted_line,
)
from services.intent_service.todo_handlers import TodoIntentHandlers


def test_the_display_noun_has_the_hyphen():
    assert noun_word("todo") == "to-do"
    assert noun_plural("todo") == "to-dos"
    assert noun_word("reminder") == "reminder"
    assert noun_plural("reminder") == "reminders"


def test_the_noun_value_is_a_key_and_is_not_respelled():
    assert conversation_noun("delete the first two to-dos", None) == "todo"
    assert conversation_noun("delete the first two todos", None) == "todo"
    assert conversation_noun(None, "active todos") == "todo"
    assert conversation_noun(None, "due reminders") == "reminder"


@pytest.mark.parametrize(
    "kind, shown",
    [
        ("active todos", "active to-dos"),
        ("todos", "to-dos"),
        ("todo", "to-do"),
        ("due reminders", "due reminders"),
        ("reminders", "reminders"),
        ("", ""),
        (None, ""),
    ],
)
def test_a_list_kind_is_shown_with_the_hyphen(kind, shown):
    assert kind_words(kind) == shown


def test_the_confirm_and_the_result_use_the_spelling():
    assert delete_confirm_question("buy milk") == 'Delete the to-do "buy milk"? (yes/no)'
    assert one_item_deleted_line("buy milk") == 'Deleted the to-do "buy milk".'


@pytest.fixture
def handlers():
    return TodoIntentHandlers.__new__(TodoIntentHandlers)


@pytest.mark.parametrize(
    "message, number",
    [
        # the spelling Piper's replies now quote
        ("complete to-do 1", "1"),
        ("mark to-do 1 as complete", "1"),
        ("delete to-do 1", "1"),
        ("delete to-do #2", "2"),
        ("Complete To-Do 4", "4"),
        # the old spelling still reads
        ("complete todo 1", "1"),
        ("delete todo 1", "1"),
        ("delete todo #12", "12"),
    ],
)
def test_the_number_pattern_reads_both_spellings(handlers, message, number):
    assert handlers._extract_todo_id(message) == number


@pytest.mark.parametrize("message", ["to do 3", "I need to do 3 things", "things to do 2 days"])
def test_the_number_pattern_does_not_read_to_do_with_a_space(handlers, message):
    assert handlers._extract_todo_id(message) is None


def test_the_delete_cap_reply_uses_the_spelling_and_quotes_a_taken_phrase():
    """The cap reply is built from the noun KEY; a person reads the display word. The
    by-name example was measured at the router in both spellings (6 of 6 each)."""
    from services.intent_service.delete_cap import capped_delete_reply
    from services.intent_service.reminder_copy import delete_no_list_lead

    reply = capped_delete_reply(["a", "b"], "todo")
    assert reply.startswith("I can delete one to-do at a time for now. You asked about these:\n")
    assert reply.endswith('Ask me to delete one by name, like "delete to-do call mom".')
    assert "todo" not in reply
    assert capped_delete_reply(["a", "b"]).startswith("I can delete one reminder at a time")
    assert delete_no_list_lead(2, "todo") == "I can delete one to-do at a time for now."
    assert delete_no_list_lead(2, "reminder") == "I can delete one reminder at a time for now."
    assert delete_no_list_lead(1, "todo") == ""


def test_the_floor_write_ask_replies_use_the_spelling():
    """floor_write_ask.py holds its own sentences: the named complete that matches
    nothing, and (read as literals) the two no-list lines."""
    import ast
    import inspect

    from services.intent_service import floor_write_ask

    assert floor_write_ask.complete_not_found_statement("call mom") == (
        'I couldn\'t find a to-do called "call mom", so nothing was changed. '
        'Say "show my to-dos" to see them.'
    )
    module = ast.parse(inspect.getsource(floor_write_ask))
    docstrings = {
        id(node.body[0].value)
        for node in ast.walk(module)
        if isinstance(node, (ast.Module, ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef))
        and node.body
        and isinstance(node.body[0], ast.Expr)
        and isinstance(node.body[0].value, ast.Constant)
    }
    literals = [
        node.value
        for node in ast.walk(module)
        if isinstance(node, ast.Constant)
        and isinstance(node.value, str)
        and id(node) not in docstrings
    ]
    assert (
        "You don't have any active to-dos to complete. Add one with 'add to-do: [task]' first."
        in literals
    )
    shown = [text for text in literals if " " in text]
    assert not [text for text in shown if "todo" in text.lower().replace("to-do", "")]


# Kind values the router's session snapshot reads; keys, never shown as they are.
_KIND_KEYS = frozenset({"active todos"})

# Phrases ``todo_handlers`` looks for in what the person TYPED. Issue 2660 deleted the
# one such list (issue 904's "all my todos" phrases; the list selector decides now), so
# nothing is exempt on this ground.
_TYPED_PHRASES: frozenset = frozenset()


def _shown_literals(module):
    """Every string literal in ``module`` that holds a space (so: a phrase, not a key),
    leaving out docstrings, log calls, input patterns and the kind keys."""
    import ast
    import inspect

    tree = ast.parse(inspect.getsource(module))
    skipped = set()
    for node in ast.walk(tree):
        if (
            isinstance(node, (ast.Module, ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef))
            and node.body
            and isinstance(node.body[0], ast.Expr)
            and isinstance(node.body[0].value, ast.Constant)
        ):
            skipped.add(id(node.body[0].value))
        if (
            isinstance(node, ast.Call)
            and isinstance(node.func, ast.Attribute)
            and isinstance(node.func.value, ast.Name)
            and node.func.value.id == "logger"
        ):
            skipped.update(id(child) for child in ast.walk(node))
    return [
        node.value
        for node in ast.walk(tree)
        if isinstance(node, ast.Constant)
        and isinstance(node.value, str)
        and id(node) not in skipped
        and " " in node.value
        and node.value not in _KIND_KEYS
        and node.value not in _TYPED_PHRASES
        and "\\b" not in node.value
        and "\\s" not in node.value
        and "(?:" not in node.value
    ]


@pytest.mark.parametrize(
    "module_name",
    [
        "services.intent_service.floor_write_ask",
        "services.intent_service.clear_todos",
        "services.intent_service.delete_todo_pick",
        "services.intent_service.destructive_confirm",
        "services.intent_service.reminder_clear",
        "services.intent_service.canonical_handlers",
        "services.intent_service.project_status_todos",
        "services.intent_service.project_todos_read",
        "services.intent_service.status_all_code",
        "services.intent_service.delete_cap",
        "services.consciousness.todo_consciousness",
        "services.intent_service.todo_handlers",
    ],
)
def test_no_phrase_in_a_finished_file_still_says_todo(module_name):
    """One spelling: a file whose replies were respelled holds no phrase with the old
    word. A file joins this list in the commit that respells it."""
    import importlib
    import re

    module = importlib.import_module(module_name)
    old = [text for text in _shown_literals(module) if re.search(r"\btodos?\b", text, re.I)]
    assert old == []


def test_the_clear_replies_show_the_kind_with_the_hyphen():
    import inspect

    from services.intent_service import clear_todos

    src = inspect.getsource(clear_todos)
    # Issue 2823 changed the first check: the clear miss no longer names a pool at all
    # (it reads ``I couldn't find a to-do called "…". You have:``), so there is no
    # kind in that line to spell. It was ``"in your {kind_words(listing_kind)}." in src``.
    # Issue 2894: the name is written through ``markdown_literal``; the words around it
    # are unchanged. It was ``'find a to-do called "{name}". You have:' in src``.
    assert 'find a to-do called "{markdown_literal(name)}". You have:' in src
    assert "in your {kind_words(listing_kind)}." not in src
    assert 'f"You have no {kind_words(pool_kind)} to clear."' in src
    assert "{listing_kind}" not in src and "{pool_kind}" not in src


def test_the_clear_questions_show_the_word_and_keep_the_key():
    """reminder_clear.py: what a person reads uses the display word; a list kind and an
    offer summary stay on the noun key."""
    from services.intent_service import reminder_clear as rc

    assert "on a to-do, " in rc.variant_one_question(noun="todo")
    assert "on a reminder, " in rc.variant_one_question(noun="reminder")
    assert rc.variant_three_question(2, noun="todo").endswith("delete these 2 to-dos? (yes/no)")
    assert rc.variant_three_question(1, noun="todo").endswith("delete this to-do? (yes/no)")
    assert rc._plural("todo", 2) == "to-dos" and rc._plural("todo", 1) == "to-do"
    assert rc._plural_key("todo", 2) == "todos" and rc._plural_key("todo", 1) == "todo"
    assert rc._empty_targets_message("clear", "todo").startswith(
        "I checked your active to-dos and there are none to clear right now."
    )


# --- offers: the summary and the decline are words a person can meet -------------------
# Arch 01M9PPB02T, CXO 01M9PPDB62: a confirm's default decline is
# "Okay — I won't {summary}. Nothing has been changed.", so a summary is not a key.


def _shown(offer):
    pending = offer["pending_action"]
    return [offer.get("question") or "", offer.get("decline_message") or "", pending["summary"]]


def test_no_to_a_multi_item_clear_says_to_dos():
    from services.intent_service import reminder_clear as rc

    offer = rc._delete_confirmation_offer(
        "u1", "delete", "todo", ["a", "b", "c"], ["x", "y", "z"], "delete all my todos"
    )
    assert offer["decline_message"] == "Okay — I won't delete anything. Your to-dos are untouched."
    assert offer["pending_action"]["summary"] == "delete 3 to-dos"
    # The default decline any confirm builds from its summary:
    default = f"Okay — I won't {offer['pending_action']['summary']}. Nothing has been changed."
    assert default == "Okay — I won't delete 3 to-dos. Nothing has been changed."


def test_the_verb_question_offer_summary_and_decline_say_to_dos():
    from services.intent_service import reminder_clear as rc

    offer = rc._verb_question_offer(
        "u1", "clear", "todo", ["a", "b"], ["x", "y"], "clear my todos", question="Which?"
    )
    assert offer["pending_action"]["summary"] == "clear 2 to-dos"
    assert "to-dos" in offer["decline_message"]


def test_one_item_summary_is_singular_and_reminders_are_unchanged():
    from services.intent_service import reminder_clear as rc

    one = rc._delete_confirmation_offer("u1", "delete", "todo", ["a"], ["x"], "m")
    assert one["pending_action"]["summary"] == "delete 1 to-do"
    rem = rc._delete_confirmation_offer("u1", "delete", "reminder", ["a", "b"], ["x", "y"], "m")
    assert rem["pending_action"]["summary"] == "delete 2 reminders"


def test_no_offer_field_a_person_can_meet_holds_the_key():
    from services.intent_service import reminder_clear as rc

    offers = [
        rc._delete_confirmation_offer("u1", "delete", "todo", ["a", "b"], ["x", "y"], "m"),
        rc._verb_question_offer("u1", "clear", "todo", ["a", "b"], ["x", "y"], "m", question="Q"),
    ]
    for offer in offers:
        for text in _shown(offer):
            assert "todo" not in text.lower(), text


def test_the_pick_offers_name_the_to_do_in_their_summary():
    import inspect

    from services.intent_service import delete_todo_pick as pick
    from services.intent_service import reminder_clear as rc

    for module, name in ((pick, "_pick_offer"), (rc, "_pick_target_offer")):
        source = inspect.getsource(getattr(module, name))
        assert '"summary": f"pick which {_word(noun)} to {verb}"' in source, name
