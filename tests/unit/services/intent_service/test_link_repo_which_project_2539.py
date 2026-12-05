"""Issue 2539: a repository named with no project gets an ARMED which-project question.

Web's served run on beta 0d82a686c6 and Lead's local run (2026-12-05): after the 2526
statement nothing listened, so the person's natural next turn, a bare project name, went
to the floor, which on OpenAI said GitHub must be connected, 2 of 3. That is false: linking
needs no GitHub connection. Arch reversed his statement ruling for this branch (mail
01M93VQXPC); the words are CXO's.

CXO's bar: the project's name after the question gets the bound ask; "no" links nothing; an
unrelated turn leaves nothing linked; no reply says GitHub isn't connected.

Also here: the alias ``link_github_repo`` (the legacy classifier's invented name for the
bare sentence on Anthropic) is link_repo's entry, and the corpus row that measures the
router's own miss.

LAYER: the handler called directly and whole turns through ``process_intent`` on the 2219
test service (the project and repository stores are the 2308 file's in-memory stand-ins; no
model, no database, no GitHub).
DENOMINATOR: the ask and its record; the answer found, not found, in another case; "no";
a bare "yes"; an unrelated command; a turn naming its own repository; another account;
the bound confirm then "yes" and then "no"; the alias; the corpus row.
"""

import inspect

import pytest

from services.domain.models import Intent
from services.intent_service import link_repo_ask
from services.intent_service.canonical_handlers import CanonicalHandlers
from services.intent_service.link_repo_ask import (
    CLARIFY_LINK_REPO_PROJECT_WORKFLOW,
    LINK_REPO_PROJECT_KIND,
    PROJECT_PENDING_FLAG,
    WHICH_PROJECT_QUESTION,
)
from services.shared_types import IntentCategory
from tests.unit.services.intent_service.test_floor_category_write_2219 import _USER, _service
from tests.unit.services.intent_service.test_link_repo_held_ask_2308 import (  # noqa: F401
    _CONFIRM,
    _LINKED,
    _PROJECT,
    _REPO,
    _linked,
    _pending,
    store,
)

_BARE = f"link {_REPO}"
_ASK = f"Which project should I link {_REPO} to? Say its name."


def _intent(message):
    return Intent(
        category=IntentCategory.PORTFOLIO,
        action="link_repo",
        confidence=1.0,
        original_message=message,
        context={"original_message": message},
    )


async def _ask(service, sid):
    return await CanonicalHandlers()._handle_link_repo(
        _intent(_BARE), sid, _USER, intent_service=service
    )


def test_the_question_is_cxos():
    assert WHICH_PROJECT_QUESTION == "Which project should I link {repo} to? Say its name."


@pytest.mark.asyncio
async def test_the_handler_asks_and_arms_with_the_repository_bound_as_typed(store):
    service = _service("execution", "link_repo")
    sid = "s-2539-ask"
    result = await _ask(service, sid)
    assert result["message"] == _ASK
    assert result["requires_clarification"] is True
    assert result["intent"]["context"][PROJECT_PENDING_FLAG] is True
    record = _pending(service, sid)
    assert record["question"] == _ASK
    assert record["workflow_type"] == CLARIFY_LINK_REPO_PROJECT_WORKFLOW
    assert record["pending_action"]["kind"] == LINK_REPO_PROJECT_KIND
    assert record["pending_action"]["repo_name"] == _REPO
    assert record["pending_action"]["user_id"] == _USER
    assert store["links"] == [] and store["repos"] == [] and store["looked_up"] == []


@pytest.mark.asyncio
async def test_the_projects_name_gets_the_bound_ask_and_yes_links_exactly_that(store):
    service = _service("execution", "link_repo")
    sid = "s-2539-exchange"
    await _ask(service, sid)
    confirm = await service.process_intent(message=_PROJECT, session_id=sid, user_id=_USER)
    assert confirm.message == _CONFIRM
    assert store["links"] == []  # nothing before "yes"
    done = await service.process_intent(message="yes", session_id=sid, user_id=_USER)
    assert done.message == _LINKED
    assert _linked(store) == [(_REPO, "proj-zz")]
    assert _pending(service, sid) is None


@pytest.mark.asyncio
async def test_the_name_then_no_links_nothing(store):
    service = _service("execution", "link_repo")
    sid = "s-2539-name-no"
    await _ask(service, sid)
    await service.process_intent(message=_PROJECT, session_id=sid, user_id=_USER)
    await service.process_intent(message="no", session_id=sid, user_id=_USER)
    assert store["links"] == [] and store["repos"] == []
    assert _pending(service, sid) is None


@pytest.mark.asyncio
async def test_no_to_the_question_links_nothing(store):
    service = _service("execution", "link_repo")
    sid = "s-2539-no"
    await _ask(service, sid)
    declined = await service.process_intent(message="no", session_id=sid, user_id=_USER)
    assert declined.message == f"Okay, I won't link {_REPO}. Nothing has been changed."
    assert store["links"] == [] and store["repos"] == []
    assert _pending(service, sid) is None


@pytest.mark.asyncio
async def test_a_name_that_is_not_a_project_gets_the_not_found_line(store):
    service = _service("execution", "link_repo")
    sid = "s-2539-missing"
    await _ask(service, sid)
    out = await service.process_intent(message="Harbor", session_id=sid, user_id=_USER)
    assert out.message.startswith("I couldn't find a project called 'Harbor'.")
    assert "GitHub" not in out.message
    assert store["links"] == [] and store["repos"] == []
    assert _pending(service, sid) is None  # a statement; nothing armed


