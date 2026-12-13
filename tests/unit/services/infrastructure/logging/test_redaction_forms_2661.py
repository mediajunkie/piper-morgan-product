"""Issue 2661: further forms for the log redaction filter (HOST, follow-up to 2640).

Every made-up value here is built from pieces at run time, so this file holds no
token-shaped string.
"""

import logging

import pytest

from services.infrastructure.logging.url_redaction import URLRedactionFilter

MARK = "[REDACTED]"


def _value(seed: str = "Qz", n: int = 6) -> str:
    return "".join((seed, "7", "mN", "4") * n)


@pytest.fixture
def redact():
    return URLRedactionFilter().redact_message


@pytest.mark.parametrize("name", ["X-Auth-Token", "x-access-token", "X-ACCESS-TOKEN"])
@pytest.mark.parametrize("shape", ["{name}: {v}", '"{name}": "{v}"', "'{name}': '{v}'"])
def test_a_session_token_header_loses_its_value(redact, name, shape):
    v = _value()
    out = redact("request headers " + shape.format(name=name, v=v) + " end")
    assert v not in out
    assert name in out and MARK in out


@pytest.mark.parametrize("name", ["Cookie", "cookie", "Set-Cookie", "SET-COOKIE"])
def test_every_pair_in_a_cookie_line_loses_its_value(redact, name):
    a, b, c = _value("Aa"), _value("Bb", 2), _value("Cc", 1)
    out = redact(f"{name}: session={a}; csrf={b}; theme={c}")
    for v in (a, b, c):
        assert v not in out
    assert out == f"{name}: session={MARK}; csrf={MARK}; theme={MARK}"


def test_a_set_cookie_line_keeps_its_flags_and_masks_each_value(redact):
    v = _value()
    out = redact(f"Set-Cookie: sid={v}; Path=/; HttpOnly; Secure; SameSite=Lax")
    assert v not in out
    assert out.startswith(f"Set-Cookie: sid={MARK};")
    assert "HttpOnly" in out and "Secure" in out


@pytest.mark.parametrize("quote", ['"', "'"])
def test_a_cookie_in_a_quoted_pair_stops_at_the_closing_quote(redact, quote):
    a, b = _value("Aa"), _value("Bb")
    q = quote
    out = redact(f"{{{q}cookie{q}: {q}sid={a}; t={b}{q}, {q}method{q}: {q}GET{q}}}")
    assert a not in out and b not in out
    assert out == f"{{{q}cookie{q}: {q}sid={MARK}; t={MARK}{q}, {q}method{q}: {q}GET{q}}}"


@pytest.mark.parametrize("name", ["Cookie", "Set-Cookie"])
def test_a_quoted_value_in_a_plain_header_is_masked(redact, name):
    """Arch, 2026-12-12: a cookie value may be wrapped in double quotes; the plain
    header form must not stop at them."""
    v = _value()
    out = redact(f'{name}: sid="{v}"')
    assert v not in out
    assert out == f"{name}: sid={MARK}"


def test_a_quoted_value_after_an_earlier_pair_is_masked(redact):
    a, b, c = _value("Aa"), _value("Bb"), _value("Cc")
    out = redact(f'Cookie: first={a}; sid="{b}"; last={c}')
    for v in (a, b, c):
        assert v not in out
    assert out == f"Cookie: first={MARK}; sid={MARK}; last={MARK}"


def test_a_quoted_value_holding_spaces_and_separators_is_masked_whole(redact):
    a, b = _value("Aa", 2), _value("Bb", 2)
    out = redact(f'Set-Cookie: sid="{a}; {b} x"; Path=/')
    assert a not in out and b not in out
    assert out == f"Set-Cookie: sid={MARK}; Path={MARK}"


def test_an_unclosed_quote_does_not_uncover_the_value(redact):
    v = _value()
    out = redact(f'Cookie: sid="{v}')
    assert v not in out


def test_escaped_quotes_inside_a_json_pair_do_not_end_the_value(redact):
    a, b = _value("Aa"), _value("Bb")
    line = '{"cookie": "sid=\\"' + a + '\\"; t=' + b + '", "method": "GET"}'
    out = redact(line)
    assert a not in out and b not in out
    assert out.endswith('", "method": "GET"}')


def test_a_dict_form_with_double_quotes_inside_is_masked_to_its_own_quote(redact):
    a, b = _value("Aa"), _value("Bb")
    out = redact("{'Cookie': 'sid=\"" + a + '"; t=' + b + "', 'method': 'GET'}")
    assert a not in out and b not in out
    assert out == "{'Cookie': 'sid=" + MARK + "; t=" + MARK + "', 'method': 'GET'}"


@pytest.mark.parametrize("n", [1, 6])
def test_a_bare_cookie_value_is_masked_whatever_its_length(redact, n):
    """HOST, 2026-12-12: a short bare value can be a session token."""
    v = _value(n=n)
    assert redact(f"Cookie: {v}") == f"Cookie: {MARK}"
    assert redact(f"Set-Cookie: {v}; Secure") == f"Set-Cookie: {MARK}; Secure"


def test_a_bare_value_beside_pairs_is_masked_too(redact):
    a, b = _value("Aa", 1), _value("Bb", 1)
    assert redact(f"Cookie: {a}; sid={b}") == f"Cookie: {MARK}; sid={MARK}"


def test_set_cookie_flags_are_kept(redact):
    v = _value()
    out = redact(f"Set-Cookie: sid={v}; HttpOnly; Secure; Partitioned")
    assert out == f"Set-Cookie: sid={MARK}; HttpOnly; Secure; Partitioned"


def test_prose_after_a_cookie_colon_is_masked_and_other_prose_is_not(redact):
    """HOST accepts over-masking the rare line that reads as a header."""
    assert redact("no cookie: the person must sign in again") == f"no cookie: {MARK}"
    for line in ("cookies: 3 set, 1 cleared", "the cookie was refused"):
        assert redact(line) == line


def test_text_after_a_cookie_on_the_same_line_errs_toward_masking(redact):
    v = _value()
    out = redact(f"Cookie: sid={v} status=200")
    assert v not in out
    assert out == f"Cookie: sid={MARK} status={MARK}"


def test_the_next_line_is_not_part_of_the_cookie(redact):
    v = _value()
    out = redact(f"Cookie: sid={v}\nstatus=200 ok")
    assert out == f"Cookie: sid={MARK}\nstatus=200 ok"


def test_the_cookie_rule_is_idempotent(redact):
    v = _value()
    once = redact(f"Set-Cookie: sid={v}; Path=/")
    assert redact(once) == once


def test_a_cookie_through_the_filter_with_arguments():
    v = _value()
    record = logging.LogRecord(
        "t", logging.INFO, __file__, 1, "sent %s", (f"Cookie: sid={v}",), None
    )
    assert URLRedactionFilter().filter(record) is True
    assert v not in record.getMessage()
    assert f"sid={MARK}" in record.getMessage()


def test_a_failure_in_the_cookie_rule_gives_the_marker_line(monkeypatch):
    f = URLRedactionFilter()

    def boom(_match):
        raise RuntimeError("x")

    monkeypatch.setattr(f, "_mask_cookie", boom)
    v = _value()
    assert f.redact_message(f"Cookie: sid={v}") == URLRedactionFilter.UNCHECKED_LINE
