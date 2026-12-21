"""Issue 2746 part 2: a released turn that asks for nothing ends in code.

Measured 2026-12-20 (offline floor run, issue 2747 comment 7901885920): after the
release line, the floor asked the closed question again, and with a fact in its context
saying the question was closed it still did so in 3 of 6 on one row and restated it as
an offer on the others.

Arch (mail 01MABEFYATVTJGAD5MRDKXB8G4, 01MABEKPNBM16X1GFTB8856HG4), CXO (mail
01MABEHC2A8CG5CX4Q98GWS072):

- a released turn the router answers "none" does not go to the floor model. Code ends
  it: the release line (part 1), then ``If you want that, say it as a plain command.``;
- a released turn the router answers any other way is routed fresh and the floor
  answers, as before. Whether a message asks for something is the router's reading,
  never code's.
"""

import inspect
from pathlib import Path

import pytest

from services.intent_service import conversational_floor as cf
from services.intent_service import inversion_live as il
from services.intent_service import released_question as rq

TAIL = "If you want that, say it as a plain command."
LINE = "I've let that question go. Nothing has been changed."


REPO_ROOT = Path(__file__).resolve().parents[4]


class _Model:
    """Stands in for the model client and counts calls."""

    def __init__(self):
        self.calls = 0

    async def complete(self, **kwargs):
        self.calls += 1
        return "A reply the model wrote."


def _record(reason="router_none", confidence=0.95, routed_live=False):
    return il.LiveRouteProvenance(routed_live=routed_live, reason=reason, confidence=confidence)


def _ctx():
    return cf.FloorContext(user_message="hmm", session_id="sess-2746-p2", user_id=None)


@pytest.fixture(autouse=True)
def _clean():
    rq.take_released()
    il.publish_live_route_provenance(None)
    yield
    rq.take_released()
    il.publish_live_route_provenance(None)


def test_the_words_are_the_ones_already_ruled():
    from services.intent_service.unarmed_offer import CONFIRM_REWRITE_PLAIN

    assert CONFIRM_REWRITE_PLAIN == TAIL


@pytest.mark.asyncio
async def test_a_released_turn_the_router_answers_none_never_calls_the_model():
    model = _Model()
    floor = cf.ConversationalFloor(llm_client=model, system_prompt_base="base")
    rq.note_released()
    il.publish_live_route_provenance(_record())
    out = await floor.respond(_ctx())
    assert out.message == TAIL
    assert out.floor_hit is True  # part 1 reads this to know the turn wrote nothing
    assert model.calls == 0
    assert rq.released_this_turn() is True  # a peek: part 1 still takes the mark


@pytest.mark.parametrize(
    "released,record",
    [
        (True, _record(reason="router_refused")),
        (True, _record(reason="router_error")),
        (True, _record(confidence=0.10)),  # under the dispatch threshold
        (True, _record(confidence=None)),
        (True, _record(routed_live=True, reason=None)),
        (True, None),  # the router was not consulted this turn
        (False, _record()),  # no question was released
        (False, None),
    ],
)
def test_every_other_turn_goes_to_the_floor(released, record):
    if released:
        rq.note_released()
    il.publish_live_route_provenance(record)
    assert rq.released_turn_tail("s") is None


@pytest.mark.asyncio
@pytest.mark.parametrize("confidence", [0.95, 0.30, None])
async def test_a_released_turn_the_router_answers_clarify_never_calls_the_model(confidence):
    """Until 2026-12-21 this turn went to the floor model ("may be a real question").
    Arch and CXO ruled it ends in code, on three measured runs in which the model asked
    the closed question again or offered another way to answer it (mails
    01MACN0K3S0V87K1EDRD6Z25PD and 01MACMXG0W9GBMNJP110EYDH1M). A clarify has no
    threshold to clear."""
    model = _Model()
    floor = cf.ConversationalFloor(llm_client=model, system_prompt_base="base")
    rq.note_released()
    il.publish_live_route_provenance(_record(reason="router_clarify", confidence=confidence))
    out = await floor.respond(_ctx())
    assert model.calls == 0 and out.message == TAIL


