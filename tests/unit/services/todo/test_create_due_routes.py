"""Step 0 of goal 1: every to-do create route gets its due date from ONE decision.

Written from Arch's design note BEFORE ``services/todo/create_due.py`` exists
(``docs/internal/architecture/current/todo-create-due-decision-design-arch-2027-01-01.md``).
This file holds the note's pins 3, 4 and 5. The rules of the decision itself are in
``test_create_due_decision.py``.

LAYER: the real create entry, project questions, consent question and "yes" road, each
through its own function. Replaced at one seam each: the to-do store, the person's
projects, their zone and the clock. No router, no model, no database.

THE CLOCK is 23:30 on 31 December 2026 for the person (Pacific) and already 2027 in
UTC, so "tomorrow" is Friday, January 1, 2027, and a route that reads the day or the
year off the server's clock gets a different answer. Answers come nine days later, so
a route that reads the words again gets a different answer too.

Each route test checks the stored date and the words first and the decisions last.
Today the dates are right and no decision is made, so each fails on its last check.
"""

import ast
import sys
import types
from datetime import datetime, timezone
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock
from zoneinfo import ZoneInfo

import pytest

from services.domain.models import Intent
from services.intent_service import temporal_utils, workflow_entries
from services.intent_service import todo_project_attach as attach
from services.intent_service.consent_gate import build_consent_check_offer
from services.intent_service.todo_handlers import TodoIntentHandlers
from services.intent_service.workflow_dispatcher import get_action_workflows
from services.intent_service.write_confirm_words import WriteAskRequest, resolve_write_ask
from services.shared_types import IntentCategory

USER = "11111111-1111-1111-1111-111111111111"
PACIFIC = "America/Los_Angeles"
ASKED_AT = datetime(2027, 1, 1, 7, 30, tzinfo=timezone.utc)
ANSWERED_AT = datetime(2027, 1, 10, 7, 30, tzinfo=timezone.utc)
NEW_YEARS_DAY = datetime(2027, 1, 1, tzinfo=timezone.utc)

TITLE = "call the dentist"
MESSAGE = "add a to-do to call the dentist tomorrow"
IN_PROJECT = "add a to-do to call the dentist tomorrow in the Atlas project"
SAID = "due Friday, January 1, 2027"
SAID_LATE = "overdue, was due Friday, January 1, 2027"


def _create_due():
    """The module, or None while it does not exist."""
    try:
        from services.todo import create_due
    except ImportError:
        return None
    return create_due


def _replace_everywhere(monkeypatch, original, replacement):
    """Replace a function under every name a ``services`` module holds it by."""
    for name, module in list(sys.modules.items()):
        if not name.startswith("services") or module is None:
            continue
        for attr, value in list(vars(module).items()):
            if value is original:
                monkeypatch.setattr(module, attr, replacement)


@pytest.fixture
def world(monkeypatch):
    """The person, their projects, the store, the clock and every decision made."""
    module = _create_due()  # loaded before any patch, so it never keeps a replacement
    state = types.SimpleNamespace(
        now=ASKED_AT, projects=[], armed=[], stored=[], decisions=[], monkeypatch=monkeypatch
    )

    async def _create(**kwargs):
        state.stored.append(kwargs)
        return types.SimpleNamespace(
            id=f"t-{len(state.stored)}",
            text=kwargs["text"],
            priority=kwargs.get("priority", "medium"),
            completed=False,
        )

    handlers = TodoIntentHandlers.__new__(TodoIntentHandlers)
    handlers.todo_service = MagicMock()
    handlers.todo_service.create_todo = AsyncMock(side_effect=_create)
    state.handlers = handlers
    state.service = types.SimpleNamespace(todo_handlers=handlers)

    async def _active(user_id):
        return [types.SimpleNamespace(id=i, name=n) for i, n in state.projects]

    async def _zone(user_id):
        return PACIFIC

    def _arm(intent_service, record, session_id, user_id):
        state.armed.append(record)
        return True

    def _anchor(user_timezone=None):
        zone = ZoneInfo(user_timezone) if user_timezone else timezone.utc
        return state.now.astimezone(zone)

    monkeypatch.setattr(attach, "_active_projects", _active)
    monkeypatch.setattr("services.utils.user_timezone.get_user_timezone", _zone)
    monkeypatch.setattr(attach, "arm_pick", _arm)
    _replace_everywhere(monkeypatch, temporal_utils._anchor_now, _anchor)

    if module is not None:
        real = module.decide_create_due

        def _spy(*args, **kwargs):
            decision = real(*args, **kwargs)
            state.decisions.append(decision)
            return decision

        _replace_everywhere(monkeypatch, real, _spy)
    return state


