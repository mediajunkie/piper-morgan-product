"""Issue 2829: a person reads "to-do" and "to-dos", never "todo" or "todos".

CXO's ruling is that what a person reads says "to-do". Issue 2828 fixed the project
question's lines. This file pins the rest: 52 strings in replies, toasts, one page
line, the to-do routes' messages and the Slack link lines.

What this pins:
- no sentence-like string in a Python file under ``services/``, ``web/`` or ``cli/``
  holds "todo" or "todos" as a word, except the strings listed one by one in
  EXCEPTIONS, each with its reason;
- the pages and their scripts do not carry the six retired labels.

LAYER: source strings (string literals read by ``ast``, without docstrings and the
arguments of log calls; three page files as text).
NOT COVERED: what the model writes in its own replies; a word built from parts with
no space in any part (the noun keys ``"todo"`` and ``"todos"`` go through
``reminder_copy.noun_word`` and ``kind_words`` before a person reads them, pinned by
issue 2655's tests); comments.
"""

import ast
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[4]

#: Every Python file under these is read, so a new module is covered on the day it lands.
SCANNED_ROOTS = ("services", "web", "cli")

#: "todo" or "todos" as a word. Not part of an identifier, a route or a file name
#: (``list_todos_query``, ``/api/v1/todos``, ``todos.py``, ``todo_ids``), and not the
#: hyphenated form.
WORD = re.compile(r"(?<![\w/.\-])todos?(?![\w/(\[=]|\.\w)", re.I)

LOG_NAMES = {"logger", "log", "logging"}

ROUTER = (
    "catalog text: a description or example the router reads, never a person; "
    "changing it is a rule 7 change"
)
PROMPT = "model prompt text, never shown to a person as written; changing it is a rule 7 change"
CHECK_NAME = "a check name: joined into the model's prompt and matched by the scope guard"
MATCHED = "a pattern or phrase matched against text, never printed"
KIND_KEY = "a list-kind key the session snapshot reads; kind_words respells it for a person"
UNPRINTED_SUMMARY = (
    "a record's summary that no reply prints: this question's decline is PICK_DECLINE_LINE"
)
ROUTING_FIXTURE = "a routing fixture: the utterance this page's pointer must route"
INTERNAL = "an internal note, label or error field; the person reads the message beside it"

