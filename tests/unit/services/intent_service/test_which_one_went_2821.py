"""Issue 2821: after a ONE-row to-do line is deleted or completed, the reply says which
one it was when another open line shares its title (CXO's words, 2026-12-24, mail
01MANB33XJ; issue 2794's follow-up).

Delete: ``Deleted the to-do "quill the ferret" (due Dec 24). 1 "quill the ferret" to-do
is left.`` Complete: ``Nice - I've marked 'mend the glimmer' (no due date) as done. Good
progress!`` No other line shares the title: both replies as they were.

A one-row delete question is armed at three sites, and each carries its date to the
result: the gate over a shown list ("delete todo 1"), the pick ("delete the quill the
ferret todo", then a number), and the router's targets. The first two are driven through
the real ``IntentService.process_intent`` (test_grouped_confirm_ordinal_2735's harness:
only the LLM boundary and the to-do store are replaced); the third and the completes use
test_todo_list_ordinals_2219's harness (in-memory rows, the real handlers), with this
file's own ``rows`` in place of its fixture.
"""

from datetime import date, datetime, timedelta, timezone
from types import SimpleNamespace
from uuid import UUID
from zoneinfo import ZoneInfo

import pytest

from services.consciousness import todo_consciousness as tc
from services.intent_service import delete_todo_pick as dtp
from services.intent_service.reminder_copy import due_short
from services.intent_service.todo_handlers import (
    completed_line_naming_its_line,
    format_todo_completed_conscious,
    one_row_deleted_from_shared_title,
)
from services.utils.datetime_utils import DEFAULT_USER_TIMEZONE
from tests.unit.services.intent_service import test_grouped_confirm_ordinal_2735 as w
from tests.unit.services.intent_service import test_todo_list_ordinals_2219 as h
from tests.unit.services.intent_service.test_todo_list_ordinals_2219 import (  # noqa: F401 fixtures
    _fresh_context,
    _no_router,
    handlers,
    intent_service,
    service,
    store,
)

LA = ZoneInfo("America/Los_Angeles")
_WHEN = (datetime.now(timezone.utc) + timedelta(days=3)).replace(
    hour=12, minute=0, second=0, microsecond=0
)
# The date words, as the list and the question say them. The year rule (issue 2794) goes
# by the PERSON's year, and these rows belong to a person with no stored zone, whose
# clock is ``DEFAULT_USER_TIMEZONE``. Left to its default, ``due_short`` reads the UTC
# year outside a turn; for the eight hours each 31 December when UTC is already in the
# new year and that person is not, the two differed and eight tests here failed (seen
# 2026-12-31 after 16:00 Pacific).
_PERSON_YEAR = datetime.now(ZoneInfo(DEFAULT_USER_TIMEZONE)).year
_DUE = due_short(_WHEN.date(), this_year=_PERSON_YEAR)
_FERRET = "quill the ferret"
_SOLO = "mend the glimmer"


@pytest.fixture
def rows():
    """Two "quill the ferret" lines of one row each (one dated, one not) and one title
    no other line shares."""
    dated = h._todo(_FERRET)
    dated.due_date = _WHEN
    return [dated, h._todo(_FERRET), h._todo(_SOLO)]


async def _line_of(handlers, row, rows_now):
    """Show the list and return the number of the line holding ``row``: lines are one per
    title and due date, so the number is found, not assumed."""
    shown = await h._show(handlers)
    text = shown if isinstance(shown, str) else shown[0]
    for line in text.split("\n"):
        number, _, rest = line.partition(". ")
        if not number.isdigit() or row.text not in rest:
            continue
        # the list says a dated line's day with its weekday: "(due Mon, Dec 28)"
        if ("(due " in rest) == (getattr(row, "due_date", None) is not None):
            return int(number)
    raise AssertionError(text)


# ── the words, CXO's verbatim ──


