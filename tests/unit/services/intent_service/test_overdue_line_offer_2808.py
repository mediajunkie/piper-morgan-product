"""Issue 2808: "the overdue one" on a line with none overdue offers the overdue line.

The list (issue 2794 shows same-titled to-dos on separate dated lines)::

    3. review prs (×2)
    4. review prs (overdue, was due Mon, Dec 21, 2020)

``complete 3`` asks one-or-all about line 3; ``the overdue one`` then gets 2794's
sentence and the offer of line 4. CXO's six lines (mail 01MASG22QS9JRPX046JTAMFVQM) and
Arch's mechanics (mail 01MASFVHSX6KZ5M3B8CDYP15WS).

Layer: ``TodoIntentHandlers`` and the answer turn through
``grouped_confirm_ordinal.handle_group_answer_turn``, with the in-memory todo service
and one-slot offer store of the 2219 pins. No LLM, no DB, no served turn. The due date
is in 2020, so every date is said with its year (the rule of issue 2794).
"""

from datetime import datetime, timezone

import pytest

# Imported here, before any test patches ``datetime_utils.user_timezone_name``:
# ``context_assembler`` binds that name when it is first imported, so a first import
# during a patched test keeps the test's stand-in for the rest of the run (it then
# failed test_grouped_confirm_ordinal_2735.py's zone test when run after this file).
import services.intent_service.context_assembler  # noqa: F401
from services.intent_service import grouped_confirm_ordinal as gco
from services.intent_service import overdue_line_offer as olo
from services.intent_service import todo_line_pick as tlp
from tests.unit.services.intent_service import test_todo_list_ordinals_2219 as h
from tests.unit.services.intent_service.test_todo_list_ordinals_2219 import (  # noqa: F401 fixtures
    _fresh_context,
    _no_router,
    handlers,
    intent_service,
    service,
    store,
)

DEC_21 = datetime(2020, 12, 21, 12, 0, tzinfo=timezone.utc)  # a Monday
DEC_14 = datetime(2020, 12, 14, 12, 0, tzinfo=timezone.utc)
NEITHER = 'Neither of the 2 "review prs" (no due date) is overdue.'
LINE_3_Q = '"review prs" (no due date) is on your list 2 times. Complete one, or both?'
LINE_4_Q = (
    '"review prs" (overdue, was due Mon, Dec 21, 2020) is on your list 2 times. '
    "Complete one, or both?"
)
RELEASE = "Okay — I haven't touched your to-dos. Nothing has been changed."


def _dated(text, due):
    todo = h._todo(text)
    todo.due_date = due
    return todo


@pytest.fixture(autouse=True)
def _utc(monkeypatch):
    from services.utils import datetime_utils

    async def _zone(user_id):
        return "UTC"

    monkeypatch.setattr(datetime_utils, "user_timezone_name", _zone)


@pytest.fixture
def overdue_copies():
    return 1


@pytest.fixture
def rows(overdue_copies):
    return [
        h._todo("urgent task", "urgent"),
        h._todo("high task", "high"),
        h._todo("review prs"),
        h._todo("review prs"),
        *[_dated("review prs", DEC_21) for _ in range(overdue_copies)],
    ]


def _line_3(rows):
    return rows[2:4]


def _line_4(rows):
    return rows[4:]


async def _answer(text, intent_service, store):
    return await gco.handle_group_answer_turn(
        store.get_and_clear_pending_offer(h._SESSION),
        text,
        session_id=h._SESSION,
        user_id=h._USER,
        intent_service=intent_service,
    )


async def _to_the_offer(handlers, store, intent_service):
    shown = await h._show(handlers)
    assert "3. review prs (×2)" in shown
    out = await h._complete(handlers, store, 3)
    assert out[0] == LINE_3_Q
    return await _answer("the overdue one", intent_service, store)


def _open(rows):
    return [not r.completed for r in rows]


# --- item 1: the offer ---------------------------------------------------------------