def test_a_clarify_with_no_release_ends_nothing():
    il.publish_live_route_provenance(_record(reason="router_clarify"))
    assert rq.released_turn_tail("s") is None


def test_the_marks_do_not_outlive_a_turn_that_never_reached_the_floor():
    """HOST's condition (mail 01MACQQVBV9QHB2P420XBVD2P7): a turn that set the marks
    and dispatched an operation never reaches the floor. ``apply_release_line`` runs on
    every turn with a reply and clears all three, so a later turn in the same context
    inherits none of them."""
    from types import SimpleNamespace
    from unittest.mock import MagicMock

    rq.note_released()
    rq.note_ends_in_code()
    rq.note_read_claimed("list_todos_query")
    result = SimpleNamespace(
        message="Done.", intent_data={"category": "execution", "action": "delete_todo"}
    )

    rq.apply_release_line(MagicMock(), result, "s", "u")

    assert result.message == "Done."  # a write: no release line
    assert rq.released_this_turn() is False
    assert rq.armed_turn({"kind": "any"}, False) is True  # the read-claim mark is gone
    rq.note_released()  # a later release that is not the one-or-all question
    il.publish_live_route_provenance(_record(reason="router_refused"))
    assert rq.released_turn_tail("s") is None  # the code-ending mark is gone


def test_a_failed_router_read_sends_the_turn_to_the_floor(monkeypatch):
    def boom():
        raise RuntimeError("no record store")

    monkeypatch.setattr(il, "peek_live_route_provenance", boom)
    rq.note_released()
    assert rq.released_turn_tail("s") is None


def test_part_one_puts_the_release_line_in_front_of_the_code_sentence():
    """The whole reply a person reads: the two paragraphs, nothing else."""
    from types import SimpleNamespace
    from unittest.mock import MagicMock

    from services.intent_service import conversation_context as cc

    cc._conversation_contexts.clear()
    offers = MagicMock()
    offers.peek_pending_offer.return_value = None
    service = SimpleNamespace(workflow_offer_service=offers)
    result = SimpleNamespace(
        message=TAIL,
        intent_data={"category": "conversation", "action": "chat", "floor_hit": True},
    )
    rq.note_released()
    rq.apply_release_line(service, result, "sess-2746-p2", None)
    assert result.message == f"{LINE}\n\n{TAIL}"
    assert "?" not in result.message
    cc._conversation_contexts.clear()


def test_the_decision_reads_no_word_of_the_message():
    for fn in (rq.released_turn_tail, rq._router_asked_for_nothing):
        code = inspect.getsource(fn)
        code = code[code.index('"""', code.index('"""') + 3) + 3 :]  # the body, not the docstring
        for name in ("message", "user_message", ".lower(", "re."):
            assert name not in code


# ── Arch's option E (mail 01MABG128QAQE9D3XB0W1S35MF): a release clears the armed-turn
# flag, so the ordinary router consult runs on the released message. Before this the
# consult stood down on every turn that popped a pending question, a released one
# included, so no routing record existed and the ending above could never fire.


@pytest.fixture
def _mark():
    token = rq._released_this_turn.set(False)
    yield
    rq._released_this_turn.reset(token)


def test_a_pending_question_counts_as_armed_until_it_is_released(_mark):
    offer = {"kind": "delete_todo_pick_question"}
    assert rq.armed_turn(offer, False) is True
    rq.note_released()
    assert rq.armed_turn(offer, False) is False


def test_no_pending_question_is_not_armed(_mark):
    assert rq.armed_turn(None, False) is False


def test_an_offer_dropped_for_another_principal_still_stands_down_after_a_release(_mark):
    rq.note_released()
    assert rq.armed_turn(None, True) is True
    assert rq.armed_turn({"kind": "x"}, True) is True


