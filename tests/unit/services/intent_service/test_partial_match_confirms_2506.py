"""Issue 2506 (Arch's ruling R1, widened by R2, 2026-12-04): a router-named target
that binds a todo only LOOSELY never completes it without a question.

Found on 2026-12-04: on OpenAI the live router read "make handle mean mark it done"
as ``complete_todo`` with ``targets: ["name:handle"]``. The resolver took the fragment
as a partial match on the one todo with "handle" in its title, and the handler
completed it with no question (3 of 3 in a local end-to-end read,
``dev/2026/12/04/2505-classifier-measurement/report-2506-local-handle.md``).

The rule is about HOW an item was bound, never about the words of the message:
- firm: an exact title (case and surrounding whitespace aside), an ordinal, a range,
  or ``last`` on a list the person was shown. One firm item completes, as before.
- loose: a partial or word-set name match, or ``all``. One loose item arms the
  confirm, in CXO's existing words for one write, and changes nothing.

Layer: the resolver (pure) and ``handle_complete_todo_targets`` with the todo service,
the offer store and the session context replaced. No model, no database. What a model
names for a sentence is not measured here.
"""

import ast
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock
from uuid import uuid4

import pytest

from services.domain.models import Intent, IntentCategory, Todo
from services.intent_service.conversation_context import NumberedList
from services.intent_service.destructive_confirm import (
    CONFIRM_PENDING_ACTION_WORKFLOW,
    CONFIRMED_CONTEXT_KEY,
)
from services.intent_service.todo_handlers import (
    BATCH_COMPLETE_IDS_KEY,
    BATCH_COMPLETE_LEFT_KEY,
    BATCH_COMPLETE_TEXTS_KEY,
    ONE_ITEM_CONFIRM_KEY,
    TodoIntentHandlers,
    resolve_router_targets,
)

SERVICES = Path(__file__).resolve().parents[4] / "services"
SENTENCE = "make handle mean mark it done"
VENDOR = "zz handle the vendor call"
PLAN = "zz review the plan"
QUESTION = f'Mark "{VENDOR}" as done? (yes/no)'
DECLINE = f'Okay — I won\'t mark "{VENDOR}" done. Nothing has been changed.'


def _todo(text: str) -> Todo:
    t = Todo(text=text, priority="medium")
    t.id = str(uuid4())
    t.completed = False
    return t


def _intent(message: str, targets, extra=None) -> Intent:
    ctx = {"original_message": message, "inversion_args": {"targets": targets}}
    if extra:
        ctx.update(extra)
    return Intent(
        category=IntentCategory.EXECUTION,
        action="complete_todo",
        original_message=message,
        confidence=0.9,
        context=ctx,
    )


@pytest.fixture
def two():
    return [_todo(VENDOR), _todo(PLAN)]


class TestTheResolverSaysHowEachItemWasBound:
    @pytest.mark.parametrize("token", ["name:handle", "handle", "name:vendor call", "NAME:Handle"])
    def test_a_partial_name_is_loose(self, two, token):
        loose: set = set()
        picked, unresolved = resolve_router_targets(
            [token], two, ordinal_candidates=[], loose=loose
        )
        assert picked == [two[0]] and unresolved == []
        assert loose == {two[0].id}

    def test_a_title_inside_the_named_text_is_loose_too(self, two):
        loose: set = set()
        picked, _ = resolve_router_targets(
            [f"name:please finish {PLAN} today"], two, ordinal_candidates=[], loose=loose
        )
        assert picked == [two[1]] and loose == {two[1].id}

    @pytest.mark.parametrize(
        "token", [f"name:{VENDOR}", VENDOR, f"name:  {VENDOR.upper()}  ", f'name:"{VENDOR}"']
    )
    def test_an_exact_title_is_firm(self, two, token):
        loose: set = set()
        picked, unresolved = resolve_router_targets(
            [token], two, ordinal_candidates=[], loose=loose
        )
        assert picked == [two[0]] and unresolved == []
        assert loose == set()

    @pytest.mark.parametrize("token", ["1", "#2", "1-2", "last"])
    def test_a_position_on_the_shown_list_is_firm(self, two, token):
        loose: set = set()
        picked, unresolved = resolve_router_targets(
            [token], two, ordinal_candidates=two, loose=loose
        )
        assert picked and unresolved == []
        assert loose == set()

    def test_all_is_loose_for_every_item(self, two):
        loose: set = set()
        picked, _ = resolve_router_targets(["all"], two, ordinal_candidates=[], loose=loose)
        assert picked == two and loose == {t.id for t in two}

    def test_an_item_named_exactly_and_also_swept_by_all_is_loose(self, two):
        loose: set = set()
        resolve_router_targets([f"name:{VENDOR}", "all"], two, ordinal_candidates=[], loose=loose)
        assert two[0].id in loose

    def test_without_the_argument_nothing_changes_for_other_callers(self, two):
        assert resolve_router_targets(["name:handle"], two, ordinal_candidates=[]) == (
            [two[0]],
            [],
        )