def _later_and_no_reading(world):
    """The answer turn: days later, and any reading of date words is a failure."""
    world.now = ANSWERED_AT
    world.decisions.clear()

    def _fail(*args, **kwargs):
        raise AssertionError("date words were read again on the answer turn")

    for name in ("read_router_due_date", "read_due_date"):
        _replace_everywhere(world.monkeypatch, getattr(temporal_utils, name), _fail)


def _made(world):
    return [(d.source, d.due, d.this_year) for d in world.decisions]


def _intent(message, args):
    return Intent(
        original_message=message,
        category=IntentCategory.EXECUTION,
        action="create_todo",
        confidence=0.95,
        context={"original_message": message, "user_id": USER, "inversion_args": dict(args)},
    )


async def _enter(world, message, args):
    return await workflow_entries.run_create_todo_workflow(
        "s1", USER, {"intent": _intent(message, args), "intent_service": world.service}
    )


PROJECT_ARGS = {"text": TITLE, "due": "tomorrow", "project": "Atlas"}


# --- pin 3: one decision per turn, the same date said and stored -----------------------


async def test_the_direct_create_says_and_stores_the_one_decision(world):
    reply = await world.handlers.handle_create_todo(
        _intent(MESSAGE, {"text": TITLE, "due": "tomorrow"}), "s1", USER
    )
    assert [(c["text"], c["due_date"]) for c in world.stored] == [(TITLE, NEW_YEARS_DAY)]
    assert reply == f"I've added '{TITLE}' to your to-dos, {SAID}."
    assert _made(world) == [("router", NEW_YEARS_DAY, 2026)]


async def test_the_entry_with_one_matching_project_decides_once_not_twice(world):
    """The entry (``workflow_entries``) hands on to ``handle_create_todo``: two places
    that may each decide on one turn."""
    world.projects = [("p1", "Atlas")]
    out = await _enter(world, IN_PROJECT, PROJECT_ARGS)
    assert [(c["project_id"], c["due_date"]) for c in world.stored] == [("p1", NEW_YEARS_DAY)]
    assert out.message == f"I've added '{TITLE}' to Atlas, {SAID}."
    assert _made(world) == [("router", NEW_YEARS_DAY, 2026)]


async def test_a_date_word_in_the_title_stays_there_and_the_due_words_are_stored(world):
    message = "add a to-do to plan the monday party tomorrow"
    reply = await world.handlers.handle_create_todo(
        _intent(message, {"text": "plan the monday party", "due": "tomorrow"}), "s1", USER
    )
    assert [(c["text"], c["due_date"]) for c in world.stored] == [
        ("plan the monday party", NEW_YEARS_DAY)
    ]
    assert reply == f"I've added 'plan the monday party' to your to-dos, {SAID}."
    assert _made(world) == [("router", NEW_YEARS_DAY, 2026)]


async def test_words_that_do_not_read_stay_in_the_title_and_decide_none(world):
    """Were the source ``router`` here, ``consumed_keys_this_turn`` (which is to read
    it) would drop the words from the title while no date is stored (issue 2524)."""
    message = "add a to-do: this friday buy milk"
    await world.handlers.handle_create_todo(
        _intent(message, {"text": "buy milk", "due": "this friday"}), "s1", USER
    )
    assert [c["text"] for c in world.stored] == ["this friday buy milk"]
    assert "due_date" not in world.stored[0]
    assert _made(world) == [("none", None, None)]


async def _confirm_ask(world, message, args):
    workflow_entries.register_default_workflows()
    intent = _intent(message, args)
    ask = await resolve_write_ask(
        get_action_workflows()["create_todo"],
        WriteAskRequest(
            intent=intent,
            message=message,
            intent_service=world.service,
            principal=USER,
            session_id="s1",
            user_id=USER,
        ),
    )
    return intent, ask


async def _confirm_yes(world, intent, ask):
    offer = build_consent_check_offer(intent, ask.words)
    return await workflow_entries.run_confirm_pending_action_workflow(
        "s1",
        USER,
        context={
            "pending_action": offer.offer["pending_action"],
            "intent_service": world.service,
        },
    )


