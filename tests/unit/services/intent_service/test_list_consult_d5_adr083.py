"""ADR-083 D5 (Arch 11-06 17:29, 17:52; xian GO 11-07): a second router call only on CLARIFY
with a list in scope, accepted only as the list family's op with positions.
"""

import asyncio
from types import SimpleNamespace

import pytest

from services.intent_service import list_consult as lc
from services.intent_service.session_snapshot import SessionSnapshot, serialize_for_prompt

_SNAP = SessionSnapshot(last_list_kind="todos", last_list_lines=7)


class _State:
    def __init__(self, state_block):
        self.state_block = state_block


_CLARIFY = SimpleNamespace(outcome="clarify", operation=None, args={})


def _op(operation, targets, outcome="operation"):
    return SimpleNamespace(outcome=outcome, operation=operation, args={"targets": targets})


@pytest.mark.parametrize("token", ["1", "7", "2-4", "first", "last", "Last"])
def test_positions(token):
    assert lc.is_position(token, 7)


@pytest.mark.parametrize("token", ["all", "0", "8", "3-9", "4-2", "review prs", "", None, 2])
def test_not_positions(token):
    assert not lc.is_position(token, 7)


def test_accepts_only_the_family_op_with_positions():
    assert lc.accepts(_op("delete_todo", ["1", "2"]), "todos", 7)
    assert lc.accepts(_op("complete_todo", ["last"]), "todos", 7)
    assert not lc.accepts(_op("complete_todo", ["all"]), "todos", 7)  # Arch 17:52
    assert not lc.accepts(_op("list_projects", ["1"]), "todos", 7)
    assert not lc.accepts(_op("delete_todo", []), "todos", 7)
    assert not lc.accepts(_op("delete_todo", ["1"]), "issues", 7)
    assert not lc.accepts(_CLARIFY, "todos", 7)


def test_the_main_calls_block_never_carries_the_list_fact():
    assert serialize_for_prompt(lc.without_list_fact(_SNAP)) == ""
    assert serialize_for_prompt(_SNAP) == "LAST LIST SHOWN: 7 numbered todos"


def _route(answer, seen):
    async def route(message, session_state, **kw):
        seen.append(session_state.state_block if session_state else None)
        if isinstance(answer, BaseException):
            raise answer
        if answer == "slow":
            await asyncio.sleep(5)
        return answer

    return route


def _consult(decision, snapshot, route):
    return asyncio.run(
        lc.consult_on_clarify(
            "delete the first two",
            decision,
            snapshot,
            route=route,
            router_snapshot=_State,
            llm_service=None,
            grammar=None,
            user_id="u",
        )
    )


def test_clarify_with_a_list_asks_once_with_the_slot_and_accepts():
    seen = []
    second = _op("delete_todo", ["1", "2"])
    assert _consult(_CLARIFY, _SNAP, _route(second, seen)) is second
    assert seen == ["LAST LIST SHOWN: 7 numbered todos"]


def test_an_all_target_keeps_the_clarify():
    assert _consult(_CLARIFY, _SNAP, _route(_op("complete_todo", ["all"]), [])) is _CLARIFY


# ── issue 2762: "all" is accepted for delete_todo only, and only alone ──


def test_delete_all_is_accepted_and_replaces_the_clarify():
    second = _op("delete_todo", ["all"])
    assert lc.accepts(second, "todos", 7)
    assert lc.accepts(_op("delete_todo", [" All "]), "reminders", 3)
    assert _consult(_CLARIFY, _SNAP, _route(second, [])) is second


@pytest.mark.parametrize(
    "operation, targets",
    [
        ("complete_todo", ["all"]),
        ("list_todos_query", ["all"]),
        ("delete_todo", ["all", "1"]),
        ("delete_todo", ["all", "all"]),
        ("delete_todo", ["everything"]),
        ("delete_todo", ["all of them"]),
        ("delete_todo", "all"),
        ("delete_todo", [None]),
    ],
)
def test_nothing_else_names_the_whole_list(operation, targets):
    assert not lc.names_the_whole_list(operation, targets)
    assert not lc.accepts(_op(operation, targets), "todos", 7)
    assert _consult(_CLARIFY, _SNAP, _route(_op(operation, targets), [])) is _CLARIFY


def test_delete_all_needs_a_list_of_its_kind_in_scope():
    assert not lc.accepts(_op("delete_todo", ["all"]), "issues", 7)
    assert not lc.accepts(_op("delete_todo", ["all"]), "todos", None)
    assert lc.D5_WHOLE_LIST_OPS == frozenset({"delete_todo"})


def test_a_non_clarify_decision_is_never_reconsulted():
    seen = []
    first = _op("list_projects", [])
    assert _consult(first, _SNAP, _route(_op("delete_todo", ["1"]), seen)) is first
    assert seen == []


def test_no_list_in_scope_is_never_reconsulted():
    seen = []
    assert (
        _consult(_CLARIFY, SessionSnapshot(), _route(_op("delete_todo", ["1"]), seen)) is _CLARIFY
    )
    assert seen == []


def test_a_failed_second_call_keeps_the_clarify():
    assert _consult(_CLARIFY, _SNAP, _route(RuntimeError("boom"), [])) is _CLARIFY


def test_a_slow_second_call_times_out_to_the_clarify(monkeypatch):
    monkeypatch.setattr(lc, "D5_CONSULT_CEILING_S", 0.05)
    assert _consult(_CLARIFY, _SNAP, _route("slow", [])) is _CLARIFY