class TestTheWords:
    def test_the_delete_result_says_the_date_and_how_many_of_the_title_are_left(self):
        assert one_row_deleted_from_shared_title(_FERRET, "Dec 24", 1, "todo") == (
            'Deleted the to-do "quill the ferret" (due Dec 24). 1 "quill the ferret" to-do is left.'
        )

    def test_more_than_one_left_is_counted_in_the_plural(self):
        assert one_row_deleted_from_shared_title(_FERRET, "Dec 24", 3, "todo") == (
            'Deleted the to-do "quill the ferret" (due Dec 24). '
            '3 "quill the ferret" to-dos are left.'
        )

    def test_the_noun_rule_holds_for_a_reminder(self):
        assert one_row_deleted_from_shared_title("water", "Dec 24", 1, "reminder") == (
            'Deleted the reminder "water" (due Dec 24). 1 "water" reminder is left.'
        )

    @pytest.fixture
    def _day(self):
        token = tc._TURN_DAY.set((date(2026, 12, 24), LA))
        yield
        tc._TURN_DAY.reset(token)

    @pytest.mark.parametrize("tag", ["no due date", "due Dec 24"])
    def test_the_completed_line_names_its_line_after_the_title(self, _day, tag):
        todo = SimpleNamespace(text=_SOLO, due_date=None, priority="medium")
        assert completed_line_naming_its_line(todo, tag) == (
            f"Nice - I've marked 'mend the glimmer' ({tag}) as done. Good progress!"
        )

    def test_no_tag_leaves_the_completed_line_as_it_was(self, _day):
        todo = SimpleNamespace(text=_SOLO, due_date=None, priority="medium")
        plain = format_todo_completed_conscious(todo)
        assert completed_line_naming_its_line(todo, "") == plain
        assert plain == "Nice - I've marked 'mend the glimmer' as done. Good progress!"


# ── delete: the confirmed one-row delete ──


@pytest.mark.asyncio
async def test_deleting_a_dated_one_row_line_says_its_date_and_the_title_left(
    handlers, store, service, rows
):
    """The served case: the question said the date, and now the result does too."""
    number = await _line_of(handlers, rows[0], rows)
    question, armed = await h._delete(handlers, store, number)
    assert question == f'Delete the to-do "quill the ferret" (due {_DUE})? (yes/no)'
    assert armed is True and service.deleted_ids == []
    done, _ = await h._say_yes_to_delete(handlers, store)
    assert service.deleted_ids == [rows[0].id]
    assert done == (
        f'Deleted the to-do "quill the ferret" (due {_DUE}). 1 "quill the ferret" to-do is left.'
    )


@pytest.mark.asyncio
async def test_two_more_of_the_title_left_are_counted(handlers, store, service, rows):
    service.rows.append(h._todo(_FERRET))  # a second undated row: that line is now ×2
    number = await _line_of(handlers, rows[0], rows)
    await h._delete(handlers, store, number)
    done, _ = await h._say_yes_to_delete(handlers, store)
    assert done == (
        f'Deleted the to-do "quill the ferret" (due {_DUE}). 2 "quill the ferret" to-dos are left.'
    )


@pytest.mark.asyncio
async def test_deleting_a_line_whose_title_no_other_line_has_is_unchanged(
    handlers, store, service, rows
):
    number = await _line_of(handlers, rows[2], rows)
    question, _ = await h._delete(handlers, store, number)
    assert question == 'Delete the to-do "mend the glimmer"? (yes/no)'
    done, _ = await h._say_yes_to_delete(handlers, store)
    assert service.deleted_ids == [rows[2].id]
    assert done == 'Deleted the to-do "mend the glimmer".'


@pytest.mark.asyncio
async def test_a_failed_count_leaves_the_plain_result(handlers, store, service, rows):
    """The row is gone either way; if the read for the count fails, the reply is the
    plain one and never a guess."""
    number = await _line_of(handlers, rows[0], rows)
    await h._delete(handlers, store, number)
    listed = service.list_todos

    async def _fails_after_the_delete(*args, **kwargs):
        if service.deleted_ids:
            raise RuntimeError("a message that could echo a value")
        return await listed(*args, **kwargs)

    service.list_todos = _fails_after_the_delete
    done, _ = await h._say_yes_to_delete(handlers, store)
    assert service.deleted_ids == [rows[0].id]
    assert done == 'Deleted the to-do "quill the ferret".'


@pytest.mark.asyncio
async def test_the_count_helper_stands_aside_without_a_date_or_a_row_left(handlers, rows):
    user = UUID(h._USER)
    result = handlers._one_row_shared_title_delete_result
    assert await result(_FERRET, None, "todo", user) is None  # the question said no date
    assert await result(_FERRET, "", "todo", user) is None
    assert await result("a title no row has", "Dec 24", "todo", user) is None  # none left
    assert await result(_FERRET, "Dec 24", "todo", user) == (
        'Deleted the to-do "quill the ferret" (due Dec 24). 2 "quill the ferret" to-dos are left.'
    )


