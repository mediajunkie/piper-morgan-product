"""Issue 2790: the first answer to clear's verb question wrote with no yes/no.

Found on 2026-12-22 while pinning issue 2787: after "Before I touch these ... do you
want me to mark it done, or delete it?", the answer ``mark them done`` marked every
bound row done at once and said ``Got it — 'clear' means mark done, and I'll remember
that.`` No confirm stood between a one-line answer and a write to the whole set. The
always-ask road (a remembered meaning, asked "like usual, or something different?")
did the same on ``like usual``. And the meaning was stored before any confirm, so a
``no`` to delete's confirm still left 'clear' remembered as delete.

Rulings: CXO 01MAGFHRKH3QXMFMSHQ0WGGW49 and 01MAGJS216JGK18Q6WV6WV88MB, Arch
01MAGGQ09PAR5JAZC69QK04N0H and 01MAGJVRY8KH32S8ZPMQR30X8Y, HOST
01MAGJQD8X09S7Q82QT0EZ6RDT.

1. A mark-done answer over more than one row shows the set and asks complete's own
   yes/no. Nothing is written and nothing is stored on that turn.
2. ``yes`` stores the meaning, marks done exactly the rows bound at the question, and
   says the ``Got it`` sentence with the summary. ``no`` stores nothing, writes nothing.
3. One row keeps the direct write.
4. The delete answer stores its meaning on the delete confirm's ``yes``, not before.
5. The exception-clause store is unchanged (xian's ruling of 2026-08-15).

Layer: whole turns through the real ``IntentService.process_intent``, the real clear
flow, the real offer store and the real verified-inference code. Replaced: the to-do
service (a list in memory whose writes fail the test until a test allows them), the
preference store (a dict), and the classifier's result for the first message. No model
is called. Not a served chat.
"""

import datetime

import pytest

from services.domain.models import Intent, Todo
from services.intent_service import reminder_clear as rc
from services.intent_service.destructive_confirm import (
    CONFIRM_PENDING_ACTION_WORKFLOW,
    CONFIRMED_CONTEXT_KEY,
)
from services.intent_service.dropped_confirm import dropped_confirm_note
from services.intent_service.workflow_dispatcher import get_registered_workflows
from services.shared_types import EffectClass, IntentCategory

# The fixtures below are used by name in the tests' arguments.
from tests.unit.services.intent_service.test_reminder_clear_verb_1605 import (  # noqa: F401
    _USER,
    _pending_offers,
    _seed_verb_default,
    _stub_classification,
    live_service,
    pref_store,
    todo_boundary,
    variant_one_question,
)

pytestmark = pytest.mark.asyncio

TITLES = [f"errand {n}" for n in range(1, 9)]
GOT_IT = "Got it — 'clear' means mark done, and I'll remember that."
GOT_IT_DELETE = "Got it — 'clear' means delete, and I'll remember that."
NOT_SAVED = (
    "\n\n(Heads up: I couldn't save that preference just now, "
    "so I may ask again in a future session.)"
)
DECLINE = "Okay — I won't mark those done. Nothing has been changed."
KEY = rc.inference_key("clear")


def _rows(titles, reminders=True):
    when = datetime.datetime(2026, 8, 13, 9, 0, tzinfo=datetime.timezone.utc)
    return [
        Todo(
            id=f"00000000-0000-4000-8000-{n:012d}",
            text=title,
            priority="medium",
            status="pending",
            completed=False,
            reminder_date=when if reminders else None,
        )
        for n, title in enumerate(titles, 1)
    ]


def _confirm_question(titles, noun="reminders"):
    return (
        f"Complete {len(titles)} {noun}?\n\n" + "\n".join(f"- {t}" for t in titles) + "\n\n(yes/no)"
    )


async def _say(service, sid, message):
    return await service.process_intent(message=message, session_id=sid, user_id=_USER)


