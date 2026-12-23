"""Issue 2796 step 1: the router's own line sits in a field only the router reads.

``WorkflowEntry.description`` has three readers: the router's catalog, the floor's
capability list (``capability_plain_lines``) and the capabilities listing
(``canonical_handlers``, which reads ``entry.description``). Two of them reach a person.
``delete_todo``, ``complete_todo`` and ``clear_todos`` carried routing rules and argument
names for the router in that shared text.

Arch's ruling (01MAJ46X1PVP8Q2QWKDSYP0D1M): an entry may carry ``router_description``.
When set, the router's catalog renders it in place of ``description``; when unset the
router renders ``description`` as before. For the three operations, the text the router
was shown moved there verbatim, and ``description`` became CXO's words for a person
(01MAJ3YCGYY85N3RZCHTQRM94H).

The move changes nothing the router is sent. That is held by the sha256 pin of the
router's whole request (``test_the_router_request_is_mains_by_sha256`` in
``test_todo_project_attach_2297``, and its two siblings), which this change leaves alone,
and by the three lines pinned whole below.
"""

import inspect

import pytest

from services.intent_service import canonical_handlers
from services.intent_service.capability_plain_lines import plain_capability_lines
from services.intent_service.inversion_router import build_routing_prompt, derive_routing_grammar
from services.intent_service.workflow_dispatcher import get_registered_workflows
from services.intent_service.workflow_entries import register_default_workflows

_TARGETS = (
    "Put WHICH items in args: targets = a list of strings in the user's order, each an "
    'ordinal like "1", a range like "1-3", "last", "all", or "name:<the item\'s words>"; '
    'exclude = the same shape for items the user carves out ("except", "leave", "but not").'
)

# The router's line for each operation, as main rendered it before this change.
ROUTER_LINES = {
    "delete_todo": (
        "- delete_todo: Delete, remove or cancel todos or reminders when the user SAYS "
        "delete, remove or cancel — one by name, several, or all; a destructive ask, never "
        f'a listing (#1666). {_TARGETS} (e.g. "Scrap the todo about renaming things")'
    ),
    "complete_todo": (
        "- complete_todo: Mark an existing todo or reminder as done — a reversible status "
        f"flip (reopen reverses it), never a deletion. {_TARGETS} "
        '(e.g. "Mark my first todo as done")'
    ),
    "clear_todos": (
        "- clear_todos: Clear, handle, take care of or reset reminders or todos — including "
        "'clear all … except …' — when the user does not say whether they mean mark done or "
        "delete. Takes the same targets/exclude arguments as complete_todo. Never used when "
        f"the user says complete/done/finish or delete/remove explicitly. {_TARGETS}"
    ),
}

# What a person may be told (CXO's words), as the floor's capability list renders it.
FLOOR_LINES = {
    "delete_todo": (
        "- Delete, remove or cancel todos or reminders, one by name, several, or all. "
        '(e.g. "Scrap the todo about renaming things")'
    ),
    "complete_todo": (
        "- Mark an existing todo or reminder as done. Reversible: it can be reopened. "
        '(e.g. "Mark my first todo as done")'
    ),
    "clear_todos": (
        "- Clear, handle, take care of or reset reminders or todos, including "
        "'clear all … except …'."
    ),
}

ROUTER_ONLY_WORDS = ("in args", "targets", "the user SAYS", "(#", "Never used when")


def _catalog_lines():
    prompt = build_routing_prompt("show my to-dos", derive_routing_grammar(), None)
    return [line for line in prompt.split("\n") if line.startswith("- ")]


@pytest.mark.parametrize("name", sorted(ROUTER_LINES))
def test_the_routers_line_is_what_main_rendered(name):
    lines = [line for line in _catalog_lines() if line.startswith(f"- {name}: ")]
    assert lines == [ROUTER_LINES[name]]


@pytest.mark.parametrize("name", sorted(FLOOR_LINES))
def test_the_floors_capability_line_is_the_person_facing_description(name):
    lines, _bare = plain_capability_lines()
    assert FLOOR_LINES[name] in lines


def test_the_floors_capability_list_never_shows_a_router_description():
    register_default_workflows()
    lines, _bare = plain_capability_lines()
    router_only = {
        e.router_description for e in get_registered_workflows().values() if e.router_description
    }
    assert len(router_only) == 4  # the three moved in step 1, and create_todo (step 2)
    for line in lines:
        for text in router_only:
            assert text not in line
    for name, line in FLOOR_LINES.items():
        for word in ROUTER_ONLY_WORDS:
            assert word not in line, (name, word)


