"""Issue 2543: a released armed turn carries the carrier's router decision forward.

Measured locally 2026-12-05 (issue 2539's runs, OpenAI): after the which-project question,
``show my projects`` was released by the carrier's consult (``list_projects``, 0.95) and
then sent to the legacy chain, because the live consult stands down on any turn whose
armed offer was popped. There the same sentence took three different routes and, 1 of 3,
the floor answered it with a false line about GitHub setup.

Arch's ruling (on the issue): the carrier forwards its RELEASE decision; the live consult
uses it in place of a second router call and skips ONLY the popped-offer guard. Every
other guard and dispatch condition applies as to a fresh decision. It saves one
classification and grants no permission.

LAYER: ``consult_inversion_live`` with the router replaced by a stand-in that fails if
called, and the carrier's answer-turn handler with the shared consult replaced. No model.
DENOMINATOR: a forwarded live READ dispatches without a router call and equals what a
fresh decision gives; the popped-offer guard still holds a turn with nothing forwarded; a
forwarded decision gets no pass on the live set, the threshold, a multi-part message, the
bound-contextual-offer guard, or a non-operation outcome; a forwarded WRITE comes back as
the same Intent a fresh one does (so the consent and confirm gates downstream see no
difference); the carrier returns the decision on RELEASE and nothing else changes; the
pop seam and the consult call are wired. NOT here: what a live model returns, and the
served check (OpenAI, 3 of 3) that closes the issue.
"""

import inspect
from types import SimpleNamespace

import pytest

from services.intent_service import inversion_live, link_repo_ask
from services.intent_service import inversion_router as ir
from services.intent_service.armed_turn_consult import ArmedReplyDecision, ArmedReplyOutcome
from services.intent_service.inversion_router import RoutingDecision
from services.intent_service.workflow_entries import register_default_workflows

LIVE = "read_status,link_repo"  # list_projects is in the read_status group
MESSAGE = "show my projects"


@pytest.fixture(autouse=True)
def _registered(monkeypatch):
    monkeypatch.setenv(inversion_live.LIVE_CATEGORIES_ENV, LIVE)
    register_default_workflows()


def _router(monkeypatch, decision=None):
    """A router stand-in. With no decision it fails the test if it is called."""
    calls = []

    async def _route(message, session_state=None, **kwargs):
        calls.append(message)
        if decision is None:
            raise AssertionError("the router was called for a turn whose decision was forwarded")
        return decision

    monkeypatch.setattr(ir, "route", _route)
    return calls


def _decision(operation="list_projects", confidence=0.95, outcome="operation", args=None):
    return RoutingDecision(
        outcome=outcome,
        operation=operation if outcome == "operation" else None,
        confidence=confidence,
        args=dict(args or {}),
    )


async def _consult(message=MESSAGE, **kwargs):
    svc = SimpleNamespace(intent_classifier=None)
    return await inversion_live.consult_inversion_live(
        message, session_id=None, user_id=None, intent_service=svc, **kwargs
    )


def _shape(intent):
    return None if intent is None else (intent.category, intent.action, dict(intent.context or {}))


# ── the forwarded decision is used, and the router is not asked again ──


@pytest.mark.asyncio
async def test_a_forwarded_live_read_dispatches_without_a_second_router_call(monkeypatch):
    calls = _router(monkeypatch)  # fails if called
    intent = await _consult(turn_had_pending_offer=True, forwarded_decision=_decision())
    assert intent is not None and intent.action == "list_projects"
    assert calls == []


@pytest.mark.asyncio
async def test_without_a_forwarded_decision_a_popped_offer_still_stands_down(monkeypatch):
    calls = _router(monkeypatch)
    assert await _consult(turn_had_pending_offer=True) is None
    assert calls == []  # the guard holds before any router call, as before