async def test_the_confirm_words_and_the_stored_row_carry_the_one_decision(world):
    intent, ask = await _confirm_ask(world, MESSAGE, {"text": TITLE, "due": "tomorrow"})
    assert ask.words.question == f'Add "{TITLE}" to your to-dos, {SAID}? (yes/no)'
    assert world.stored == []
    asked = _made(world)

    _later_and_no_reading(world)
    done = await _confirm_yes(world, intent, ask)
    assert [(c["text"], c["due_date"]) for c in world.stored] == [(TITLE, NEW_YEARS_DAY)]
    assert done["message"] == f"I've added '{TITLE}' to your to-dos, {SAID_LATE}."
    assert asked == [("router", NEW_YEARS_DAY, 2026)]
    assert _made(world) == [("bound", NEW_YEARS_DAY, 2026)]


async def test_a_question_that_showed_no_date_stores_none_even_if_one_is_readable(world):
    """The bound record has a title and no ``due``. Falling through to the router's
    words would store a date the person was never shown (issue 2797)."""
    message = "add a to-do: this friday buy milk"
    intent, ask = await _confirm_ask(world, message, {"text": "buy milk", "due": "this friday"})
    assert ask.words.question == 'Add "this friday buy milk" to your to-dos? (yes/no)'
    intent.original_message = MESSAGE
    intent.context = {
        **intent.context,
        "original_message": MESSAGE,
        "inversion_args": {"text": TITLE, "due": "tomorrow"},
    }

    _later_and_no_reading(world)
    await _confirm_yes(world, intent, ask)
    assert [c["text"] for c in world.stored] == ["this friday buy milk"]
    assert "due_date" not in world.stored[0]
    assert _made(world) == [("bound", None, None)]


# --- two pins added after the deliberate breaks (Arch's review, 01MB9KKW9EGSN3WNXXKTBCK0EC) ---
# Written by the builder, not the separate agent: breaks 9 and 10 of Arch's twelve got
# past every test above.


async def test_the_entry_with_no_title_hands_its_decision_on_and_none_is_made_twice(world):
    """Break 9. A project is named, none matches and no title survives the guard: the
    entry hands the turn to ``handle_create_todo`` with the decision it made."""
    message = "a new one for the Atlas project please"
    # The router's title holds words the person did not say, so the guard refuses it.
    out = await _enter(world, message, {"text": "call the doctor", "project": "Atlas"})
    assert world.stored == []
    assert out.message.startswith("I didn't catch what you'd like me to add.")
    assert _made(world) == [("none", None, None)]


async def test_the_consent_question_decides_from_the_words_not_from_an_older_bound_record(world):
    """Break 10. The question is asked before anything is bound for it, so a record
    an earlier ask left on the intent is not its date."""
    from services.intent_service.write_confirm_words import bind_write_values

    workflow_entries.register_default_workflows()
    intent = _intent(MESSAGE, {"text": TITLE, "due": "tomorrow"})
    bind_write_values(intent, "create_todo", text="an older title")
    ask = await resolve_write_ask(
        get_action_workflows()["create_todo"],
        WriteAskRequest(
            intent=intent,
            message=MESSAGE,
            intent_service=world.service,
            principal=USER,
            session_id="s1",
            user_id=USER,
        ),
    )
    assert ask.words.question == f'Add "{TITLE}" to your to-dos, {SAID}? (yes/no)'
    assert _made(world) == [("router", NEW_YEARS_DAY, 2026)]


# --- pin 4: a date given before the project question is stored after it (2820) ---------


@pytest.mark.parametrize(
    "projects, answer, project_id, where",
    [
        ([("p1", "Atlas"), ("p2", "atlas")], "1", "p1", "to Atlas"),
        ([("p1", "Zephyr"), ("p2", "Launch")], "Zephyr", "p1", "to Zephyr"),
    ],
    ids=["numbered-pick", "name-answer"],
)
async def test_a_date_given_before_the_project_question_is_stored_after_it(
    world, projects, answer, project_id, where
):
    world.projects = projects
    await _enter(world, IN_PROJECT, PROJECT_ARGS)
    assert world.stored == []
    record = world.armed[0]
    assert record["pending_action"]["due"] == NEW_YEARS_DAY.isoformat()
    assert record["pending_action"]["this_year"] == 2026
    asked = _made(world)

    _later_and_no_reading(world)
    turn = await attach.handle_todo_project_pick_turn(record, answer, "s1", USER, world.service)
    assert [(c["text"], c["project_id"], c["due_date"]) for c in world.stored] == [
        (TITLE, project_id, NEW_YEARS_DAY)
    ]
    assert turn["message"] == f"I've added '{TITLE}' {where}, {SAID_LATE}."
    assert asked == [("router", NEW_YEARS_DAY, 2026)]
    assert _made(world) == [("bound", NEW_YEARS_DAY, 2026)]


