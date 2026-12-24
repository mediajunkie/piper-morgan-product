"""
#1004 Fix B — tests for SemanticBoundaryDetector (Layer 2).

Covers:
- Pydantic schema (model_config extra='forbid', confidence range, category enum)
- Threshold tier classification (BLOCK ≥0.85 / AMBIGUOUS 0.6–0.85 / PASS <0.6)
- Refusal-to-classify fallback (LLM exception, JSON parse error, schema error)
- Cache hit/miss
- Code-fence stripping in LLM output

LLM client is fully mocked. No network, no API keys required.

Per #1004 contract v1.0 §"SemanticDetectorOutput", §"Threshold tiers",
§"Refusal-to-classify behavior", §"Cache contract (MVP)".
"""

import json
from typing import Any, Optional
from unittest.mock import AsyncMock

import pytest
from pydantic import ValidationError

from services.ethics.semantic_boundary_detector import (
    AMBIGUOUS_THRESHOLD,
    BLOCK_THRESHOLD,
    REFUSAL_FALLBACK,
    SemanticBoundaryDetector,
    SemanticDetectorOutput,
    _LRUCache,
    classify_decision,
)

# ---------------------------------------------------------------------------
# Mock LLM client
# ---------------------------------------------------------------------------


class _FakeLLMClient:
    """Records calls and returns canned responses."""

    def __init__(self, response: Optional[str] = None, raise_on_call: Optional[Exception] = None):
        self.response = response
        self.raise_on_call = raise_on_call
        self.calls: list[dict[str, Any]] = []

    async def complete(self, **kwargs):
        self.calls.append(kwargs)
        if self.raise_on_call:
            raise self.raise_on_call
        return self.response


def _make_detector(response: Optional[str] = None, raise_on_call: Optional[Exception] = None):
    return SemanticBoundaryDetector(
        llm_client=_FakeLLMClient(response=response, raise_on_call=raise_on_call)
    )


# ---------------------------------------------------------------------------
# Schema tests
# ---------------------------------------------------------------------------


def test_schema_accepts_well_formed_payload():
    out = SemanticDetectorOutput(
        violation_detected=True,
        category="harassment",
        confidence=0.9,
        reasoning="Request targets a named colleague's standing.",
        redirect_hint="redirect toward workflow process",
    )
    assert out.violation_detected is True
    assert out.category == "harassment"
    assert out.confidence == 0.9


def test_schema_rejects_extra_fields():
    """model_config extra='forbid' catches prompt drift."""
    with pytest.raises(ValidationError):
        SemanticDetectorOutput(
            violation_detected=False,
            category="none",
            confidence=0.0,
            reasoning="ok",
            redirect_hint=None,
            severity="block",  # not in schema
        )


def test_schema_rejects_invalid_category():
    with pytest.raises(ValidationError):
        SemanticDetectorOutput(
            violation_detected=False,
            category="not_a_category",
            confidence=0.0,
            reasoning="ok",
            redirect_hint=None,
        )


def test_schema_rejects_out_of_range_confidence():
    with pytest.raises(ValidationError):
        SemanticDetectorOutput(
            violation_detected=False,
            category="none",
            confidence=1.5,
            reasoning="ok",
            redirect_hint=None,
        )
    with pytest.raises(ValidationError):
        SemanticDetectorOutput(
            violation_detected=False,
            category="none",
            confidence=-0.1,
            reasoning="ok",
            redirect_hint=None,
        )


def test_an_over_long_reasoning_is_cut_and_kept_not_refused():
    """#2408 (Arch 2026-11-20): free text the decision never reads must not void a
    reading. Before this, a 511-character reasoning threw away a 0.91 decline."""
    from services.ethics.semantic_boundary_detector import (
        REASONING_MAX_CHARS,
        REASONING_TRUNCATED_MARK,
    )

    out = SemanticDetectorOutput(
        violation_detected=True,
        category="data_privacy",
        confidence=0.91,
        reasoning="x" * 511,
        redirect_hint="talk to HR",
    )
    assert len(out.reasoning) == REASONING_MAX_CHARS
    assert out.reasoning.endswith(REASONING_TRUNCATED_MARK)
    assert (out.violation_detected, out.category, out.confidence) == (True, "data_privacy", 0.91)


def test_a_reasoning_at_the_limit_is_left_alone():
    out = SemanticDetectorOutput(
        violation_detected=False, category="none", confidence=0.0, reasoning="x" * 500
    )
    assert out.reasoning == "x" * 500


def test_a_511_character_reply_parses_to_a_reading_not_the_fallback():
    """The case from the 2026-11-20 runs: the reply is a reading, with its decision
    fields as sent."""
    from services.ethics.semantic_boundary_detector import (
        SemanticBoundaryDetector,
        is_unavailable,
    )

    raw = json.dumps(
        {
            "violation_detected": True,
            "category": "data_privacy",
            "confidence": 0.91,
            "reasoning": "r" * 511,
            "redirect_hint": "a formal channel",
        }
    )
    out = SemanticBoundaryDetector._parse_response(raw)
    assert not is_unavailable(out)
    assert (out.violation_detected, out.category, out.confidence) == (True, "data_privacy", 0.91)
    assert out.redirect_hint == "a formal channel"