@pytest.mark.asyncio
async def test_a_forwarded_decision_gives_the_intent_a_fresh_one_gives(monkeypatch):
    """The whole claim: forwarding changes WHO asked the router, not what comes out."""
    for decision in (
        _decision("list_projects"),
        _decision("link_repo", args={"repo": "acme/widgets", "project": "Launch"}),
    ):
        _router(monkeypatch, decision)
        fresh = await _consult(
            "link acme/widgets to Launch" if decision.operation == "link_repo" else MESSAGE
        )
        _router(monkeypatch)
        forwarded = await _consult(
            "link acme/widgets to Launch" if decision.operation == "link_repo" else MESSAGE,
            turn_had_pending_offer=True,
            forwarded_decision=decision,
        )
        assert fresh is not None, decision.operation
        assert _shape(forwarded) == _shape(fresh), decision.operation


# ── it grants no permission: every other gate still applies ──


@pytest.mark.asyncio
async def test_an_operation_outside_the_live_set_is_not_dispatched(monkeypatch):
    monkeypatch.setenv(inversion_live.LIVE_CATEGORIES_ENV, "read_temporal")
    _router(monkeypatch)
    assert await _consult(turn_had_pending_offer=True, forwarded_decision=_decision()) is None


@pytest.mark.asyncio
async def test_a_forwarded_write_is_refused_outside_the_live_set_and_dispatched_inside_it(
    monkeypatch,
):
    """HOST's suggested pin (mail 01M949HV2F): a forwarded WRITE with args meets the
    live-set check like any other. On beta today ``link_repo`` is not live, so a forwarded
    ``link_repo`` is not dispatched there. The confirm the policy requires runs
    downstream on the Intent and is not driven here."""
    write = _decision("link_repo", args={"repo": "acme/widgets", "project": "Launch"})
    _router(monkeypatch)
    monkeypatch.setenv(inversion_live.LIVE_CATEGORIES_ENV, "read_status")
    assert (
        await _consult(
            "link acme/widgets to Launch", turn_had_pending_offer=True, forwarded_decision=write
        )
        is None
    )
    monkeypatch.setenv(inversion_live.LIVE_CATEGORIES_ENV, "read_status,link_repo")
    inside = await _consult(
        "link acme/widgets to Launch", turn_had_pending_offer=True, forwarded_decision=write
    )
    assert inside is not None and inside.action == "link_repo"


@pytest.mark.asyncio
async def test_with_no_live_set_nothing_is_dispatched(monkeypatch):
    monkeypatch.setenv(inversion_live.LIVE_CATEGORIES_ENV, "")
    _router(monkeypatch)
    assert await _consult(turn_had_pending_offer=True, forwarded_decision=_decision()) is None


@pytest.mark.asyncio
async def test_a_sub_threshold_decision_is_not_dispatched(monkeypatch):
    _router(monkeypatch)
    low = _decision(confidence=0.3)
    assert await _consult(turn_had_pending_offer=True, forwarded_decision=low) is None


@pytest.mark.asyncio
@pytest.mark.parametrize("outcome", ["none", "clarify", "refused", "error"])
async def test_a_non_operation_outcome_is_not_dispatched(monkeypatch, outcome):
    _router(monkeypatch)
    decision = _decision(outcome=outcome)
    assert await _consult(turn_had_pending_offer=True, forwarded_decision=decision) is None


@pytest.mark.asyncio
async def test_an_invented_operation_is_not_dispatched(monkeypatch):
    _router(monkeypatch)
    made_up = _decision("drop_all_projects")
    assert await _consult(turn_had_pending_offer=True, forwarded_decision=made_up) is None


@pytest.mark.asyncio
async def test_a_bound_contextual_offer_still_stands_down(monkeypatch):
    _router(monkeypatch)
    assert await _consult(turn_bound_contextual_offer=True, forwarded_decision=_decision()) is None


@pytest.mark.asyncio
async def test_a_two_part_message_still_stands_down(monkeypatch):
    _router(monkeypatch)
    from services.intent_service.pre_classifier import PreClassifier

    # The splitter is answered "two parts" here: the claim pinned is that the split
    # guard still runs before a forwarded decision is used, not what the splitter splits.
    monkeypatch.setattr(
        PreClassifier,
        "detect_multiple_intents",
        staticmethod(lambda message: SimpleNamespace(intents=[object(), object()])),
    )
    out = await _consult(turn_had_pending_offer=True, forwarded_decision=_decision())
    assert out is None


