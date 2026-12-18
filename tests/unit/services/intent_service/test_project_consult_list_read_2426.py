"""Issue 2426, ADR-083 D6 amendment (ACCEPTED 2026-12-18 on xian's word): the project
consult may also accept ``list_todos_query`` with a ``project`` arg that equals exactly
one shown stored project, ignoring case. A read, handed to the 2424 handler. Nothing
else in D6 changes; the write's rules are pinned in ``test_project_consult_2425.py``.

Screen, 12-17 (``dev/2026/12/17/2426-screen/consult.md``): for "show me the todos in the
Launch project" the main call CLARIFYs 6 of 6 and the consult names ``list_todos_query``
with ``project=Launch`` 6 of 6; before this change every one was kept as CLARIFY.
"""

import asyncio
import dataclasses
from types import SimpleNamespace

import pytest

from services.intent_service import project_consult as pc
from services.intent_service import todo_project_attach as attach
from services.intent_service.inversion_router import RoutingDecision
from services.intent_service.inversion_router import SessionSnapshot as RouterSnapshot

MSG = "show me the todos in the Launch project"
USER = "3f7b8a52-1595-4b00-9e00-000000002426"
PROJECTS = [
    SimpleNamespace(id="p-1", name="Launch"),
    SimpleNamespace(id="p-2", name="Harbor Pilot"),
    SimpleNamespace(id="p-3", name="Harbor Survey"),
]
CLARIFY = RoutingDecision(outcome="clarify", rationale="which project?", llm_calls=1)


def _read(args, operation="list_todos_query", outcome="operation"):
    return RoutingDecision(
        outcome=outcome,
        operation=operation if outcome == "operation" else None,
        args=args,
        confidence=0.9,
        llm_calls=1,
    )


def _consult(second, projects=PROJECTS, message=MSG, first=CLARIFY):
    calls = []

    async def route(message, session_state=None, **kw):
        calls.append(message)
        return second

    async def read(user_id):
        return projects

    result = asyncio.run(
        pc.consult_projects_on_clarify(
            message,
            first,
            "",
            route=route,
            router_snapshot=RouterSnapshot,
            llm_service=None,
            grammar=None,
            user_id=USER,
            session_id="s",
            read_projects=read,
        )
    )
    return result, calls


def test_the_read_with_one_stored_project_is_accepted_with_the_stored_spelling():
    result, calls = _consult(_read({"project": "launch"}))
    assert calls == [MSG]  # one extra call, as D6
    assert result.outcome == "operation"
    assert result.operation == "list_todos_query"
    assert result.args == {"project": "Launch"}


def test_the_2424_handlers_own_reader_sees_the_accepted_name():
    """The accepted read goes to ``project_todos_read``, which resolves the name with
    ``router_project_name``. Acceptance is refused unless that reader returns it."""
    result, _ = _consult(_read({"project": "Launch"}))
    intent = SimpleNamespace(
        original_message=MSG,
        context={"inversion_args": dict(result.args), "original_message": MSG},
    )
    assert attach.router_project_name(intent) == "Launch"


def test_no_title_is_asked_of_a_read_and_still_asked_of_the_write():
    assert pc.accepted_project(_read({"project": "Launch"}), PROJECTS, MSG) == "Launch"
    write = _read({"project": "Launch"}, operation="create_todo")
    assert pc.accepted_project(write, PROJECTS, MSG) is None


@pytest.mark.parametrize(
    "second, message",
    [
        (_read({"project": "Zebra"}), "show me the todos in the Zebra project"),  # not stored
        (_read({"project": "Harbor"}), "show me the todos in the Harbor project"),  # not equal
        (_read({"project": "Launch project"}), MSG),  # not equal to a stored name
        (_read({}), MSG),  # no project
        (_read({"project": ""}), MSG),
        (_read({"project": ["Launch"]}), MSG),
        (_read({"project_name": "Launch"}), MSG),  # the amendment names the project arg
        (_read({"project": "Harbor Pilot"}), MSG),  # a stored name the person did not say
        (_read({"project": "Launch"}, operation="list_projects"), MSG),
        (_read({"project": "Launch"}, operation="get_project_status"), MSG),
        (_read({"project": "Launch"}, operation="complete_todo"), MSG),
        (_read({"project": "Launch"}, operation="delete_todo"), MSG),
        (_read({"project": "Launch"}, operation="clear_todos"), MSG),
        (_read({"project": "Launch"}, outcome="clarify"), MSG),
        (_read({}, outcome="none"), MSG),
        (
            RoutingDecision(
                outcome="plan",
                operations=[{"operation": "list_todos_query", "args": {"project": "Launch"}}],
            ),
            MSG,
        ),
    ],
)
def test_anything_else_keeps_the_clarify_byte_for_byte(second, message):
    snapshot = dataclasses.asdict(CLARIFY)
    result, _ = _consult(second, message=message)
    assert result is CLARIFY
    assert dataclasses.asdict(CLARIFY) == snapshot


def test_a_name_matching_two_stored_projects_keeps_the_clarify():
    twins = [SimpleNamespace(id="a", name="Launch"), SimpleNamespace(id="b", name="launch")]
    result, _ = _consult(_read({"project": "Launch"}), projects=twins)
    assert result is CLARIFY


def test_a_stored_name_beyond_the_ones_shown_is_not_accepted():
    many = [SimpleNamespace(id=f"p{i}", name=f"Alpha {i:02d}") for i in range(pc.MAX_PROJECT_NAMES)]
    many.append(SimpleNamespace(id="z", name="Launch"))  # sorts after the twenty shown
    result, _ = _consult(_read({"project": "Launch"}), projects=many)
    assert result is CLARIFY


def test_an_answered_main_call_is_never_consulted():
    first = _read({})
    result, calls = _consult(_read({"project": "Launch"}), first=first)
    assert result is first and calls == []


def test_the_acceptance_set_is_exactly_one_write_and_one_read():
    """HOST's custody line: what the check may accept. A third operation here is a
    change to ADR-083 D6 and needs xian's word."""
    assert pc.CONSULT_OPERATIONS == frozenset({"create_todo", "list_todos_query"})
    assert pc.CONSULT_OPERATION == "create_todo"
    assert pc.CONSULT_READ_OPERATION == "list_todos_query"
    from services.intent_service import project_todos_read as read_mod

    assert read_mod.LIST_TODOS_ACTION == pc.CONSULT_READ_OPERATION
