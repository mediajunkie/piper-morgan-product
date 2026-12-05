"""Issue 2534: a long file is read in pieces, so its summary covers the whole document.

xian, 2026-12-05: Piper should read long files in pieces, and it is a Production need.
Arch's mechanism ruling (on the issue) and levers (mail 01M93YBQKM): the extracted text is
split by length into pieces of about 12,000 characters; a file that fits one piece takes
one call; a longer one takes one light-tier map call per piece (300 tokens, at most five
points), at most four at once, for the first 8 pieces, then one reduce call on the default
tier. Past the cap the reply says how much was read (CXO's words).
A piece that fails is named and the rest is summarized.

LAYER: ``DocumentAnalyzer`` with a stand-in model client that records every call and
answers by task; the real splitter, extractor and summary parser. No model is called.
DENOMINATOR: the splitter (cover, order, limit, break preference); one piece → one call;
three pieces → 3 + 1 calls with a fact that sits only in piece 3 reaching the reduce call;
over the cap → 8 + 1 calls and CXO's line with the real numbers; a failed middle piece;
two failed pieces; every piece failing; the bound of four; .docx, PDF and text; the two
model rows; user_id on every call. NOT here: the question path (document_handlers' own
slice), the wait line (no place to say it yet), and what a live model writes.
"""

import asyncio
import io
import json

import pytest

from services.analysis import document_analyzer as da
from services.analysis.text_pieces import PIECE_CHARS, split_pieces
from services.llm.config import MODEL_CONFIGS

SUMMARY_JSON = json.dumps(
    {"title": "Harbor report", "document_type": "report", "key_findings": ["A"], "sections": []}
)
FACT = "The lighthouse keeper is named Odalys Brightwater."