async def test_a_date_given_before_the_no_projects_question_is_stored_after_the_yes(world):
    await _enter(world, IN_PROJECT, PROJECT_ARGS)
    assert world.stored == []
    payload = world.armed[0]["pending_action"]
    asked = _made(world)

    _later_and_no_reading(world)
    out = await attach.run_create_todo_without_project_workflow(
        "s1", USER, {"pending_action": payload, "intent_service": world.service}
    )
    assert [(c["text"], c["due_date"]) for c in world.stored] == [(TITLE, NEW_YEARS_DAY)]
    assert "project_id" not in world.stored[0]
    assert out["message"] == f"I've added '{TITLE}' without a project, {SAID_LATE}."
    assert asked == [("router", NEW_YEARS_DAY, 2026)]
    assert _made(world) == [("bound", NEW_YEARS_DAY, 2026)]


async def test_a_project_question_that_bound_no_date_stores_none_after_it(world):
    """The record keeps the original message. Its date words are not a second chance."""
    world.projects = [("p1", "Atlas"), ("p2", "atlas")]
    await _enter(world, IN_PROJECT, {"text": TITLE, "project": "Atlas"})
    record = world.armed[0]
    assert record["pending_action"]["due"] is None
    assert "tomorrow" in record["pending_action"]["original_message"]

    _later_and_no_reading(world)
    turn = await attach.handle_todo_project_pick_turn(record, "1", "s1", USER, world.service)
    assert "due_date" not in world.stored[0]
    assert turn["message"] == f"I've added '{TITLE}' to Atlas."
    assert _made(world) == [("bound", None, None)]


# --- pin 5: the ratchet (issue 2945) ---------------------------------------------------
#
# SCOPE (Arch's ruling 6, Addendum 1 of the design note): this counts the CHAT create
# routes, under ``services/``. The web page's own create (``web/api/routes/todos.py``)
# takes an ISO ``YYYY-MM-DD`` from a date picker, which is structured input and not a
# reading of words, so it is outside this count. A count of 2 here says nothing about it.
# LIMIT: the census goes by function name, so a create under a new name, or a due date
# passed by position, would slip past.
# NOT A LOOPHOLE (Arch, mail 01MB9V0NHYN3A8MYAGDA4V7MVX): the census forbids the ROUTER's
# reader (``read_router_due_date``) outside the module. The to-do reader's acceptance step
# (``todo_detail_read.router_due_words_lost``) calls ``read_due_date`` on its OWN due
# words, with no zone, to accept or refuse a reading. It stores nothing and decides no
# date, and the decision gives those same words the same reading.

SERVICES = Path(__file__).resolve().parents[4] / "services"
THE_MODULE = "todo/create_due.py"
PARSER = "read_router_due_date"
# The parser's own file, and the title guard, which checks a phrase and stores nothing.
PARSER_HOME = "intent_service/temporal_utils.py"
GUARD = ("intent_service/todo_handlers.py", "consumed_keys_this_turn")
# What writes a to-do, or hands its date to the function that does.
CREATES = frozenset(
    {
        "create_todo",
        "_create_todos_from_items",
        "create_titles_in_project",
        "create_titles_without_project",
    }
)
MOVED = frozenset({"_router_due_date", "_bound_due_date", "_read_router_due_date"})

# Measured on origin/main before the build. Only ever lower it.
DECIDING_MODULES_CEILING = 2


def _name(node):
    if isinstance(node, ast.Name):
        return node.id
    return node.attr if isinstance(node, ast.Attribute) else ""


def _due_dicts(function):
    """Names in ``function`` that hold a dict with a ``due_date`` key, which a create
    may take as ``**name``."""
    names = set()
    for node in ast.walk(function):
        if isinstance(node, ast.Assign) and _has_due_key(node.value):
            names |= {_name(t) for t in node.targets}
        for target in getattr(node, "targets", []):
            if (
                isinstance(target, ast.Subscript)
                and isinstance(target.slice, ast.Constant)
                and target.slice.value == "due_date"
            ):
                names.add(_name(target.value))
    return names


