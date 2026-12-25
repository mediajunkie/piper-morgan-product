"""Issue 2822 (Arch 2026-12-24, mail 01MANGJX2ZA05ADBKABJWWNHE7; CXO 01MANGPQS2HZEXDW7ZJYBTJGX7):
"mark X as done" by name reaches every open to-do, whether or not a reminder is due.

Found on beta ``8242b7a7c5`` in Web's served read for issue 2794: with a "call mom"
reminder due, ``mark sort the plinth as done`` was answered ``I couldn't find "sort the
plinth" in your due reminders. You have: …`` and the open to-do was not completed. The
handler used one pool for names: the due reminders when any were due.

The rule:
- a NAME is looked up among every open to-do (a due reminder is one of them);
- a firm match (the exact title, which the person's words held) beats a loose one,
  whichever of the two it is;
- ``all``, positions and ranges are unchanged: ``all`` still means the due reminders
  when any are due (CXO 2026-10-06).

Layer: ``handle_complete_todo_targets`` and ``resolve_router_targets`` with the todo
service, the due-reminder read, the offer store and the session context replaced. No
model, no database. What the router names for a sentence is not measured here.
"""

from unittest.mock import AsyncMock, MagicMock
from uuid import uuid4

import pytest

from services.domain.models import Intent, IntentCategory, Todo
from services.intent_service.todo_handlers import (
    TodoIntentHandlers,
    _names_only,
    resolve_router_targets,
)

PLINTH = "sort the plinth"
PLATES = "sort the plates"
MOM = "call mom"
DONE = f"Nice - I've marked '{PLINTH}' as done. Good progress!"


def _todo(text: str) -> Todo:
    t = Todo(text=text, priority="medium")
    t.id = str(uuid4())
    t.completed = False
    return t


def _intent(message: str, targets, exclude=None) -> Intent:
    args = {"targets": targets}
    if exclude:
        args["exclude"] = exclude
    return Intent(
        category=IntentCategory.EXECUTION,
        action="complete_todo",
        original_message=message,
        confidence=0.9,
        context={"original_message": message, "inversion_args": args},
    )


def _handlers(open_rows, due_rows):
    h = TodoIntentHandlers()
    h.todo_service = AsyncMock()
    h.todo_service.list_todos = AsyncMock(return_value=list(open_rows))
    h.todo_service.complete_todo = AsyncMock(
        side_effect=lambda todo_id, user_id: next(t for t in open_rows if t.id == str(todo_id))
    )
    h._due_reminder_todos = AsyncMock(return_value=list(due_rows))
    return h


@pytest.fixture
def offers():
    store = MagicMock()
    store.set_pending_offer = MagicMock()
    return store


@pytest.fixture(autouse=True)
def session_ctx(monkeypatch):
    ctx = MagicMock()
    ctx.last_numbered_list = None
    monkeypatch.setattr(
        "services.intent_service.conversation_context.get_or_create_context",
        lambda session_id, user_id=None: ctx,
    )
    return ctx


def _completed_ids(handlers):
    return [str(c.kwargs["todo_id"]) for c in handlers.todo_service.complete_todo.await_args_list]


class TestANameReachesEveryOpenTodo:
    @pytest.mark.asyncio
    @pytest.mark.parametrize("targets", [[f"name:{PLINTH}"], [PLINTH]])
    async def test_the_served_case_a_reminder_of_another_name_is_due(self, offers, targets):
        """Web's read on beta: both shapes the router gives the target."""
        plinth, mom = _todo(PLINTH), _todo(MOM)
        h = _handlers([plinth, mom], due_rows=[mom])
        msg, armed = await h.handle_complete_todo_targets(
            _intent(f"mark {PLINTH} as done", targets), "s1", uuid4(), offers, "u"
        )
        assert (msg, armed) == (DONE, False)
        assert _completed_ids(h) == [plinth.id]
        assert "reminder" not in msg

    @pytest.mark.asyncio
    async def test_with_no_reminder_due_it_completes_as_before(self, offers):
        plinth, mom = _todo(PLINTH), _todo(MOM)
        h = _handlers([plinth, mom], due_rows=[])
        msg, armed = await h.handle_complete_todo_targets(
            _intent(f"mark {PLINTH} as done", [f"name:{PLINTH}"]), "s1", uuid4(), offers, "u"
        )
        assert (msg, armed) == (DONE, False)
        assert _completed_ids(h) == [plinth.id]

    @pytest.mark.asyncio
    async def test_a_due_reminder_named_exactly_completes_as_before(self, offers):
        plinth, mom = _todo(PLINTH), _todo(MOM)
        h = _handlers([plinth, mom], due_rows=[mom])
        msg, armed = await h.handle_complete_todo_targets(
            _intent(f"mark {MOM} as done", [f"name:{MOM}"]), "s1", uuid4(), offers, "u"
        )
        assert armed is False and MOM in msg
        assert _completed_ids(h) == [mom.id]


