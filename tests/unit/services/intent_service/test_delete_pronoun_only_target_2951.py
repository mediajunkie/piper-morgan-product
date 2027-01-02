"""Issue 2951: a delete whose only router target is a pronoun asks which one.

Written before the fix. On main ``handle_delete_todo_targets`` looks the pronoun up as a
title, and the partial match binds "it" to "clean the kitchen". Complete already asks
(issue 2328), so the wanted reply is read from complete's own guard, run on the same rows
and target, with "delete" in place of "complete". The sentence is not retyped here.

Each test's docstring says "TRUE ON MAIN TODAY" when it guards against a regression; every
other test fails on main.

NAMED READING, mixed targets (a question for the architect, not a ruling): when one target
is only a pronoun and another is a real name ("delete it and call mom"), the whole turn gets
the which-one question over every open row. The pronoun binds nothing, and the named row is
not confirmed alone, because that would drop half of the ask without saying so. Pinned only
by ``test_reading_a_pronoun_beside_a_real_name_asks_over_every_open_row``.

Layer: the real handler, resolver and offer store. Only the to-do store is a fake, and the
shown list is recorded through the handler's own method. No model, database or network.
"""

from unittest.mock import AsyncMock, MagicMock
from uuid import uuid4

import pytest

from services.domain.models import Intent, Todo
from services.intent_service import todo_handlers as th
from services.intent_service.delete_todo_pick import DELETE_PICK_KIND, last_numbered_list
from services.intent_service.destructive_confirm import (
    CONFIRMED_CONTEXT_KEY,
    RESOLVED_TODO_CONTEXT_KEY,
)
from services.intent_service.soft_invocation import WorkflowOfferService
from services.shared_types import IntentCategory

CONFIRM_KIND = "todo_batch_delete"

# Each pronoun the word-set check accepts, with a title that contains its letters.
PRONOUN_AND_TITLE = [
    ("it", "clean the kitchen"),
    ("that", "thatch the shed roof"),
    ("this", "pull up the thistles"),
    ("them", "pick a party theme"),
    ("these", "proofread the theses"),
    ("those", "return those library books"),
    ("they", "ask if they deliver"),
    ("that one", "dust that one shelf"),
    ("this one", "water this one fern"),
    ("those ones", "wash those ones by hand"),
]
LETTER_ROWS = ["pitch the tent", "edit the draft", "that's the plan"]


class _Chat:
    """One person, one session, and a to-do store holding ``titles``."""

    def __init__(self, *titles, session=True):
        self.rows = []
        for title in titles:
            row = Todo(text=title, priority="medium")
            row.id = str(uuid4())
            self.rows.append(row)
        self.user = uuid4()
        self.session = f"s-{uuid4()}" if session else None
        self.offers = WorkflowOfferService()
        self.handlers = th.TodoIntentHandlers()
        self.store = self.handlers.todo_service = AsyncMock()
        self.store.list_todos = AsyncMock(return_value=self.rows)
        self.store.delete_todo = AsyncMock(return_value=True)

    def show_list(self):
        self.handlers._remember_numbered_list(
            self.session,
            str(self.user),
            "active todos",
            [r.id for r in self.rows],
            [r.text for r in self.rows],
            groups=[[r.id] for r in self.rows],
        )

    async def ask(self, verb, targets, message=None, extra=None):
        message = message or f"{verb} it"
        intent = Intent(
            category=IntentCategory.EXECUTION,
            action=f"{verb}_todo",
            original_message=message,
            confidence=0.95,
            context={
                "original_message": message,
                "inversion_args": {"targets": targets},
                **(extra or {}),
            },
        )
        handle = getattr(self.handlers, f"handle_{verb}_todo_targets")
        return await handle(intent, self.session, self.user, self.offers, str(self.user))

    def armed(self):
        offer = self.offers.peek_pending_offer(self.session, str(self.user))
        return offer["pending_action"] if offer else None

    def ids(self):
        return [str(r.id) for r in self.rows]


async def _complete_reply_said_for_delete(titles, target, shown=False, session=True):
    """What complete's guard (issue 2328) says for these rows, with delete's verb."""
    assert not any("complete" in t for t in titles)
    chat = _Chat(*titles, session=session)
    if shown:
        chat.show_list()
    reply, armed = await chat.ask("complete", [target])
    chat.store.complete_todo.assert_not_called()
    return reply.replace("complete", "delete"), armed


def _assert_which_one_is_armed(chat):
    """The which-one pick is armed for delete over every open row; no row is bound."""
    pending = chat.armed()
    assert pending is not None, "no question is armed"
    assert pending["kind"] == DELETE_PICK_KIND, f"armed {pending['kind']}, not the pick"
    assert pending["verb"] == "delete"
    assert pending["pick_ids"] == chat.ids()
    chat.store.delete_todo.assert_not_called()


# ── the fault ────────────────────────────────────────────────────────────────


