"""Issue 2526: an imperative link with no repository asks CXO's question, ARMED.

Measured locally 2026-12-05 on both providers with link_repo live: "link a repo to
Launch" got the handler's own older line ("Which repository would you like to link?
Please provide the repository name in owner/repo format …") with no carrier. The answer
on the next turn linked nothing, 4 of 4; one reply then said GitHub had to be connected
first. Cause: an explicit imperative proceeds past the consent ask (1510), so the armed
question in ``link_repo_write_ask`` (issue 2308) never ran, and the handler's
missing-repository branch asked a question nobody was listening for.

Now that branch does what the write ask does, through the same module
(``link_repo_ask``): project found, CXO's question armed on its own carrier; a named
project that doesn't exist, the not-found line; no project named, or nowhere to arm, the
not-sure statement (a question that cannot be armed is not asked).

LAYER: the handler called directly with the storage seam replaced, and the REAL
``process_intent`` for the whole exchange (the 2308 file's harness and fixture).
DENOMINATOR: the four outcomes of the branch; the answer, yes, no and an unrelated turn
after the armed question; the both-named imperative unchanged; the old line gone.
"""

import inspect

import pytest

from services.domain.models import Intent
from services.intent_service.canonical_handlers import CanonicalHandlers
from services.intent_service.link_repo_ask import (
    LINK_REPO_REPOSITORY_KIND,
    REPOSITORY_PENDING_FLAG,
)
from services.intent_service.write_confirm_words import NOT_SURE_STATEMENT
from services.shared_types import IntentCategory
from tests.unit.services.intent_service.test_floor_category_write_2219 import _USER, _service
from tests.unit.services.intent_service.test_link_repo_held_ask_2308 import (  # noqa: F401
    _CONFIRM,
    _LINKED,
    _PROJECT,
    _REPO,
    _WHICH,
    _linked,
    _pending,
    store,
)

_IMPERATIVE = f"link a repo to {_PROJECT}"
_OLD_LINE = "Which repository would you like to link?"


def _intent(message):
    return Intent(
        category=IntentCategory.PORTFOLIO,
        action="link_repo",
        confidence=1.0,
        original_message=message,
        context={"original_message": message},
    )


@pytest.mark.asyncio
async def test_the_handler_asks_cxos_question_and_arms_it(store):
    service = _service("execution", "link_repo")
    sid = "s-2526-handler"
    result = await CanonicalHandlers()._handle_link_repo(
        _intent(_IMPERATIVE), sid, _USER, intent_service=service
    )
    assert result["message"] == _WHICH
    assert result["requires_clarification"] is True
    assert result["intent"]["context"][REPOSITORY_PENDING_FLAG] is True
    record = _pending(service, sid)
    assert record["question"] == _WHICH
    assert record["pending_action"]["kind"] == LINK_REPO_REPOSITORY_KIND
    assert record["pending_action"]["project_id"] == "proj-zz"
    assert record["pending_action"]["user_id"] == _USER
    assert store["links"] == [] and store["repos"] == []


@pytest.mark.asyncio
async def test_with_nowhere_to_arm_it_the_question_is_not_asked(store):
    """No offer service in hand (or no session): the not-sure statement, not a question."""
    for service, sid in ((None, "s-2526-none"), (_service("execution", "link_repo"), "")):
        result = await CanonicalHandlers()._handle_link_repo(
            _intent(_IMPERATIVE), sid, _USER, intent_service=service
        )
        assert result["message"] == NOT_SURE_STATEMENT
        assert result["requires_clarification"] is False
        assert "?" not in result["message"]
    assert store["links"] == []


@pytest.mark.asyncio
async def test_a_project_that_does_not_exist_gets_the_not_found_line(store):
    service = _service("execution", "link_repo")
    sid = "s-2526-missing"
    result = await CanonicalHandlers()._handle_link_repo(
        _intent("link a repo to Harbor"), sid, _USER, intent_service=service
    )
    assert result["message"].startswith("I couldn't find a project called 'harbor'.")
    assert result["requires_clarification"] is False
    assert _pending(service, sid) is None
    assert store["links"] == []


@pytest.mark.asyncio
async def test_neither_named_is_the_not_sure_statement(store):
    service = _service("execution", "link_repo")
    sid = "s-2526-neither"
    result = await CanonicalHandlers()._handle_link_repo(
        _intent("link it"), sid, _USER, intent_service=service
    )
    assert result["message"] == NOT_SURE_STATEMENT
    assert _pending(service, sid) is None
    assert store["looked_up"] == []


@pytest.mark.asyncio
async def test_the_whole_exchange_the_answer_then_yes_links_exactly_that(store):
    service = _service("execution", "link_repo")
    sid = "s-2526-exchange"
    asked = await service.process_intent(message=_IMPERATIVE, session_id=sid, user_id=_USER)
    assert asked.message == _WHICH
    assert _pending(service, sid)["pending_action"]["kind"] == LINK_REPO_REPOSITORY_KIND
    confirm = await service.process_intent(message=_REPO, session_id=sid, user_id=_USER)
    assert confirm.message == _CONFIRM
    assert store["links"] == []  # nothing before "yes"
    done = await service.process_intent(message="yes", session_id=sid, user_id=_USER)
    assert done.message == _LINKED
    assert _linked(store) == [(_REPO, "proj-zz")]
    assert _pending(service, sid) is None


@pytest.mark.asyncio
async def test_no_to_the_question_links_nothing(store):
    service = _service("execution", "link_repo")
    sid = "s-2526-no"
    await service.process_intent(message=_IMPERATIVE, session_id=sid, user_id=_USER)
    declined = await service.process_intent(message="no", session_id=sid, user_id=_USER)
    assert declined.message == (
        f"Okay, I won't link a repository to {_PROJECT}. Nothing has been changed."
    )
    assert store["links"] == [] and store["repos"] == []
    assert _pending(service, sid) is None


@pytest.mark.asyncio
async def test_the_answer_then_no_links_nothing(store):
    service = _service("execution", "link_repo")
    sid = "s-2526-answer-no"
    await service.process_intent(message=_IMPERATIVE, session_id=sid, user_id=_USER)
    await service.process_intent(message=_REPO, session_id=sid, user_id=_USER)
    await service.process_intent(message="no", session_id=sid, user_id=_USER)
    assert store["links"] == []
    assert _pending(service, sid) is None


@pytest.mark.asyncio
async def test_both_named_still_links_at_once_with_no_question(store):
    """1510: the imperative is the consent. Unchanged by this fix."""
    service = _service("execution", "link_repo")
    sid = "s-2526-both"
    result = await CanonicalHandlers()._handle_link_repo(
        _intent(f"link {_REPO} to {_PROJECT}"), sid, _USER, intent_service=service
    )
    assert result["message"] == _LINKED
    assert _linked(store) == [(_REPO, "proj-zz")]
    assert _pending(service, sid) is None


def test_the_unarmed_line_is_gone_and_the_rail_passes_the_offer_service():
    from services.intent_service import workflow_entries

    handler = inspect.getsource(CanonicalHandlers._handle_link_repo)
    code = "\n".join(l for l in handler.splitlines() if not l.strip().startswith("#"))
    assert _OLD_LINE not in code
    assert "arm_which_repository(" in handler
    rail = inspect.getsource(workflow_entries.run_link_repo_workflow)
    assert "intent_service=intent_service" in rail