def test_d5_has_its_own_ceiling_within_arch_cap():
    """Arch 11-07 09:24: D5's own constant, never the selector's, and at most 5 s."""
    from services.intent_service.todo_handlers import SELECTOR_CEILING_S

    # Shipped within xian's go ("up to 2.5 s"); Arch 13:42.
    assert 0 < lc.D5_CONSULT_CEILING_S <= 2.5
    assert SELECTOR_CEILING_S == 2.5  # the selector keeps its own number


def test_accepted_consult_logs_repair_data(monkeypatch):
    """#2318: the consult line says whether the second call needed the repair retry.
    Issue 2800: the validator's error text is written only with the log knob on."""
    from services.utils.utterance_log import KNOB

    monkeypatch.setenv(KNOB, "1")
    rec = _Recorder()
    monkeypatch.setattr(lc, "logger", rec)
    second = _op("delete_todo", ["2"])
    second.llm_calls = 2
    second.repair_attempted = True
    second.repair_error = "targets: not a list"
    second.served_provider = "anthropic"
    second.served_model = "claude-haiku-4-5"
    second.usage = {"input_tokens": 3300, "output_tokens": 63}
    second.llm_latency_ms = 1090

    async def route(message, state, **kw):
        return second

    _consult(_CLARIFY, _SNAP, route)
    [(_, _, fields)] = [c for c in rec.calls if c[1] == "inversion_live_d5_consult"]
    assert fields["llm_calls"] == 2 and fields["repair_attempted"] is True
    assert fields["repair_error"] == "targets: not a list"
    assert fields["served_provider"] == "anthropic"
    assert fields["served_model"] == "claude-haiku-4-5"
    assert fields["output_tokens"] == 63
    assert fields["llm_latency_ms"] == 1090  # #2318: beside elapsed_ms


def test_the_repair_error_is_a_digest_with_the_knob_off_2800(monkeypatch):
    """Issue 2800 (Arch): a validator message can quote a value the model returned,
    so by default the consult line carries its fingerprint, never its text."""
    from services.utils.utterance_log import KNOB, utterance_sha256

    monkeypatch.delenv(KNOB, raising=False)
    rec = _Recorder()
    monkeypatch.setattr(lc, "logger", rec)
    second = _op("delete_todo", ["2"])
    second.repair_attempted = True
    second.repair_error = "targets: not a list"

    async def route(message, state, **kw):
        return second

    _consult(_CLARIFY, _SNAP, route)
    [(_, _, fields)] = [c for c in rec.calls if c[1] == "inversion_live_d5_consult"]
    assert fields["repair_error"] == f"sha256={utterance_sha256('targets: not a list')}"
    assert "not a list" not in repr(fields)


def test_no_repair_error_logs_none_2800(monkeypatch):
    rec = _Recorder()
    monkeypatch.setattr(lc, "logger", rec)

    async def route(message, state, **kw):
        return _op("delete_todo", ["2"])

    _consult(_CLARIFY, _SNAP, route)
    [(_, _, fields)] = [c for c in rec.calls if c[1] == "inversion_live_d5_consult"]
    assert fields["repair_error"] is None


def test_shadow_call_block_has_no_list_fact(monkeypatch):
    """D5: no first router call carries the list fact; the shadow observer's block is
    main's bytes too (live's is pinned through without_list_fact)."""
    from services.intent_service import inversion_router, inversion_shadow

    seen = {}

    async def fake_route(message, session_state, **kw):
        seen["block"] = getattr(session_state, "state_block", None)
        return SimpleNamespace(outcome="clarify", operation=None, args={})

    monkeypatch.setattr(inversion_router, "route", fake_route)
    snap = SessionSnapshot(last_list_kind="todos", last_list_lines=7, recent_issue_number=5)
    asyncio.run(
        inversion_shadow._shadow_check(
            "delete the second one",
            None,
            session_id="s",
            user_id="u",
            llm_service=None,
            offer_service=None,
            snapshot=snap,
        )
    )
    assert "block" in seen
    assert "LAST LIST SHOWN" not in (seen["block"] or "")
    assert seen["block"] == serialize_for_prompt(lc.without_list_fact(snap))


class _Recorder:
    def __init__(self):
        self.calls = []

    def info(self, event, **kw):
        self.calls.append(("info", event, kw))

    def warning(self, event, **kw):
        self.calls.append(("warning", event, kw))


@pytest.mark.parametrize(
    "second",
    [_op("delete_todo", ["1", "2"]), _op("delete_todo", ["all"]), None],
    ids=["accepted", "kept", "error"],
)
def test_d5_consult_logs_at_warning(monkeypatch, second):
    """#2318: alpha keeps warning-level events only; every D5 consult outcome is
    readable there (no message text)."""
    rec = _Recorder()
    monkeypatch.setattr(lc, "logger", rec)

    async def route(message, state, **kw):
        if second is None:
            raise RuntimeError("boom")
        return second

    _consult(_CLARIFY, _SNAP, route)
    events = [c for c in rec.calls if c[1] == "inversion_live_d5_consult"]
    assert [c[0] for c in events] == ["warning"]
    assert "message" not in events[0][2]
    # Arch 11-07 09:24: the second call's time rides every outcome.
    assert isinstance(events[0][2]["elapsed_ms"], int)