async def _ask_verb(monkeypatch, service, sid, first="clear my reminders"):
    _stub_classification(monkeypatch, service, first, "complete_todo")
    out = await _say(service, sid, first)
    assert out.message.endswith(variant_one_question()), out.message
    return out


def _nothing_written(state):
    return state["completed"] == [] and state["deleted"] == []


# ── the first answer ──


async def test_mark_them_done_over_eight_rows_asks_and_writes_nothing(
    live_service, monkeypatch, pref_store, todo_boundary
):
    todo_boundary["todos"] = _rows(TITLES)
    sid = "2790-asks"
    await _ask_verb(monkeypatch, live_service, sid)

    # The boundary still refuses every write: a completion here fails the test.
    out = await _say(live_service, sid, "mark them done")

    assert out.message == _confirm_question(TITLES)
    assert out.requires_clarification is True
    assert _nothing_written(todo_boundary)
    assert "verified_inferences" not in pref_store
    record = _pending_offers(live_service)[sid]
    assert record["workflow_type"] == CONFIRM_PENDING_ACTION_WORKFLOW
    assert record["question"] == out.message
    assert record["pending_action"]["action"] == rc.CLEAR_COMPLETE_WORKFLOW
    bound = record["pending_action"]["intent"].context
    assert bound["clear_target_ids"] == [t.id for t in todo_boundary["todos"]]
    assert bound[rc.PENDING_MEANING_KEY] == rc.VALUE_COMPLETE


async def test_yes_stores_the_meaning_and_marks_exactly_the_eight_done(
    live_service, monkeypatch, pref_store, todo_boundary
):
    todo_boundary["todos"] = _rows(TITLES)
    sid = "2790-yes"
    await _ask_verb(monkeypatch, live_service, sid)
    await _say(live_service, sid, "mark them done")
    # A row added after the question is not in the bound set and must stay untouched.
    todo_boundary["todos"] = todo_boundary["todos"] + _rows(["errand 9"])[:1]
    todo_boundary["todos"][-1].id = "00000000-0000-4000-8000-000000000099"
    todo_boundary["allow_complete"] = True

    out = await _say(live_service, sid, "yes")

    assert out.message == (
        f"{GOT_IT}\n\nMarked 8 reminders done:\n\n" + "\n".join(f"- {t}" for t in TITLES)
    )
    assert todo_boundary["completed"] == [f"00000000-0000-4000-8000-{n:012d}" for n in range(1, 9)]
    assert todo_boundary["deleted"] == []
    stored = pref_store["verified_inferences"][KEY]
    assert stored["value"] == rc.VALUE_COMPLETE and stored["source"] == "user_verified"
    assert sid not in _pending_offers(live_service)


async def test_no_stores_nothing_and_marks_nothing_done(
    live_service, monkeypatch, pref_store, todo_boundary
):
    todo_boundary["todos"] = _rows(TITLES)
    sid = "2790-no"
    await _ask_verb(monkeypatch, live_service, sid)
    await _say(live_service, sid, "mark them done")

    out = await _say(live_service, sid, "no")

    assert out.message == DECLINE
    assert _nothing_written(todo_boundary)
    assert "verified_inferences" not in pref_store
    assert sid not in _pending_offers(live_service)


async def test_never_mind_stores_nothing_and_marks_nothing_done(
    live_service, monkeypatch, pref_store, todo_boundary
):
    todo_boundary["todos"] = _rows(TITLES)
    sid = "2790-never-mind"
    await _ask_verb(monkeypatch, live_service, sid)
    await _say(live_service, sid, "mark them done")

    out = await _say(live_service, sid, "never mind")

    assert out.message == DECLINE
    assert _nothing_written(todo_boundary)
    assert "verified_inferences" not in pref_store