@pytest.mark.asyncio
async def test_the_offer_follows_2794s_sentence_and_binds_line_4s_ids(
    handlers, store, service, rows, intent_service
):
    out = await _to_the_offer(handlers, store, intent_service)
    assert out["message"] == f"{NEITHER} Line 4 is the overdue one. Complete it? (yes/no)"
    assert out["requires_clarification"] is True
    record = store.slot["pending_action"]
    assert record["kind"] == olo.OVERDUE_LINE_OFFER_KIND
    assert record["offered_ids"] == [r.id for r in _line_4(rows)]
    assert record["origin"]["line_ids"] == [r.id for r in _line_3(rows)]
    # No date words are stored for the offered line (CXO's condition on 2807).
    assert "2020" not in str({k: v for k, v in record.items() if k != "origin"})
    assert service.completed_ids == []


# --- item 6: yes on a one-copy line --------------------------------------------------


@pytest.mark.asyncio
async def test_yes_completes_the_offered_copy_and_no_other(
    handlers, store, service, rows, intent_service
):
    await _to_the_offer(handlers, store, intent_service)
    out = await _answer("yes", intent_service, store)
    assert out["message"] == (
        "Nice - I've marked 'review prs' (overdue, was due Mon, Dec 21, 2020) as done. "
        "Good progress!"
    )
    assert service.completed_ids == [_line_4(rows)[0].id]
    assert _open(_line_3(rows)) == [True, True]
    assert store.slot is None


# --- item 2: the overdue line holds several ------------------------------------------


@pytest.mark.asyncio
@pytest.mark.parametrize("overdue_copies", [2])
async def test_a_line_of_several_is_offered_as_a_line_and_yes_asks_one_or_all(
    handlers, store, service, rows, intent_service
):
    out = await _to_the_offer(handlers, store, intent_service)
    assert out["message"] == (
        f"{NEITHER} Line 4 is the overdue one, and it holds 2 of them. "
        "Look at line 4 instead? (yes/no)"
    )
    out = await _answer("yes", intent_service, store)
    # CXO (mail 01MASQG8KHEE7XQ5CZCX43DPZG): the list's own words for the line, not
    # "due Dec 21, 2020", right after the person called it the overdue one.
    assert out["message"] == LINE_4_Q
    assert service.completed_ids == []  # a yes never completes them all
    record = store.slot["pending_action"]
    assert record["kind"] == tlp.GROUP_LINE_KIND
    assert record["line_ids"] == [r.id for r in _line_4(rows)]
    out = await _answer("one", intent_service, store)
    assert service.completed_ids == [_line_4(rows)[0].id]


@pytest.mark.asyncio
@pytest.mark.parametrize("overdue_copies", [2])
async def test_the_one_or_all_question_keeps_the_lists_words_when_asked_again(
    handlers, store, service, rows, intent_service
):
    """The tag is worked out again on the answer turn (2807), in the same words."""
    await _to_the_offer(handlers, store, intent_service)
    await _answer("yes", intent_service, store)
    out = await _answer("hmm, the purple one", intent_service, store)
    assert LINE_4_Q in out["message"]
    assert "(due Dec 21, 2020)" not in out["message"]
    assert service.completed_ids == []


# --- item 3: the overdue line is off the shown list ----------------------------------


def _forget_line_4(rows):
    from services.intent_service.conversation_context import get_or_create_context

    shown = get_or_create_context(h._SESSION, user_id=h._USER).last_numbered_list
    gone = {r.id for r in _line_4(rows)}
    shown.groups = [g for g in shown.groups if not gone & set(g)]


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "overdue_copies,offer",
    [
        (1, "The overdue one was due Mon, Dec 21, 2020. Complete it? (yes/no)"),
        (
            2,
            "The overdue ones were due Mon, Dec 21, 2020, and there are 2 of them. "
            "Look at them instead? (yes/no)",
        ),
    ],
)
async def test_a_line_the_list_did_not_show_is_named_by_its_date(
    handlers, store, service, rows, intent_service, offer
):
    await h._show(handlers)
    await h._complete(handlers, store, 3)
    _forget_line_4(rows)
    out = await _answer("the overdue one", intent_service, store)
    assert out["message"] == f"{NEITHER} {offer}"
    assert store.slot["pending_action"]["offered_ids"] == [r.id for r in _line_4(rows)]