class _CappedPage(list):
    """A page of rows that says more matched than it holds, as ``TodoPage`` does."""

    capped = True


@pytest.mark.asyncio
async def test_a_capped_page_gives_no_count_and_the_plain_result_stands(
    handlers, store, service, rows
):
    """Arch's condition: a count read from a capped page can be short, so none is said."""
    listed = service.list_todos

    async def _capped(*args, **kwargs):
        return _CappedPage(await listed(*args, **kwargs))

    user = UUID(h._USER)
    result = handlers._one_row_shared_title_delete_result
    assert await result(_FERRET, "Dec 24", "todo", user) is not None  # an uncapped read counts
    service.list_todos = _capped
    assert await result(_FERRET, "Dec 24", "todo", user) is None
    service.list_todos = listed
    number = await _line_of(handlers, rows[0], rows)
    await h._delete(handlers, store, number)

    async def _capped_after_the_delete(*args, **kwargs):
        page = await listed(*args, **kwargs)
        return _CappedPage(page) if service.deleted_ids else page

    service.list_todos = _capped_after_the_delete
    done, _ = await h._say_yes_to_delete(handlers, store)
    assert service.deleted_ids == [rows[0].id]
    assert done == 'Deleted the to-do "quill the ferret".'


# ── complete: from the list's number, and from the pick ──


@pytest.mark.asyncio
async def test_completing_the_undated_line_names_it_no_due_date(handlers, store, service, rows):
    number = await _line_of(handlers, rows[1], rows)
    msg, armed = await h._complete(handlers, store, number, "complete it")
    assert service.completed_ids == [rows[1].id] and armed is False
    assert msg == "Nice - I've marked 'quill the ferret' (no due date) as done. Good progress!"


@pytest.mark.asyncio
async def test_completing_the_dated_line_names_its_date(handlers, store, service, rows):
    number = await _line_of(handlers, rows[0], rows)
    msg, _ = await h._complete(handlers, store, number, "complete it")
    assert service.completed_ids == [rows[0].id]
    assert msg == f"Nice - I've marked 'quill the ferret' (due {_DUE}) as done. Good progress!"


@pytest.mark.asyncio
async def test_completing_a_line_whose_title_no_other_line_has_is_unchanged(
    handlers, store, service, rows
):
    number = await _line_of(handlers, rows[2], rows)
    msg, _ = await h._complete(handlers, store, number, "complete it")
    assert service.completed_ids == [rows[2].id]
    assert msg == "Nice - I've marked 'mend the glimmer' as done. Good progress!"


def _pick_services(service, store):
    return SimpleNamespace(
        todo_handlers=SimpleNamespace(todo_service=service), workflow_offer_service=store
    )


@pytest.mark.asyncio
@pytest.mark.parametrize("index, tag", [(1, "no due date"), (0, None)])
async def test_a_complete_from_the_pick_names_its_line_too(service, store, rows, index, tag):
    """The pick's own complete ("complete the quill the ferret todo", then a number)."""
    # This call is made outside a chat turn, so no person's day is set and the product
    # reads the UTC year (``due_short``'s own fallback). The expected words do the same.
    words = tag or f"due {due_short(_WHEN.date())}"
    out = await dtp._complete_bound(
        [rows[index].id],
        _FERRET,
        "todo",
        "complete the quill the ferret todo",
        h._SESSION,
        h._USER,
        {},
        _pick_services(service, store),
    )
    assert service.completed_ids == [rows[index].id]
    assert out["message"] == (
        f"Nice - I've marked 'quill the ferret' ({words}) as done. Good progress!"
    )


@pytest.mark.asyncio
async def test_a_complete_from_the_pick_with_no_shared_title_is_unchanged(service, store, rows):
    out = await dtp._complete_bound(
        [rows[2].id],
        _SOLO,
        "todo",
        "complete the mend the glimmer todo",
        h._SESSION,
        h._USER,
        {},
        _pick_services(service, store),
    )
    assert service.completed_ids == [rows[2].id]
    assert out["message"] == "Nice - I've marked 'mend the glimmer' as done. Good progress!"


# ── whole turns: the gate over a shown list, and the pick ──