async def test_one_row_keeps_the_direct_write(live_service, monkeypatch, pref_store, todo_boundary):
    """CXO: a set of exactly one row keeps today's behaviour."""
    todo_boundary["todos"] = _rows(["errand 1"])
    sid = "2790-one"
    _stub_classification(monkeypatch, live_service, "clear my reminders", "complete_todo")
    await _say(live_service, sid, "clear my reminders")
    todo_boundary["allow_complete"] = True

    out = await _say(live_service, sid, "mark it done")

    assert out.message == f"{GOT_IT}\n\nMarked 1 reminder done:\n\n- errand 1"
    assert len(todo_boundary["completed"]) == 1
    assert pref_store["verified_inferences"][KEY]["value"] == rc.VALUE_COMPLETE


async def test_the_to_do_noun_takes_the_same_road(
    live_service, monkeypatch, pref_store, todo_boundary
):
    todo_boundary["todos"] = _rows(TITLES, reminders=False)
    sid = "2790-todos"
    _stub_classification(monkeypatch, live_service, "clear my todos", "complete_todo")
    await _say(live_service, sid, "clear my todos")

    asked = await _say(live_service, sid, "mark them done")

    assert asked.message == _confirm_question(TITLES, "to-dos")
    assert _nothing_written(todo_boundary) and "verified_inferences" not in pref_store
    todo_boundary["allow_complete"] = True
    done = await _say(live_service, sid, "yes")
    assert done.message.startswith(f"{GOT_IT}\n\nMarked 8 to-dos done:")
    assert len(todo_boundary["completed"]) == 8


async def test_reversal_without_the_rule_the_first_answer_writes_all_eight(
    live_service, monkeypatch, pref_store, todo_boundary
):
    """The old branch back: with the rule switched off, one answer writes the set."""
    monkeypatch.setattr(rc, "_confirms_before_marking_done", lambda ids: False)
    todo_boundary["todos"] = _rows(TITLES)
    sid = "2790-reversal"
    await _ask_verb(monkeypatch, live_service, sid)
    todo_boundary["allow_complete"] = True

    out = await _say(live_service, sid, "mark them done")

    assert out.message.startswith(f"{GOT_IT}\n\nMarked 8 reminders done:")
    assert len(todo_boundary["completed"]) == 8
    assert pref_store["verified_inferences"][KEY]["value"] == rc.VALUE_COMPLETE


# ── the remembered-meaning road (always ask) ──


def _always_ask(pref_store):
    _seed_verb_default(pref_store, "complete")
    pref_store["inference_verification_meta"] = {
        "mode": "always_ask",
        "set_at": "2026-08-14T07:22:00+00:00",
    }


@pytest.mark.parametrize("answer", ["yes, like usual", "mark them done"])
async def test_like_usual_over_eight_rows_asks_then_yes_writes(
    live_service, monkeypatch, pref_store, todo_boundary, answer
):
    _always_ask(pref_store)
    todo_boundary["todos"] = _rows(TITLES)
    sid = f"2790-usual-{len(answer)}"
    _stub_classification(monkeypatch, live_service, "clear my reminders", "complete_todo")
    first = await _say(live_service, sid, "clear my reminders")
    assert first.message.endswith(rc.variant_two_always_ask_question())

    asked = await _say(live_service, sid, answer)

    assert asked.message == _confirm_question(TITLES)
    assert _nothing_written(todo_boundary)
    bound = _pending_offers(live_service)[sid]["pending_action"]["intent"].context
    assert rc.PENDING_MEANING_KEY not in bound  # the stored default never moves here
    todo_boundary["allow_complete"] = True
    done = await _say(live_service, sid, "yes")
    assert done.message == "Marked 8 reminders done:\n\n" + "\n".join(f"- {t}" for t in TITLES)
    assert len(todo_boundary["completed"]) == 8
    assert pref_store["verified_inferences"][KEY]["value"] == "complete"


