"""Issue 2547: a file summary the spending limit stops before it is written.

LAYER: ``DocumentAnalyzer.analyze_text`` with a stand-in model client that asks the
real account cap before each call (as the provider legs do), a stand-in for the
account's stored row, then ``IntentService.process_intent``'s real tail for the whole
reply. No model, no served turn.
DENOMINATOR: the limit reached after some digest calls (long file); the count becoming
unreadable part way; the limit reached on a short file's only call; a summary with no
refusal; a failure that is not a spend refusal; the whole reply (the line alone).
"""

import json

import pytest

from services.analysis import document_analyzer as da
from services.analysis.text_pieces import PIECE_CHARS
from services.llm import account_spend_words as words
from services.llm import request_key as rk
from services.llm import spend_cap as sc
from tests.unit.services.llm.test_account_spend_cap_2547 import ACCOUNT, MODEL, FakeStore
from tests.unit.web.test_account_spend_reply_2547 import CAP_FIRST, _turn

# CXO's words, copied from mail 01M98NEH20.
CAP_LINE = (
    "I stopped part way through this file: finishing would take you past your spending "
    "limit for today, so I don't have a summary to give you. You can change the limit in "
    "Settings, under Spending limit."
)
UNREADABLE_LINE = (
    "I stopped part way through this file because I couldn't check your spending count, "
    "so I don't have a summary to give you. Please try again in a little while."
)
GOOD = json.dumps(
    {"title": "Harbor report", "document_type": "report", "key_findings": ["A"], "sections": []}
)
SHORT = "Tide tables and ferry timings for the harbor. " * 40
LONG = ("Tide tables and ferry timings for the harbor.\n\n" * 900)[: PIECE_CHARS * 3 - 100]


@pytest.fixture
def store(monkeypatch):
    fake = FakeStore()
    monkeypatch.setattr(sc, "_account_store", lambda: fake)
    monkeypatch.setattr(da, "MAP_CALLS_AT_ONCE", 1)  # pieces in order, so "after N" is exact
    sc._account_reserved.clear()
    sc._account_unrecorded.clear()
    yield fake
    sc._account_reserved.clear()
    sc._account_unrecorded.clear()


class _CappedModel:
    """Asks the account cap before each call and reports after, as the legs do.
    ``after`` runs once ``after_calls`` calls have been sent."""

    def __init__(self, after_calls=None, after=None, fail_with=None):
        self.sent, self.after_calls, self.after, self.fail_with = [], after_calls, after, fail_with

    async def complete(self, task_type, prompt, response_format=None, user_id=None, **kw):
        reservation = await sc.reserve_account_call(MODEL, 300, 50)
        self.sent.append(task_type)
        await sc.settle_account_call(reservation, {"input_tokens": 10, "output_tokens": 1})
        if self.after is not None and len(self.sent) == self.after_calls:
            self.after()
        if self.fail_with is not None:
            raise self.fail_with
        return json.dumps({"points": ["a point"]}) if task_type == "document_map" else GOOD


def bound():
    return rk.request_api_key({"anthropic": "person-key"}, account_id=ACCOUNT)


async def _analyze(text, model):
    return await da.DocumentAnalyzer(llm_client=model).analyze_text(text, user_id=ACCOUNT)


@pytest.mark.asyncio
async def test_the_limit_reached_after_the_first_digest_gets_cxos_line_and_no_summary(store):
    model = _CappedModel(after_calls=1, after=lambda: setattr(store, "counted", 10.0))
    with bound():
        result = await _analyze(LONG, model)
        assert rk.request_turn_spend().refusal_said is True
        assert words.spend_lines_for_turn() == []  # the tail appends nothing after it
    assert model.sent == ["document_map"]  # nothing sent after the refusal, no reduce
    assert result.summary == CAP_LINE
    assert result.key_findings == []
    assert result.metadata["refusal"] is True
    assert result.metadata["detected_kind"] == "summary_spend_stopped"
    assert result.metadata.get("summary_coverage") is None


@pytest.mark.asyncio
async def test_the_count_becoming_unreadable_part_way_gets_its_own_line(store):
    model = _CappedModel(after_calls=2, after=lambda: setattr(store, "fail_read", True))
    with bound():
        result = await _analyze(LONG, model)
    assert result.summary == UNREADABLE_LINE
    assert result.metadata["detected_kind"] == "summary_spend_stopped"


@pytest.mark.asyncio
async def test_a_short_files_only_call_refused_says_nothing_was_sent(store):
    store.counted = 9.9999999
    model = _CappedModel()
    with bound():
        result = await _analyze(SHORT, model)
    assert model.sent == []
    assert result.summary == CAP_FIRST  # true here: no call was sent in the turn
    assert result.metadata["refusal"] is True


@pytest.mark.asyncio
async def test_a_router_call_sent_earlier_in_the_turn_means_the_first_form_is_never_used(store):
    """CXO's pin (mail 01M98PN7ZC): "Nothing was sent" is true only if no model call at
    all was sent in the turn. A router call was sent, then the short file's summary
    call is refused: the line is the part-way-through-this-file form."""
    model = _CappedModel()
    with bound():
        router = await sc.reserve_account_call(MODEL, 300, 50)  # the turn's router call
        await sc.settle_account_call(router, {"input_tokens": 10, "output_tokens": 1})
        store.counted = 10.0
        result = await _analyze(SHORT, model)
    assert model.sent == []  # the summary's own call was not sent
    assert result.summary == CAP_LINE
    assert "Nothing was sent" not in result.summary


@pytest.mark.asyncio
async def test_a_summary_with_no_refusal_is_a_summary_as_before(store):
    with bound():
        result = await _analyze(LONG, _CappedModel())
    assert "Harbor report" in result.summary
    assert result.metadata.get("refusal") is not True


@pytest.mark.asyncio
async def test_a_failure_that_is_not_a_spend_refusal_keeps_its_own_reply(store):
    with bound():
        result = await _analyze(SHORT, _CappedModel(fail_with=RuntimeError("provider is down")))
    assert result.summary.startswith("Summary generation failed.")
    assert "spending" not in result.summary


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "arm, line",
    [
        (lambda s: setattr(s, "counted", 10.0), CAP_LINE),
        (lambda s: setattr(s, "fail_read", True), UNREADABLE_LINE),
    ],
)
async def test_the_whole_reply_is_the_line_alone(store, arm, line):
    """Arch's pin (mail 01M98N6KAR), both cases: no "Summary generation failed", no
    "What's above", no part-way form after it. Through the reply's real tail."""
    model = _CappedModel(after_calls=1, after=lambda: arm(store))
    shown = {}

    async def summarize():
        shown["summary"] = (await _analyze(LONG, model)).summary

    with bound():
        await summarize()
        # the handler shows a refusal-marked result plain; the tail then runs
        said = shown["summary"]

        async def nothing_more():
            return None

        whole, stored, _ = await _turn(nothing_more, message=said)
    assert whole == stored == line
    for never in ("Summary generation failed", "What's above", "I stopped part way:"):
        assert never not in whole
