"""Issue 2640: the log redaction filter covers more forms of a secret.

Every made-up value here is built from pieces at run time, so this file holds no
token-shaped string (HOST, 2026-12-12).
"""

import logging
from pathlib import Path

import pytest

from services.infrastructure.logging import url_redaction
from services.infrastructure.logging.url_redaction import URLRedactionFilter

ROOT = Path(__file__).resolve().parents[5]
MARK = "[REDACTED]"


def _body(n: int = 8) -> str:
    """A made-up value body with digits, upper and lower case."""
    return "".join(("Ab", "3", "xY", "9") * n)


def _made_up(*prefix_pieces: str, n: int = 8) -> str:
    return "".join(prefix_pieces) + _body(n)


# (label, prefix pieces). Joined only at run time.
SHAPES = [
    ("provider key a", ("s", "k-", "ant-")),
    ("provider key b", ("s", "k-")),
    ("chat token", ("xo", "xb-")),
    ("chat app token", ("xa", "pp-")),
    ("code host token p", ("gh", "p_")),
    ("code host token o", ("gh", "o_")),
    ("code host token s", ("gh", "s_")),
    ("code host token u", ("gh", "u_")),
    ("code host token r", ("gh", "r_")),
    ("code host fine-grained", ("github", "_pat_")),
    ("map key", ("AI", "za")),
    ("host token a", ("fo", "1_")),
    ("host token b", ("fm", "1_")),
    ("host token c", ("fm", "2_")),
]


@pytest.fixture
def f() -> URLRedactionFilter:
    return URLRedactionFilter()


@pytest.mark.parametrize("label,pieces", SHAPES, ids=[s[0] for s in SHAPES])
def test_a_token_shape_is_masked_wherever_it_appears(f, label, pieces):
    value = _made_up(*pieces)
    out = f.redact_message(f"provider said: invalid credential {value} (request 42)")
    assert value not in out
    assert out == f"provider said: invalid credential {MARK} (request 42)"


def test_scheme_word_token_is_masked(f):
    value = "Fly" + "V1 " + _body()
    out = f.redact_message(f"deploy failed with {value}")
    assert _body() not in out and MARK in out


@pytest.mark.parametrize(
    "template",
    [
        "Authorization: Bearer {v}",
        "authorization: bearer {v}",
        "Authorization: Basic {v}",
        "Authorization: {v}",
        "Proxy-Authorization: Bearer {v}",
        '{{"Authorization": "Bearer {v}", "accept": "json"}}',
        "{{'authorization': 'Bearer {v}'}}",
        "x-api-key: {v}",
        '"X-Api-Key": "{v}"',
        "api-key: {v}",
    ],
)
def test_a_header_value_is_masked_and_its_name_kept(f, template):
    value = "t0Ken" * 5  # no known prefix: only the header form can catch it
    out = f.redact_message("sending " + template.format(v=value) + " to upstream")
    assert value not in out
    assert out == "sending " + template.format(v=MARK) + " to upstream"


def test_an_unknown_scheme_does_not_uncover_its_value(f):
    value = "t0Ken" * 5
    out = f.redact_message(f"Authorization: Custom {value} then more text")
    assert value not in out
    assert out == f"Authorization: {MARK} {MARK} then more text"


def test_a_scheme_word_alone_is_left(f):
    assert f.redact_message("Authorization: Bearer") == "Authorization: Bearer"


def test_a_bearer_value_is_masked_outside_a_header(f):
    value = "t0Ken" * 5
    out = f.redact_message(f"upstream echoed Bearer {value} in its error")
    assert out == f"upstream echoed Bearer {MARK} in its error"


@pytest.mark.parametrize(
    "line",
    [
        "bearer token missing from the request",
        "the bearer of this message",
        "priority: high",
        "status_code=200 path=/api/v1/todos",
        "event github_pat_at_rest_clear_failed user=abc",
        "task-" + "a1B2" * 8,
        "risk-" + "a1B2" * 8,
        "authorization failed for user 12",
    ],
)
def test_ordinary_lines_are_left_alone(f, line):
    assert f.redact_message(line) == line


def test_every_new_form_is_idempotent(f):
    lines = [
        "Authorization: Bearer " + "t0Ken" * 5,
        '{"authorization": "Bearer ' + "t0Ken" * 5 + '", "x": 1}',
        "x-api-key: " + _made_up("s", "k-", "ant-"),
        "got Bearer " + "t0Ken" * 5 + " back",
        "key " + _made_up("gh", "s_") + " refused",
    ]
    for line in lines:
        once = f.redact_message(line)
        assert f.redact_message(once) == once


def test_a_log_record_with_the_value_as_an_argument_is_masked(f):
    value = _made_up("s", "k-", "ant-")
    record = logging.LogRecord("t", logging.ERROR, __file__, 1, "call failed: %s", (value,), None)
    assert f.filter(record) is True
    assert value not in record.getMessage()
    assert MARK in record.getMessage()


def test_an_exception_text_carrying_a_header_is_masked(f):
    value = "t0Ken" * 5
    err = RuntimeError(f"401 for request with headers {{'Authorization': 'Bearer {value}'}}")
    record = logging.LogRecord("t", logging.ERROR, __file__, 1, "upstream error: %s", (err,), None)
    f.filter(record)
    assert value not in record.getMessage()