async def test_like_usual_then_no_writes_nothing_and_keeps_the_stored_meaning(
    live_service, monkeypatch, pref_store, todo_boundary
):
    _always_ask(pref_store)
    todo_boundary["todos"] = _rows(TITLES)
    sid = "2790-usual-no"
    _stub_classification(monkeypatch, live_service, "clear my reminders", "complete_todo")
    await _say(live_service, sid, "clear my reminders")
    await _say(live_service, sid, "yes, like usual")

    out = await _say(live_service, sid, "no")

    assert out.message == DECLINE
    assert _nothing_written(todo_boundary)
    assert pref_store["verified_inferences"][KEY]["value"] == "complete"


# ── the delete answer: its meaning is stored on the yes ──


async def test_delete_answer_then_no_leaves_clear_unremembered(
    live_service, monkeypatch, pref_store, todo_boundary
):
    todo_boundary["todos"] = _rows(["errand 1"])  # issue 2019: one row arms the confirm
    sid = "2790-delete-no"
    _stub_classification(monkeypatch, live_service, "clear my reminders", "complete_todo")
    await _say(live_service, sid, "clear my reminders")
    asked = await _say(live_service, sid, "delete it")
    # Issue 2795: nothing is set until the yes, so the confirm does not say "You've set".
    assert asked.message == 'Delete the reminder "errand 1"? (yes/no)'
    assert "verified_inferences" not in pref_store

    out = await _say(live_service, sid, "no")

    assert "I won't delete anything" in out.message
    assert "remember" not in out.message.lower()
    assert _nothing_written(todo_boundary)
    assert "verified_inferences" not in pref_store


async def test_delete_answer_then_yes_stores_delete_and_deletes_the_row(
    live_service, monkeypatch, pref_store, todo_boundary
):
    todo_boundary["todos"] = _rows(["errand 1"])
    sid = "2790-delete-yes"
    _stub_classification(monkeypatch, live_service, "clear my reminders", "complete_todo")
    await _say(live_service, sid, "clear my reminders")
    await _say(live_service, sid, "delete it")
    todo_boundary["allow_delete"] = True

    out = await _say(live_service, sid, "yes")

    # CXO 01MAHS8RBDXS650PEJAAKEJCZK: the yes is where the question's promise is kept.
    assert out.message == f'{GOT_IT_DELETE}\n\nDeleted the reminder "errand 1".'
    assert len(todo_boundary["deleted"]) == 1
    stored = pref_store["verified_inferences"][KEY]
    assert stored["value"] == rc.VALUE_DELETE and stored["source"] == "user_verified"


async def test_delete_yes_when_the_meaning_could_not_be_saved_does_not_say_got_it(
    live_service, monkeypatch, pref_store, todo_boundary
):
    from services.intent_service import collaboration_gate as cg

    todo_boundary["todos"] = _rows(["errand 1"])
    sid = "2790-delete-unsaved"
    _stub_classification(monkeypatch, live_service, "clear my reminders", "complete_todo")
    await _say(live_service, sid, "clear my reminders")
    await _say(live_service, sid, "delete it")

    async def _fails(user_id, key, value):
        return False

    monkeypatch.setattr(cg, "_save_preference", _fails)
    todo_boundary["allow_delete"] = True

    out = await _say(live_service, sid, "yes")

    assert out.message == f'Deleted the reminder "errand 1".{NOT_SAVED}'
    assert "Got it" not in out.message
    assert len(todo_boundary["deleted"]) == 1


async def test_a_remembered_delete_says_nothing_new_about_remembering(
    live_service, monkeypatch, pref_store, todo_boundary
):
    """'clear' already means delete: the confirm carries no meaning, so its yes reply
    is the summary alone, as before."""
    _seed_verb_default(pref_store, "delete")
    todo_boundary["todos"] = _rows(["errand 1"])
    sid = "2790-delete-remembered"
    _stub_classification(monkeypatch, live_service, "clear my reminders", "complete_todo")
    asked = await _say(live_service, sid, "clear my reminders")
    assert asked.message.endswith("(yes/no)")
    todo_boundary["allow_delete"] = True

    out = await _say(live_service, sid, "yes")

    assert out.message == 'Deleted the reminder "errand 1".'
    assert pref_store["verified_inferences"][KEY]["verified_at"] == "2026-08-13T22:22:00+00:00"


