"""Issue 2757 (Arch's section 6 ruling, mail 01MACSTNBXS8ES0HTPJEDX462Z): a READ asked
for while one of the two other questions is open is dispatched, as on a pick.

Issue 2755 fixed "show my to-dos" on the delete pick and on one-or-all. Two questions
lost it another way:

- **clear's verb question** releases through ``armed_turn_consult.classify_armed_reply``
  when the router names another operation. That release was not marked, so the live
  consult stood down and the conversation model wrote the reply.
- **the grouped delete confirm** is dropped by any answer that is not yes, no, a
  question about state or an ordinal. No router was asked at all.

Now the verb question marks the turn when the operation its consult named is a
registered READ, and the grouped confirm makes the same reads-only check the four
question handlers make. Either way the mark is issue 2755's: the live consult runs and
what the router names goes through every normal gate.

Layer: the real ``IntentService.process_intent``, with the router and the conversation
model replaced and the classifier's result fixed. Not a served chat; no model is called.
"""

import sys

import pytest

from services.intent_service import released_question as rq
from tests.unit.services.intent_service.test_numbered_delete_always_asks_2675 import (  # noqa: F401 fixtures
    service,
    todos,
)
from tests.unit.services.intent_service.test_open_question_read_claim_2755 import (  # noqa: F401 fixtures
    ASK,
    _ask,
    router,
)
from tests.unit.services.intent_service.test_released_whole_turn_2746 import (  # noqa: F401 fixtures
    LINE,
    MODEL_REPLY,
    TAIL,
    _arm,
    _clean,
    _still_armed,
    model,
)

KINDS = ["clear's verb question", "ordinal confirm"]
_MODULE = {"clear's verb question": "clear_todos", "ordinal confirm": "grouped_confirm_ordinal"}


@pytest.mark.asyncio
@pytest.mark.parametrize("kind", KINDS)
async def test_a_list_asked_for_on_the_question_is_the_list_operations_reply(
    monkeypatch, service, todos, router, model, kind
):
    armed = await _arm(kind, monkeypatch, service, todos)

    out = await _ask(armed, monkeypatch, router)

    assert router.from_handler == [ASK]  # the question's own read of the message
    assert router.from_consult == [ASK]  # and the live consult ran on it
    assert model.calls == 0, out.message  # the conversation model wrote nothing
    assert MODEL_REPLY not in out.message
    assert (out.intent_data or {}).get("action") == "list_todos_query", out.intent_data
    assert TAIL not in out.message  # not a miss: never the second sentence
    if kind == "ordinal confirm":
        # CXO (mail 01MAD1CT94ZX875GW0ADBHREAZ): a destructive yes/no closed by a read
        # says so first, then the list operation's reply.
        assert out.message.startswith(LINE + "\n\n"), out.message
        assert out.message.count(LINE) == 1
    else:
        assert LINE not in out.message  # the verb question: no line, as the pick
    assert _still_armed(armed) is None
    assert armed.written() == []


@pytest.mark.asyncio
async def test_yes_after_the_list_closed_the_grouped_confirm_deletes_nothing(
    monkeypatch, service, todos, router, model
):
    """CXO's second pin: the confirm is closed, so a bare "yes" on the next turn
    answers nothing."""
    armed = await _arm("ordinal confirm", monkeypatch, service, todos)
    await _ask(armed, monkeypatch, router)
    router.consult = ("none", None, {})

    await _ask(armed, monkeypatch, router, message="yes")

    assert armed.written() == []
    assert _still_armed(armed) is None


@pytest.mark.asyncio
@pytest.mark.parametrize("kind", KINDS)
async def test_a_write_the_consult_names_on_that_turn_writes_nothing(
    monkeypatch, service, todos, router, model, kind
):
    """The two reads differ: the question's read says READ, the consult's says delete.
    The delete meets its own gate; nothing is written on this turn."""
    armed = await _arm(kind, monkeypatch, service, todos)
    router.consult = ("operation", "delete_todo", {"targets": ["1"]})

    out = await _ask(armed, monkeypatch, router)

    assert router.from_consult == [ASK]
    assert armed.written() == [], out.message
    assert "Deleted" not in out.message and "Done" not in out.message