@pytest.mark.asyncio
async def test_a_bare_yes_asks_again_for_the_same_repository(store):
    service = _service("execution", "link_repo")
    sid = "s-2539-yes"
    await _ask(service, sid)
    again = await service.process_intent(message="yes", session_id=sid, user_id=_USER)
    assert again.message == _ASK
    assert _pending(service, sid)["pending_action"]["repo_name"] == _REPO
    assert store["links"] == []


@pytest.mark.asyncio
async def test_a_turn_naming_its_own_repository_is_not_read_as_a_project_name(store):
    out = await link_repo_ask.handle_link_repo_project_turn(
        {
            "question": _ASK,
            "pending_action": {
                "kind": LINK_REPO_PROJECT_KIND,
                "user_id": _USER,
                "repo_name": _REPO,
            },
        },
        f"link other/thing to {_PROJECT}",
        "s-2539-new",
        _USER,
        intent_service=None,
    )
    assert out is None  # falls through; routes as its own request
    assert store["looked_up"] == []


def _record():
    return {
        "question": _ASK,
        "pending_action": {"kind": LINK_REPO_PROJECT_KIND, "user_id": _USER, "repo_name": _REPO},
    }


@pytest.mark.asyncio
async def test_a_long_or_claimed_turn_releases_the_question(store):
    for text in (
        "what is on my calendar tomorrow afternoon and the day after",  # longer than a name
        "hello",  # claimed by the pre-classifier
    ):
        out = await link_repo_ask.handle_link_repo_project_turn(
            _record(), text, "s-2539-release", _USER, intent_service=None
        )
        assert out is None, text
    assert store["links"] == [] and store["looked_up"] == []


@pytest.mark.asyncio
async def test_a_short_unrelated_turn_is_taken_as_a_name_and_links_nothing(store):
    """KNOWN LIMIT, pinned as it is and reported to Arch and CXO: a turn of six words or
    fewer that the pre-classifier does not claim is compared with project names. It finds
    none, so the reply is the not-found line and nothing is linked or armed. The code
    reads no meaning from the answer, so it cannot tell such a turn from a name."""
    out = await link_repo_ask.handle_link_repo_project_turn(
        _record(), "show my projects", "s-2539-short", _USER, intent_service=None
    )
    assert out["message"].startswith("I couldn't find a project called 'show my projects'.")
    assert out["requires_clarification"] is False
    assert store["links"] == [] and store["repos"] == []


@pytest.mark.asyncio
async def test_another_accounts_turn_is_refused_and_looks_nothing_up(store):
    out = await link_repo_ask.handle_link_repo_project_turn(
        {
            "question": _ASK,
            "pending_action": {
                "kind": LINK_REPO_PROJECT_KIND,
                "user_id": _USER,
                "repo_name": _REPO,
            },
        },
        _PROJECT,
        "s-2539-other",
        "someone-else",
        intent_service=None,
    )
    assert out["message"] == link_repo_ask.PRINCIPAL_MISMATCH_LINE
    assert out["intent_data"]["principal_mismatch"] is True
    assert store["looked_up"] == [] and store["links"] == []


@pytest.mark.asyncio
async def test_a_foreign_record_is_not_this_handlers(store):
    out = await link_repo_ask.handle_link_repo_project_turn(
        {"pending_action": {"kind": "something_else"}}, _PROJECT, "s", _USER, intent_service=None
    )
    assert out is None


def test_the_answer_is_compared_with_stored_names_and_nothing_is_parsed_from_it():
    src = inspect.getsource(link_repo_ask.handle_link_repo_project_turn)
    assert "find_link_project(answer, str(user_id))" in src
    for parse in ("re.search", "re.match", "re.compile", "re.sub", "re.findall"):
        assert parse not in src


def test_the_landing_is_registered_read_and_not_action_triggered():
    from services.intent_service.workflow_entries import EffectClass
    from tests.unit.services.intent_service.test_link_repo_held_ask_2308 import (
        get_action_workflows,
        get_registered_workflows,
    )

    entry = get_registered_workflows()[CLARIFY_LINK_REPO_PROJECT_WORKFLOW]
    assert entry.effect == EffectClass.READ
    assert CLARIFY_LINK_REPO_PROJECT_WORKFLOW not in get_action_workflows()


def test_the_seam_and_the_release_table_know_the_kind():
    from services.intent import intent_service

    src = inspect.getsource(intent_service)
    assert '_vi_payload.get("kind") == "link_repo_project_question"' in src
    assert '"link_repo_project_question": "link_repo_project_question_released"' in src
    assert "handle_link_repo_project_turn(" in src


def test_link_github_repo_is_link_repos_entry():
    from tests.unit.services.intent_service.test_link_repo_held_ask_2308 import (
        get_action_workflows,
    )

    wf = get_action_workflows()
    assert wf["link_github_repo"] is wf["link_repo"]


def test_the_corpus_row_measures_the_routers_miss():
    import pathlib

    import yaml

    corpus = yaml.safe_load(
        pathlib.Path("tests/fixtures/inversion_corpus_phase0.yaml").read_text()
    )["corpus"]
    rows = [r for r in corpus if r["phrase"] == "link pipermorgan/piper-test"]
    assert len(rows) == 1
    assert rows[0]["expected"] == "action:link_repo" and rows[0]["category"] == "PORTFOLIO"