# ── the write's own checks, and the record ──


def _bound_intent(confirmed, user=_USER):
    return Intent(
        category=IntentCategory.EXECUTION,
        action=rc.CLEAR_COMPLETE_WORKFLOW,
        original_message="clear my reminders",
        confidence=1.0,
        context={
            "user_id": user,
            "clear_target_ids": [t.id for t in _rows(TITLES)],
            "clear_target_texts": list(TITLES),
            "clear_noun": "reminder",
            "clear_verb": "clear",
            rc.PENDING_MEANING_KEY: rc.VALUE_COMPLETE,
            **({CONFIRMED_CONTEXT_KEY: True} if confirmed else {}),
        },
    )


async def test_without_the_confirm_marker_the_entry_stores_and_writes_nothing(
    live_service, pref_store, todo_boundary
):
    out = await rc.run_clear_reminders_complete_workflow(
        "2790-unconfirmed",
        user_id=_USER,
        context={"intent": _bound_intent(False), "intent_service": live_service},
    )
    assert out["message"] == "Let's hold off on that — nothing has been changed."
    assert out["intent_data"]["not_confirmed"] is True
    assert _nothing_written(todo_boundary) and "verified_inferences" not in pref_store


async def test_another_persons_yes_stores_and_writes_nothing(
    live_service, pref_store, todo_boundary
):
    other = "3f7b8a52-2790-4b00-9e00-000000002790"
    out = await rc.run_clear_reminders_complete_workflow(
        "2790-other",
        user_id=other,
        context={"intent": _bound_intent(True), "intent_service": live_service},
    )
    assert out["intent_data"]["principal_mismatch"] is True
    assert _nothing_written(todo_boundary) and "verified_inferences" not in pref_store


async def test_a_meaning_that_could_not_be_saved_says_so_after_the_yes(
    live_service, monkeypatch, pref_store, todo_boundary
):
    from services.intent_service import collaboration_gate as cg

    async def _fails(user_id, key, value):
        return False

    monkeypatch.setattr(cg, "_save_preference", _fails)
    todo_boundary["todos"] = _rows(TITLES)
    todo_boundary["allow_complete"] = True
    out = await rc.run_clear_reminders_complete_workflow(
        "2790-unsaved",
        user_id=_USER,
        context={"intent": _bound_intent(True), "intent_service": live_service},
    )
    # 2793 (CXO 01MAHTP11PA19HQ9GSH2ZJ2GTB): not stored, so no "I'll remember that".
    assert out["message"].startswith("Marked 8 reminders done:")
    assert "Got it" not in out["message"]
    assert out["message"].endswith(NOT_SAVED)
    assert len(todo_boundary["completed"]) == 8


async def test_the_entry_is_a_write_that_only_a_confirm_can_reach():
    from services.intent_service.workflow_entries import register_default_workflows

    register_default_workflows()
    entry = get_registered_workflows()[rc.CLEAR_COMPLETE_WORKFLOW]
    assert entry.effect is EffectClass.WRITE
    assert entry.action_triggered is False
    assert entry.entry_point is rc.run_clear_reminders_complete_workflow


async def test_a_dropped_question_is_released_with_completes_own_line(
    live_service, monkeypatch, pref_store, todo_boundary
):
    """Function layer: the armed record is one the release rule reads (issue 2786's
    road), with the eight titles it was going to change."""
    todo_boundary["todos"] = _rows(TITLES)
    sid = "2790-dropped"
    await _ask_verb(monkeypatch, live_service, sid)
    await _say(live_service, sid, "mark them done")

    note = dropped_confirm_note(_pending_offers(live_service)[sid])

    assert note == "I haven't marked those 8 as done."
    assert tuple(note.titles) == tuple(TITLES)
    assert note.noun == "reminder"
