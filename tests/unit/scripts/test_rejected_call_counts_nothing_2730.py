"""Issue 2730: what a failed call is recorded as, and when a run stops.

HOST's ruling (mail 01MA9ZWZGF1BHYA19VFWG6F8GS), after a 108-call OpenAI run on
2026-12-20 sent 62 calls into "no credits" answers and counted each at its upper
estimate ($1.2896 for $0.00 of work):

1. A quota or billing answer (HTTP 402, or HTTP 429 ``insufficient_quota``) stops the
   run at once. A plain rate-limit 429 does not.
2. A call the provider answered with a 4xx error body counts nothing. An unknown
   outcome (timeout, dropped connection, 5xx, no body) keeps its upper estimate.
3. The run still writes one ledger row, even at $0.00.
4. A sender can mark each failed call ``rejected_no_charge`` or ``unknown_outcome``.

LAYER: ``LLMClient._openai_complete`` and ``_anthropic_complete`` under the key binder,
with a stand-in SDK client whose answers are scripted. Nothing is sent; every key is a
made-up string; the ledger is the folder's own temporary file.
"""

import asyncio
import json
import sys
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import MagicMock, patch

import pytest

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "scripts"))

import dev_key_binding as binder  # noqa: E402

from services.llm import request_key as rk  # noqa: E402
from services.llm import spend_cap as sc  # noqa: E402
from services.llm.clients import LLMClient  # noqa: E402
from services.llm.config import LLMModel  # noqa: E402

MODEL = "gpt-4o"  # $2.50 in, $10.00 out per million tokens
MEASURED = 1000 * 2.50 / 1e6 + 100 * 10.00 / 1e6  # one answered call below


class _StatusError(Exception):
    """Shaped like an SDK status error: ``status_code`` and a parsed ``body``."""

    def __init__(self, status_code, body):
        super().__init__(f"Error code: {status_code}")
        self.status_code = status_code
        self.body = body


# The body OpenAI sent on 2026-12-20, as the SDK hands it over (the inner error object).
QUOTA = _StatusError(
    429,
    {
        "message": "You have no credits remaining.",
        "type": "insufficient_quota",
        "param": None,
        "code": "insufficient_quota",
    },
)
RATE_LIMIT = _StatusError(
    429, {"message": "Rate limit reached", "type": "requests", "code": "rate_limit_exceeded"}
)
BAD_KEY = _StatusError(401, {"message": "Incorrect API key", "type": "invalid_request_error"})
BAD_REQUEST = _StatusError(400, {"message": "bad", "type": "invalid_request_error"})
PAYMENT = _StatusError(402, {"message": "payment required"})
SERVER = _StatusError(500, {"message": "server error"})
NO_BODY = _StatusError(400, None)
REQUEST_TIMEOUT = _StatusError(408, {"message": "timeout"})
OK = SimpleNamespace(
    choices=[SimpleNamespace(message=SimpleNamespace(content="ok"))],
    usage=SimpleNamespace(prompt_tokens=1000, completion_tokens=100, prompt_tokens_details=None),
)


def _sdk(script):
    """A stand-in for ``openai.OpenAI`` that answers from ``script``, in order."""
    answers = list(script)
    sent = []
    client = MagicMock()

    def create(**kw):
        sent.append(kw)
        answer = answers.pop(0)
        if isinstance(answer, BaseException):
            raise answer
        return answer

    client.chat.completions.create = create
    return MagicMock(return_value=client), sent


def _config():
    return {
        "model": SimpleNamespace(value=MODEL),
        "temperature": 0.3,
        "max_tokens": 300,
        "fallback_model": None,
    }


def _call():
    return asyncio.run(LLMClient.__new__(LLMClient)._openai_complete("p" * 40, _config()))


@pytest.fixture
def env(monkeypatch):
    monkeypatch.setenv("PIPER_CREDENTIAL_STORE", "db")
    monkeypatch.setenv("OPENAI_API_KEY", "fake-env-openai")
    monkeypatch.setenv("ANTHROPIC_API_KEY", "fake-env-anthropic")


def _rows(ledger):
    return [json.loads(line) for line in ledger.read_text().splitlines() if line.strip()]


UPPER = sc.upper_usd(MODEL, 40, 300)


# --- (a) the first quota answer sends exactly one call ------------------------------


def test_the_first_quota_answer_stops_the_run_after_exactly_one_call(env, own_spend_ledger, capsys):
    sdk, sent = _sdk([QUOTA, OK, OK])
    with pytest.raises(SystemExit) as exit_info:
        with binder.developer_keys_bound(providers=("openai",), max_usd=1.0, planned_calls=3):
            with patch("services.llm.clients.OpenAI", sdk):
                with pytest.raises(_StatusError):
                    _call()
                cap = sc.current_cap()
                assert cap.stopped_cause and "insufficient_quota" in cap.stopped_cause
                for _ in range(2):
                    with pytest.raises(sc.SpendRunStopped) as stopped:
                        _call()
                    assert "Nothing was sent" in str(stopped.value)
                assert (cap.counted_usd, cap.reserved_usd) == (0.0, 0.0)
                assert (cap.rejected_calls, cap.unmeasured_calls) == (1, 0)
    assert len(sent) == 1
    assert "the run was stopped" in str(exit_info.value)
    assert "insufficient_quota" in str(exit_info.value)
    out = capsys.readouterr().out
    assert "STOPPED: the provider answered HTTP 429 insufficient_quota" in out
    # (d) the run's one row is written, at $0.00.
    rows = _rows(own_spend_ledger)
    assert len(rows) == 1 and rows[0]["provider"] == "openai" and rows[0]["usd"] == 0.0