# --- item 4: no ---------------------------------------------------------------------


@pytest.mark.asyncio
async def test_no_changes_nothing_and_asks_line_3s_question_again(
    handlers, store, service, rows, intent_service
):
    await _to_the_offer(handlers, store, intent_service)
    out = await _answer("no", intent_service, store)
    assert out["message"] == (
        'Okay — nothing has been changed. Of the 2 "review prs" on line 3, '
        "complete one, or both?"
    )
    assert service.completed_ids == []
    record = store.slot["pending_action"]
    assert record["kind"] == tlp.GROUP_LINE_KIND
    assert record["line_ids"] == [r.id for r in _line_3(rows)]  # the recorded ids
    assert store.slot["question"] == out["message"]  # the question stored is the one said
    out = await _answer("both", intent_service, store)
    assert service.completed_ids == [r.id for r in _line_3(rows)]
    assert _open(_line_4(rows)) == [True]


@pytest.mark.asyncio
async def test_no_names_line_3_by_its_tag_when_the_list_no_longer_shows_it(
    handlers, store, service, rows, intent_service
):
    """CXO's call 1 (mail 01MASQG8KHEE7XQ5CZCX43DPZG): the tag stands in for the number."""
    from services.intent_service.conversation_context import get_or_create_context

    await _to_the_offer(handlers, store, intent_service)
    shown = get_or_create_context(h._SESSION, user_id=h._USER).last_numbered_list
    gone = {r.id for r in _line_3(rows)}
    shown.groups = [g for g in shown.groups if not gone & set(g)]
    out = await _answer("no", intent_service, store)
    assert out["message"] == (
        'Okay — nothing has been changed. Of the 2 "review prs" (no due date), '
        "complete one, or both?"
    )
    assert service.completed_ids == []
    assert store.slot["pending_action"]["line_ids"] == [r.id for r in _line_3(rows)]


# --- item 5: neither yes nor no ------------------------------------------------------


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "overdue_copies,again",
    [
        (1, "I didn't catch that. Line 4 is the overdue one. Complete it? Say yes or no."),
        (2, "I didn't catch that. Look at line 4 instead? Say yes or no."),
    ],
)
async def test_an_unclear_answer_asks_once_more_then_releases(
    handlers, store, service, rows, intent_service, again
):
    await _to_the_offer(handlers, store, intent_service)
    out = await _answer("purple", intent_service, store)
    assert out["message"] == again
    assert store.slot["pending_action"]["kind"] == olo.OVERDUE_LINE_OFFER_KIND
    out = await _answer("purple", intent_service, store)
    assert out["message"] == RELEASE
    assert store.slot is None
    assert service.completed_ids == []


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "overdue_copies,again",
    [
        (
            1,
            "I didn't catch that. The overdue one was due Mon, Dec 21, 2020. "
            "Complete it? Say yes or no.",
        ),
        (2, "I didn't catch that. Look at them instead? Say yes or no."),
    ],
)
async def test_the_second_ask_for_a_line_off_the_list(
    handlers, store, service, rows, intent_service, again
):
    await h._show(handlers)
    await h._complete(handlers, store, 3)
    _forget_line_4(rows)
    await _answer("the overdue one", intent_service, store)
    out = await _answer("purple", intent_service, store)
    assert out["message"] == again


@pytest.mark.asyncio
async def test_yes_after_the_second_ask_still_completes_only_the_offered_copy(
    handlers, store, service, rows, intent_service
):
    await _to_the_offer(handlers, store, intent_service)
    await _answer("purple", intent_service, store)
    await _answer("yes", intent_service, store)
    assert service.completed_ids == [_line_4(rows)[0].id]


# --- acceptance row 3: only when exactly one other line is overdue --------------------