class TestAFirmMatchBeatsALooseOneAcrossBothLists:
    @pytest.mark.asyncio
    async def test_the_exact_open_todo_wins_over_a_due_reminder_that_shares_words(self, offers):
        """Arch's case: a due "sort the plates" must not turn "mark sort the plinth as
        done" into a question about the plates."""
        plates, plinth = _todo(PLATES), _todo(PLINTH)
        h = _handlers([plates, plinth], due_rows=[plates])
        msg, armed = await h.handle_complete_todo_targets(
            _intent(f"mark {PLINTH} as done", [f"name:{PLINTH}"]), "s1", uuid4(), offers, "u"
        )
        assert (msg, armed) == (DONE, False)
        assert _completed_ids(h) == [plinth.id]
        offers.set_pending_offer.assert_not_called()

    def test_the_resolver_reads_names_from_the_wider_rows(self):
        plates, plinth = _todo(PLATES), _todo(PLINTH)
        loose: set = set()
        picked, unresolved = resolve_router_targets(
            [f"name:{PLINTH}"],
            [plates],
            ordinal_candidates=[],
            loose=loose,
            said=f"mark {PLINTH} as done",
            name_candidates=[plates, plinth],
        )
        assert picked == [plinth] and unresolved == [] and loose == set()

    def test_without_the_argument_names_read_the_candidates_as_before(self):
        """Other callers are unchanged. This is also the fault in small: with only the
        due reminder to read, the name binds it loosely, by its shared words."""
        plates = _todo(PLATES)
        loose: set = set()
        picked, unresolved = resolve_router_targets(
            [f"name:{PLINTH}"], [plates], ordinal_candidates=[], loose=loose
        )
        assert picked == [plates] and unresolved == [] and loose == {plates.id}

    @pytest.mark.asyncio
    async def test_a_loose_name_still_asks_first(self, offers):
        """Issue 2506, unchanged: a fragment is not permission, on either list."""
        plinth, mom = _todo(PLINTH), _todo(MOM)
        h = _handlers([plinth, mom], due_rows=[mom])
        msg, armed = await h.handle_complete_todo_targets(
            _intent("mark the plinth one as done", ["name:plinth"]), "s1", uuid4(), offers, "u"
        )
        assert armed is True
        assert msg == f'Mark "{PLINTH}" as done? (yes/no)'
        assert _completed_ids(h) == []


class TestOneTitleOnBothLists:
    @pytest.mark.asyncio
    async def test_a_due_reminder_and_an_open_todo_of_one_title_ask_which(self, offers):
        """Arch's rule 4: several rows hold the name, so the person is asked; nothing is
        completed on this turn."""
        due_mom, open_mom, plinth = _todo(MOM), _todo(MOM), _todo(PLINTH)
        h = _handlers([due_mom, open_mom, plinth], due_rows=[due_mom])
        msg, armed = await h.handle_complete_todo_targets(
            _intent(f"mark {MOM} as done", [f"name:{MOM}"]), "s1", uuid4(), offers, "u"
        )
        assert armed is True
        assert _completed_ids(h) == []
        assert msg.rstrip().endswith("?") or "(yes/no)" in msg or "Which" in msg
        assert "due reminders" not in msg