# --- never raises, never lets an unchecked line through (HOST) ----------------------


class _Boom:
    pattern = "boom"

    def sub(self, *args, **kwargs):
        raise RuntimeError("pattern failed")


@pytest.mark.parametrize("broken", ["_header_pattern", "_bearer_pattern", "_shape_patterns"])
def test_a_failing_step_replaces_the_whole_line_with_the_marker(f, broken):
    value = _made_up("s", "k-", "ant-")
    setattr(f, broken, (_Boom(),) if broken == "_shape_patterns" else _Boom())
    out = f.redact_message(f"call failed with {value}")
    assert out == URLRedactionFilter.UNCHECKED_LINE
    assert value not in out


def test_a_failing_step_still_writes_the_record(f):
    value = _made_up("s", "k-", "ant-")
    f._bearer_pattern = _Boom()
    record = logging.LogRecord("t", logging.ERROR, __file__, 1, "call failed: %s", (value,), None)
    assert f.filter(record) is True
    assert record.getMessage() == URLRedactionFilter.UNCHECKED_LINE


def test_a_failing_mask_function_is_also_caught(f, monkeypatch):
    monkeypatch.setattr(
        URLRedactionFilter, "_mask_header", lambda self, m: (_ for _ in ()).throw(ValueError("x"))
    )
    assert f.redact_message("Authorization: Bearer " + "t0Ken" * 5) == f.UNCHECKED_LINE


@pytest.mark.parametrize("broken", ["_redaction_pattern", "_query_only_pattern"])
def test_an_older_step_failing_writes_the_marker_not_the_line(f, broken):
    """The filter's own fallback (HOST): before, a record whose redaction failed was
    written as it came."""
    value = _made_up("s", "k-", "ant-")
    setattr(f, broken, _Boom())
    record = logging.LogRecord("t", logging.ERROR, __file__, 1, "call failed: %s", (value,), None)
    assert f.filter(record) is True
    assert record.getMessage() == URLRedactionFilter.UNCHECKED_LINE
    assert record.args is None


def test_a_failure_while_keeping_arguments_writes_the_marker(f, monkeypatch):
    value = _made_up("s", "k-", "ant-")

    def boom(self, record):
        raise RuntimeError("could not keep arguments")

    monkeypatch.setattr(URLRedactionFilter, "_keep_arguments_redacted", boom)
    record = logging.LogRecord("t", logging.ERROR, __file__, 1, "call failed: %s", (value,), None)
    assert f.filter(record) is True
    assert record.getMessage() == URLRedactionFilter.UNCHECKED_LINE


# --- one list, in two places ----------------------------------------------------------

SERVICES_COPY = ROOT / "services" / "infrastructure" / "logging" / "secret_shapes.py"
SCRIPTS_COPY = ROOT / "scripts" / "secret_shapes.py"


def test_the_two_copies_are_byte_equal():
    assert SERVICES_COPY.read_bytes() == SCRIPTS_COPY.read_bytes()


def test_the_filter_reads_the_services_copy():
    from services.infrastructure.logging import secret_shapes

    assert url_redaction._SHAPES is secret_shapes
    f = URLRedactionFilter()
    assert list(f._shape_patterns) == [secret_shapes.PREFIXED_KEY, secret_shapes.EXTRA_KEY]


def test_the_filter_module_reaches_nothing_under_scripts():
    source = (ROOT / "services" / "infrastructure" / "logging" / "url_redaction.py").read_text()
    assert "scripts" not in source


def test_the_guards_read_the_scripts_copy_and_nothing_under_services():
    for name in ("mailbox_bearer_lint.py", "staged_credential_scan.py"):
        source = (ROOT / "scripts" / name).read_text()
        assert "secret_shapes" in source, name
        assert "from services" not in source and "import services" not in source, name


@pytest.mark.parametrize("path", [SERVICES_COPY, SCRIPTS_COPY], ids=["services", "scripts"])
def test_the_shared_list_imports_only_the_standard_library(path):
    import ast

    names = set()
    for node in ast.walk(ast.parse(path.read_text())):
        if isinstance(node, ast.Import):
            names.update(a.name.split(".")[0] for a in node.names)
        elif isinstance(node, ast.ImportFrom):
            names.add((node.module or "").split(".")[0])
    assert names <= {"__future__", "re"}


def test_the_guards_and_the_filter_agree_on_what_a_name_is():
    """One rule for "this is a log event name, not a token", applied by both readers."""
    import sys

    sys.path.insert(0, str(ROOT / "scripts"))
    try:
        import staged_credential_scan as scan
    finally:
        sys.path.remove(str(ROOT / "scripts"))
    name = "github" + "_pat_" + "at_rest_clear_failed"
    token = _made_up("github", "_pat_")
    f = URLRedactionFilter()
    assert scan.find(f"event {name}") == [] and f.redact_message(f"event {name}") == f"event {name}"
    assert scan.find(f"value {token}") == [token]
    assert f.redact_message(f"value {token}") == f"value {MARK}"