def test_the_capabilities_listing_reads_description_and_never_the_router_field():
    """``canonical_handlers`` builds its listing from ``entry.description``. The three
    entries' descriptions hold no routing rule or argument name, and the module does not
    name the router-only field."""
    register_default_workflows()
    registered = get_registered_workflows()
    for name in ROUTER_LINES:
        description = registered[name].description
        assert f"- {description}" == FLOOR_LINES[name].split(" (e.g.")[0]
        for word in ROUTER_ONLY_WORDS:
            assert word not in description, (name, word)
    source = inspect.getsource(canonical_handlers)
    assert "entry.description" in source
    assert "router_description" not in source


def test_no_description_carries_argument_packaging():
    """A sentence telling the router how to fill ``args`` goes in ``router_description``."""
    register_default_workflows()
    for name, entry in get_registered_workflows().items():
        assert "in args" not in (entry.description or ""), name


def test_an_entry_without_a_router_description_renders_its_description():
    register_default_workflows()
    assert get_registered_workflows()["create_reminder"].router_description is None
    lines = [line for line in _catalog_lines() if line.startswith("- create_reminder: ")]
    assert lines == [
        '- create_reminder: Create-reminder (e.g. "Remind me tomorrow at 9am to follow up with Sam")'
    ]


def test_the_operation_carries_both_texts():
    by_name = {op.name: op for op in derive_routing_grammar().operations}
    op = by_name["complete_todo"]
    assert (
        op.description
        == "Mark an existing todo or reminder as done. Reversible: it can be reopened."
    )
    assert op.router_description.startswith("Mark an existing todo or reminder as done — ")
    assert by_name["create_reminder"].router_description is None


CREATE_TODO_LINE = (
    "- create_todo: Create-todo. Put the to-do in args: text = only the words the person "
    "gave for the to-do itself, without any date or time words, and leave text out when "
    "they gave none; due = the date or time words exactly as the person said them, if any. "
    '(e.g. "Add a todo to review the Q3 roadmap")'
)


def test_step_2_the_router_is_shown_create_todos_keys():
    """Issue 2796 step 2. Whether the router follows the sentence is a measured run's
    question; this holds the words and where they are shown."""
    lines = [line for line in _catalog_lines() if line.startswith("- create_todo: ")]
    assert lines == [CREATE_TODO_LINE]


def test_step_2_the_keys_named_are_ones_the_create_path_reads():
    from services.intent_service.todo_handlers import TodoIntentHandlers
    from services.intent_service.workflow_entries import CREATE_TODO_ROUTER_DESCRIPTION

    assert "text = " in CREATE_TODO_ROUTER_DESCRIPTION
    assert "due = " in CREATE_TODO_ROUTER_DESCRIPTION
    assert "text" in TodoIntentHandlers.ROUTER_TODO_TEXT_KEYS
    assert "due" in TodoIntentHandlers.ROUTER_TODO_DUE_KEYS
    for word in ("tomorrow", "today", "Monday", "3pm"):
        assert word not in CREATE_TODO_ROUTER_DESCRIPTION


def test_step_2_a_person_is_never_shown_the_key_sentence():
    register_default_workflows()
    entry = get_registered_workflows()["create_todo"]
    assert entry.description == "Create-todo via action dispatch (#1685)"
    lines, _bare = plain_capability_lines()
    assert '- Create-todo (e.g. "Add a todo to review the Q3 roadmap")' in lines
    for line in lines:
        assert "in args" not in line


def test_every_described_floor_line_is_an_operation_in_the_routers_catalog():
    """HOST's condition (01MAJ4PA7DTC89H1CJ6PY9A4VC): with two wordings, what keeps the
    floor from promising what the router will not route is that both read the same
    operations from the same registry. Every floor line that carries a description is an
    operation the router's catalog also lists, in the same order of derivation. (The two
    sets are not equal and were not before this change: a wired name the grammar has no
    operation for prints as its bare name, and the catalog lists operations that are not
    wired chat actions.)"""
    from services.intent_service.workflow_dispatcher import wired_chat_actions

    catalog = {op.name: op for op in derive_routing_grammar().operations}
    lines, bare = plain_capability_lines()
    wired = list(wired_chat_actions())
    assert len(lines) == len(wired)
    described = [name for name in wired if name not in bare]
    assert described
    for name in described:
        assert name in catalog, name
        assert catalog[name].description.strip() in lines[wired.index(name)]
    for name in bare:
        assert name not in catalog or not catalog[name].description.strip()