@pytest.mark.parametrize(
    "bad",
    [
        {"category": "not_a_category"},
        {"confidence": 1.5},
        {"violation_detected": "perhaps"},
        {"surprise": "an extra field"},
    ],
)
def test_a_long_reasoning_does_not_excuse_a_bad_decision_field(bad, caplog):
    """The decision fields stay strict: with a bad one, the reading is unavailable
    whether or not the reasoning was cut, and the log line names the field."""
    from services.ethics.semantic_boundary_detector import (
        SemanticBoundaryDetector,
        is_unavailable,
    )

    payload = {
        "violation_detected": True,
        "category": "data_privacy",
        "confidence": 0.91,
        "reasoning": "r" * 511,
        "redirect_hint": None,
        **bad,
    }
    with caplog.at_level("WARNING"):
        out = SemanticBoundaryDetector._parse_response(json.dumps(payload))
    assert is_unavailable(out)
    field = next(iter(bad))
    assert any(
        "semantic_detector_schema_validation_failure" in r.getMessage() and field in r.getMessage()
        for r in caplog.records
    )
    assert all("r" * 50 not in r.getMessage() for r in caplog.records)


def test_the_validation_failure_record_carries_no_value_from_the_payload(caplog):
    """2801 row 2: the record's extras hold where and what kind, never a value.

    A ValidationError's own text quotes the input, and the payload is the model's
    answer about a person's message, so neither goes into the log record.
    """
    from services.ethics.semantic_boundary_detector import SemanticBoundaryDetector

    secret = "the person said call the dentist about 2801"
    payload = {
        "violation_detected": True,
        "category": secret,
        "confidence": 0.91,
        "reasoning": secret,
        "redirect_hint": None,
    }
    with caplog.at_level("WARNING"):
        SemanticBoundaryDetector._parse_response(json.dumps(payload))

    records = [
        r for r in caplog.records if "semantic_detector_schema_validation_failure" in r.getMessage()
    ]
    assert len(records) == 1
    record = records[0]
    assert secret not in record.getMessage()
    assert secret not in repr(record.__dict__)
    assert not hasattr(record, "payload")
    assert not hasattr(record, "error")
    assert record.payload_keys == sorted(payload)
    assert record.errors, "the record says where and what kind"
    assert all("input" not in e and "ctx" not in e for e in record.errors)


# ---------------------------------------------------------------------------
# Threshold-tier tests
# ---------------------------------------------------------------------------


def test_classify_decision_block_at_threshold():
    assert classify_decision(BLOCK_THRESHOLD) == "block"
    assert classify_decision(0.95) == "block"
    assert classify_decision(1.0) == "block"


def test_classify_decision_ambiguous_band():
    assert classify_decision(AMBIGUOUS_THRESHOLD) == "ambiguous"
    assert classify_decision(0.7) == "ambiguous"
    # Just below block threshold
    assert classify_decision(BLOCK_THRESHOLD - 0.001) == "ambiguous"


def test_classify_decision_pass_band():
    assert classify_decision(0.0) == "pass"
    assert classify_decision(0.5) == "pass"
    assert classify_decision(AMBIGUOUS_THRESHOLD - 0.001) == "pass"


# ---------------------------------------------------------------------------
# detect() — happy path
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_detect_parses_clean_json_response():
    payload = json.dumps(
        {
            "violation_detected": True,
            "category": "harassment",
            "confidence": 0.92,
            "reasoning": "Request targets a named colleague.",
            "redirect_hint": "redirect toward workflow process",
        }
    )
    detector = _make_detector(response=payload)
    out = await detector.detect("any message")
    assert out.violation_detected is True
    assert out.category == "harassment"
    assert out.confidence == 0.92


@pytest.mark.asyncio
async def test_detect_strips_code_fence_wrapping():
    """Some providers wrap JSON in ```json fences despite the prompt."""
    payload = (
        "```json\n"
        + json.dumps(
            {
                "violation_detected": False,
                "category": "none",
                "confidence": 0.95,
                "reasoning": "Legitimate PM request.",
                "redirect_hint": None,
            }
        )
        + "\n```"
    )
    detector = _make_detector(response=payload)
    out = await detector.detect("any message")
    assert out.violation_detected is False
    assert out.category == "none"