def _has_due_key(value):
    for node in ast.walk(value):
        if isinstance(node, ast.Dict):
            if any(isinstance(k, ast.Constant) and k.value == "due_date" for k in node.keys):
                return True
        if isinstance(node, ast.Call) and _name(node.func) == "dict":
            if any(k.arg == "due_date" for k in node.keywords):
                return True
    return False


def _census(source, path):
    """``(kind, path, function, line)`` for each call in ``source`` that reads the
    router's due words, calls a helper the note moves, or passes a due date to a
    create. A create that also passes ``reminder_date`` is a reminder."""
    tree = ast.parse(source)
    aliases = {PARSER}
    for node in ast.walk(tree):
        if isinstance(node, ast.ImportFrom):
            aliases |= {a.asname for a in node.names if a.name == PARSER and a.asname}
    sites = []

    def _visit(node, function, due_dicts):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            function, due_dicts = node.name, _due_dicts(node)
        if isinstance(node, ast.Call):
            called = _name(node.func)
            if called in aliases:
                sites.append(("parser", path, function, node.lineno))
            if called in MOVED:
                sites.append(("moved", path, function, node.lineno))
            named = {k.arg for k in node.keywords}
            spread = [k.value for k in node.keywords if k.arg is None]
            passes = "due_date" in named or any(
                _name(v) in due_dicts or _has_due_key(v) for v in spread
            )
            if called in CREATES and passes:
                kind = "reminder" if "reminder_date" in named else "create"
                sites.append((kind, path, function, node.lineno))
        for child in ast.iter_child_nodes(node):
            _visit(child, function, due_dicts)

    _visit(tree, "<module>", set())
    return sites


def _services_census():
    sites = []
    for file in sorted(SERVICES.rglob("*.py")):
        path = file.relative_to(SERVICES).as_posix()
        if path not in (THE_MODULE, PARSER_HOME):
            sites += _census(file.read_text(encoding="utf-8"), path)
    return sites


def _of(sites, *kinds):
    return [s for s in sites if s[0] in kinds and s[1:3] != GUARD]


def test_the_census_sees_each_shape_it_counts_and_not_the_others():
    source = """
from services.intent_service.temporal_utils import read_router_due_date as rd
async def keyword(s, d):
    await s.create_todo(text="x", due_date=d)
async def spread(s, d):
    kw = {"due_date": d} if d else {}
    await s.create_todo(text="x", **kw)
async def subscript(s, d):
    kw = {}
    kw["due_date"] = d
    await s.create_todo(text="x", **kw)
async def inline(s, d):
    await s.create_titles_in_project([], **dict(due_date=d))
async def reminder(s, d):
    await s.create_todo(text="x", reminder_date=d, due_date=d)
async def undated(s, kw):
    await s.create_todo(text="x", **kw)
def words(d):
    return format_line(due_date=d)
def aliased(p):
    return rd(p)
def old(h, b):
    return h._bound_due_date(b)
"""
    assert [(kind, function) for kind, _, function, _ in _census(source, "x.py")] == [
        ("create", "keyword"),
        ("create", "spread"),
        ("create", "subscript"),
        ("create", "inline"),
        ("reminder", "reminder"),
        ("parser", "aliased"),
        ("moved", "old"),
    ]


def test_no_more_modules_decide_or_carry_a_creates_due_date_than_the_ceiling():
    """The note's pin 5. Measured on origin/main before the build: 2 modules,
    ``intent_service/todo_handlers.py`` and ``intent_service/todo_project_attach.py``.
    They hold 2 parser calls on the create path and 6 calls that pass a to-do's due
    date (4 and 2). Both modules still hand the decided date to the store after the
    build, so this ceiling stops a third; the two tests below stop a second decider."""
    sites = _of(_services_census(), "parser", "create")
    modules = sorted({path for _, path, _, _ in sites})
    assert len(modules) <= DECIDING_MODULES_CEILING, sites


def test_nothing_on_the_create_path_reads_the_routers_due_words_but_the_module():
    """ "The module is its only caller on the create path." Two calls on main today."""
    assert _of(_services_census(), "parser") == []


def test_no_route_calls_the_three_moved_helpers():
    """ "Their callers switch to ``decide_create_due``." Six calls on main today."""
    assert _of(_services_census(), "moved") == []


def test_reminder_creates_are_counted_apart_and_do_not_grow():
    """Out of this step: 3 on main today. A to-do create cannot hide among them."""
    assert len(_of(_services_census(), "reminder")) <= 3
