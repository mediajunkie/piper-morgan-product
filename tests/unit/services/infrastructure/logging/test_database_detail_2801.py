"""2801 row 1b: no log line keeps a database error's detail text.

Postgres adds ``DETAIL:``, ``HINT:`` and ``CONTEXT:`` lines to an error, and a
detail can repeat the row being written. The one handler-level filter cuts them,
in a message, in a rendered JSON line, and in the exception and stack text a
handler prints.
"""

import io
import json
import logging
import sys

import pytest

from services.infrastructure.logging import secret_shapes
from services.infrastructure.logging.url_redaction import (
    URLRedactionFilter,
    _all_handlers,
    handlers_without_redaction,
)

SECRET = "buy milk for the 2801 dentist"
MARKER = URLRedactionFilter.DATABASE_DETAIL_MARKER

DRIVER_TEXT = (
    "(sqlalchemy.dialects.postgresql.asyncpg.Error) <class 'NotNullViolationError'>: "
    'null value in column "title" violates not-null constraint\n'
    f"DETAIL:  Failing row contains (2, {SECRET}, null).\n"
    "[SQL: INSERT INTO todos (id, note, title) VALUES ($1, $2, $3)]\n"
    "[SQL parameters hidden due to hide_parameters=True]"
)


@pytest.fixture
def redact():
    return URLRedactionFilter().redact_message


def test_the_detail_is_cut_and_the_lines_the_driver_writes_stay(redact):
    out = redact(DRIVER_TEXT)
    assert SECRET not in out
    assert f"DETAIL: {MARKER}" in out
    assert "violates not-null constraint" in out
    assert "[SQL: INSERT INTO todos" in out
    assert "[SQL parameters hidden due to hide_parameters=True]" in out


def test_a_row_with_its_own_line_breaks_is_cut_whole(redact):
    """A known limit, accepted by HOST (2026-12-24): the cut ends at the first line
    that looks like one the driver writes. A note that itself holds a line break
    followed by ``[SQL:`` ends the cut early, and the rest of that person's own note
    after it is kept. It takes deliberate input and shows only their own words.
    """
    text = (
        "null value\n"
        f"DETAIL:  Failing row contains (2, first line\n{SECRET}\n\nand after a blank line, null).\n"
        "[SQL: INSERT INTO todos]"
    )
    out = redact(text)
    assert SECRET not in out
    assert "after a blank line" not in out
    assert out.endswith("[SQL: INSERT INTO todos]")


@pytest.mark.parametrize("label", ["DETAIL", "HINT", "CONTEXT"])
def test_each_label_is_cut(redact, label):
    out = redact(f"error\n{label}:  {SECRET}")
    assert out == f"error\n{label}: {MARKER}"


def test_a_detail_then_a_hint_leave_one_marker_and_no_text(redact):
    out = redact(f"error\nDETAIL:  Key (title)=({SECRET}) already exists.\nHINT:  {SECRET}")
    assert SECRET not in out
    assert out == f"error\nDETAIL: {MARKER}"


def test_with_nothing_after_it_the_cut_runs_to_the_end(redact):
    assert redact(f"error DETAIL:  {SECRET}") == f"error DETAIL: {MARKER}"


def test_a_second_pass_changes_nothing(redact):
    once = redact(DRIVER_TEXT)
    assert redact(once) == once


def test_a_rendered_json_line_loses_the_detail_and_stays_json(redact):
    line = json.dumps(
        {"event": "save_failed", "error": DRIVER_TEXT, "after": 'kept "as it was"', "n": 3}
    )
    out = redact(line)
    assert SECRET not in out
    parsed = json.loads(out)
    assert parsed["after"] == 'kept "as it was"'
    assert parsed["n"] == 3
    assert MARKER in parsed["error"]
    assert "[SQL: INSERT INTO todos" in parsed["error"]
    assert redact(out) == out


def test_a_json_line_whose_detail_is_last_stays_json(redact):
    line = json.dumps({"event": "x", "error": f"e\nDETAIL:  Failing row contains ({SECRET})."})
    out = redact(line)
    assert SECRET not in out
    assert json.loads(out)["error"] == f"e\nDETAIL: {MARKER}"


@pytest.mark.parametrize(
    "line",
    [
        "see the details: nothing here is a database line",
        "a hint: lower case is prose",
        "DETAILS: plural is not the label",
        "context_id=12 stays",
    ],
)
def test_prose_is_left_alone(redact, line):
    assert redact(line) == line


def test_the_rule_is_not_in_the_list_the_commit_scanner_reads():
    """Arch's condition: the scanner must not start flagging prose."""
    import inspect

    assert "DETAIL" not in inspect.getsource(secret_shapes)


class _Boom(Exception):
    pass


def _handler_with_only_our_filter():
    stream = io.StringIO()
    handler = logging.StreamHandler(stream)
    handler.setFormatter(logging.Formatter("%(levelname)s %(message)s"))
    handler.addFilter(URLRedactionFilter())
    logger = logging.Logger("test_2801_bare")
    logger.addHandler(handler)
    return logger, stream


