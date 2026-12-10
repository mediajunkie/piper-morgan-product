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
The router call (the shared armed-turn consult) is replaced by a stand-in that returns the
outcome each test names; no test here says what a live model returns for any sentence.
DENOMINATOR: the ask and its record; the consult's three outcomes (BIND bare, BIND on
link_repo with a project arg found and not found, RELEASE, CONFIRM found and not found,
CONFIRM with args); what the consult is
asked; "no" and a bare "yes" (neither reaches the consult); a turn naming its own
repository; another account; no intent service; the bound confirm then "yes" and then
"no"; the alias; the corpus row.
"""

import inspect

import pytest

from services.domain.models import Intent
from services.intent_service import link_repo_ask
from services.intent_service.armed_turn_consult import (  # noqa: E402
    ArmedReplyDecision,
    ArmedReplyOutcome,
)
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


def _miss(name):
    """CXO's words for a first or second miss (mail 01M93YFZF8)."""
    return (
        f"I couldn't find a project called '{name}'. "
        f"Which project should I link {_REPO} to? Say its name."
    )


def _whole(name):
    return (
        f"I couldn't find a project called '{name}'. Check the name and try again, "
        "or say 'show my projects' to see your project list."
    )


_CONSULT = "services.intent_service.armed_turn_consult.classify_armed_reply"


@pytest.fixture
def consult(monkeypatch):
    """Stand in for the shared armed-turn consult (the router call). Each test says which
    of the three outcomes the router gave; ``calls`` records what the carrier asked."""
    state = {"decision": ArmedReplyDecision(outcome=ArmedReplyOutcome.BIND), "calls": []}

    async def _classify(text, user_id, **kwargs):
        state["calls"].append((text, user_id, kwargs))
        return state["decision"]

    monkeypatch.setattr(_CONSULT, _classify)
    return state


class _Offers:
    def __init__(self):
        self.records = {}

    def set_pending_offer(self, session_id, record, user_id=None):
        self.records[session_id] = record


class _Svc:
    def __init__(self):
        self.workflow_offer_service = _Offers()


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
async def test_the_projects_name_gets_the_bound_ask_and_yes_links_exactly_that(store, consult):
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
async def test_the_name_then_no_links_nothing(store, consult):
    service = _service("execution", "link_repo")
    sid = "s-2539-name-no"
    await _ask(service, sid)
    await service.process_intent(message=_PROJECT, session_id=sid, user_id=_USER)
    await service.process_intent(message="no", session_id=sid, user_id=_USER)
    assert store["links"] == [] and store["repos"] == []
    assert _pending(service, sid) is None


@pytest.mark.asyncio
async def test_no_to_the_question_links_nothing(store, consult):
    service = _service("execution", "link_repo")
    sid = "s-2539-no"
    await _ask(service, sid)
    declined = await service.process_intent(message="no", session_id=sid, user_id=_USER)
    assert declined.message == f"Okay, I won't link {_REPO}. Nothing has been changed."
    assert consult["calls"] == []  # a decline never reaches the router
    assert store["links"] == [] and store["repos"] == []
    assert _pending(service, sid) is None


@pytest.mark.asyncio
async def test_a_miss_says_why_and_asks_again_and_the_corrected_name_binds(store, consult):
    service = _service("execution", "link_repo")
    sid = "s-2539-missing"
    await _ask(service, sid)
    out = await service.process_intent(message="Harbor", session_id=sid, user_id=_USER)
    assert out.message == _miss("Harbor")
    assert "GitHub" not in out.message
    record = _pending(service, sid)
    assert record["pending_action"]["kind"] == LINK_REPO_PROJECT_KIND
    assert record["pending_action"]["misses"] == 1
    assert record["pending_action"]["repo_name"] == _REPO
    confirm = await service.process_intent(message=_PROJECT, session_id=sid, user_id=_USER)
    assert confirm.message == _CONFIRM
    done = await service.process_intent(message="yes", session_id=sid, user_id=_USER)
    assert done.message == _LINKED and _linked(store) == [(_REPO, "proj-zz")]


