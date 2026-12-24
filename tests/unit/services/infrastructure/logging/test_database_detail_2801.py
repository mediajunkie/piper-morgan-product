"""2801 row 1b: no log line keeps a database error's detail text.

Postgres adds ``DETAIL:``, ``HINT:`` and ``CONTEXT:`` lines to an error, and a
detail can repeat the row being written. The one handler-level filter cuts them,
in a message, in a rendered JSON line, and in the exception and stack text a
handler prints.
"""

import enum
import io
import json
import logging
import sys
from datetime import datetime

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


# --- Row 1c: a value quoted in an error's first line; JSON chosen by parsing ---

FIRST_LINE_FORMS = [
    f'invalid input syntax for type uuid: "{SECRET}"',
    f'invalid input syntax for type timestamp with time zone: "{SECRET}"',
    f'invalid input value for enum todostatus: "{SECRET}"',
    f"invalid input for query argument $1: '{SECRET}' (invalid UUID '{SECRET}': length)",
    f"invalid UUID '{SECRET}': length must be between 32..36 characters, got 29",
]


@pytest.mark.parametrize("first_line", FIRST_LINE_FORMS)
def test_a_value_quoted_in_the_first_line_is_cut_and_the_words_before_it_stay(redact, first_line):
    text = (
        f"(sqlalchemy.dialects.postgresql.asyncpg.Error) <class 'E'>: {first_line}\n"
        "[SQL: SELECT CAST($1 AS uuid)]\n"
        "[SQL parameters hidden due to hide_parameters=True]"
    )
    out = redact(text)
    assert SECRET not in out
    kept = (
        "invalid UUID "
        if first_line.startswith("invalid UUID")
        else first_line.split(": ")[0] + ": "
    )
    assert f"{kept}{MARKER}\n[SQL: SELECT CAST($1 AS uuid)]" in out
    assert redact(out) == out


@pytest.mark.parametrize("first_line", FIRST_LINE_FORMS)
def test_a_first_line_value_inside_a_json_line_is_cut_and_the_line_stays_json(redact, first_line):
    line = json.dumps({"event": "x", "error": f"E: {first_line}\n[SQL: SELECT 1]", "n": 3})
    out = redact(line)
    assert SECRET not in out
    parsed = json.loads(out)
    assert parsed["n"] == 3
    assert parsed["error"].endswith(f"{MARKER}\n[SQL: SELECT 1]")
    assert redact(out) == out


def test_a_value_with_its_own_quote_and_line_break_is_cut_whole(redact):
    text = f'invalid input syntax for type uuid: "a "quoted" start\n{SECRET}"\n[SQL: SELECT 1]'
    out = redact(text)
    assert SECRET not in out and "quoted" not in out
    assert out.endswith(f"{MARKER}\n[SQL: SELECT 1]")


def test_a_leading_brace_does_not_make_a_line_json(redact):
    """Row 1c (b): the JSON form would stop at the first bare quote; a line that only
    starts with a brace is plain text and is cut to its end."""
    text = f'{{not json}} DETAIL:  Key (title)=(a "quoted" {SECRET}) already exists.'
    out = redact(text)
    assert SECRET not in out and "quoted" not in out
    assert out == f"{{not json}} DETAIL: {MARKER}"


@pytest.mark.parametrize(
    "text,expected",
    [
        ('{"a": 1}', True),
        ('[{"a": 1}]', True),
        ('  {"a": "DETAIL:  x"}  ', True),
        ("{not json}", False),
        ('"a json string is not a line of ours"', False),
        ("12", False),
        ("plain words", False),
        ("", False),
    ],
)
def test_json_is_chosen_by_parsing(text, expected):
    assert URLRedactionFilter._is_json_line(text) is expected


@pytest.mark.parametrize(
    "line",
    [
        "invalid input: the form was empty",
        "the input syntax for type hints changed",
        "invalid input for query: none given",
    ],
)
def test_near_misses_of_the_first_line_forms_are_left_alone(redact, line):
    assert redact(line) == line


# --- Row 1d: Python's own conversion errors quote the value ---

PYTHON_FORMS = [
    (int, "invalid literal for int() with base 10: "),
    (float, "could not convert string to float: "),
    (datetime.fromisoformat, "Invalid isoformat string: "),
    (lambda v: datetime.strptime(v, "%Y"), "time data "),
    (lambda v: datetime.strptime("2024 " + v, "%Y"), "unconverted data remains: "),
]


def _raised(convert, value):
    try:
        convert(value)
    except ValueError as error:
        return error
    raise AssertionError("premise: the conversion raises")