def _text(pieces: int, fact_in: int = 0) -> str:
    """About ``pieces`` pieces of paragraphs; ``FACT`` sits only in piece ``fact_in``."""
    para = ("Tide tables and ferry timings for the harbor. " * 12).strip() + "\n\n"
    out = []
    for n in range(1, pieces + 1):
        body = para * (PIECE_CHARS // len(para))
        if n == fact_in:
            body = body[: len(body) // 2] + FACT + "\n\n" + body[len(body) // 2 :]
        out.append(body[: PIECE_CHARS - 200] + "\n\n")
    return "".join(out)


class _Model:
    def __init__(self, fail_pieces=(), delay=0.0):
        self.calls, self.fail, self.delay = [], set(fail_pieces), delay
        self.running = self.peak = 0

    async def complete(self, task_type, prompt, response_format=None, user_id=None, **kw):
        self.calls.append({"task": task_type, "prompt": prompt, "user_id": user_id})
        if task_type != "document_map":
            return SUMMARY_JSON
        self.running += 1
        self.peak = max(self.peak, self.running)
        try:
            if self.delay:
                await asyncio.sleep(self.delay)
            n = int(prompt.split("PART ", 1)[1].split(" ", 1)[0])
            if n in self.fail:
                raise TimeoutError("provider timed out")
            return json.dumps({"points": [f"point from part {n}"]})
        finally:
            self.running -= 1

    def tasks(self):
        return [c["task"] for c in self.calls]


async def _summarize(text, **model_kw):
    model = _Model(**model_kw)
    analyzer = da.DocumentAnalyzer(llm_client=model)
    result = await analyzer.analyze_text(text, user_id="u-2534")
    return result, model


# ── the splitter ──


def test_the_pieces_cover_the_text_in_order_and_none_is_over_the_limit():
    text = _text(5)
    pieces = split_pieces(text)
    assert "".join(pieces) == text
    assert all(0 < len(p) <= PIECE_CHARS for p in pieces)
    assert len(pieces) == 5


def test_a_split_prefers_a_paragraph_break_then_a_line_then_a_space():
    para = "x" * 9_500 + "\n\n" + "y" * 9_500
    assert split_pieces(para)[0].endswith("\n\n")
    line = "x" * 9_500 + "\n" + "y" * 9_500
    assert split_pieces(line)[0].endswith("\n")
    words = ("word " * 5_000).strip()
    assert split_pieces(words)[0].endswith(" ")
    solid = "z" * 30_000  # nothing to break on: cut at the limit
    assert [len(p) for p in split_pieces(solid)] == [12_000, 12_000, 6_000]
    assert split_pieces("") == [] and split_pieces("short") == ["short"]


# ── one piece ──


@pytest.mark.asyncio
async def test_a_one_piece_file_makes_exactly_one_call_over_all_of_its_text():
    text = _text(1, fact_in=1)[: PIECE_CHARS - 500]
    result, model = await _summarize(text)
    assert model.tasks() == ["summarize"]
    assert text in model.calls[0]["prompt"]
    assert result.metadata.get("summary_coverage") is None


# ── several pieces ──


@pytest.mark.asyncio
async def test_a_fact_that_sits_only_in_piece_three_is_read():
    """Arch's first pin. The stand-in model does not summarize, so the claim pinned is
    that piece 3's text reaches a map call and its digest reaches the reduce call."""
    text = _text(3, fact_in=3)
    assert FACT not in "".join(split_pieces(text)[:2])
    result, model = await _summarize(text)
    assert model.tasks().count("document_map") == 3
    assert model.tasks()[-1] == "document_reduce" and len(model.calls) == 4
    third = [c for c in model.calls if c["prompt"].count("PART 3 OF 3")][0]
    assert FACT in third["prompt"]
    reduce = model.calls[-1]["prompt"]
    for n in (1, 2, 3):
        assert f"point from part {n}" in reduce
    assert result.metadata.get("summary_coverage") is None
    assert result.summary and "Summary generation failed" not in result.summary


@pytest.mark.asyncio
async def test_an_over_cap_file_makes_exactly_nine_calls_and_says_how_much_it_read():
    result, model = await _summarize(_text(11))
    assert model.tasks().count("document_map") == 8 and len(model.calls) == 9
    assert "PART 8 OF 8" in "".join(c["prompt"] for c in model.calls)
    assert "PART 9" not in "".join(c["prompt"] for c in model.calls)
    assert result.metadata["summary_coverage"] == "I read the first 8 of 11 parts of this file."


@pytest.mark.asyncio
async def test_a_failing_middle_piece_is_named_and_the_rest_is_summarized():
    result, model = await _summarize(_text(3), fail_pieces={2})
    assert len(model.calls) == 4  # three map calls were made, then the reduce
    reduce = model.calls[-1]["prompt"]
    assert "point from part 1" in reduce and "point from part 3" in reduce
    assert "point from part 2" not in reduce
    assert result.metadata["summary_coverage"] == (
        "I couldn't read part 2 of this file, so this summary leaves it out."
    )
    assert "Summary generation failed" not in result.summary


@pytest.mark.asyncio
async def test_two_failed_pieces_and_a_partial_read_are_both_said():
    result, _model = await _summarize(_text(10), fail_pieces={3, 5})
    assert result.metadata["summary_coverage"] == (
        "I read the first 8 of 10 parts of this file. "
        "I couldn't read parts 3 and 5 of this file, so this summary leaves them out."
    )


@pytest.mark.asyncio
async def test_when_every_piece_fails_the_error_path_runs_and_no_reduce_is_made():
    result, model = await _summarize(_text(3), fail_pieces={1, 2, 3})
    assert "document_reduce" not in model.tasks()
    assert result.summary.startswith("Summary generation failed.")
    assert result.metadata.get("summary_coverage") is None


@pytest.mark.asyncio
async def test_at_most_four_map_calls_run_at_once():
    _result, model = await _summarize(_text(8), delay=0.01)
    assert model.peak == da.MAP_CALLS_AT_ONCE == 4


@pytest.mark.asyncio
async def test_every_call_is_made_for_the_person_who_asked():
    _result, model = await _summarize(_text(3))
    assert {c["user_id"] for c in model.calls} == {"u-2534"}


# ── the words and the settings ──


def test_the_lines_and_the_cap():
    assert da.PARTIAL_READ_LINE == "I read the first {read} of {total} parts of this file."
    assert da.MAX_PIECES_READ == 8 and PIECE_CHARS == 12_000
    assert da.Reading(1, 1).line() is None and da.Reading(8, 8).line() is None
    assert da.Reading(34, 8).line() == "I read the first 8 of 34 parts of this file."
    assert da.Reading(4, 4, [1, 2, 4]).line() == (
        "I couldn't read parts 1, 2 and 4 of this file, so this summary leaves them out."
    )


def test_the_two_model_rows_are_arches_levers():
    assert MODEL_CONFIGS["document_map"] == {
        "model_tier": "light",
        "temperature": 0.2,
        "max_tokens": 300,
    }
    assert MODEL_CONFIGS["document_reduce"]["model_tier"] == "default"
    # 2,000, not the 1,000 first ruled: measured 2026-12-05, the 1,000 cap cut the JSON
    # summary short on Anthropic and the person saw "Parsing Error". See the row's comment.
    assert MODEL_CONFIGS["document_reduce"]["max_tokens"] == 2000
    assert MODEL_CONFIGS["summarize"]["max_tokens"] == 2000  # the single call is unchanged


def test_the_map_prompt_asks_for_at_most_five_points():
    from services.prompts import get_document_map_prompt

    prompt = get_document_map_prompt()
    assert "at most 5" in prompt and "{n}" in prompt and "{total}" in prompt
    assert "{content}" in prompt and "#" not in prompt  # no code comment inside a prompt


# ── every type the extractor reads ──


@pytest.mark.asyncio
@pytest.mark.parametrize("kind", ["txt", "docx", "pdf"])
async def test_text_docx_and_pdf_all_take_the_path(tmp_path, kind):
    from unittest.mock import patch

    text = _text(3, fact_in=3)
    if kind == "txt":
        data, name = text.encode(), "harbor.txt"
    elif kind == "docx":
        import docx

        document = docx.Document()
        for para in text.split("\n\n"):
            if para:
                document.add_paragraph(para)
        buf = io.BytesIO()
        document.save(buf)
        data, name = buf.getvalue(), "harbor.docx"
    else:
        pytest.importorskip("reportlab")
        from reportlab.lib.pagesizes import letter
        from reportlab.pdfgen import canvas

        buf = io.BytesIO()
        page = canvas.Canvas(buf, pagesize=letter)
        lines = [text[i : i + 90] for i in range(0, len(text), 90)]
        for start in range(0, len(lines), 50):
            y = 750
            for line in lines[start : start + 50]:
                page.drawString(40, y, line.replace("\n", " "))
                y -= 14
            page.showPage()
        page.save()
        data, name = buf.getvalue(), "harbor.pdf"
    path = tmp_path / name
    path.write_bytes(data)
    model = _Model()
    analyzer = da.DocumentAnalyzer(llm_client=model)
    with patch("services.file_context.storage.read_file_from_storage", return_value=data):
        result = await analyzer.analyze(str(path), filename=name, user_id="u-2534")
    assert model.tasks().count("document_map") >= 2, model.tasks()
    assert model.tasks()[-1] == "document_reduce"
    assert any(FACT[:30] in c["prompt"] for c in model.calls if c["task"] == "document_map")
    assert "Summary generation failed" not in result.summary
