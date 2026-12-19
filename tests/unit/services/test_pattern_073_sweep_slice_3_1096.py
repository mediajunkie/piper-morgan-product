"""
Tests for #1096 slice 3 Pattern-073 fixes — sweep of consciousness +
intent_service handler empty-state / future-promise copy.

Slice 3 (this file) covers:
- (removed 2026-12-19, issue 2719) format_patterns_learned_conscious: its three
  source tests went with learning_consciousness.py, deleted once 2580 group D
  cut 1 removed its only caller
- handle_next_todo empty state: "nothing pending" → "no active todos"
  to bound the claim to what was queried
"""

import inspect
from pathlib import Path

import pytest


@pytest.fixture
def todo_handlers_source() -> str:
    return Path("services/intent_service/todo_handlers.py").read_text()


# handle_next_todo empty-state --------------------------------------------


def test_next_todo_empty_state_does_not_assert_nothing_pending(
    todo_handlers_source: str,
) -> None:
    """Pattern-073: 'nothing pending' is a categorical claim that exceeds
    the bounded knowledge 'list_todos returned 0 active todos'. Check that
    the phrase does not appear inside a triple-quoted or regular string
    literal that gets returned to the user (the explanatory comment may
    legitimately reference the old phrase to document the discipline)."""
    src = todo_handlers_source
    start = src.find("async def handle_next_todo")
    end = src.find("async def handle_complete_todo(")
    assert start >= 0 and end > start
    block = src[start:end]
    # The phrase must not appear inside a quoted return-string literal
    # (i.e., after `return (` or `return "` patterns within the block).
    # Simple heuristic: check that "nothing pending!" with the bang doesn't appear
    # (the old copy had that exclamation; comments don't).
    assert "nothing pending!" not in block, (
        "Pattern-073 violation: 'nothing pending!' phrasing must be removed " "from rendered output"
    )


def test_next_todo_empty_state_uses_bounded_observation(
    todo_handlers_source: str,
) -> None:
    """The replacement copy describes 'active todos' (what was queried) and
    'there are none' (the bounded observation)."""
    src = todo_handlers_source
    start = src.find("async def handle_next_todo")
    end = src.find("async def handle_complete_todo(")
    block = src[start:end]
    assert "active todos" in block
    assert "there are none" in block


def test_next_todo_empty_state_documents_discipline(
    todo_handlers_source: str,
) -> None:
    """The change includes a comment citing #1096 + Pattern-073."""
    src = todo_handlers_source
    start = src.find("async def handle_next_todo")
    end = src.find("async def handle_complete_todo(")
    block = src[start:end]
    assert "#1096 slice 3" in block
    assert "Pattern-073" in block