@pytest.mark.asyncio
async def test_two_misses_ask_again_and_the_third_gets_the_whole_line_disarmed(store, consult):
    """Arch: at most two re-asks. CXO: after the second miss, the whole line; never a
    third question. Nobody is held in a loop."""
    service = _service("execution", "link_repo")
    sid = "s-2539-three-misses"
    await _ask(service, sid)
    first = await service.process_intent(message="Harbor", session_id=sid, user_id=_USER)
    second = await service.process_intent(message="Harbour", session_id=sid, user_id=_USER)
    assert first.message == _miss("Harbor") and second.message == _miss("Harbour")
    assert _pending(service, sid)["pending_action"]["misses"] == 2
    third = await service.process_intent(message="Harbr", session_id=sid, user_id=_USER)
    assert third.message == _whole("Harbr")
    assert "?" not in third.message
    assert _pending(service, sid) is None
    assert store["links"] == [] and store["repos"] == []


@pytest.mark.asyncio
async def test_a_bare_yes_between_misses_does_not_reset_the_cap(store, consult):
    service = _service("execution", "link_repo")
    sid = "s-2539-yes-between"
    await _ask(service, sid)
    await service.process_intent(message="Harbor", session_id=sid, user_id=_USER)
    await service.process_intent(message="yes", session_id=sid, user_id=_USER)
    assert _pending(service, sid)["pending_action"]["misses"] == 1


@pytest.mark.asyncio
async def test_a_bare_yes_asks_again_for_the_same_repository(store, consult):
    service = _service("execution", "link_repo")
    sid = "s-2539-yes"
    await _ask(service, sid)
    again = await service.process_intent(message="yes", session_id=sid, user_id=_USER)
    assert again.message == _ASK
    assert _pending(service, sid)["pending_action"]["repo_name"] == _REPO
    assert consult["calls"] == []  # a bare yes never reaches the router
    assert store["links"] == []


def _record():
    return {
        "question": _ASK,
        "pending_action": {"kind": LINK_REPO_PROJECT_KIND, "user_id": _USER, "repo_name": _REPO},
    }


@pytest.mark.asyncio
async def test_a_turn_naming_its_own_repository_is_a_new_request(store, consult):
    out = await link_repo_ask.handle_link_repo_project_turn(
        _record(), f"link other/thing to {_PROJECT}", "s-2539-new", _USER, intent_service=_Svc()
    )
    assert out is None  # falls through; routes as its own request
    assert store["looked_up"] == [] and consult["calls"] == []


@pytest.mark.asyncio
async def test_the_consult_is_asked_with_link_repo_as_the_answering_operation(store, consult):
    svc = _Svc()
    await link_repo_ask.handle_link_repo_project_turn(
        _record(), _PROJECT, "s-2539-consult", _USER, intent_service=svc
    )
    ((text, user, kwargs),) = consult["calls"]
    assert text == _PROJECT and user == _USER
    assert kwargs["answering_operations"] == frozenset({"link_repo"})
    assert kwargs["session_id"] == "s-2539-consult" and kwargs["intent_service"] is svc
    assert "confirm_bare_reads" not in kwargs and "pending_offer_summary" not in kwargs


@pytest.mark.asyncio
async def test_release_routes_the_turn_normally_and_looks_nothing_up(store, consult):
    """Arch's case: ``show my projects`` after the question is a new request."""
    consult["decision"] = ArmedReplyDecision(
        outcome=ArmedReplyOutcome.RELEASE, operation="list_projects", confidence=0.95
    )
    svc = _Svc()
    out = await link_repo_ask.handle_link_repo_project_turn(
        _record(), "show my projects", "s-2539-release", _USER, intent_service=svc
    )
    # Issue 2543: a RELEASE hands the router's decision forward instead of returning
    # None, so the released turn is not classified a second time.
    assert set(out) == {link_repo_ask.FORWARD_RELEASE_KEY}
    assert out[link_repo_ask.FORWARD_RELEASE_KEY].operation == "list_projects"
    assert store["looked_up"] == [] and store["links"] == []
    assert svc.workflow_offer_service.records == {}  # nothing re-armed