class TestOneLooselyBoundItemAsksFirst:
    @pytest.fixture
    def handlers(self, two):
        h = TodoIntentHandlers()
        h.todo_service = AsyncMock()
        h.todo_service.list_todos = AsyncMock(return_value=two)
        h.todo_service.complete_todo = AsyncMock(
            side_effect=lambda todo_id, user_id: next(t for t in two if t.id == str(todo_id))
        )
        h._due_reminder_todos = AsyncMock(return_value=[])
        return h

    @pytest.fixture
    def offers(self):
        store = MagicMock()
        store.set_pending_offer = MagicMock()
        return store

    @pytest.fixture
    def session_ctx(self, monkeypatch):
        ctx = MagicMock()
        ctx.last_numbered_list = None
        monkeypatch.setattr(
            "services.intent_service.conversation_context.get_or_create_context",
            lambda session_id, user_id=None: ctx,
        )
        return ctx

    @pytest.mark.asyncio
    @pytest.mark.parametrize("targets", [["name:handle"], ["handle"]])
    async def test_the_2506_sentence_changes_nothing_and_shows_the_confirm(
        self, handlers, offers, session_ctx, two, targets
    ):
        """The router's own two target shapes from the 2026-12-04 read."""
        msg, armed = await handlers.handle_complete_todo_targets(
            _intent(SENTENCE, targets), "s1", uuid4(), offers, "u"
        )
        assert (msg, armed) == (QUESTION, True)
        handlers.todo_service.complete_todo.assert_not_awaited()
        offers.set_pending_offer.assert_called_once()
        session_id, offer = offers.set_pending_offer.call_args.args
        assert session_id == "s1"
        assert offers.set_pending_offer.call_args.kwargs == {"user_id": "u"}
        assert offer["workflow_type"] == CONFIRM_PENDING_ACTION_WORKFLOW
        assert offer["question"] == QUESTION
        assert offer["decline_message"] == DECLINE
        bound = offer["pending_action"]["intent"]
        assert offer["pending_action"]["action"] == "complete_todo"
        assert bound.context[BATCH_COMPLETE_IDS_KEY] == [two[0].id]
        assert bound.context[BATCH_COMPLETE_TEXTS_KEY] == [VENDOR]
        assert bound.context[BATCH_COMPLETE_LEFT_KEY] == [PLAN]

    @pytest.mark.asyncio
    async def test_an_honest_partial_ask_gets_the_same_one_confirm(
        self, handlers, offers, session_ctx
    ):
        """The accepted cost (Arch, CXO): "mark the vendor call done" is asked once."""
        msg, armed = await handlers.handle_complete_todo_targets(
            _intent("mark the vendor call done", ["name:vendor call"]), "s1", uuid4(), offers, "u"
        )
        assert (msg, armed) == (QUESTION, True)
        handlers.todo_service.complete_todo.assert_not_awaited()

    @pytest.mark.asyncio
    async def test_the_yes_completes_exactly_the_one_named_and_says_only_that(
        self, handlers, offers, session_ctx, two
    ):
        """CXO 2026-12-04 (mail 01M90V6N7J): after a yes to the one-item confirm the
        line is ``Marked "X" as done.``: no count, no list of what was not touched."""
        await handlers.handle_complete_todo_targets(
            _intent(SENTENCE, ["name:handle"]), "s1", uuid4(), offers, "u"
        )
        bound = offers.set_pending_offer.call_args.args[1]["pending_action"]["intent"]
        assert bound.context[ONE_ITEM_CONFIRM_KEY] is True  # written where the confirm arms
        offers.set_pending_offer.reset_mock()
        msg, armed = await handlers.handle_complete_todo_targets(
            self._confirmed_from(bound), "s1", uuid4(), offers, "u"
        )
        assert armed is False
        called = [
            str(c.kwargs["todo_id"]) for c in handlers.todo_service.complete_todo.call_args_list
        ]
        assert called == [two[0].id]
        assert msg == f'Marked "{VENDOR}" as done.'
        offers.set_pending_offer.assert_not_called()

    @staticmethod
    def _confirmed_from(bound: Intent) -> Intent:
        return Intent(
            category=bound.category,
            action=bound.action,
            original_message=bound.original_message,
            confidence=bound.confidence,
            context={**bound.context, CONFIRMED_CONTEXT_KEY: True},
        )

    @pytest.mark.asyncio
    async def test_a_carve_out_that_leaves_one_item_keeps_the_batch_line(
        self, handlers, offers, session_ctx, two
    ):
        """Arch 2026-12-04: the line keys on WHICH confirm was shown, never on the count.
        "everything but the plan" binds one item and the leftovers line is the point."""
        intent = _intent("mark everything done except the plan", ["all"])
        intent.context["inversion_args"]["exclude"] = [f"name:{PLAN}"]
        msg, armed = await handlers.handle_complete_todo_targets(intent, "s1", uuid4(), offers, "u")
        assert armed is True
        assert msg != QUESTION and msg.startswith("Complete 1 ")
        bound = offers.set_pending_offer.call_args.args[1]["pending_action"]["intent"]
        assert ONE_ITEM_CONFIRM_KEY not in bound.context
        assert bound.context[BATCH_COMPLETE_IDS_KEY] == [two[0].id]
        msg, armed = await handlers.handle_complete_todo_targets(
            self._confirmed_from(bound), "s1", uuid4(), offers, "u"
        )
        assert msg.split("\n\n") == ["Marked 1 to-do done:", f"- {VENDOR}", f'Left "{PLAN}" as is.']

    @pytest.mark.asyncio
    async def test_a_stale_marker_never_rides_into_a_batch_confirm(
        self, handlers, offers, session_ctx, two
    ):
        intent = _intent("mark both done", ["all"], extra={ONE_ITEM_CONFIRM_KEY: True})
        msg, armed = await handlers.handle_complete_todo_targets(intent, "s1", uuid4(), offers, "u")
        assert armed is True
        bound = offers.set_pending_offer.call_args.args[1]["pending_action"]["intent"]
        assert ONE_ITEM_CONFIRM_KEY not in bound.context
        assert len(bound.context[BATCH_COMPLETE_IDS_KEY]) == 2

    @pytest.mark.asyncio
    async def test_a_todo_gone_by_the_yes_says_so_in_one_line_and_claims_nothing(
        self, handlers, offers, session_ctx, two
    ):
        """CXO 2026-12-04 (mail 01M90VTD60): a singular line here too."""
        await handlers.handle_complete_todo_targets(
            _intent(SENTENCE, ["name:handle"]), "s1", uuid4(), offers, "u"
        )
        bound = offers.set_pending_offer.call_args.args[1]["pending_action"]["intent"]
        handlers.todo_service.complete_todo = AsyncMock(return_value=None)
        msg, armed = await handlers.handle_complete_todo_targets(
            self._confirmed_from(bound), "s1", uuid4(), offers, "u"
        )
        assert armed is False
        assert msg == (
            f"I couldn't mark \"{VENDOR}\" done. It's no longer there, "
            "so nothing has been changed."
        )

    @pytest.mark.asyncio
    async def test_a_batch_whose_one_item_is_gone_keeps_the_batch_failure_line(
        self, handlers, offers, session_ctx, two
    ):
        intent = _intent("mark everything done except the plan", ["all"])
        intent.context["inversion_args"]["exclude"] = [f"name:{PLAN}"]
        await handlers.handle_complete_todo_targets(intent, "s1", uuid4(), offers, "u")
        bound = offers.set_pending_offer.call_args.args[1]["pending_action"]["intent"]
        handlers.todo_service.complete_todo = AsyncMock(return_value=None)
        msg, _ = await handlers.handle_complete_todo_targets(
            self._confirmed_from(bound), "s1", uuid4(), offers, "u"
        )
        assert msg.splitlines()[0] == "Marked nothing done:"
        assert f'Couldn\'t mark "{VENDOR}" done' in msg

    @pytest.mark.asyncio
    async def test_all_over_a_single_item_asks_first(self, handlers, offers, session_ctx, two):
        """R2: ``all`` used to complete with no question when the pool held one item."""
        handlers.todo_service.list_todos = AsyncMock(return_value=two[:1])
        msg, armed = await handlers.handle_complete_todo_targets(
            _intent("make take care of mean mark it done", ["all"]), "s1", uuid4(), offers, "u"
        )
        assert (msg, armed) == (QUESTION, True)
        handlers.todo_service.complete_todo.assert_not_awaited()

    @pytest.mark.asyncio
    async def test_with_no_session_it_neither_arms_nor_writes(self, handlers, offers, two):
        msg, armed = await handlers.handle_complete_todo_targets(
            _intent(SENTENCE, ["name:handle"]), None, uuid4(), offers, "u"
        )
        assert armed is False
        assert msg == (
            f"I found \"{VENDOR}\", but I can't ask you to confirm here, so I haven't marked "
            "it done. Nothing has been changed."
        )
        handlers.todo_service.complete_todo.assert_not_awaited()
        offers.set_pending_offer.assert_not_called()

    @pytest.mark.asyncio
    @pytest.mark.parametrize("target", [f"name:{VENDOR}", f"name:{VENDOR.title()}", VENDOR])
    async def test_an_exact_title_still_completes_with_no_question(
        self, handlers, offers, session_ctx, two, target
    ):
        msg, armed = await handlers.handle_complete_todo_targets(
            _intent(f"complete {VENDOR}", [target]), "s1", uuid4(), offers, "u"
        )
        assert armed is False and "?" not in msg
        handlers.todo_service.complete_todo.assert_awaited_once()
        assert str(handlers.todo_service.complete_todo.call_args.kwargs["todo_id"]) == two[0].id
        offers.set_pending_offer.assert_not_called()

    @pytest.mark.asyncio
    @pytest.mark.parametrize("target,index", [("1", 0), ("2", 1), ("last", 1)])
    async def test_a_position_on_a_shown_list_still_completes_with_no_question(
        self, handlers, offers, session_ctx, two, target, index
    ):
        session_ctx.last_numbered_list = NumberedList(
            kind="todos", ids=[t.id for t in two], texts=[t.text for t in two]
        )
        msg, armed = await handlers.handle_complete_todo_targets(
            _intent("complete that one", [target]), "s1", uuid4(), offers, "u"
        )
        assert armed is False and "?" not in msg
        assert str(handlers.todo_service.complete_todo.call_args.kwargs["todo_id"]) == two[index].id
        offers.set_pending_offer.assert_not_called()