def _whole(monkeypatch):
    """The three rows behind the real service, shown as lines 1 to 3."""
    from services.intent_service.todo_handlers import TodoIntentHandlers
    from services.todo.todo_management_service import TodoManagementService

    t = [w._todo(_FERRET, _WHEN), w._todo(_FERRET), w._todo(_SOLO)]
    state = {"todos": t, "deleted": [], "sid": f"e2e-2821-{t[0].id}"}

    async def _list_todos(self, user_id, include_completed=False):
        return [x for x in state["todos"] if x.id not in set(state["deleted"])]

    async def _delete(self, todo_id, user_id):
        state["deleted"].append(str(todo_id))
        return True

    monkeypatch.setattr(TodoManagementService, "list_todos", _list_todos)
    monkeypatch.setattr(TodoManagementService, "delete_todo", _delete)
    TodoIntentHandlers._remember_numbered_list(
        state["sid"], w._USER, "todos", [x.id for x in t], [x.text for x in t]
    )
    return state


_DATED_Q = f'Delete the to-do "quill the ferret" (due {_DUE})? (yes/no)'
_DATED_DONE = (
    f'Deleted the to-do "quill the ferret" (due {_DUE}). 1 "quill the ferret" to-do is left.'
)


@pytest.mark.asyncio
async def test_a_numbered_delete_from_the_shown_list_says_which_one_went(monkeypatch):
    state = _whole(monkeypatch)
    service = w._service()
    confirm = await w._turn(service, state, "delete todo 1")
    assert confirm.message == _DATED_Q and state["deleted"] == []
    done = await w._turn(service, state, "yes")
    assert state["deleted"] == [state["todos"][0].id]
    assert done.message == _DATED_DONE


@pytest.mark.asyncio
async def test_a_delete_from_the_pick_says_which_one_went(monkeypatch):
    state = _whole(monkeypatch)
    service = w._service()
    pick = await w._turn(service, state, "delete the quill the ferret todo")
    assert pick.message.split("\n")[0] == "Which to-do should I delete?"
    assert state["deleted"] == []
    confirm = await w._turn(service, state, "1")
    assert confirm.message == _DATED_Q
    done = await w._turn(service, state, "yes")
    assert state["deleted"] == [state["todos"][0].id]
    assert done.message == _DATED_DONE


@pytest.mark.asyncio
async def test_a_numbered_delete_of_an_unshared_title_is_unchanged_in_a_whole_turn(monkeypatch):
    state = _whole(monkeypatch)
    service = w._service()
    confirm = await w._turn(service, state, "delete todo 3")
    assert confirm.message == 'Delete the to-do "mend the glimmer"? (yes/no)'
    done = await w._turn(service, state, "yes")
    assert state["deleted"] == [state["todos"][2].id]
    assert done.message == 'Deleted the to-do "mend the glimmer".'


# ── the undated line of a title a dated line shares (CXO 01MAPRB4PR52CB0QW3HRESARGV) ──

_UNDATED_Q = 'Delete the to-do "quill the ferret" (no due date)? (yes/no)'
_UNDATED_DONE = (
    'Deleted the to-do "quill the ferret" (no due date). 1 "quill the ferret" to-do is left.'
)


def test_the_undated_words_are_cxos():
    from services.intent_service.reminder_copy import delete_confirm_question
    from services.intent_service.todo_handlers import NO_DUE_DATE_TAG

    assert delete_confirm_question(_FERRET, "todo", tag=NO_DUE_DATE_TAG) == _UNDATED_Q
    assert one_row_deleted_from_shared_title(_FERRET, NO_DUE_DATE_TAG, 1, "todo") == _UNDATED_DONE
    # a date wins over the tag, and neither leaves the question as it was
    assert delete_confirm_question(_FERRET, "todo", due="Dec 24", tag=NO_DUE_DATE_TAG) == (
        'Delete the to-do "quill the ferret" (due Dec 24)? (yes/no)'
    )
    assert (
        delete_confirm_question(_FERRET, "todo") == 'Delete the to-do "quill the ferret"? (yes/no)'
    )