@pytest.mark.asyncio
async def test_the_carriers_verdict_is_accepted_as_it_is(monkeypatch):
    """What the pop seam really passes is the consult's ``ArmedReplyDecision``."""
    _router(monkeypatch)
    release = ArmedReplyDecision(
        outcome=ArmedReplyOutcome.RELEASE, operation="list_projects", confidence=0.95
    )
    intent = await _consult(turn_had_pending_offer=True, forwarded_decision=release)
    assert intent is not None and intent.action == "list_projects"
    empty = ArmedReplyDecision(outcome=ArmedReplyOutcome.RELEASE, operation=None)
    assert await _consult(turn_had_pending_offer=True, forwarded_decision=empty) is None


def test_only_the_popped_offer_guard_and_the_router_call_are_skipped():
    src = inspect.getsource(inversion_live.consult_inversion_live)
    assert src.count("forwarded_decision is None") == 1  # the popped-offer guard, once
    assert src.count("forwarded_decision is not None") == 1  # in place of the router call
    skipped = src.index("if forwarded_decision is not None:")
    assert src.index("detect_multiple_intents") < skipped  # the split guard runs first
    assert src.index("assemble_session_snapshot(") < skipped  # and the snapshot guard
    assert skipped < src.index("threshold = live_min_confidence()")  # then every condition


# ── the carrier ──


class _Offers:
    def __init__(self):
        self.records = {}

    def set_pending_offer(self, session_id, record, user_id=None):
        self.records[session_id] = record


def _record():
    return {
        "question": "Which project should I link acme/widgets to? Say its name.",
        "pending_action": {
            "kind": link_repo_ask.LINK_REPO_PROJECT_KIND,
            "user_id": "u-2543",
            "repo_name": "acme/widgets",
        },
    }


@pytest.mark.asyncio
async def test_the_carrier_hands_its_release_forward_as_a_routing_decision(monkeypatch):
    async def _classify(text, user_id, **kwargs):
        return ArmedReplyDecision(
            outcome=ArmedReplyOutcome.RELEASE,
            operation="list_projects",
            confidence=0.95,
            rationale="asks for the project list",
        )

    monkeypatch.setattr(
        "services.intent_service.armed_turn_consult.classify_armed_reply", _classify
    )
    svc = SimpleNamespace(workflow_offer_service=_Offers())
    out = await link_repo_ask.handle_link_repo_project_turn(
        _record(), MESSAGE, "s-2543", "u-2543", intent_service=svc
    )
    assert set(out) == {link_repo_ask.FORWARD_RELEASE_KEY}
    decision = out[link_repo_ask.FORWARD_RELEASE_KEY]
    assert isinstance(decision, ArmedReplyDecision)  # the consult's own verdict, as it is
    assert (decision.operation, decision.confidence) == ("list_projects", 0.95)
    routed = inversion_live._routing_decision_from_release(decision)
    assert isinstance(routed, RoutingDecision)
    assert (routed.outcome, routed.operation, routed.confidence) == (
        "operation",
        "list_projects",
        0.95,
    )
    # The carrier does not import the router's decision type (the shadow boundary).
    assert "inversion_router" not in inspect.getsource(link_repo_ask.handle_link_repo_project_turn)
    assert svc.workflow_offer_service.records == {}  # nothing re-armed, nothing dispatched


def test_the_pop_seam_passes_it_to_the_live_consult_and_returns_nothing_itself():
    from services.intent import intent_service

    src = inspect.getsource(intent_service)
    assert "_forwarded_release = None" in src
    assert "_forwarded_release = _lrp_turn[_lrp.FORWARD_RELEASE_KEY]" in src
    assert "forwarded_decision=_forwarded_release" in src
    assert src.count("forwarded_decision=") == 1  # one consult site; the sibling path is unchanged
