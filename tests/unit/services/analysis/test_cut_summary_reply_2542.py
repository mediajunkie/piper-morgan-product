"""Issue 2542: a cut or unparseable summary reply is never shown as "Parsing Error".

Found 2026-12-05 on issue 2534's built path: with the reduce call capped at 1,000 tokens
the Anthropic summary's JSON was cut before its closing code fence, and the person would
have been shown a document titled "Parsing Error" with the finding "JSON parsing failed:
Expecting value: line 1 column 1 (char 0)". The single call had the same defect.

CXO's bar and words: a planted cut reply produces ``I couldn't finish summarizing this
file. Please try again.``, never the scaffold, no internal error text, no JSON message.
Arch: with it, the reduce prompt asks for a bounded summary so the reply has room.

LAYER: the parser and ``DocumentAnalyzer`` with a stand-in model that returns planted
replies; the handler's reading notes. No model is called.
DENOMINATOR: a cut fenced reply, a cut bare reply, prose, an empty reply, on the single
call and on the reduce call; the result is marked a refusal and carries no findings and
no reading note; the log line holds none of the reply's text; a good reply is unchanged;
the reduce prompt's bound; the single call's prompt is unchanged.
"""

import json
import logging

import pytest

from services.analysis import document_analyzer as da
from services.analysis.summary_parser import SummaryParser, SummaryUnreadable
from services.analysis.text_pieces import PIECE_CHARS
from services.prompts import get_document_reduce_prompt, get_json_summary_prompt

LINE = "I couldn't finish summarizing this file. Please try again."
GOOD = json.dumps(
    {"title": "Harbor report", "document_type": "report", "key_findings": ["A"], "sections": []}
)
SECRET = "the-harbor-ledger-total-is-4417"
CUT_FENCED = '```json\n{\n  "title": "Harbor report",\n  "key_findings": [\n    "' + SECRET
CUT_BARE = '{"title": "Harbor report", "key_findings": ["' + SECRET
PLANTED = [CUT_FENCED, CUT_BARE, f"Here is a summary: {SECRET}", ""]


class _Model:
    def __init__(self, final_reply):
        self.final_reply, self.tasks = final_reply, []

    async def complete(self, task_type, prompt, response_format=None, user_id=None, **kw):
        self.tasks.append(task_type)
        if task_type == "document_map":
            return json.dumps({"points": ["a point"]})
        return self.final_reply


async def _summarize(text, reply):
    model = _Model(reply)
    result = await da.DocumentAnalyzer(llm_client=model).analyze_text(text, user_id="u-2542")
    return result, model


SHORT = "Tide tables and ferry timings for the harbor. " * 40
LONG = ("Tide tables and ferry timings for the harbor.\n\n" * 900)[: PIECE_CHARS * 3 - 100]


@pytest.mark.parametrize("reply", PLANTED)
def test_the_parser_raises_and_returns_no_summary(reply):
    with pytest.raises(SummaryUnreadable):
        SummaryParser().parse_json(reply)


@pytest.mark.asyncio
@pytest.mark.parametrize("reply", PLANTED)
@pytest.mark.parametrize("text,last_task", [(SHORT, "summarize"), (LONG, "document_reduce")])
async def test_a_planted_cut_reply_gets_cxos_line_never_the_scaffold(reply, text, last_task):
    result, model = await _summarize(text, reply)
    assert model.tasks[-1] == last_task
    assert result.summary == LINE
    assert result.key_findings == []
    for scaffold in ("Parsing Error", "JSON", "Expecting value", "Error", SECRET, "```"):
        assert scaffold not in result.summary
    assert result.metadata["refusal"] is True  # shown plain, not as "Here's my summary of …"
    assert result.metadata["detected_kind"] == "summary_unfinished"
    assert result.metadata.get("summary_coverage") is None  # no reading note on no summary
    assert result.metadata["key_points"] == []


@pytest.mark.asyncio
async def test_the_handler_shows_it_plain():
    from services.intent_service.document_handlers import _reading_notes

    result, _model = await _summarize(SHORT, CUT_FENCED)
    assert _reading_notes(result) == {"refusal": True, "coverage": None}


@pytest.mark.asyncio
async def test_the_log_says_what_failed_and_none_of_the_replys_text(caplog):
    with caplog.at_level(logging.ERROR):
        await _summarize(SHORT, CUT_FENCED)
    logged = "\n".join(r.getMessage() for r in caplog.records)
    assert "Summary reply could not be read" in logged
    assert "opens with a code fence: True" in logged and "closes with one: False" in logged
    assert SECRET not in logged and "Harbor report" not in logged


@pytest.mark.asyncio
@pytest.mark.parametrize("text", [SHORT, LONG])
async def test_a_good_reply_is_a_summary_as_before(text):
    result, _model = await _summarize(text, GOOD)
    assert "Harbor report" in result.summary and result.summary != LINE
    assert not result.metadata.get("refusal")


def test_the_line_is_cxos():
    assert da.SUMMARY_UNFINISHED_LINE == LINE


def test_the_scaffold_is_gone_from_the_parser():
    import inspect

    from services.analysis import summary_parser

    code = "\n".join(
        l for l in inspect.getsource(summary_parser).splitlines() if not l.strip().startswith("#")
    )
    assert 'title="Parsing Error"' not in code and "_create_error_summary" not in code
    assert "json_response[:200]" not in code  # the reply's text is not logged


def test_the_reduce_prompt_is_the_summary_prompt_plus_one_bound():
    reduce, single = get_document_reduce_prompt(), get_json_summary_prompt()
    assert "at most 5 key_findings" in reduce and "at most 6 sections" in reduce
    assert "at most 4 points each" in reduce
    assert "at most 5 key_findings" not in single  # the single call's prompt is unchanged
    bound = [l for l in reduce.splitlines() if l not in single.splitlines()]
    assert len(bound) == 1
    assert reduce.index(bound[0]) < reduce.index("Document content:")
    reduce.format(content="x")  # still one placeholder, still formats


@pytest.mark.asyncio
async def test_the_reduce_call_uses_the_bounded_prompt_and_the_single_call_does_not():
    prompts = {}

    class _Recorder(_Model):
        async def complete(self, task_type, prompt, response_format=None, user_id=None, **kw):
            prompts.setdefault(task_type, prompt)
            return await super().complete(task_type, prompt)

    await da.DocumentAnalyzer(llm_client=_Recorder(GOOD)).analyze_text(LONG, user_id="u")
    await da.DocumentAnalyzer(llm_client=_Recorder(GOOD)).analyze_text(SHORT, user_id="u")
    assert "at most 5 key_findings" in prompts["document_reduce"]
    assert "at most 5 key_findings" not in prompts["summarize"]
