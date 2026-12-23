"""Issues 2782 and 2780: the reminder task question takes a reply as the task only on a
positive reading, and its consult is shown what the question is waiting for.

Measured on main (Lead's run, 2026-12-22, mail 01MAFYBACMWMQXG0B6WSXJAFH2): with the task
question open ("What should the reminder say?"), ``hmm, let me think`` was bound as the
reminder's task 6 of 6. The router read it as ``none`` ("not a command"), and ``none``
bound. That is true of a task and of an aside alike, so it cannot say which one this is.

The change (ADR-078 D4a, accepted 2026-12-22 on xian's go; Arch's sequence, mail
01MAG8A9VMT5JQE35FDZXFP706; HOST's bounds, mail 01MAG8D6R59QA4P6TN7C95PCN5):

- the question's own consult passes one code-built line from the armed record
  (``set a reminder; waiting for what the reminder should say``);
- the reply is the task only when the router names ``create_reminder`` at or above the
  threshold (the 2770 rule). ``none`` asks again and keeps the question open.

What these pins do NOT show: what a real router makes of a bare task or an aside when it
is shown the line. That is the measured run (its own PLANNED and HOST's GO).

Layer: the real ``IntentService.process_intent`` and handlers. Replaced: the router model
(a fixed reading), the to-do service (a mock that records writes). No model is called.
"""

import inspect
import pathlib

import pytest

from services.intent_service import inversion_router as ir
from services.intent_service import todo_handlers as th
from services.intent_service.inversion_router import RoutingDecision
from tests.unit.services.intent_service.test_task_clarify_1654 import (  # noqa: F401
    _TASK_REASK_TAIL,
    _TIME_ASK,
    _USER,
    REMINDER_TASK_QUESTION_KIND,
    REMINDER_TIME_QUESTION_KIND,
    _fire_no_task_ask,
    _mock_todo_service,
    _pending_offers,
    svc,
)

LINE = "set a reminder; waiting for what the reminder should say"
REASK = f"No reminder has been saved yet — I still need to know what it's for. {_TASK_REASK_TAIL}"
ASIDES = ["hmm, let me think", "ok cool", "that makes sense"]


def _router(monkeypatch, decision):
    """Fix the router's reading and record what each call was shown."""
    seen = []

    async def _route(message, session_state=None, **kwargs):
        seen.append((message, getattr(session_state, "pending_offer_summary", None)))
        return decision

    monkeypatch.setattr(ir, "route", _route)
    return seen


def _positive(confidence=0.95):
    return RoutingDecision(outcome="operation", operation="create_reminder", confidence=confidence)


def _open_kind(svc):
    stored = list(_pending_offers(svc).values())
    assert len(stored) == 1, stored
    return stored[0]["pending_action"]["kind"]


# ── The rule ─────────────────────────────────────────────────────────────────────────


@pytest.mark.asyncio
@pytest.mark.parametrize("aside", ASIDES)
async def test_a_reply_the_router_reads_as_none_is_not_the_task(monkeypatch, svc, aside):
    """The measured fault. Before this change the reply was bound and Piper asked
    when to remind the person of it."""
    sid = f"2782-none-{ASIDES.index(aside)}"
    mock = _mock_todo_service(svc)
    await _fire_no_task_ask(svc, sid)
    _router(monkeypatch, RoutingDecision(outcome="none"))

    out = await svc.process_intent(message=aside, session_id=sid, user_id=_USER)

    assert out.message == REASK
    assert _open_kind(svc) == REMINDER_TASK_QUESTION_KIND  # still the task question
    assert _TIME_ASK not in out.message
    assert (out.intent_data or {}).get("reminder_task_bound") is not True
    mock.create_todo.assert_not_awaited()


@pytest.mark.asyncio
async def test_reversal_when_none_binds_the_aside_becomes_the_task(monkeypatch, svc):
    """Let ``none`` count as an answer again and the turn is the one measured."""
    monkeypatch.setattr(th, "_TASK_ANSWER_OPERATIONS", frozenset({"create_reminder", None}))
    sid = "2782-reversal"
    _mock_todo_service(svc)
    await _fire_no_task_ask(svc, sid)
    _router(monkeypatch, RoutingDecision(outcome="none"))

    out = await svc.process_intent(message="hmm, let me think", session_id=sid, user_id=_USER)

    assert "**hmm, let me think**" in out.message
    assert _TIME_ASK in out.message
    assert _open_kind(svc) == REMINDER_TIME_QUESTION_KIND


@pytest.mark.asyncio
async def test_a_positive_reading_takes_the_reply_as_the_task(monkeypatch, svc):
    sid = "2782-positive"
    mock = _mock_todo_service(svc)
    await _fire_no_task_ask(svc, sid)
    seen = _router(monkeypatch, _positive())

    out = await svc.process_intent(message="review the beta notes", session_id=sid, user_id=_USER)

    assert "**review the beta notes**" in out.message
    assert _TIME_ASK in out.message
    assert _open_kind(svc) == REMINDER_TIME_QUESTION_KIND
    mock.create_todo.assert_not_awaited()  # no time yet: nothing saved
    # the consult was shown the one line, and nothing else from the session
    assert seen == [("review the beta notes", LINE)]