@pytest.mark.parametrize("convert,label", PYTHON_FORMS)
def test_a_real_python_conversion_error_reaches_the_log_cut(convert, label):
    """The premise first (the interpreter's message does quote the value), then the
    line a handler writes for it, message and traceback both."""
    error = _raised(convert, SECRET)
    assert label in str(error) and SECRET in str(error), "premise: the message quotes it"

    stream = io.StringIO()
    handler = logging.StreamHandler(stream)
    handler.setFormatter(logging.Formatter("%(levelname)s %(message)s"))
    handler.addFilter(URLRedactionFilter())
    logger = logging.Logger("test_2801_python_forms")
    logger.addHandler(handler)
    try:
        raise RuntimeError("could not read the argument") from error
    except RuntimeError:
        logger.error("argument failed: %s", error, exc_info=True)

    out = stream.getvalue()
    assert "argument failed" in out
    assert out.count(label + MARKER) == 2, "once in the message, once in the chained cause"
    assert "could not read the argument" in out, "the outer error's own words stay"
    assert SECRET not in out


@pytest.mark.parametrize("convert,label", PYTHON_FORMS)
def test_a_python_conversion_error_inside_a_json_line_is_cut(redact, convert, label):
    error = _raised(convert, SECRET)
    line = json.dumps({"event": "x", "error": str(error), "n": 3})
    out = redact(line)
    assert SECRET not in out
    parsed = json.loads(out)
    assert parsed["n"] == 3
    assert parsed["error"] == label + MARKER
    assert redact(out) == out


def test_a_python_value_holding_a_quote_is_cut_whole(redact):
    error = _raised(int, f"it's {SECRET}")
    out = redact(f"bad count: {error}")
    assert out == f"bad count: invalid literal for int() with base 10: {MARKER}"


@pytest.mark.parametrize(
    "line",
    [
        "time data was collected for 3 runs",
        "the time data does not match the format we expected",
        "could not convert string",
        "invalid literal",
        "Invalid isoformat",
        "3 rows of unconverted data remain",
    ],
)
def test_near_misses_of_the_python_forms_are_left_alone(redact, line):
    assert redact(line) == line


def test_time_data_on_one_line_and_its_phrase_on_a_later_line_is_left_alone(redact):
    """Arch's review of row 1d: the label and its phrase are on one line or it is
    not the interpreter's message."""
    text = "time data was collected for 3 runs\nrun 2 does not match format v2 of the report"
    assert redact(text) == text


# --- Row 1e: an enum's own error writes the value first ---


class _Colour(enum.Enum):
    RED = "red"


ENUM_VALUES = [
    SECRET,
    f"it's {SECRET}",
    f'say "{SECRET}"',
    f"""it's "{SECRET}" """,
    f"{SECRET}\\path",
    f"{SECRET}\nline two",
    f"a 'b' {SECRET}",
]


def _enum_error(value):
    try:
        _Colour(value)
    except ValueError as error:
        return error
    raise AssertionError("premise: the enum refuses the value")


@pytest.mark.parametrize("value", ENUM_VALUES)
def test_a_real_enum_error_reaches_the_log_cut(value):
    """The premise first (the message does hold the value), then the line a handler
    writes for it, message and chained cause both. The phrase and the enum's name
    stay."""
    error = _enum_error(value)
    assert SECRET in str(error) and " is not a valid _Colour" in str(error)

    stream = io.StringIO()
    handler = logging.StreamHandler(stream)
    handler.setFormatter(logging.Formatter("%(levelname)s %(message)s"))
    handler.addFilter(URLRedactionFilter())
    logger = logging.Logger("test_2801_enum_form")
    logger.addHandler(handler)
    try:
        raise RuntimeError("could not read the status") from error
    except RuntimeError:
        logger.error("status failed: %s", error, exc_info=True)

    out = stream.getvalue()
    assert f"status failed: {MARKER} is not a valid _Colour" in out
    assert out.count(f"{MARKER} is not a valid _Colour") == 2, "the message and the chained cause"
    assert "could not read the status" in out
    assert SECRET not in out


@pytest.mark.parametrize("value", ENUM_VALUES)
def test_an_enum_error_inside_a_json_line_is_cut_and_the_line_stays_json(redact, value):
    line = json.dumps({"event": "x", "error": f"bad: {_enum_error(value)}", "n": 3})
    out = redact(line)
    assert json.loads(out) == {
        "event": "x",
        "error": f"bad: {MARKER} is not a valid _Colour",
        "n": 3,
    }
    assert redact(out) == out


def test_only_the_quoted_run_directly_before_the_phrase_is_cut(redact):
    text = f"note 'keep me' then '{SECRET}' is not a valid _Colour"
    assert redact(text) == f"note 'keep me' then {MARKER} is not a valid _Colour"


@pytest.mark.parametrize(
    "line",
    [
        "x is not a valid choice",
        "this is not a valid 'thing'",
        "'a' and b is not a valid c",
        "5 is not a valid _Colour",
    ],
)
def test_near_misses_of_the_enum_form_are_left_alone(redact, line):
    assert redact(line) == line