@pytest.mark.asyncio
async def test_two_other_overdue_lines_keep_2794s_reply(
    handlers, store, service, rows, intent_service
):
    rows.append(_dated("review prs", DEC_14))
    service.rows.append(rows[-1])
    out = await _to_the_offer(handlers, store, intent_service)
    assert out["message"] == f"{NEITHER} Complete one, or both?"
    assert store.slot["pending_action"]["kind"] == tlp.GROUP_LINE_KIND


@pytest.mark.asyncio
async def test_another_line_that_is_not_overdue_keeps_2794s_reply(
    handlers, store, service, rows, intent_service
):
    _line_4(rows)[0].due_date = datetime(2099, 1, 5, 12, 0, tzinfo=timezone.utc)
    out = await _to_the_offer(handlers, store, intent_service)
    assert out["message"] == f"{NEITHER} Complete one, or both?"
    assert store.slot["pending_action"]["kind"] == tlp.GROUP_LINE_KIND


# --- the answer acts only on the offered ids, as they stand ---------------------------


@pytest.mark.asyncio
async def test_a_copy_closed_since_the_offer_completes_nothing(
    handlers, store, service, rows, intent_service
):
    await _to_the_offer(handlers, store, intent_service)
    _line_4(rows)[0].completed = True
    out = await _answer("yes", intent_service, store)
    assert 'I can\'t find "review prs" on your list anymore.' in out["message"]
    assert service.completed_ids == []


@pytest.mark.asyncio
@pytest.mark.parametrize("overdue_copies", [2])
async def test_copies_no_longer_on_one_day_get_the_list_changed_reply(
    handlers, store, service, rows, intent_service
):
    """Issue 2807's check on the offered ids (Arch)."""
    from services.intent_service.line_day_check import LINE_DAY_CHANGED_FLAG
    from services.intent_service.reminder_copy import LIST_CHANGED_OPENING

    await _to_the_offer(handlers, store, intent_service)
    _line_4(rows)[1].due_date = DEC_14
    out = await _answer("yes", intent_service, store)
    assert out["message"].startswith(LIST_CHANGED_OPENING)
    assert out["intent_data"][LINE_DAY_CHANGED_FLAG] is True
    assert service.completed_ids == []


@pytest.mark.asyncio
async def test_another_persons_answer_is_refused(handlers, store, service, rows, intent_service):
    await _to_the_offer(handlers, store, intent_service)
    out = await gco.handle_group_answer_turn(
        store.get_and_clear_pending_offer(h._SESSION),
        "yes",
        session_id=h._SESSION,
        user_id="00000000-0000-4000-8000-00000000beef",
        intent_service=intent_service,
    )
    assert out["message"] == "Let's hold off on that — nothing has been changed."
    assert service.completed_ids == []


def test_the_kind_is_routed_and_its_landing_is_registered_as_a_read():
    from services.intent_service.acceptance import declared_axes_for_workflow
    from services.shared_types import EffectClass

    assert olo.OVERDUE_LINE_OFFER_KIND in gco.GROUP_ANSWER_KINDS
    axes = declared_axes_for_workflow(olo.OVERDUE_LINE_OFFER_WORKFLOW)
    assert axes is not None and axes[0] is EffectClass.READ


@pytest.mark.asyncio
async def test_the_landing_asks_the_offer_again_and_writes_nothing(
    handlers, store, service, rows, intent_service
):
    await _to_the_offer(handlers, store, intent_service)
    offer = store.get_and_clear_pending_offer(h._SESSION)
    out = await olo.run_confirm_todo_overdue_line_offer_workflow(
        h._SESSION,
        user_id=h._USER,
        context={"pending_action": offer["pending_action"], "intent_service": intent_service},
    )
    assert out["message"] == (
        "I didn't catch that. Line 4 is the overdue one. Complete it? Say yes or no."
    )
    assert store.slot["pending_action"]["offered_ids"] == [r.id for r in _line_4(rows)]
    assert service.completed_ids == []