async def test_acceptance_it_never_confirms_clean_the_kitchen():
    """The issue's own case: rows "clean the kitchen" and "call mom", target name:it."""
    titles = ["clean the kitchen", "call mom"]
    chat = _Chat(*titles)

    reply, armed = await chat.ask("delete", ["name:it"])

    assert "(yes/no)" not in reply
    assert 'Delete the to-do "clean the kitchen"' not in reply
    assert (reply, armed) == await _complete_reply_said_for_delete(titles, "name:it")
    assert armed is True
    assert "Which one should I delete?" in reply
    _assert_which_one_is_armed(chat)
    # The rows shown are the session's numbered list, so "2" means "call mom" next turn.
    assert [str(i) for i in last_numbered_list(chat.session, str(chat.user)).ids] == chat.ids()


@pytest.mark.parametrize("prefix", ["name:", ""], ids=["name-prefix", "bare"])
@pytest.mark.parametrize("pronoun,title", PRONOUN_AND_TITLE, ids=[p for p, _ in PRONOUN_AND_TITLE])
async def test_every_pronoun_asks_which_one(pronoun, title, prefix):
    assert th._is_pronoun_only_target(pronoun) and pronoun in title  # the case is a real one
    titles = [title, "call mom"]
    chat = _Chat(*titles)

    reply, armed = await chat.ask("delete", [prefix + pronoun], f"delete {pronoun}")

    assert "(yes/no)" not in reply
    assert (reply, armed) == await _complete_reply_said_for_delete(titles, prefix + pronoun)
    _assert_which_one_is_armed(chat)


@pytest.mark.parametrize("target", ["name:it", "name:that", "it", "that", "Name:It", 'name:"it"'])
async def test_rows_that_hold_the_letters_are_never_bound(target):
    chat = _Chat(*LETTER_ROWS)

    reply, armed = await chat.ask("delete", [target])

    assert "(yes/no)" not in reply and "couldn't find" not in reply
    assert (reply, armed) == await _complete_reply_said_for_delete(LETTER_ROWS, target)
    _assert_which_one_is_armed(chat)


async def test_with_the_list_on_screen_the_question_stands_alone():
    """Complete does not repeat a list the person can already see; nor does delete."""
    titles = ["clean the kitchen", "call mom"]
    chat = _Chat(*titles)
    chat.show_list()

    reply, armed = await chat.ask("delete", ["name:it"])

    assert (reply, armed) == await _complete_reply_said_for_delete(titles, "name:it", shown=True)
    assert "clean the kitchen" not in reply
    _assert_which_one_is_armed(chat)


async def test_with_no_session_nothing_is_asked_and_no_row_is_named_as_the_target():
    """Nothing could hold an answer, so complete asks nothing; delete says the same."""
    titles = ["clean the kitchen", "call mom"]
    chat = _Chat(*titles, session=False)

    reply, armed = await chat.ask("delete", ["name:it"])

    assert (reply, armed) == await _complete_reply_said_for_delete(titles, "name:it", session=False)
    assert armed is False
    chat.store.delete_todo.assert_not_called()


@pytest.mark.parametrize("target", ["name:it", "that", "name:those ones"])
async def test_the_resolver_is_never_called_for_a_pronoun(target, monkeypatch):
    chat = _Chat("clean the kitchen", "call mom")
    spy = MagicMock(wraps=th.resolve_router_targets)
    monkeypatch.setattr(th, "resolve_router_targets", spy)

    await chat.ask("delete", [target])

    _assert_which_one_is_armed(chat)
    spy.assert_not_called()


async def test_reading_a_pronoun_beside_a_real_name_asks_over_every_open_row():
    """The NAMED READING at the top of this file. On main the pronoun binds "clean the
    kitchen", and the reply says the person asked about it."""
    chat = _Chat("clean the kitchen", "call mom", "water the plants")

    reply, armed = await chat.ask("delete", ["name:it", "name:call mom"], "delete it and call mom")

    assert "You asked about these" not in reply and "(yes/no)" not in reply
    assert armed is True
    assert all(r.text in reply for r in chat.rows)
    _assert_which_one_is_armed(chat)


# ── a target quoted whole (Arch's review, mail 01MBA3AD0VTN1SW0825MK7MYRH) ─────────────────
#
# Written by the builder, before the change. Only the resolver took off outer quotes,
# so ``"name:it"`` reached the pronoun check as one word that is not a pronoun, got past
# the guard on BOTH verbs, and was then matched by its letters.


@pytest.mark.parametrize("target", ['"name:it"', "'name:that'", "“name:it”", '"it"', "'that one'"])
async def test_a_delete_target_quoted_whole_still_asks_which_one(target):
    chat = _Chat("clean the kitchen", "thatch the shed roof", "call mom")

    reply, armed = await chat.ask("delete", [target])

    assert "(yes/no)" not in reply and "couldn't find" not in reply
    assert "Which one should I delete?" in reply and armed is True
    _assert_which_one_is_armed(chat)