@pytest.mark.asyncio
@pytest.mark.parametrize("kind", KINDS)
async def test_when_the_consult_names_nothing_the_verb_question_goes_to_the_floor(
    monkeypatch, service, todos, router, model, kind
):
    """The two reads disagree. On the verb question nothing was released by a miss, so
    the floor answers with no line. The grouped confirm ends in code (see below)."""
    armed = await _arm(kind, monkeypatch, service, todos)
    router.consult = ("none", None, {})

    out = await _ask(armed, monkeypatch, router)

    assert router.from_consult == [ASK]
    if kind == "ordinal confirm":
        # Arch (mail 01MAD22N5C47SMQKZFYC4AWSYC): the grouped confirm's turn carries
        # the release mark, so a consult that routes nothing ends the turn in code
        # with both release sentences, as any released turn. The model is not called.
        assert out.message == f"{LINE}\n\n{TAIL}"
        assert model.calls == 0
    else:
        assert out.message == MODEL_REPLY
        assert model.calls == 1
    assert armed.written() == []


@pytest.mark.asyncio
@pytest.mark.parametrize("kind", KINDS)
async def test_a_write_the_questions_own_read_names_is_not_marked(
    monkeypatch, service, todos, router, model, kind
):
    """HOST's line from issue 2755 holds here: only a registered READ marks the turn.
    The question's read names a write from another family; the live consult stays
    stood down, as before this change."""
    armed = await _arm(kind, monkeypatch, service, todos)
    router.handler = ("operation", "create_reminder", {})

    out = await _ask(armed, monkeypatch, router, message="remind me to call the bank")

    assert router.from_consult == []
    assert armed.written() == [], out.message


@pytest.mark.asyncio
@pytest.mark.parametrize("kind", KINDS)
async def test_without_the_mark_the_operation_is_dropped(
    monkeypatch, service, todos, router, model, kind
):
    """The reversal: with the mark off this is the defect. The live consult does not
    run and the conversation model writes the reply."""
    monkeypatch.setattr(rq, "note_read_claimed", lambda operation: None)
    module = sys.modules[f"services.intent_service.{_MODULE[kind]}"]
    monkeypatch.setattr(module, "note_read_claimed", lambda operation: None)
    armed = await _arm(kind, monkeypatch, service, todos)

    out = await _ask(armed, monkeypatch, router)

    assert router.from_consult == []
    # Issue 2786: a model-written reply after a dropped write question opens with the line.
    assert out.message == f"{LINE}\n\n{MODEL_REPLY}" and model.calls == 1


# ── The grouped confirm asks the router only for an answer it drops ──────────────


@pytest.mark.asyncio
@pytest.mark.parametrize("answer", ["yes", "no", "never mind", "how many are there?"])
async def test_the_grouped_confirm_asks_no_router_for_an_answer_it_reads(
    monkeypatch, service, todos, router, model, answer
):
    """Yes, no and a question about state are read by the acceptance seam. The new
    check costs them no router call."""
    armed = await _arm("ordinal confirm", monkeypatch, service, todos)

    await _ask(armed, monkeypatch, router, message=answer)

    assert router.from_handler == []


@pytest.mark.asyncio
async def test_yes_to_the_grouped_confirm_still_deletes_one_copy(
    monkeypatch, service, todos, router, model
):
    armed = await _arm("ordinal confirm", monkeypatch, service, todos)

    await _ask(armed, monkeypatch, router, message="yes")

    assert len(armed.written()) == 1


@pytest.mark.asyncio
async def test_an_ordinal_to_the_grouped_confirm_asks_no_router_and_binds_as_before(
    monkeypatch, service, todos, router, model
):
    armed = await _arm("ordinal confirm", monkeypatch, service, todos)

    out = await _ask(armed, monkeypatch, router, message="the second one")

    assert router.from_handler == []
    assert out.message == 'Delete the to-do "review prs"? (yes/no)'
    assert armed.written() == []


# ── CXO's line on the grouped confirm, by Arch's mechanism ───────────────────────


@pytest.mark.asyncio
async def test_without_the_release_mark_the_grouped_confirm_gives_the_list_with_no_line(
    monkeypatch, service, todos, router, model
):
    """The reversal of CXO's line alone: the READ is still dispatched, unannounced."""
    module = sys.modules["services.intent_service.grouped_confirm_ordinal"]
    monkeypatch.setattr(module, "note_released", lambda: None)
    armed = await _arm("ordinal confirm", monkeypatch, service, todos)

    out = await _ask(armed, monkeypatch, router)

    assert (out.intent_data or {}).get("action") == "list_todos_query", out.intent_data
    assert LINE not in out.message


def test_the_read_mark_can_be_looked_at_without_clearing_it():
    rq.take_released()
    assert rq.read_claimed_this_turn() is False
    rq.note_read_claimed("delete_todo")  # a write: not marked
    assert rq.read_claimed_this_turn() is False
    rq.note_read_claimed("list_todos_query")
    assert rq.read_claimed_this_turn() is True
    assert rq.read_claimed_this_turn() is True  # a look, not a take
    rq.take_released()
    assert rq.read_claimed_this_turn() is False