#: (file, the start of the string) -> why it stays.
EXCEPTIONS: dict = {
    (
        "services/account_data/owner_inventory.py",
        "base rows of the user's todos (no owner column of their own)",
    ): INTERNAL,
    ("services/intent/intent_service.py", "todo lookup failed at the #1190 confirm gate"): INTERNAL,
    ("services/intent_service/action_registry.py", "Add a new todo to the user's list"): ROUTER,
    # Issue 2797 (b): the same catalog example, with its second, day-first phrasing
    # (the key is the string's first 60 characters).
    (
        "services/intent_service/action_registry.py",
        "Add a todo to review the Q3 roadmap / Next week, add a to-do",
    ): ROUTER,
    (
        "services/intent_service/action_registry.py",
        "Delete an existing todo from the user's list",
    ): ROUTER,
    ("services/intent_service/action_registry.py", "Mark an existing todo as done"): ROUTER,
    ("services/intent_service/action_registry.py", "Mark my first todo as done"): ROUTER,
    (
        "services/intent_service/action_registry.py",
        "Pull up whichever todo you think comes next",
    ): ROUTER,
    ("services/intent_service/action_registry.py", "Scrap the todo about renaming things"): ROUTER,
    ("services/intent_service/action_registry.py", "Show me completed todos"): ROUTER,
    ("services/intent_service/action_registry.py", "Show me my open todos"): ROUTER,
    ("services/intent_service/action_registry.py", "Show me my todos"): ROUTER,
    ("services/intent_service/action_registry.py", "What's my next todo?"): ROUTER,
    ("services/intent_service/chat_pointers.py", "show me my todos"): ROUTING_FIXTURE,
    (
        "services/intent_service/conversational_floor.py",
        "'. Engage with their actual question. If your response natur",
    ): PROMPT,
    (
        "services/intent_service/conversational_floor.py",
        ") — from the user's todo list; call each one a 'todo'",
    ): PROMPT,
    (
        "services/intent_service/conversational_floor.py",
        "): every pending todo is also a due reminder and is listed u",
    ): PROMPT,
    (
        "services/intent_service/conversational_floor.py",
        "- COMPLETED TODOS: none — the user's todo list was checked t",
    ): PROMPT,
    ("services/intent_service/conversational_floor.py", "- PENDING TODOS ("): PROMPT,
    (
        "services/intent_service/conversational_floor.py",
        "- PENDING TODOS: none — the user's todo list was checked thi",
    ): PROMPT,
    ("services/intent_service/conversational_floor.py", "- Recently completed todos ("): PROMPT,
    (
        "services/intent_service/conversational_floor.py",
        "- Vocabulary: each item above surfaced as a REMINDER — call ",
    ): PROMPT,
    (
        "services/intent_service/conversational_floor.py",
        "- Your reply also has the user's todo list available (PENDIN",
    ): PROMPT,
    (
        "services/intent_service/conversational_floor.py",
        "You are Piper Morgan, a PM colleague. When a user asks for h",
    ): PROMPT,
    ("services/intent_service/conversational_floor.py", "completed todos"): CHECK_NAME,
    ("services/intent_service/conversational_floor.py", "pending todos"): CHECK_NAME,
    ("services/intent_service/conversational_floor.py", "• Pending todo (OVERDUE, was due"): PROMPT,
    ("services/intent_service/conversational_floor.py", "• Pending todo (due"): PROMPT,
    ("services/intent_service/conversational_floor.py", "• Pending todo (due today):"): PROMPT,
    ("services/intent_service/conversational_floor.py", "• Pending todo:"): PROMPT,
    ("services/intent_service/pre_classifier.py", "\\bmy todos\\b"): MATCHED,
    ("services/intent_service/pre_classifier.py", "\\bwhat are my todos\\b"): MATCHED,
    ("services/intent_service/scope_guard.py", "completed todos"): CHECK_NAME,
    ("services/intent_service/scope_guard.py", "pending todos"): CHECK_NAME,
    ("services/intent_service/scope_guard.py", "todo list"): MATCHED,
    (
        "services/intent_service/todo_handlers.py",
        "(?:complete|finish|done with)\\s+(?:the\\s+)?(.+?)(?:\\s+todo|\\",
    ): MATCHED,
    ("services/intent_service/todo_handlers.py", "active todos"): KIND_KEY,
    (
        "services/intent_service/todo_project_attach.py",
        "add the todo without a project",
    ): UNPRINTED_SUMMARY,
    (
        "services/intent_service/todo_project_attach.py",
        "pick which project to add the todo to",
    ): UNPRINTED_SUMMARY,
    (
        "services/intent_service/todo_select_resolve.py",
        "You decide what part of their todo list a user's message ask",
    ): PROMPT,
    (
        "services/intent_service/unrun_query_action.py",
        "- LOOKUP NOT RUN THIS TURN: the specific lookup the user's c",
    ): PROMPT,
    (
        "services/intent_service/unrun_query_action.py",
        "Any PENDING TODOS listed in this context are the user's whol",
    ): PROMPT,
    (
        "services/intent_service/unrun_query_action.py",
        "The PENDING TODOS listed in this context are {shown} of the ",
    ): PROMPT,
    (
        "services/intent_service/workflow_entries.py",
        "Add the bound todo without a project from an accepted offer ",
    ): ROUTER,
    (
        "services/intent_service/workflow_entries.py",
        "Clear, handle, take care of or reset reminders or todos — in",
    ): ROUTER,
    (
        "services/intent_service/workflow_entries.py",
        "Clear, handle, take care of or reset reminders or todos, inc",
    ): ROUTER,
    (
        "services/intent_service/workflow_entries.py",
        "Complete the bound overdue todo from an accepted standup off",
    ): ROUTER,
    (
        "services/intent_service/workflow_entries.py",
        "Delete, remove or cancel todos or reminders when the user SA",
    ): ROUTER,
    (
        "services/intent_service/workflow_entries.py",
        "Delete, remove or cancel todos or reminders, one by name, se",
    ): ROUTER,
    (
        "services/intent_service/workflow_entries.py",
        "Mark an existing todo or reminder as done — a reversible sta",
    ): ROUTER,
    (
        "services/intent_service/workflow_entries.py",
        "Mark an existing todo or reminder as done. Reversible: it ca",
    ): ROUTER,
    (
        "services/intent_service/workflow_entries.py",
        "Re-ask the #2297 which-project pick of a todo create on a ba",
    ): ROUTER,
    (
        "services/intent_service/workflow_entries.py",
        "Show the open todos of one of the user's projects, asking wh",
    ): ROUTER,
    (
        "services/intent_service/workflow_entries.py",
        "todo list/next query via action dispatch",
    ): ROUTER,
    ("web/app.py", "Todos SEC-RBAC API"): INTERNAL,
}


def _is_log_call(node) -> bool:
    """``logger.info(...)`` and ``svc.logger.warning(...)`` alike."""
    if not (isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)):
        return False
    owner = node.func.value
    name = owner.id if isinstance(owner, ast.Name) else getattr(owner, "attr", None)
    return name in LOG_NAMES


def _is_sentence(text: str) -> bool:
    """A string a person could read: it has a space and a letter. A bare key
    (``"todo"``, ``"todos"``) is not one."""
    stripped = text.strip()
    return " " in stripped and any(ch.isalpha() for ch in stripped)