@pytest.mark.asyncio
async def test_confirm_looks_the_name_up_and_a_found_project_gets_the_bound_ask(store, consult):
    """Measured locally 2026-12-05: on Anthropic the stateless router answers ``clarify``
    to every bare project name (CONFIRM). A CONFIRM that only re-asked meant a name never
    bound there. The bound yes/no is the confirm: it shows the value, and only yes writes."""
    consult["decision"] = ArmedReplyDecision(
        outcome=ArmedReplyOutcome.CONFIRM, reason="router_clarify"
    )
    svc = _Svc()
    out = await link_repo_ask.handle_link_repo_project_turn(
        _record(), _PROJECT, "s-2539-confirm-found", _USER, intent_service=svc
    )
    assert out["message"] == _CONFIRM and out["requires_clarification"] is True
    assert store["looked_up"] == [_PROJECT] and store["links"] == []
    armed = svc.workflow_offer_service.records["s-2539-confirm-found"]
    assert armed["pending_action"].get("kind") != LINK_REPO_PROJECT_KIND  # the bound confirm


@pytest.mark.asyncio
async def test_confirm_with_a_name_that_is_not_a_project_gets_the_not_found_line(store, consult):
    consult["decision"] = ArmedReplyDecision(
        outcome=ArmedReplyOutcome.CONFIRM, reason="router_clarify"
    )
    svc = _Svc()
    out = await link_repo_ask.handle_link_repo_project_turn(
        _record(), "Harbor", "s-2539-confirm-missing", _USER, intent_service=svc
    )
    assert out["message"] == _miss("Harbor") and out["requires_clarification"] is True
    record = svc.workflow_offer_service.records["s-2539-confirm-missing"]
    assert record["pending_action"]["misses"] == 1 and record["question"] == _miss("Harbor")
    assert store["links"] == []


@pytest.mark.asyncio
async def test_confirm_never_uses_the_routers_args_for_the_name(store, consult):
    """Args on a CONFIRM are for display only (#2098): the name looked up is the text."""
    consult["decision"] = ArmedReplyDecision(
        outcome=ArmedReplyOutcome.CONFIRM,
        operation="link_repo",
        confidence=0.4,
        args={"project": _PROJECT},
    )
    out = await link_repo_ask.handle_link_repo_project_turn(
        _record(), "that one", "s-2539-confirm-args", _USER, intent_service=_Svc()
    )
    assert store["looked_up"] == ["that one"]
    assert out["message"] == _miss("that one")


@pytest.mark.asyncio
async def test_a_bind_on_link_repo_looks_up_the_routers_project_arg(store, consult):
    """``link it to <project>``: the router reads link_repo; its project arg is the name
    looked up among the person's own projects, and the repository stays the bound one."""
    consult["decision"] = ArmedReplyDecision(
        outcome=ArmedReplyOutcome.BIND,
        operation="link_repo",
        confidence=0.95,
        args={"project": _PROJECT, "repo": "someone/else"},
    )
    svc = _Svc()
    out = await link_repo_ask.handle_link_repo_project_turn(
        _record(), f"link it to {_PROJECT}", "s-2539-bind-op", _USER, intent_service=svc
    )
    assert out["message"] == _CONFIRM  # the BOUND repository, not the router's
    assert store["looked_up"] == [_PROJECT] and store["links"] == []


@pytest.mark.asyncio
async def test_a_bind_with_an_arg_that_is_not_a_project_gets_the_not_found_line(store, consult):
    consult["decision"] = ArmedReplyDecision(
        outcome=ArmedReplyOutcome.BIND, operation="link_repo", args={"name": "Harbor"}
    )
    out = await link_repo_ask.handle_link_repo_project_turn(
        _record(), "link it to Harbor", "s-2539-bind-missing", _USER, intent_service=_Svc()
    )
    assert out["message"] == _miss("Harbor")
    assert store["links"] == []


@pytest.mark.asyncio
async def test_one_final_full_stop_is_tried_once_when_the_name_as_typed_finds_nothing(
    store, consult
):
    """Arch's narrow fallback (2026-12-05): ``<name>.`` finds the project; the name as
    typed is looked up FIRST; the confirm shows the stored name."""
    out = await link_repo_ask.handle_link_repo_project_turn(
        _record(), f"{_PROJECT}.", "s-2539-stop", _USER, intent_service=_Svc()
    )
    assert out["message"] == _CONFIRM
    assert store["looked_up"] == [f"{_PROJECT}.", _PROJECT]
    assert store["links"] == []


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "typed", [f"{_PROJECT}..", f'"{_PROJECT}"', f"{_PROJECT}!", f"{_PROJECT}?."]
)
async def test_nothing_else_is_trimmed(typed, store, consult):
    out = await link_repo_ask.handle_link_repo_project_turn(
        _record(), typed, "s-2539-no-trim", _USER, intent_service=_Svc()
    )
    # The quoted word drops the same one full stop the lookup tried without, and no more.
    shown = typed[:-1] if typed.endswith(".") and not typed.endswith("..") else typed
    assert out["message"] == _miss(shown)
    assert _PROJECT not in store["looked_up"]
    assert store["links"] == []


