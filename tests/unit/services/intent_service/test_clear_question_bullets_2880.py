"""Issue 2880: the clear verb question bullets its titles above five.

Concept: a question that names a set stays readable as the set grows, and still names every row.

After issue 2878, ``clear all my to-dos`` with no stored clear preference named every
title in one sentence before its done-or-delete question. At twelve that buries the
question. CXO's ruling on the issue: above five titles they are bullets, as the
complete confirm's are, then the same question in the same words; five or fewer stay
in the sentence. Every row is still named (no "and N more"): the answer goes on to a
confirm over them.

Layer: the real ``IntentService.process_intent``. Replaced: the to-do service (a list
in memory), the classifier's result with the router's targets ``["all"]``, and the
stored clear preference (none). No model is called.

What this does not cover (Arch, mail 01MAYN62TGF574PND9RRX4HKQ6): the router does not
build targets ``["all"]`` on beta, so these tests reach the question by an input beta
never produces. The served road to it is the answer to the numbered pick (say
``clear all my to-dos``, then name the rows by number), which is how Web read it.

Issue 2885: the titles are a Markdown list (``- title``, blank lines around it) and the
question is its own paragraph, because the chat page renders Markdown and showed the
earlier bullet-glyph lines as one run-on paragraph.
"""

from unittest.mock import AsyncMock

import pytest

from services.intent_service.reminder_clear import variant_one_question
from tests.unit.services.intent_service.test_numbered_delete_always_asks_2675 import (  # noqa: F401
    _USER,
    _say,
    _session,
    _todo,
    service,
    todos,
)

THE_QUESTION = variant_one_question("clear", "todo")


@pytest.fixture(autouse=True)
def no_stored_preference(monkeypatch):
    monkeypatch.setenv("PIPER_INVERSION_LIVE_CATEGORIES", "complete_todo,delete_todo")
    monkeypatch.setattr(
        "services.intent_service.verified_inference.get_verified_inference",
        AsyncMock(return_value=None),
    )


async def _clear_all(monkeypatch, service, todos, titles):
    todos["todos"][:] = [_todo(t) for t in titles]
    out = await _say(
        monkeypatch,
        service,
        _session(),
        "clear all my to-dos",
        router_targets=["all"],
        action="clear_todos",
    )
    return out.message


def test_the_question_is_the_ratified_one():
    """The words after the list are not this change's: pinned so a bulleted lead is
    seen to be followed by the same question a sentence lead is."""
    assert THE_QUESTION.startswith("Before I touch these — when you say 'clear' on a to-do,")


@pytest.mark.asyncio
async def test_six_titles_are_bullets_then_the_same_question(monkeypatch, service, todos):
    """Fails before the change: one sentence, ``You want to clear 6 to-dos: "a one",
    "a two", …``."""
    titles = ["a one", "a two", "a three", "a four", "a five", "a six"]

    asked = await _clear_all(monkeypatch, service, todos, titles)

    assert asked == (
        "You want to clear 6 to-dos:\n\n"
        "- a one\n- a two\n- a three\n- a four\n- a five\n- a six\n\n" + THE_QUESTION
    )
    assert todos["completed"] == [] and todos["deleted"] == []


@pytest.mark.asyncio
async def test_five_titles_stay_in_the_sentence(monkeypatch, service, todos):
    titles = ["a one", "a two", "a three", "a four", "a five"]

    asked = await _clear_all(monkeypatch, service, todos, titles)

    assert asked == (
        'You want to clear 5 to-dos: "a one", "a two", "a three", "a four" and "a five". '
        + THE_QUESTION
    )


@pytest.mark.asyncio
async def test_thirty_titles_are_all_named(monkeypatch, service, todos):
    titles = [f"errand {n}" for n in range(1, 31)]

    asked = await _clear_all(monkeypatch, service, todos, titles)

    assert asked.startswith("You want to clear 30 to-dos:\n\n")
    assert [line[2:] for line in asked.splitlines() if line.startswith("- ")] == titles
    assert "more" not in asked
    assert asked.endswith(THE_QUESTION)


@pytest.mark.asyncio
async def test_the_same_title_twice_is_one_bullet_with_its_count(monkeypatch, service, todos):
    titles = ["a one", "a two", "a two", "a three", "a four", "a five", "a six"]

    asked = await _clear_all(monkeypatch, service, todos, titles)

    assert asked.startswith(
        "You want to clear 7 to-dos:\n\n- a one\n- a two (2 items)\n- a three\n"
    )