def read_strings(source: str):
    """Every sentence-like string literal in ``source`` with its line, leaving out
    docstrings and the arguments of log calls."""
    tree = ast.parse(source)
    skipped = set()
    for node in ast.walk(tree):
        body = getattr(node, "body", None)
        if (
            isinstance(node, (ast.Module, ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef))
            and body
            and isinstance(body[0], ast.Expr)
            and isinstance(body[0].value, ast.Constant)
            and isinstance(body[0].value.value, str)
        ):
            skipped.add(id(body[0].value))
        if _is_log_call(node):
            for inner in ast.walk(node):
                if isinstance(inner, ast.Constant):
                    skipped.add(id(inner))
    return [
        (node.lineno, node.value)
        for node in ast.walk(tree)
        if isinstance(node, ast.Constant)
        and isinstance(node.value, str)
        and id(node) not in skipped
        and _is_sentence(node.value)
    ]


def word_uses(module: str, source: str):
    """``(module, start of the string)`` for each string that holds the word."""
    return [
        (module, " ".join(text.split())[:60])
        for _line, text in read_strings(source)
        if WORD.search(text)
    ]


def scanned_files():
    found = []
    for root in SCANNED_ROOTS:
        found.extend(sorted((ROOT / root).rglob("*.py")))
    return found


@pytest.fixture(scope="module")
def all_uses():
    uses = []
    for path in scanned_files():
        module = path.relative_to(ROOT).as_posix()
        uses.extend(word_uses(module, path.read_text(encoding="utf-8")))
    return uses


def test_the_scan_reads_the_whole_tree():
    """The denominator: a scan that silently read nothing would pass everything."""
    names = {path.relative_to(ROOT).as_posix() for path in scanned_files()}
    assert len(names) > 400
    for module in (
        "services/intent_service/todo_handlers.py",
        "services/intent/intent_service.py",
        "services/integrations/slack/link_copy.py",
        "web/api/routes/todos.py",
    ):
        assert module in names


def test_no_string_a_person_reads_says_todo_outside_the_named_exceptions(all_uses):
    unexpected = sorted(set(use for use in all_uses if use not in EXCEPTIONS))
    assert unexpected == [], (
        'a string says "todo" as a word (issue 2829). If a person reads it, write '
        f'"to-do"; if not, name it in EXCEPTIONS with its reason: {unexpected}'
    )


def test_every_named_exception_still_exists(all_uses):
    present = set(all_uses)
    stale = sorted(key for key in EXCEPTIONS if key not in present)
    assert stale == [], f"exceptions that no longer match a string; remove them: {stale}"


def test_every_named_exception_carries_its_reason():
    assert all(isinstance(why, str) and len(why) > 20 for why in EXCEPTIONS.values())


@pytest.mark.parametrize(
    "line",
    [
        'message = "I couldn\'t check your todos just now."',
        'message = f"I need you to be logged in to {verb} todos. Nothing has been changed."',
        'detail = "Failed to create todo"',
        "hint = \"Say 'show my todos' to see the list.\"",
        "summary = f'mark the overdue todo \"{text}\" done'",
        'raise ValueError("Todo text cannot be empty")',
        'label = "your todos"',
    ],
)
def test_the_scan_catches_the_word(line):
    assert word_uses("throwaway.py", line) != []


@pytest.mark.parametrize(
    "line",
    [
        'message = "I couldn\'t check your to-dos just now."',
        'noun = "todo"',
        'kind = "todos"',
        'action = "the list_todos_query action"',
        'path = "GET /api/v1/todos for the page"',
        'name = "see todos.py for the route"',
        'logger.info("Todo created successfully")',
        'svc.logger.warning(f"Failed to fetch todo activity: {err}")',
        'def f():\n    """Mark a todo done."""\n    return 1',
        'key = "no todo_ids were given"',
    ],
)
def test_the_scan_leaves_what_is_not_the_word(line):
    assert word_uses("throwaway.py", line) == []


#: The labels the pages and their scripts no longer carry.
RETIRED_PAGE_LABELS = (
    ("web/static/js/toast-messages.js", "Todo added"),
    ("web/static/js/toast-messages.js", "Todo saved"),
    ("web/static/js/toast-messages.js", "Todo completed"),
    ("web/static/js/toast-messages.js", "Todo removed"),
    ("templates/todos.html", "Add some text for your todo"),
    ("templates/privacy-settings.html", "Conversations and todos"),
)


@pytest.mark.parametrize("path,label", RETIRED_PAGE_LABELS)
def test_the_page_no_longer_carries_a_retired_label(path, label):
    assert label not in (ROOT / path).read_text(encoding="utf-8")


#: The same lines as a person now reads them.
PAGE_LINES = (
    ("web/static/js/toast-messages.js", "body: 'To-do added'"),
    ("web/static/js/toast-messages.js", "body: 'To-do saved'"),
    ("web/static/js/toast-messages.js", "body: 'To-do completed'"),
    ("web/static/js/toast-messages.js", "body: 'To-do removed'"),
    ("templates/todos.html", "Add some text for your to-do"),
    ("templates/privacy-settings.html", "Conversations and to-dos can't be exported yet."),
)


@pytest.mark.parametrize("path,line", PAGE_LINES)
def test_the_page_carries_the_line_with_the_ruled_word(path, line):
    assert line in (ROOT / path).read_text(encoding="utf-8")