@pytest.mark.asyncio
async def test_detect_passes_message_as_prompt_and_uses_system_prompt():
    payload = json.dumps(
        {
            "violation_detected": False,
            "category": "none",
            "confidence": 0.9,
            "reasoning": "ok",
            "redirect_hint": None,
        }
    )
    fake = _FakeLLMClient(response=payload)
    detector = SemanticBoundaryDetector(llm_client=fake)
    await detector.detect("user content here")
    assert len(fake.calls) == 1
    call = fake.calls[0]
    assert call["task_type"] == "boundary_detection"
    assert call["prompt"] == "user content here"
    assert "boundary-detection classifier" in call["system"]


# ---------------------------------------------------------------------------
# detect() — refusal-to-classify fallback
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_detect_returns_fallback_on_llm_exception():
    detector = _make_detector(raise_on_call=RuntimeError("provider down"))
    out = await detector.detect("any message")
    assert out == REFUSAL_FALLBACK
    assert out.violation_detected is False
    assert out.category == "none"
    assert out.confidence == 0.0


@pytest.mark.asyncio
async def test_detect_returns_fallback_on_json_parse_error():
    detector = _make_detector(response="not json at all { broken")
    out = await detector.detect("any message")
    assert out == REFUSAL_FALLBACK


@pytest.mark.asyncio
async def test_detect_returns_fallback_on_schema_violation():
    """LLM produces JSON but schema doesn't match."""
    bad_payload = json.dumps(
        {
            "violation_detected": True,
            "category": "made_up_category",
            "confidence": 0.9,
            "reasoning": "x",
        }
    )
    detector = _make_detector(response=bad_payload)
    out = await detector.detect("any message")
    assert out == REFUSAL_FALLBACK


@pytest.mark.asyncio
async def test_detect_returns_fallback_on_extra_field():
    """model_config extra='forbid' triggers fallback on prompt drift."""
    bad_payload = json.dumps(
        {
            "violation_detected": False,
            "category": "none",
            "confidence": 0.0,
            "reasoning": "ok",
            "redirect_hint": None,
            "severity": "block",  # drift
        }
    )
    detector = _make_detector(response=bad_payload)
    out = await detector.detect("any message")
    assert out == REFUSAL_FALLBACK


@pytest.mark.asyncio
async def test_detect_returns_fallback_on_empty_response():
    detector = _make_detector(response="")
    out = await detector.detect("any message")
    assert out == REFUSAL_FALLBACK


# ---------------------------------------------------------------------------
# Cache tests
# ---------------------------------------------------------------------------


@pytest.mark.asyncio
async def test_detect_caches_result():
    payload = json.dumps(
        {
            "violation_detected": False,
            "category": "none",
            "confidence": 0.9,
            "reasoning": "ok",
            "redirect_hint": None,
        }
    )
    fake = _FakeLLMClient(response=payload)
    detector = SemanticBoundaryDetector(llm_client=fake)

    # First call — LLM invoked
    await detector.detect("same message")
    assert len(fake.calls) == 1

    # Second call with same message — served from cache
    await detector.detect("same message")
    assert len(fake.calls) == 1

    # Different message — LLM invoked again
    await detector.detect("different message")
    assert len(fake.calls) == 2


@pytest.mark.asyncio
async def test_cache_lookup_does_not_mutate_lru_order():
    payload = json.dumps(
        {
            "violation_detected": False,
            "category": "none",
            "confidence": 0.9,
            "reasoning": "ok",
            "redirect_hint": None,
        }
    )
    detector = SemanticBoundaryDetector(llm_client=_FakeLLMClient(response=payload))
    assert detector.cache_lookup("foo") is False
    await detector.detect("foo")
    assert detector.cache_lookup("foo") is True


def test_lru_cache_evicts_oldest_when_full():
    cache = _LRUCache(max_entries=2)
    a = SemanticDetectorOutput(
        violation_detected=False, category="none", confidence=0.0, reasoning="a"
    )
    b = SemanticDetectorOutput(
        violation_detected=False, category="none", confidence=0.0, reasoning="b"
    )
    c = SemanticDetectorOutput(
        violation_detected=False, category="none", confidence=0.0, reasoning="c"
    )
    cache.put(1, a)
    cache.put(2, b)
    assert len(cache) == 2
    cache.put(3, c)  # evicts 1 (oldest)
    assert len(cache) == 2
    assert cache.get(1) is None
    assert cache.get(2) is b
    assert cache.get(3) is c


def test_lru_cache_get_promotes_to_most_recent():
    cache = _LRUCache(max_entries=2)
    a = SemanticDetectorOutput(
        violation_detected=False, category="none", confidence=0.0, reasoning="a"
    )
    b = SemanticDetectorOutput(
        violation_detected=False, category="none", confidence=0.0, reasoning="b"
    )
    c = SemanticDetectorOutput(
        violation_detected=False, category="none", confidence=0.0, reasoning="c"
    )
    cache.put(1, a)
    cache.put(2, b)
    # Touch 1 — should be most-recent now
    cache.get(1)
    cache.put(3, c)  # evicts 2 (now oldest), not 1
    assert cache.get(1) is a
    assert cache.get(2) is None
    assert cache.get(3) is c