class TestWhatDoesNotChange:
    @pytest.mark.asyncio
    async def test_all_still_means_the_due_reminders_when_any_are_due(self, offers):
        """CXO 2026-10-06, kept by Arch's rule 5."""
        mom, dentist, plinth = _todo(MOM), _todo("call the dentist"), _todo(PLINTH)
        h = _handlers([mom, dentist, plinth], due_rows=[mom, dentist])
        msg, armed = await h.handle_complete_todo_targets(
            _intent("mark all as done", ["all"]), "s1", uuid4(), offers, "u"
        )
        assert armed is True
        assert _completed_ids(h) == []
        offer = offers.set_pending_offer.call_args.args[1]
        bound = offer["pending_action"]["intent"].context
        from services.intent_service.todo_handlers import BATCH_COMPLETE_IDS_KEY

        assert bound[BATCH_COMPLETE_IDS_KEY] == [mom.id, dentist.id]
        assert PLINTH not in msg

    @pytest.mark.asyncio
    async def test_all_but_a_name_keeps_the_due_pool_and_finds_the_name(self, offers):
        mom, dentist, plinth = _todo(MOM), _todo("call the dentist"), _todo(PLINTH)
        h = _handlers([mom, dentist, plinth], due_rows=[mom, dentist])
        msg, armed = await h.handle_complete_todo_targets(
            _intent("mark all but call mom as done", ["all"], exclude=[f"name:{MOM}"]),
            "s1",
            uuid4(),
            offers,
            "u",
        )
        assert armed is True
        assert _completed_ids(h) == []
        offer = offers.set_pending_offer.call_args.args[1]
        from services.intent_service.todo_handlers import BATCH_COMPLETE_IDS_KEY

        assert offer["pending_action"]["intent"].context[BATCH_COMPLETE_IDS_KEY] == [dentist.id]

    @pytest.mark.asyncio
    async def test_all_but_an_open_todo_that_is_not_due_is_not_a_miss(self, offers):
        """The carve-out names a row outside the due pool. It is found (so the reply is
        not "couldn't find"), it removes nothing, and the due reminders are asked about."""
        mom, dentist, plinth = _todo(MOM), _todo("call the dentist"), _todo(PLINTH)
        h = _handlers([mom, dentist, plinth], due_rows=[mom, dentist])
        msg, armed = await h.handle_complete_todo_targets(
            _intent(f"mark all but {PLINTH} as done", ["all"], exclude=[f"name:{PLINTH}"]),
            "s1",
            uuid4(),
            offers,
            "u",
        )
        assert armed is True and "couldn't find" not in msg
        assert _completed_ids(h) == []
        offer = offers.set_pending_offer.call_args.args[1]
        from services.intent_service.todo_handlers import BATCH_COMPLETE_IDS_KEY

        assert offer["pending_action"]["intent"].context[BATCH_COMPLETE_IDS_KEY] == [
            mom.id,
            dentist.id,
        ]

    @pytest.mark.parametrize(
        "tokens,expected",
        [
            ([f"name:{PLINTH}"], True),
            ([PLINTH, f"name:{MOM}"], True),
            (["all"], False),
            (["ALL"], False),
            (["1"], False),
            (["#2"], False),
            (["1-3"], False),
            (["last"], False),
            ([f"name:{PLINTH}", "2"], False),
            ([], False),
            (["  "], False),
        ],
    )
    def test_names_only(self, tokens, expected):
        assert _names_only(tokens) is expected


class TestOneTitleADueReminderAndAnUndatedTodo:
    @pytest.mark.asyncio
    async def test_the_pick_dates_the_due_line_and_not_the_other(self, offers):
        """CXO, mail 01MANM5RETN6SMCCBMEMZF3PGJ: a due ``call mom`` and an undated one
        are two lines a person can tell apart (2794's date words); nothing is
        completed until they pick."""
        from datetime import datetime
        from zoneinfo import ZoneInfo

        from services.consciousness.todo_consciousness import set_turn_day

        zone = ZoneInfo("America/Los_Angeles")
        now = datetime.now(zone)
        set_turn_day(now.date(), zone)
        due_mom, plain_mom = _todo(MOM), _todo(MOM)
        due_mom.due_date = now
        due_mom.reminder_date = now
        h = _handlers([_todo(PLINTH), due_mom, plain_mom], due_rows=[due_mom])
        msg, armed = await h.handle_complete_todo_targets(
            _intent(f"mark {MOM} as done", [f"name:{MOM}"]), "s1", uuid4(), offers, "u"
        )
        assert armed is True and _completed_ids(h) == []
        assert msg == (
            "Which to-do should I complete?\n"
            f"1. {MOM} (due today)\n"
            f"2. {MOM}\n"
            "\n"
            "Say the number, or 'never mind' to leave them alone."
        )