@pytest.mark.asyncio
async def test_a_miss_quotes_the_name_with_its_one_full_stop_trimmed(store, consult):
    out = await link_repo_ask.handle_link_repo_project_turn(
        _record(), "Harbor.", "s-2539-stop-miss", _USER, intent_service=_Svc()
    )
    assert out["message"] == _miss("Harbor")
    assert store["looked_up"] == ["Harbor.", "Harbor"]


@pytest.mark.asyncio
async def test_a_record_already_at_two_misses_gets_the_whole_line(store, consult):
    record = _record()
    record["pending_action"]["misses"] = 2
    svc = _Svc()
    out = await link_repo_ask.handle_link_repo_project_turn(
        record, "Harbor", "s-2539-capped", _USER, intent_service=svc
    )
    assert out["message"] == _whole("Harbor") and out["requires_clarification"] is False
    assert svc.workflow_offer_service.records == {}


def test_the_miss_line_is_cxos_and_the_cap_is_two():
    assert link_repo_ask.PROJECT_NOT_FOUND_THEN_QUESTION == (
        "I couldn't find a project called '{name}'. "
        "Which project should I link {repo} to? Say its name."
    )
    assert link_repo_ask.MAX_PROJECT_REASKS == 2


@pytest.mark.asyncio
async def test_a_name_found_as_typed_is_not_looked_up_twice(store, consult):
    await link_repo_ask.handle_link_repo_project_turn(
        _record(), _PROJECT, "s-2539-once", _USER, intent_service=_Svc()
    )
    assert store["looked_up"] == [_PROJECT]


@pytest.mark.asyncio
async def test_with_no_intent_service_the_turn_routes_normally(store, consult):
    out = await link_repo_ask.handle_link_repo_project_turn(
        _record(), _PROJECT, "s-2539-none", _USER, intent_service=None
    )
    assert out is None and consult["calls"] == [] and store["looked_up"] == []


@pytest.mark.asyncio
async def test_another_accounts_turn_is_refused_and_looks_nothing_up(store, consult):
    out = await link_repo_ask.handle_link_repo_project_turn(
        _record(), _PROJECT, "s-2539-other", "someone-else", intent_service=_Svc()
    )
    assert out["message"] == link_repo_ask.PRINCIPAL_MISMATCH_LINE
    assert out["intent_data"]["principal_mismatch"] is True
    assert store["looked_up"] == [] and store["links"] == [] and consult["calls"] == []


@pytest.mark.asyncio
async def test_a_foreign_record_is_not_this_handlers(store, consult):
    out = await link_repo_ask.handle_link_repo_project_turn(
        {"pending_action": {"kind": "something_else"}}, _PROJECT, "s", _USER, intent_service=_Svc()
    )
    assert out is None and consult["calls"] == []


def test_answer_or_new_request_is_the_shared_consults_call_not_a_rule_here():
    """Arch's 10-07 rule, restated for this carrier 2026-12-05: no pre-classifier check,
    no word count, no pattern. The project is resolved among the person's own."""
    src = inspect.getsource(link_repo_ask.handle_link_repo_project_turn)
    code = "\n".join(l for l in src.splitlines() if not l.strip().startswith("#"))
    assert "classify_armed_reply(" in code
    assert "answering_operations=PROJECT_ANSWERING_OPERATIONS" in code
    assert link_repo_ask.PROJECT_ANSWERING_OPERATIONS == frozenset({"link_repo"})
    for bespoke in ("PreClassifier", ".split()", "_MAX_", "re.search", "re.match", "re.compile"):
        assert bespoke not in code, bespoke
    assert "find_link_project(answer, str(user_id))" in code
    assert not hasattr(link_repo_ask, "_MAX_PROJECT_ANSWER_WORDS")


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