def _functions_calling_the_resolver() -> set:
    callers = set()
    for path in sorted(SERVICES.rglob("*.py")):
        text = path.read_text(encoding="utf-8")
        if "resolve_router_targets(" not in text:
            continue
        tree = ast.parse(text)
        for node in ast.walk(tree):
            if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                continue
            if node.name == "resolve_router_targets":
                continue
            for call in ast.walk(node):
                if (
                    isinstance(call, ast.Call)
                    and isinstance(call.func, ast.Name)
                    and call.func.id == "resolve_router_targets"
                ):
                    callers.add(f"{path.relative_to(SERVICES.parent)}::{node.name}")
    return callers


def test_every_caller_of_the_resolver_is_one_that_was_read_for_this_rule():
    """A new caller that WRITES on one resolved item must take the ``loose`` set too.

    The four today (read 2026-12-04): complete (this rule), delete (DESTRUCTIVE: always
    confirms), the clear resolver (asks, or re-enters complete or delete, so their gates
    run), and the clear resolver's refinement of a set the person is answering about.

    Issue 2862 (read 2026-12-26; Arch's ruling, mail 01MATQQXT7E6XN6JRB001034WW) adds a
    fifth: the complete entry's ask, ``floor_write_ask._exact_router_row``. It writes
    nothing: it chooses which row a yes/no question names. It passes ``loose`` and
    ``said`` and returns a row only for one firm binding
    (``test_write_ask_reads_router_targets_2862.py``).
    """
    assert _functions_calling_the_resolver() == {
        "services/intent_service/floor_write_ask.py::_exact_router_row",
        "services/intent_service/todo_handlers.py::handle_complete_todo_targets",
        "services/intent_service/todo_handlers.py::handle_delete_todo_targets",
        "services/intent_service/clear_todos.py::run_clear_todos",
        "services/intent_service/clear_todos.py::_refine_bound_set",
    }