def test_the_run_stops_even_when_the_script_sends_nothing_after_the_quota_answer(env):
    sdk, sent = _sdk([QUOTA])
    with pytest.raises(SystemExit) as exit_info:
        with binder.developer_keys_bound(providers=("openai",), max_usd=1.0):
            with patch("services.llm.clients.OpenAI", sdk):
                with pytest.raises(_StatusError):
                    _call()
    assert len(sent) == 1 and "the run was stopped" in str(exit_info.value)


def test_a_402_stops_the_run_too(env):
    sdk, sent = _sdk([PAYMENT, OK])
    with pytest.raises(SystemExit):
        with binder.developer_keys_bound(providers=("openai",), max_usd=1.0):
            with patch("services.llm.clients.OpenAI", sdk):
                with pytest.raises(_StatusError):
                    _call()
                with pytest.raises(sc.SpendRunStopped):
                    _call()
    assert len(sent) == 1


# --- (b) a mixed run sums to counts plus the unknown outcome's estimate only ---------


def test_a_mixed_run_counts_measured_calls_and_the_timeouts_estimate_only(
    env, own_spend_ledger, capsys
):
    sdk, sent = _sdk([OK, BAD_KEY, TimeoutError("timed out"), RATE_LIMIT, BAD_REQUEST, OK])
    with binder.developer_keys_bound(providers=("openai",), max_usd=1.0, planned_calls=6):
        with patch("services.llm.clients.OpenAI", sdk):
            outcomes = []
            for _ in range(6):
                cap = sc.current_cap()
                marks = cap.marks()
                try:
                    _call()
                    outcomes.append("succeeded")
                except Exception:
                    outcomes.append(cap.outcome_since(marks))
            assert cap.stopped_cause is None  # a plain rate limit is not a stop
            assert cap.measured_usd == pytest.approx(2 * MEASURED)
            assert cap.estimated_usd == pytest.approx(UPPER)
            assert (cap.rejected_calls, cap.unmeasured_calls, cap.refused) == (3, 1, 0)
            assert cap.reserved_usd == 0.0
    assert len(sent) == 6
    assert outcomes == [
        "succeeded",
        "rejected_no_charge",
        "unknown_outcome",
        "rejected_no_charge",
        "rejected_no_charge",
        "succeeded",
    ]
    rows = _rows(own_spend_ledger)
    assert len(rows) == 1 and rows[0]["usd"] == pytest.approx(2 * MEASURED + UPPER, abs=1e-6)
    out = capsys.readouterr().out
    assert "3 more calls were answered with a 4xx error by the provider and count nothing" in out
    assert "1 more calls returned no token counts" in out


# --- (c) the cap still stops a run of unknown outcomes -------------------------------


def test_the_cap_still_stops_a_run_whose_calls_time_out(env, own_spend_ledger):
    sdk, sent = _sdk([TimeoutError("timed out")] * 5)
    cap_usd = 2.5 * UPPER  # room for two estimates, not three
    with pytest.raises(SystemExit) as exit_info:
        with binder.developer_keys_bound(providers=("openai",), max_usd=cap_usd):
            with patch("services.llm.clients.OpenAI", sdk):
                for _ in range(2):
                    with pytest.raises(TimeoutError):
                        _call()
                with pytest.raises(sc.SpendCapReached) as refused:
                    _call()
                assert not isinstance(refused.value, sc.SpendRunStopped)
    assert len(sent) == 2
    assert "stopped at its" in str(exit_info.value)
    assert _rows(own_spend_ledger)[0]["usd"] == pytest.approx(2 * UPPER, abs=1e-6)


@pytest.mark.parametrize("error", [SERVER, NO_BODY, REQUEST_TIMEOUT, ConnectionError("dropped")])
def test_an_unknown_outcome_keeps_its_upper_estimate(env, error):
    sdk, _ = _sdk([error])
    with binder.developer_keys_bound(providers=("openai",), max_usd=1.0):
        with patch("services.llm.clients.OpenAI", sdk):
            with pytest.raises(type(error)):
                _call()
            cap = sc.current_cap()
            assert cap.estimated_usd == pytest.approx(UPPER)
            assert (cap.rejected_calls, cap.unmeasured_calls) == (0, 1)
            assert cap.stopped_cause is None


# --- (d) a zero-spend run still writes its one row ----------------------------------