def test_the_chat_module_tells_the_consult_through_armed_turn():
    """The consult's argument is computed after the pending-question handlers have run,
    so the release mark is set by then. A source pin on the one line; the turn itself
    is driven whole in ``test_released_whole_turn_2746.py``."""
    from services.intent import intent_service as chat

    source = inspect.getsource(chat)
    assert (
        "turn_had_pending_offer=armed_turn(pending_offer, _offer_dropped_for_principal)" in source
    )
    assert source.index("handle_delete_todo_pick_turn(") < source.index(
        "turn_had_pending_offer=armed_turn("
    )


@pytest.mark.asyncio
async def test_a_released_turn_reaches_the_router_and_an_armed_one_does_not(monkeypatch, _mark):
    """The consult itself: with a live set, a turn that popped a pending question makes
    no router call; the same turn after a release makes one and publishes its record."""
    from services.intent_service import inversion_router as ir

    calls = []

    async def _route(message, session_state=None, **kwargs):
        calls.append(message)
        return ir.RoutingDecision(
            outcome="none", operation=None, confidence=0.95, rationale="", args={}
        )

    monkeypatch.setattr(ir, "route", _route)
    monkeypatch.setenv("PIPER_INVERSION_LIVE_CATEGORIES", "todos")
    offer = {"kind": "delete_todo_pick_question"}

    armed = await il.consult_inversion_live(
        "purple",
        session_id="s",
        user_id="u",
        intent_service=None,
        turn_had_pending_offer=rq.armed_turn(offer, False),
    )
    assert armed is None and calls == []
    assert il.peek_live_route_provenance() is None

    rq.note_released()
    released = await il.consult_inversion_live(
        "purple",
        session_id="s",
        user_id="u",
        intent_service=None,
        turn_had_pending_offer=rq.armed_turn(offer, False),
    )
    assert released is None and calls == ["purple"]
    record = il.peek_live_route_provenance()
    assert record is not None and record.reason == "router_none"
    assert rq.released_turn_tail("s") == TAIL


# --- the one-or-all question: its released turn ends in code whatever the router said ---


@pytest.mark.asyncio
@pytest.mark.parametrize("record", [None, "clarify"], ids=["no router record", "clarify"])
async def test_a_release_that_ends_in_code_never_calls_the_model(record):
    """Arch's ruling (mail 01MABGMVJQ000ZRXC8DWB506PP), fired by the 2026-12-21 run: 0 of
    6 replies to "the newest one" came without an offer to answer the closed question
    another way, on the third wording."""
    model = _Model()
    floor = cf.ConversationalFloor(llm_client=model, system_prompt_base="base")
    rq.note_released()
    rq.note_ends_in_code()
    if record:
        il.publish_live_route_provenance(_record(reason=f"router_{record}"))
    out = await floor.respond(_ctx())
    assert out.message == TAIL
    assert out.floor_hit is True
    assert model.calls == 0


@pytest.mark.asyncio
async def test_the_ending_mark_alone_ends_nothing():
    """Without a release this turn there is no closed question to speak of."""
    model = _Model()
    floor = cf.ConversationalFloor(llm_client=model, system_prompt_base="base")
    rq.note_ends_in_code()
    assert rq.released_turn_tail() is None
    await floor.respond(_ctx())
    assert model.calls == 1


def test_the_ending_mark_is_cleared_with_the_release_mark():
    rq.note_released()
    rq.note_ends_in_code()
    assert rq.take_released() is True
    rq.note_released()  # the next turn's release, by a question that does not end in code
    assert rq.released_turn_tail() is None
    rq.take_released()


def test_only_the_one_or_all_question_asks_for_the_code_ending():
    """One question was ruled. A second site is a new ruling, not an edit."""
    sites = []
    for path in sorted((REPO_ROOT / "services").rglob("*.py")):
        if path.name == "released_question.py":
            continue
        sites += [
            path.name for line in path.read_text().splitlines() if "note_ends_in_code()" in line
        ]
    assert sites == ["todo_line_pick.py", "todo_line_pick.py"]