@pytest.mark.asyncio
async def test_the_task_saved_is_the_persons_own_text_not_the_routers(monkeypatch, svc):
    """The router's arguments are never the task: code takes the reply as typed."""
    sid = "2782-own-text"
    _mock_todo_service(svc)
    await _fire_no_task_ask(svc, sid)
    decision = RoutingDecision(
        outcome="operation",
        operation="create_reminder",
        confidence=0.95,
        args={"task": "something the router made up"},
    )
    _router(monkeypatch, decision)

    out = await svc.process_intent(message="review the beta notes", session_id=sid, user_id=_USER)

    stored = next(iter(_pending_offers(svc).values()))
    assert stored["pending_action"]["task_text"] == "review the beta notes"
    assert "made up" not in out.message


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "decision",
    [
        _positive(confidence=0.3),
        RoutingDecision(outcome="clarify"),
    ],
    ids=["below the threshold", "clarify"],
)
async def test_an_unsure_reading_asks_again_and_saves_nothing(monkeypatch, svc, decision):
    sid = f"2782-unsure-{decision.outcome}"
    mock = _mock_todo_service(svc)
    await _fire_no_task_ask(svc, sid)
    _router(monkeypatch, decision)

    out = await svc.process_intent(message="review the beta notes", session_id=sid, user_id=_USER)

    assert out.message == REASK
    assert _open_kind(svc) == REMINDER_TASK_QUESTION_KIND
    mock.create_todo.assert_not_awaited()


@pytest.mark.asyncio
async def test_never_mind_after_the_second_ask_drops_it(monkeypatch, svc):
    """The second ask leaves a way out, and it works."""
    sid = "2782-never-mind"
    mock = _mock_todo_service(svc)
    await _fire_no_task_ask(svc, sid)
    _router(monkeypatch, RoutingDecision(outcome="none"))
    await svc.process_intent(message="hmm, let me think", session_id=sid, user_id=_USER)

    out = await svc.process_intent(message="never mind", session_id=sid, user_id=_USER)

    assert _pending_offers(svc) == {}
    assert "haven't set a reminder" in out.message
    mock.create_todo.assert_not_awaited()


# ── The line ─────────────────────────────────────────────────────────────────────────


def test_the_line_is_the_records_own_summary_and_quotes_nothing_the_person_typed():
    record = th.build_reminder_task_offer("remind me about the surprise party at 3pm", "u")
    assert th._task_question_summary(record) == LINE
    assert th._task_question_summary({"pending_action": {}}) is None
    assert th._task_question_summary({"pending_action": {"summary": "   "}}) is None
    assert th._task_question_summary({}) is None


def test_the_task_question_asks_the_shared_consult_once_with_its_line_and_operation():
    """Ratchet. One consult call in the handler, naming its own operation and passing
    its own line; the bind is reached only past the positive-reading check."""
    source = inspect.getsource(th.handle_reminder_task_turn)
    assert source.count("await classify_armed_reply(") == 1
    assert "answering_operations=_TASK_ANSWER_OPERATIONS" in source
    assert "pending_offer_summary=_task_question_summary(pending_offer)" in source
    assert th._TASK_ANSWER_OPERATIONS == frozenset({"create_reminder"})
    after_consult = source.split("await classify_armed_reply(", 1)[1]
    check = "if consult.operation not in _TASK_ANSWER_OPERATIONS:"
    assert after_consult.count(check) == 1
    assert after_consult.index(check) < after_consult.index("task_text = re.sub(")


def test_three_carriers_pass_a_line_and_each_builds_it_from_its_own_record():
    """Ratchet (ADR-078 D4a: each carrier is added with its own measured read). The
    carriers are the drafted-issue title consult, the reminder time question and the
    reminder task question. A fourth is a new landing with its own run."""
    root = pathlib.Path(th.__file__).resolve().parents[2]
    builders = {}
    for path in sorted((root / "services").rglob("*.py")):
        text = path.read_text()
        for name in ("_held_draft_summary(", "_time_question_summary(", "_task_question_summary("):
            calls = text.count(f"pending_offer_summary={name}")
            if calls:
                builders[(path.name, name)] = calls
    assert builders == {
        ("drafted_issue.py", "_held_draft_summary("): 1,
        ("todo_handlers.py", "_time_question_summary("): 1,
        ("todo_handlers.py", "_task_question_summary("): 1,
    }
    passing = sorted(
        path.name
        for path in (root / "services").rglob("*.py")
        if "pending_offer_summary=_" in path.read_text()
    )
    assert passing == ["drafted_issue.py", "todo_handlers.py"]


def test_the_catalog_says_what_the_line_means_for_create_reminder():
    """Lever (b) (Arch, mail 01MAGPXBEHXVVR1NWP14Z8B324): the catalog, not the
    session-state line, teaches the router that a reply to the open task question is
    the reminder's text. The sentence names the line's own words, so the two cannot
    drift apart; the line stays data."""
    from services.intent_service import todo_handlers as th
    from services.intent_service.inversion_router import derive_routing_grammar
    from services.intent_service.workflow_entries import register_default_workflows

    register_default_workflows()
    ops = {op.name: op for op in derive_routing_grammar().operations}
    described = ops["create_reminder"].description
    assert th._TASK_QUESTION_WAITING in described
    assert "unless it is plainly another request" in described
    # The line is the record's summary and the waiting words: no instruction in it.
    line = th._task_question_summary({"pending_action": {"summary": "set a reminder"}})
    assert line == f"set a reminder; {th._TASK_QUESTION_WAITING}"
    # No other operation's description names the line.
    assert [n for n, op in ops.items() if th._TASK_QUESTION_WAITING in op.description] == [
        "create_reminder"
    ]