def test_a_run_of_rejected_calls_only_writes_one_row_at_zero_and_finishes(env, own_spend_ledger):
    sdk, sent = _sdk([BAD_REQUEST, BAD_REQUEST])
    with binder.developer_keys_bound(providers=("openai",), max_usd=1.0):
        with patch("services.llm.clients.OpenAI", sdk):
            for _ in range(2):
                with pytest.raises(_StatusError):
                    _call()
    assert len(sent) == 2
    rows = _rows(own_spend_ledger)
    assert len(rows) == 1 and rows[0]["usd"] == 0.0
    # The reader takes a zero amount: only a negative one is refused (not changed here).
    assert binder.recorded_provider_spend("openai") == (0.0, 0.0)


# --- the classifiers ----------------------------------------------------------------


@pytest.mark.parametrize(
    "error, rejected, stops",
    [
        (QUOTA, True, True),
        (PAYMENT, True, True),
        (RATE_LIMIT, True, False),
        (BAD_KEY, True, False),
        (BAD_REQUEST, True, False),
        (SERVER, False, False),
        (NO_BODY, False, False),
        (REQUEST_TIMEOUT, False, False),
        (TimeoutError(), False, False),
        (RuntimeError("x"), False, False),
        (None, False, False),
    ],
)
def test_the_two_classifiers(error, rejected, stops):
    assert sc.provider_rejected(error) is rejected
    assert (sc.quota_or_billing_cause(error) is not None) is stops


def test_a_quota_body_nested_under_error_is_read_as_well():
    nested = _StatusError(429, {"error": {"type": "insufficient_quota", "code": None}})
    assert sc.quota_or_billing_cause(nested)


def test_the_real_sdk_errors_carry_the_two_attributes_read():
    """The classifiers read ``status_code`` and ``body`` by name; pin that the SDKs'
    own status errors carry them, so an SDK rename fails here and not in a paid run."""
    import anthropic
    import httpx
    import openai

    request = httpx.Request("POST", "https://example.invalid/v1")
    body = {"message": "no credits", "type": "insufficient_quota", "code": "insufficient_quota"}
    quota = openai.RateLimitError(
        "no credits", response=httpx.Response(429, request=request), body=body
    )
    assert sc.provider_rejected(quota) and sc.quota_or_billing_cause(quota)
    denied = anthropic.AuthenticationError(
        "bad key", response=httpx.Response(401, request=request), body={"type": "error"}
    )
    assert sc.provider_rejected(denied) and sc.quota_or_billing_cause(denied) is None
    assert not sc.provider_rejected(openai.APITimeoutError(request=request))
    assert not sc.provider_rejected(anthropic.APIConnectionError(request=request))


# --- the Anthropic leg reads the error the same way ---------------------------------


def test_the_anthropic_leg_counts_nothing_for_a_rejected_key_and_stops_on_402(env, monkeypatch):
    answers = [BAD_KEY, PAYMENT]
    sent = []

    def create(**params):
        sent.append(params)
        raise answers.pop(0)

    client = SimpleNamespace(messages=SimpleNamespace(create=create))
    monkeypatch.setattr(rk, "anthropic_client_for_request", lambda: client)
    haiku = {"model": LLMModel.CLAUDE_HAIKU, "max_tokens": 1000, "temperature": 0.0}

    def call():
        return asyncio.run(LLMClient.__new__(LLMClient)._anthropic_complete("x" * 30, haiku))

    with pytest.raises(SystemExit):
        with binder.developer_keys_bound(providers=("anthropic",), max_usd=1.0):
            for _ in range(2):
                with pytest.raises(_StatusError):
                    call()
            cap = sc.current_cap()
            assert (cap.counted_usd, cap.rejected_calls) == (0.0, 2)
            with pytest.raises(sc.SpendRunStopped):
                call()
    assert len(sent) == 2


# --- what did NOT change ------------------------------------------------------------


def test_the_account_cap_still_counts_a_rejected_calls_estimate(monkeypatch):
    """The ruling is about a seat's RUN. A person's account count is Arch's ruling of
    2026-12-06 and is unchanged: only a model the provider refuses to the key counts
    nothing there."""
    adds = []

    class Store:
        async def current_period_key(self, account_id):
            return "2026-12-20"

        async def read(self, account_id, period_key):
            return sc.AccountCount(counted_usd=0.0, cap_usd=sc.ACCOUNT_DEFAULT_CAP_USD)

        async def add(self, account_id, period_key, measured, estimated, **kw):
            adds.append((round(measured, 6), round(estimated, 6)))

    monkeypatch.setattr(sc, "_account_store", lambda: Store())
    sc._account_reserved.clear()
    sc._account_unrecorded.clear()
    sdk, sent = _sdk([BAD_KEY])
    with rk.request_api_key(
        {"openai": "person-key"}, account_id="11111111-2222-3333-4444-555555555555"
    ):
        with patch("services.llm.clients.OpenAI", sdk):
            with pytest.raises(_StatusError):
                asyncio.run(LLMClient.__new__(LLMClient)._openai_complete("p" * 40, _config()))
    sc._account_reserved.clear()
    sc._account_unrecorded.clear()
    assert len(sent) == 1
    assert adds == [(0.0, round(UPPER, 6))]