def test_exception_text_through_a_bare_handler_with_only_our_filter_is_scrubbed():
    """HOST's pin: a record with exc_info set, a custom handler, no other filter."""
    logger, stream = _handler_with_only_our_filter()
    try:
        raise _Boom(DRIVER_TEXT)
    except _Boom:
        logger.error("save failed", exc_info=True)
    out = stream.getvalue()
    assert "ERROR save failed" in out
    assert "Traceback (most recent call last)" in out
    assert "_Boom" in out
    assert SECRET not in out
    assert MARKER in out


def test_the_filter_keeps_the_scrubbed_text_and_clears_the_exception():
    record = None
    try:
        raise _Boom(DRIVER_TEXT)
    except _Boom:
        record = logging.LogRecord("n", logging.ERROR, __file__, 1, "m", None, sys.exc_info())
    assert URLRedactionFilter().filter(record) is True
    assert record.exc_info is None
    assert SECRET not in record.exc_text
    assert MARKER in record.exc_text
    again = record.exc_text
    URLRedactionFilter().filter(record)
    assert record.exc_text == again


def test_text_an_earlier_handler_formatted_is_scrubbed_too():
    record = logging.LogRecord("n", logging.ERROR, __file__, 1, "m", None, None)
    record.exc_text = "Traceback (most recent call last):\n_Boom: " + DRIVER_TEXT
    URLRedactionFilter().filter(record)
    assert SECRET not in record.exc_text
    assert MARKER in record.exc_text


def test_stack_text_is_scrubbed():
    record = logging.LogRecord("n", logging.ERROR, __file__, 1, "m", None, None)
    record.stack_info = f"Stack (most recent call last):\n  x\nDETAIL:  {SECRET}"
    URLRedactionFilter().filter(record)
    assert SECRET not in record.stack_info


def test_a_chained_traceback_keeps_its_later_part():
    logger, stream = _handler_with_only_our_filter()
    try:
        try:
            raise _Boom(DRIVER_TEXT)
        except _Boom as first:
            raise RuntimeError("the save did not finish") from first
    except RuntimeError:
        logger.exception("save failed")
    out = stream.getvalue()
    assert SECRET not in out
    assert "The above exception was the direct cause" in out
    assert "RuntimeError: the save did not finish" in out


def test_an_ordinary_traceback_comes_out_character_for_character_the_same():
    """HOST's ask C: every existing form now runs over traceback text, and a filter
    that mangles tracebacks gets switched off. A plain one must pass untouched."""
    record = None
    try:
        raise ValueError("something went wrong at 10:42: retry later")
    except ValueError:
        record = logging.LogRecord("n", logging.ERROR, __file__, 1, "m", None, sys.exc_info())
    expected = logging.Formatter().formatException(record.exc_info)
    assert "ValueError: something went wrong at 10:42: retry later" in expected
    assert __file__ in expected and ", line " in expected
    URLRedactionFilter().filter(record)
    assert record.exc_text == expected


def test_exception_text_that_cannot_be_checked_becomes_the_fixed_marker(monkeypatch):
    """HOST's ask 2: a failed scrub writes the marker, never the raw text; never raises."""

    def broken(self, exc_info):
        raise ValueError("formatter broke")

    monkeypatch.setattr(logging.Formatter, "formatException", broken)
    record = None
    try:
        raise _Boom(DRIVER_TEXT)
    except _Boom:
        record = logging.LogRecord("n", logging.ERROR, __file__, 1, "m", None, sys.exc_info())
    assert URLRedactionFilter().filter(record) is True
    assert record.exc_info is None
    assert record.exc_text == URLRedactionFilter.UNCHECKED_LINE
    assert record.stack_info is None


def test_an_exception_field_that_is_not_a_triple_becomes_the_fixed_marker():
    record = logging.LogRecord("n", logging.ERROR, __file__, 1, "m", None, None)
    record.exc_info = True
    assert URLRedactionFilter().filter(record) is True
    assert record.exc_info is None
    assert record.exc_text == URLRedactionFilter.UNCHECKED_LINE


def test_a_record_with_no_exception_is_as_it_was():
    record = logging.LogRecord("n", logging.INFO, __file__, 1, "plain %s", ("line",), None)
    URLRedactionFilter().filter(record)
    assert record.getMessage() == "plain line"
    assert record.exc_info is None and record.exc_text is None and record.stack_info is None


def test_the_evidence_handler_is_inside_the_scan_and_carries_the_filter():
    """HOST's pin: the evidence logger builds its own handler; the scan must see it."""
    from services.infrastructure.logging.evidence import (
        EVIDENCE_LOGGER_NAME,
        configure_evidence_logger,
    )

    log = configure_evidence_logger()
    own = [h for h in log.handlers if getattr(h, "piper_evidence_handler", False)]
    assert len(own) == 1
    assert (EVIDENCE_LOGGER_NAME, own[0]) in _all_handlers()
    assert EVIDENCE_LOGGER_NAME not in handlers_without_redaction()
