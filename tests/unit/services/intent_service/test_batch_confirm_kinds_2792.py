"""Issue 2792: the two batch to-do confirms are marked as yes/no confirms.

Arch's ruling (the issue's comment of 2026-12-23): ``todo_batch_complete`` and
``todo_batch_delete`` are yes/no questions whose plain accept carries out the bound
action, so they belong in ``destructive_confirm._CONFIRM_KINDS``. The table's one
consumer is the session snapshot, which adds the fixed words ``(yes/no confirm)`` to
its OPEN QUESTION line. While a question is open that snapshot reaches only the shadow
observer, which answers nothing: the live consult stands down on an armed snapshot
(pinned in ``test_inversion_live_1595.py``). So this change alters no reply. Whether a
``yes`` reaches the entry is decided elsewhere and is unchanged (issue 2790's pins).
"""

import inspect

import pytest

from services.intent_service import destructive_confirm as dc
from services.intent_service import reminder_clear as rc
from services.intent_service import todo_handlers as th
from services.intent_service.session_snapshot import SessionSnapshot, serialize_for_prompt
from services.intent_service.snapshot_assembly import assemble_session_snapshot
from tests.unit.services.intent_service.test_first_answer_confirm_2790 import (
    TITLES,
    _rows,
    _say,
)
from tests.unit.services.intent_service.test_reminder_clear_verb_1605 import (  # noqa: F401
    _USER,
    _stub_classification,
    live_service,
    pref_store,
    todo_boundary,
)

KINDS = ("todo_batch_complete", "todo_batch_delete")


@pytest.mark.parametrize("kind", KINDS)
def test_each_batch_confirm_kind_is_a_yes_no_confirm(kind):
    offer = {"workflow_type": "confirm_pending_action", "pending_action": {"kind": kind}}
    assert dc.offer_is_confirm(offer) is True


def test_the_literals_are_the_ones_the_records_are_built_with():
    """The table holds literals (its module cannot import the builders), so this is
    the drift guard: each literal is the kind a real record is stamped with."""
    built = inspect.getsource(th)
    for kind in KINDS:
        assert f'"kind": "{kind}"' in built
        assert kind in dc._CONFIRM_KINDS
    assert rc.CLEAR_COMPLETE_CONFIRMATION_KIND in dc._CONFIRM_KINDS


@pytest.mark.parametrize("kind", KINDS)
def test_the_router_line_carries_the_marker(kind):
    offer = {"workflow_type": "confirm_pending_action", "pending_action": {"kind": kind}}
    snap = SessionSnapshot(
        pending_offer_kind=kind,
        pending_offer_question="Complete 2 to-dos? (yes/no)",
        pending_offer_is_confirm=dc.offer_is_confirm(offer),
    )
    first = serialize_for_prompt(snap).splitlines()[0]
    assert first == f"OPEN QUESTION (yes/no confirm): [{kind}] Complete 2 to-dos? (yes/no)"


def test_the_marker_adds_only_its_fixed_words():
    """What the change adds to the router's request: the marker, and nothing else."""
    base = dict(
        pending_offer_kind="todo_batch_delete", pending_offer_question="Delete 2 to-dos? (yes/no)"
    )
    without = serialize_for_prompt(SessionSnapshot(**base, pending_offer_is_confirm=False))
    marked = serialize_for_prompt(SessionSnapshot(**base, pending_offer_is_confirm=True))
    assert marked == without.replace("OPEN QUESTION:", "OPEN QUESTION (yes/no confirm):", 1)


@pytest.mark.asyncio
async def test_a_real_armed_batch_confirm_reads_as_a_confirm_in_the_snapshot(
    live_service, monkeypatch, pref_store, todo_boundary
):
    """A whole turn arms the record (the clear flow's confirm after a mark-done
    answer, kind ``todo_batch_complete``); the snapshot the router would be shown
    then says it is a yes/no."""
    todo_boundary["todos"] = _rows(TITLES)
    sid = "2792-armed"
    _stub_classification(monkeypatch, live_service, "clear my reminders", "complete_todo")
    await _say(live_service, sid, "clear my reminders")
    asked = await _say(live_service, sid, "mark them done")
    assert asked.message.endswith("(yes/no)")

    snap = await assemble_session_snapshot(sid, _USER, live_service)

    assert snap.pending_offer_kind == "todo_batch_complete"
    assert snap.pending_offer_is_confirm is True
    assert serialize_for_prompt(snap).startswith(
        "OPEN QUESTION (yes/no confirm): [todo_batch_complete] "
    )