class TestAClearReentry:
    @pytest.mark.asyncio
    async def test_it_resolves_the_row_the_clear_ask_bound_by_the_same_rule(self, offers):
        """Issues 2785 and 2823: the clear ask and this re-entry choose their rows by
        one rule (``_name_pools``). The ask bound the named open to-do while another
        reminder was due; the re-entry resolves that same row and completes it."""
        plinth, mom = _todo(PLINTH), _todo(MOM)
        h = _handlers([plinth, mom], due_rows=[mom])
        intent = _intent(f"clear {PLINTH}", [f"name:{PLINTH}"])
        intent.context.update(
            {"via_clear_verb": True, "clear_family_resolved": True, "clear_bound_ids": [plinth.id]}
        )
        msg, armed = await h.handle_complete_todo_targets(intent, "s1", uuid4(), offers, "u")
        assert armed is False
        assert _completed_ids(h) == [plinth.id]
        assert PLINTH in msg

    @pytest.mark.asyncio
    async def test_a_set_that_no_longer_matches_what_was_bound_completes_nothing(self, offers):
        """The bound set is still the limit: a second open to-do of the same title
        makes the name resolve to two rows, which is not the one row bound, so
        nothing is completed."""
        due_mom, open_mom = _todo(MOM), _todo(MOM)
        h = _handlers([due_mom, open_mom], due_rows=[due_mom])
        intent = _intent(f"clear {MOM}", [f"name:{MOM}"])
        intent.context.update(
            {"via_clear_verb": True, "clear_family_resolved": True, "clear_bound_ids": [due_mom.id]}
        )
        _msg, _armed = await h.handle_complete_todo_targets(intent, "s1", uuid4(), offers, "u")
        assert _completed_ids(h) == []

    @pytest.mark.asyncio
    async def test_an_answer_turn_reentry_for_a_due_reminder_asks_about_only_it(self, offers):
        """Arch 01MANSDWQQ6: the ask was "all" with a reminder due, so it bound the
        due reminder. The answer turn re-enters with a name token that code builds
        from the bound title, so this turn's tokens differ from the ask's and the
        name is read among every open to-do. It still resolves the one bound row.
        The person's own words did not hold that title, so it gets the one-item
        confirm (issues 2506 and 2513, unchanged here) and nothing is completed yet."""
        plinth, mom = _todo(PLINTH), _todo(MOM)
        h = _handlers([plinth, mom], due_rows=[mom])
        intent = _intent("clear my reminders", [f"name:{MOM}"])
        intent.context.update(
            {"via_clear_verb": True, "clear_family_resolved": True, "clear_bound_ids": [mom.id]}
        )
        msg, armed = await h.handle_complete_todo_targets(intent, "s1", uuid4(), offers, "u")
        assert armed is True
        assert _completed_ids(h) == []
        assert msg == f'Mark "{MOM}" as done? (yes/no)'


class TestANameThatMatchesNothing:
    @pytest.mark.asyncio
    async def test_the_reply_lists_every_open_todo_and_names_no_reminder_pool(self, offers):
        """CXO 01MANGPQS2H: the reply does not name the due reminders, and the list
        under it is the open to-dos, not only the due ones."""
        plinth, mom = _todo(PLINTH), _todo(MOM)
        h = _handlers([plinth, mom], due_rows=[mom])
        msg, _armed = await h.handle_complete_todo_targets(
            _intent("mark feed the heron as done", ["name:feed the heron"]),
            "s1",
            uuid4(),
            offers,
            "u",
        )
        assert _completed_ids(h) == []
        assert "due reminders" not in msg and "active to-dos" not in msg
        assert PLINTH in msg and MOM in msg
        # CXO's ruled reply, whole (mail 01MANM5RETN6SMCCBMEMZF3PGJ).
        assert msg == (
            'I couldn\'t find a to-do called "feed the heron". You have:\n'
            f"1. {PLINTH}\n"
            f"2. {MOM}\n"
            "\n"
            "Which one should I complete? Say the number or the name, or 'never mind' "
            "to leave them alone."
        )

    @pytest.mark.asyncio
    async def test_the_same_head_when_no_reminder_is_due(self, offers):
        plinth, mom = _todo(PLINTH), _todo(MOM)
        h = _handlers([plinth, mom], due_rows=[])
        msg, _armed = await h.handle_complete_todo_targets(
            _intent("mark feed the heron as done", ["name:feed the heron"]),
            "s1",
            uuid4(),
            offers,
            "u",
        )
        assert msg.splitlines()[0] == 'I couldn\'t find a to-do called "feed the heron". You have:'