def test_the_undated_tag_is_only_for_an_undated_row_beside_a_dated_one(rows):
    from services.intent_service.todo_handlers import shared_title_one_row_undated_tag

    dated, undated, solo = rows
    assert shared_title_one_row_undated_tag(undated, rows) == "no due date"
    assert shared_title_one_row_undated_tag(dated, rows) == ""  # it says its date instead
    assert shared_title_one_row_undated_tag(solo, rows) == ""
    # two undated rows of one title and no dated one: one grouped line, no tag
    twin = h._todo(_FERRET)
    assert shared_title_one_row_undated_tag(undated, [undated, twin, solo]) == ""


@pytest.mark.asyncio
async def test_the_router_path_delete_of_the_undated_line_says_no_due_date(
    handlers, store, service, rows
):
    number = await _line_of(handlers, rows[1], rows)
    question, armed = await h._delete(handlers, store, number)
    assert question == _UNDATED_Q and armed is True
    done, _ = await h._say_yes_to_delete(handlers, store)
    assert service.deleted_ids == [rows[1].id]
    assert done == _UNDATED_DONE


@pytest.mark.asyncio
async def test_a_numbered_delete_of_the_undated_line_says_no_due_date(monkeypatch):
    state = _whole(monkeypatch)
    service = w._service()
    confirm = await w._turn(service, state, "delete todo 2")
    assert confirm.message == _UNDATED_Q and state["deleted"] == []
    done = await w._turn(service, state, "yes")
    assert state["deleted"] == [state["todos"][1].id]
    assert done.message == _UNDATED_DONE


@pytest.mark.asyncio
async def test_a_delete_of_the_undated_line_from_the_pick_says_no_due_date(monkeypatch):
    state = _whole(monkeypatch)
    service = w._service()
    await w._turn(service, state, "delete the quill the ferret todo")
    confirm = await w._turn(service, state, "2")
    assert confirm.message == _UNDATED_Q
    done = await w._turn(service, state, "yes")
    assert state["deleted"] == [state["todos"][1].id]
    assert done.message == _UNDATED_DONE


# ── the "no": it names the line the question named (CXO 01MAPSVTQ7EDKY2B8D8G6QERVB) ──

_NO_DATED = (
    f'Okay — I won\'t delete the to-do "quill the ferret" (due {_DUE}). Nothing has been changed.'
)
_NO_UNDATED = (
    'Okay — I won\'t delete the to-do "quill the ferret" (no due date). Nothing has been changed.'
)


def test_the_decline_words_are_cxos():
    from services.intent_service.todo_handlers import NO_DUE_DATE_TAG, one_row_delete_decline_line

    assert one_row_delete_decline_line(_FERRET, "todo", "Dec 28") == (
        'Okay — I won\'t delete the to-do "quill the ferret" (due Dec 28). '
        "Nothing has been changed."
    )
    assert one_row_delete_decline_line(_FERRET, "todo", NO_DUE_DATE_TAG) == _NO_UNDATED


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "first, second, said",
    [
        ("delete todo 1", None, _NO_DATED),
        ("delete todo 2", None, _NO_UNDATED),
        ("delete the quill the ferret todo", "1", _NO_DATED),
        ("delete the quill the ferret todo", "2", _NO_UNDATED),
        (
            "delete todo 3",
            None,
            'Okay — I won\'t delete the to-do "mend the glimmer". Nothing has been changed.',
        ),
    ],
)
async def test_no_names_the_line_only_when_another_line_shares_the_title(
    monkeypatch, first, second, said
):
    """From the shown list's number and from the pick. A title nothing shares keeps the
    decline it had."""
    state = _whole(monkeypatch)
    service = w._service()
    await w._turn(service, state, first)
    if second:
        await w._turn(service, state, second)
    out = await w._turn(service, state, "no")
    assert state["deleted"] == []
    assert out.message == said


@pytest.mark.asyncio
@pytest.mark.parametrize("index, said", [(0, _NO_DATED), (1, _NO_UNDATED)])
async def test_the_router_path_records_the_same_decline(handlers, store, rows, index, said):
    number = await _line_of(handlers, rows[index], rows)
    await h._delete(handlers, store, number)
    assert store.slot["decline_message"] == said


@pytest.mark.asyncio
async def test_the_router_path_decline_for_an_unshared_title_is_unchanged(handlers, store, rows):
    number = await _line_of(handlers, rows[2], rows)
    await h._delete(handlers, store, number)
    assert store.slot["decline_message"] == (
        'Okay — I won\'t delete "mend the glimmer". Nothing has been changed.'
    )