@pytest.mark.parametrize("target", ['"name:it"', "'name:that'", "“name:it”"])
async def test_a_complete_target_quoted_whole_still_asks_which_one(target):
    """Issue 2328's own intent: a pronoun names no row, so nothing is completed or
    confirmed by its letters."""
    chat = _Chat("clean the kitchen", "thatch the shed roof", "call mom")

    reply, armed = await chat.ask("complete", [target])

    assert "(yes/no)" not in reply and "couldn't find" not in reply
    assert "Which one should I complete?" in reply and armed is True
    pending = chat.armed()
    assert pending["kind"] == DELETE_PICK_KIND and pending["verb"] == "complete"
    assert pending["pick_ids"] == chat.ids()
    chat.store.complete_todo.assert_not_called()


# ── no regression ────────────────────────────────────────────────────────────


def _assert_confirm_binds(chat, row):
    pending = chat.armed()
    assert pending is not None and pending["kind"] == CONFIRM_KIND
    assert pending["intent"].context[th.BATCH_DELETE_IDS_KEY] == [row.id]
    chat.store.delete_todo.assert_not_called()


async def test_a_real_name_still_arms_the_confirm_for_its_one_row():
    """TRUE ON MAIN TODAY."""
    chat = _Chat("clean the kitchen", "call mom")

    reply, armed = await chat.ask("delete", ["name:kitchen"], "delete the kitchen one")

    assert (reply, armed) == ('Delete the to-do "clean the kitchen"? (yes/no)', True)
    _assert_confirm_binds(chat, chat.rows[0])


async def test_an_ordinal_still_binds_against_the_shown_list():
    """TRUE ON MAIN TODAY."""
    chat = _Chat("clean the kitchen", "call mom")
    chat.show_list()

    reply, armed = await chat.ask("delete", ["2"], "delete the second one")

    assert (reply, armed) == ('Delete the to-do "call mom"? (yes/no)', True)
    _assert_confirm_binds(chat, chat.rows[1])


async def test_a_pronoun_among_other_words_is_still_a_name():
    """TRUE ON MAIN TODAY."""
    chat = _Chat("edit it twice", "call mom")

    reply, armed = await chat.ask("delete", ["name:edit it"], "delete edit it")

    assert (reply, armed) == ('Delete the to-do "edit it twice"? (yes/no)', True)
    _assert_confirm_binds(chat, chat.rows[0])


async def test_with_nothing_open_the_reply_still_says_so():
    """TRUE ON MAIN TODAY. There is nothing to pick from, so nothing is asked."""
    chat = _Chat()

    reply, armed = await chat.ask("delete", ["name:it"])

    assert (reply, armed) == ("You have no active to-dos to delete.", False)
    assert chat.armed() is None


async def test_a_confirmed_yes_still_deletes_the_bound_row_when_the_target_was_a_pronoun():
    """TRUE ON MAIN TODAY. The yes carries the bound id; it is not asked again."""
    chat = _Chat("clean the kitchen", "call mom")
    row = chat.rows[1]

    reply, armed = await chat.ask(
        "delete",
        ["name:it"],
        extra={
            CONFIRMED_CONTEXT_KEY: True,
            th.BATCH_DELETE_IDS_KEY: [row.id],
            th.BATCH_DELETE_TEXTS_KEY: [row.text],
            th.BATCH_DELETE_LEFT_KEY: [],
        },
    )

    assert (reply, armed) == ('Deleted the to-do "call mom".', False)
    deleted = [str(c.kwargs["todo_id"]) for c in chat.store.delete_todo.call_args_list]
    assert deleted == [row.id]


async def test_a_yes_to_the_gates_own_confirm_is_still_left_to_the_other_handler():
    """TRUE ON MAIN TODAY (issue 1975): "delete it" just after a reminder was saved is
    confirmed by the gate, which binds the row under its own key."""
    chat = _Chat("clean the kitchen", "call mom")
    row = chat.rows[1]
    bound = {"todo_id": row.id, "text": row.text, "number": "2"}

    result = await chat.ask(
        "delete",
        ["name:it"],
        extra={CONFIRMED_CONTEXT_KEY: True, RESOLVED_TODO_CONTEXT_KEY: bound},
    )

    assert result is None
    assert chat.armed() is None


async def test_completes_own_guard_still_asks_in_completes_words():
    """TRUE ON MAIN TODAY (issue 2328)."""
    chat = _Chat("clean the kitchen", "call mom")

    reply, armed = await chat.ask("complete", ["name:it"])

    assert armed is True
    assert reply == (
        "I haven't shown you a numbered list yet. Here are your to-dos:\n\n"
        '1. "clean the kitchen"\n2. "call mom"\n\n'
        "Which one should I complete? Say the number or the name, or 'never mind' to leave "
        "them alone."
    )
    pending = chat.armed()
    assert pending["kind"] == DELETE_PICK_KIND and pending["verb"] == "complete"
    assert pending["pick_ids"] == chat.ids()
    chat.store.complete_todo.assert_not_called()
