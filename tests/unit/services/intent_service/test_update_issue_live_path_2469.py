"""Issue 2469, Arch's condition 2 on the LIVE path (mail 01M8J237E6, items 4a and 4b).

Once ``update_issue`` is live, the router picks the action. In two screened turns it
picks the right action and leaves out what the write needs:

(a) "change the status of issue #108 … to Done": no ``state`` arg from either model.
    The person meets today's clarify-first close question, and nothing is written.
(b) "change its title to Fix login" with no shown or created issue: gpt-4o-mini gives
    ``update_issue`` with a title and no number. The person meets the "not sure"
    statement (and the number ask if the handler is reached), and nothing is written.

"Nothing to write without a confirmed value and a gated number" has to hold on the
live path, not only through the handler. So each test goes through the real
``consult_inversion_live`` with ``UPDATE_ISSUE`` in the live set and the router stubbed
to the decision the screen recorded, then the entry's real write ask, then the real
handler. The allowlist name and the entry's key are on main (the flip commit); the
token is set only by the fixture, as it is set only by xian's hand on the host.

Layer: the consult, the write ask and the handler. Not the router's model (stubbed to
the screened decision), not GitHub (the write seam is a mock that must not be awaited).
"""

from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

import pytest

from services.intent_service import inversion_live, workflow_dispatcher
from services.intent_service.inversion_router import RoutingDecision
from services.intent_service.workflow_dispatcher import get_action_workflows
from services.intent_service.workflow_entries import register_default_workflows
from services.intent_service.write_confirm_words import (
    NOT_SURE_STATEMENT,
    WRITE_ASK_BOUND_KEY,
    WriteAskRequest,
    resolve_write_ask,
)
from tests.unit.services.intent_service.test_floor_category_write_2219 import (  # noqa: F401
    _USER,
    _service,
    boundary,
)
from tests.unit.services.intent_service.test_write_ask_binding_2304 import ROUTER
from tests.utils.chat_path_source import chat_path_function_source

STATUS_ASK = "change the status of issue #108 in acme/web to Done"
NO_REFERENT_ASK = "change its title to Fix login"


@pytest.fixture
def update_issue_live(monkeypatch):
    """The live set for this test: the UPDATE_ISSUE token (the allowlist name and the
    entry's key are on main since the flip commit)."""
    register_default_workflows()
    monkeypatch.setenv(inversion_live.LIVE_CATEGORIES_ENV, "UPDATE_ISSUE")
    return get_action_workflows()["update_issue"]


def _router_says(monkeypatch, args):
    from services.intent_service import inversion_router

    async def _route(message, session_state=None, **kwargs):
        return RoutingDecision(
            outcome="operation", operation="update_issue", confidence=0.95, args=dict(args)
        )

    monkeypatch.setattr(inversion_router, "route", _route)


async def _live_turn(monkeypatch, entry, message, args, sid):
    """The consult, then the entry's write ask, then (when the ask arms nothing) the
    handler. Returns (intent, ask, handler result or None, the write mock)."""
    _router_says(monkeypatch, args)
    intent = await inversion_live.consult_inversion_live(
        message,
        session_id=None,
        user_id=None,
        intent_service=SimpleNamespace(intent_classifier=None),
    )
    assert intent is not None and intent.action == "update_issue", "the turn did not route live"
    assert intent.context["inversion_args"] == args
    intent.context = {**intent.context, "original_message": message, "user_id": _USER}
    service = _service(action="update_issue")
    wrote = AsyncMock()
    with (
        patch(f"{ROUTER}.initialize", new=AsyncMock()),
        patch(f"{ROUTER}.is_available", new=AsyncMock(return_value=True)),
        patch(f"{ROUTER}.update_issue", new=wrote),
    ):
        ask = await resolve_write_ask(
            entry,
            WriteAskRequest(
                intent=intent,
                message=message,
                intent_service=service,
                principal=_USER,
                session_id=sid,
                user_id=_USER,
            ),
        )
        result = None
        if ask.words is None:
            result = await service._handle_update_issue(intent, "wf-2469-live", sid, _USER)
    return intent, ask, result, wrote


@pytest.mark.asyncio
async def test_the_token_is_what_makes_the_turn_live(monkeypatch):
    """Without UPDATE_ISSUE in the live set the same decision does not route: the code
    being on main changes nothing until the token is set. (QUERY, the op's category,
    is not the token and is not set here either.)"""
    register_default_workflows()
    monkeypatch.delenv(inversion_live.LIVE_CATEGORIES_ENV, raising=False)
    _router_says(monkeypatch, {"issue_number": "108"})
    out = await inversion_live.consult_inversion_live(
        STATUS_ASK,
        session_id=None,
        user_id=None,
        intent_service=SimpleNamespace(intent_classifier=None),
    )
    assert out is None


def test_the_entry_declares_its_own_key_and_the_gate_mirrors_the_token():
    import sys
    from pathlib import Path

    register_default_workflows()
    entry = get_action_workflows()["update_issue"]
    assert entry.flip_write_allowlist_key == "update_issue"
    assert "update_issue" in workflow_dispatcher.FLIP_WRITE_ALLOWLIST
    assert workflow_dispatcher.flip_write_allowed(entry)
    sys.path.insert(0, str(Path(__file__).resolve().parents[4] / "scripts"))
    import inversion_phase3_deletion_gate as gate

    assert "UPDATE_ISSUE" in gate.CURRENT_LIVE_CATEGORIES


@pytest.mark.asyncio
async def test_a_status_change_with_no_state_arg_gets_the_close_question_and_writes_nothing(
    monkeypatch, update_issue_live, boundary
):
    """4a. Both router models gave this phrasing no ``state`` (screen, 2026-11-28)."""
    intent, ask, result, wrote = await _live_turn(
        monkeypatch, update_issue_live, STATUS_ASK, {"issue_number": "108"}, "s-2469-live-a"
    )
    wrote.assert_not_awaited()
    assert ask.words is None, "no field was named, so no change question may be armed"
    assert WRITE_ASK_BOUND_KEY not in intent.context
    assert result is not None and result.requires_clarification is True
    assert "#108" in result.message and "close" in result.message.lower()


@pytest.mark.asyncio
async def test_a_title_with_no_issue_to_put_it_on_is_refused_and_writes_nothing(
    monkeypatch, update_issue_live, boundary
):
    """4b. gpt-4o-mini routed this, stateless, with a title and no number."""
    intent, ask, result, wrote = await _live_turn(
        monkeypatch, update_issue_live, NO_REFERENT_ASK, {"title": "Fix login"}, "s-2469-live-b"
    )
    wrote.assert_not_awaited()
    assert ask.words is None and ask.reply == NOT_SURE_STATEMENT
    assert WRITE_ASK_BOUND_KEY not in intent.context
    # Reached anyway, the handler's own gate refuses: an ask for the number, no write.
    assert result is not None and result.success is False
    assert result.requires_clarification is True
    assert result.clarification_type == "issue_number_required"


# --- the rail asks for a router-filled value on a direct request (Arch 2026-12-01) ----
#
# Web's served turn on beta, 2026-12-01: "rename #1 to Fix login again" got the "not
# sure" statement. The router had filled the title; the consent verdict for a direct
# imperative is PROCEED, so the rail never ran the entry's write ask, and the handler's
# backstop (condition 7) declined. The tests above call the ask themselves, which is how
# the gap hid. These go through ``_dispatch_action_rail``, where the verdict is decided.
# Arch's ruling (mail 01M8SBB58J): the entry declares ``router_filled_values``; on such a
# turn PROCEED becomes COLLABORATE, with no teach line.

RAIL_REPO = "pipermorgan/piper-test"
RENAME = "rename #1 to Fix login again"
RENAME_ARGS = {"issue": "#1", "repo": RAIL_REPO, "title": "Fix login again"}
RENAME_QUESTION = (
    'Change the title of issue #1 in pipermorgan/piper-test to "Fix login again"? (yes/no)'
)
SET_MARKED = "set the title of #1 to Fix login"


def _rail_intent(message, args):
    from services.domain.models import Intent
    from services.shared_types import IntentCategory

    return Intent(
        category=IntentCategory.QUERY,
        action="update_issue",
        confidence=0.95,
        original_message=message,
        context={
            "original_message": message,
            "user_id": _USER,
            "repository": RAIL_REPO,
            "inversion_live": True,
            "inversion_args": dict(args),
        },
    )


async def _on_the_rail(service, intent, message, sid, wrote):
    with (
        patch(f"{ROUTER}.initialize", new=AsyncMock()),
        patch(f"{ROUTER}.is_available", new=AsyncMock(return_value=True)),
        patch(f"{ROUTER}.update_issue", new=wrote),
    ):
        return await service._dispatch_action_rail(
            intent,
            message=message,
            session_id=sid,
            user_id=_USER,
            workflow_id="wf-2469-rail",
            all_suggestions=[],
            preferences=None,
        )


@pytest.mark.asyncio
async def test_a_direct_rename_gets_the_values_question_and_nothing_is_written(boundary):
    from services.intent_service import consent_gate

    # The verdict for this wording is PROCEED: without the entry's predicate the rail
    # would dispatch straight to the handler.
    register_default_workflows()
    entry = get_action_workflows()["update_issue"]
    verdict = await consent_gate.evaluate_consent(
        entry.effect, RENAME, _USER, outwardness=entry.outwardness, action="update_issue"
    )
    assert verdict is consent_gate.ConsentDecision.PROCEED

    service = _service(action="update_issue")
    wrote = AsyncMock()
    sid = "s-2469-rail-rename"
    outcome = await _on_the_rail(service, _rail_intent(RENAME, RENAME_ARGS), RENAME, sid, wrote)
    assert outcome.on_rail and outcome.result is not None
    # The question alone: no teach line in front of it (the person did ask directly).
    assert outcome.result.message == RENAME_QUESTION
    wrote.assert_not_awaited()
    pending = service.workflow_offer_service.peek_pending_offer(sid, user_id=_USER)
    carried = pending["pending_action"]["intent"]
    bound = carried.context[WRITE_ASK_BOUND_KEY]
    assert (bound["op"], bound["issue_number"], bound["repository"], bound["title"]) == (
        "update_issue",
        1,
        RAIL_REPO,
        "Fix login again",
    )


@pytest.mark.asyncio
async def test_yes_after_the_rails_question_writes_exactly_the_bound_values(boundary):
    from services.intent_service.workflow_entries import run_confirm_pending_action_workflow

    service = _service(action="update_issue")
    sid = "s-2469-rail-yes"
    await _on_the_rail(service, _rail_intent(RENAME, RENAME_ARGS), RENAME, sid, AsyncMock())
    pending = service.workflow_offer_service.peek_pending_offer(sid, user_id=_USER)
    wrote = AsyncMock(return_value={"number": 1, "title": "Fix login again"})
    with (
        patch(f"{ROUTER}.initialize", new=AsyncMock()),
        patch(f"{ROUTER}.is_available", new=AsyncMock(return_value=True)),
        patch(f"{ROUTER}.update_issue", new=wrote),
    ):
        await run_confirm_pending_action_workflow(
            sid,
            _USER,
            context={"pending_action": pending["pending_action"], "intent_service": service},
        )
    kwargs = wrote.await_args.kwargs
    assert (kwargs["issue_number"], kwargs["owner"], kwargs["repo_name"]) == (
        1,
        "pipermorgan",
        "piper-test",
    )
    assert kwargs["title"] == "Fix login again"
    assert [kwargs[k] for k in ("body", "state", "labels", "assignees")] == [None] * 4


@pytest.mark.asyncio
async def test_a_title_the_person_typed_still_writes_with_no_question(boundary):
    """Unchanged (#1509): a slot-filled title on a direct request proceeds. The router's
    args repeat the person's title, so nothing here is router-filled."""
    service = _service(action="update_issue")
    wrote = AsyncMock(return_value={"number": 1, "title": "Fix login"})
    sid = "s-2469-rail-typed"
    args = {"issue": "#1", "repo": RAIL_REPO, "title": "Fix login"}
    outcome = await _on_the_rail(service, _rail_intent(SET_MARKED, args), SET_MARKED, sid, wrote)
    assert outcome.result.message == "Updated issue #1: Fix login"
    assert wrote.await_count == 1
    assert service.workflow_offer_service.peek_pending_offer(sid, user_id=_USER) is None


@pytest.mark.asyncio
async def test_a_predicate_that_says_no_leaves_the_verdict_alone(boundary, monkeypatch):
    """The upgrade is the predicate's alone: with it answering False, the rename turn
    proceeds to the handler, whose condition 7 backstop still declines (pinned on its
    own in test_update_issue_router_args_2469.py)."""
    service = _service(action="update_issue")
    entry = get_action_workflows()["update_issue"]
    monkeypatch.setattr(entry, "router_filled_values", lambda intent: False)
    wrote = AsyncMock()
    sid = "s-2469-rail-quiet"
    outcome = await _on_the_rail(service, _rail_intent(RENAME, RENAME_ARGS), RENAME, sid, wrote)
    assert outcome.result.message == NOT_SURE_STATEMENT
    wrote.assert_not_awaited()
    assert service.workflow_offer_service.peek_pending_offer(sid, user_id=_USER) is None


def test_the_predicate_reads_what_the_ask_reads():
    from services.intent_service.write_confirm_words import update_issue_router_filled

    assert update_issue_router_filled(_rail_intent(RENAME, RENAME_ARGS)) is True
    typed = {"issue": "#1", "repo": RAIL_REPO, "title": "Fix login"}
    assert update_issue_router_filled(_rail_intent(SET_MARKED, typed)) is False
    # The honesty guard still applies: a title with a word the person did not say is
    # not read at all, so it is not "router-filled" either.
    invented = {"issue": "#1", "title": "Fix the login page"}
    assert update_issue_router_filled(_rail_intent(RENAME, invented)) is False


def test_only_update_issue_and_the_to_do_create_declare_the_predicate():
    """The field is off by default; another entry that sets it is a reviewed change.
    Issue 2851 (Arch, 2026-12-26) is the second: the to-do create declares it for a
    turn the router answered under its floor. Until then this test asserted that
    ``update_issue`` was the only one."""
    register_default_workflows()
    declared = {
        id(e): name
        for name, e in get_action_workflows().items()
        if e.router_filled_values is not None
    }
    update = get_action_workflows()["update_issue"]
    create = get_action_workflows()["create_todo"]
    assert set(declared) == {id(update), id(create)}
    assert update.router_filled_values.__name__ == "update_issue_router_filled"
    assert create.router_filled_values.__name__ == "create_reached_below_floor"


# --- the repository comes from the person's own default, as the handler takes it -------
#
# Served on beta 10cfe00718 (Web, 2026-12-01): "rename #1 to Fix login again" in a fresh
# chat still got the "not sure" statement, after the fix above. The rail did ask the
# entry for its question, but the question could not name a repository: the message
# carries none, nothing had been shown, and the ask read only the turn's context, the
# slot-fill and the gate. The handler takes the person's designated default there
# (``_write_target_ask`` then ``_resolve_default_repository``), which is how "change the
# title of #1 to Fix login" wrote in the same chat. The rail pins above passed because
# they put the repository in the context.

WRITE_TARGET = "services.integrations.github.repo_resolver.get_user_write_target"


def _bare_rail_intent(message, args):
    intent = _rail_intent(message, args)
    intent.context = {k: v for k, v in intent.context.items() if k != "repository"}
    return intent


@pytest.mark.asyncio
async def test_a_rename_with_no_repository_in_the_turn_asks_in_the_persons_default(boundary):
    service = _service(action="update_issue")
    wrote = AsyncMock()
    sid = "s-2469-rail-default"
    with patch(WRITE_TARGET, new=AsyncMock(return_value=RAIL_REPO)):
        outcome = await _on_the_rail(
            service,
            _bare_rail_intent(RENAME, {"issue": "#1", "title": "Fix login again"}),
            RENAME,
            sid,
            wrote,
        )
    assert outcome.result.message == RENAME_QUESTION
    wrote.assert_not_awaited()
    pending = service.workflow_offer_service.peek_pending_offer(sid, user_id=_USER)
    bound = pending["pending_action"]["intent"].context[WRITE_ASK_BOUND_KEY]
    assert (bound["issue_number"], bound["repository"], bound["title"]) == (
        1,
        RAIL_REPO,
        "Fix login again",
    )


@pytest.mark.asyncio
async def test_the_routers_own_repo_arg_is_never_the_repository(boundary):
    """The router wrote a repository the person did not type. It is not read: the
    question names the person's designated default, like the handler's write."""
    service = _service(action="update_issue")
    sid = "s-2469-rail-router-repo"
    args = {"issue": "#1", "repo": "someone-else/other-repo", "title": "Fix login again"}
    with patch(WRITE_TARGET, new=AsyncMock(return_value=RAIL_REPO)):
        outcome = await _on_the_rail(
            service, _bare_rail_intent(RENAME, args), RENAME, sid, AsyncMock()
        )
    assert outcome.result.message == RENAME_QUESTION
    assert "someone-else" not in outcome.result.message


@pytest.mark.asyncio
async def test_with_no_designated_default_the_handler_asks_which_repository(boundary):
    """No default the person chose: the ask stands aside and the handler asks its own
    question (2205), which keeps the answer and re-dispatches. Nothing is written and
    the "not sure" statement is not said."""
    service = _service(action="update_issue")
    wrote = AsyncMock()
    sid = "s-2469-rail-no-default"
    with patch(WRITE_TARGET, new=AsyncMock(return_value=None)):
        outcome = await _on_the_rail(
            service,
            _bare_rail_intent(RENAME, {"issue": "#1", "title": "Fix login again"}),
            RENAME,
            sid,
            wrote,
        )
    assert outcome.result.message == (
        "Which repository is #1 in? Say owner/name, and I'll keep it as your default."
    )
    assert outcome.result.message != NOT_SURE_STATEMENT
    wrote.assert_not_awaited()


# ── Issue 2492: the repository named in ordinary words (Arch 2026-12-01, 01M8SVDN15) ──
# A residual of the rename seam: with a router-filled title and "in the piper-test
# repo", the ask named nothing useful and the turn ended on the "not sure" statement.
# The ask now reads a named repository through the ONE function the handler reads it
# with. Built from the served turn's shape: no repository in the intent's context,
# nothing shown, a fresh session.

REPO_NAME = "services.intent_service.repo_clarification.resolve_repo_name"
RENAME_NAMED = "rename #1 to Fix login again in the piper-test repo"
RENAME_UNMATCHED = "rename #1 to Fix login again in my test repo"
TITLE_ARGS = {"issue": "#1", "title": "Fix login again"}


def _resolution(status, full_name=None, candidates=()):
    from services.intent_service.repo_clarification import RepoNameResolution

    return RepoNameResolution(status=status, full_name=full_name, candidates=list(candidates))


@pytest.mark.asyncio
async def test_a_named_repository_that_resolves_is_the_one_the_question_names(boundary):
    """The person's designated default is another repository. They named this one, so
    the question names this one, and nothing is written before yes."""
    service = _service(action="update_issue")
    wrote = AsyncMock()
    sid = "s-2492-named"
    resolve = AsyncMock(return_value=_resolution("resolved", RAIL_REPO))
    with (
        patch(REPO_NAME, new=resolve),
        patch(WRITE_TARGET, new=AsyncMock(return_value="someone/default-repo")),
    ):
        outcome = await _on_the_rail(
            service, _bare_rail_intent(RENAME_NAMED, TITLE_ARGS), RENAME_NAMED, sid, wrote
        )
    assert outcome.result.message == RENAME_QUESTION
    assert "default-repo" not in outcome.result.message
    assert resolve.await_args.args[1] == "piper-test"
    wrote.assert_not_awaited()
    pending = service.workflow_offer_service.peek_pending_offer(sid, user_id=_USER)
    bound = pending["pending_action"]["intent"].context[WRITE_ASK_BOUND_KEY]
    assert (bound["issue_number"], bound["repository"], bound["title"]) == (
        1,
        RAIL_REPO,
        "Fix login again",
    )


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "resolution",
    [
        ("not_found", None, ()),
        ("ambiguous", None, ("acme/test", "pipermorgan/test")),
        ("unavailable", None, ()),
    ],
    ids=["not-found", "ambiguous", "unavailable"],
)
async def test_a_named_repository_that_does_not_resolve_gets_the_handlers_ask(boundary, resolution):
    """Not the "not sure" statement, and never the default: a named repository is not
    second-guessed (the wrong-repository write is the worse failure). The handler's own
    repository question is about the name the person gave."""
    status, full_name, candidates = resolution
    service = _service(action="update_issue")
    wrote = AsyncMock()
    with (
        patch(REPO_NAME, new=AsyncMock(return_value=_resolution(status, full_name, candidates))),
        patch(WRITE_TARGET, new=AsyncMock(return_value=RAIL_REPO)),
    ):
        outcome = await _on_the_rail(
            service,
            _bare_rail_intent(RENAME_UNMATCHED, TITLE_ARGS),
            RENAME_UNMATCHED,
            f"s-2492-{status}",
            wrote,
        )
    message = outcome.result.message
    assert message != NOT_SURE_STATEMENT
    assert message != RENAME_QUESTION, "the default must not stand in for a named repository"
    assert "repositor" in message.lower()
    wrote.assert_not_awaited()


@pytest.mark.asyncio
async def test_an_owner_and_name_in_the_phrase_is_taken_as_written(boundary):
    service = _service(action="update_issue")
    message = "rename #1 to Fix login again in my repo called pipermorgan/piper-test"
    with patch(WRITE_TARGET, new=AsyncMock(return_value=None)):
        outcome = await _on_the_rail(
            service, _bare_rail_intent(message, TITLE_ARGS), message, "s-2492-full", AsyncMock()
        )
    assert outcome.result.message == RENAME_QUESTION


@pytest.mark.asyncio
async def test_no_repository_named_keeps_the_default_path(boundary):
    """Unchanged: nothing named, so the person's designated default is the repository."""
    service = _service(action="update_issue")
    resolve = AsyncMock(return_value=_resolution("resolved", "never/used"))
    with (
        patch(REPO_NAME, new=resolve),
        patch(WRITE_TARGET, new=AsyncMock(return_value=RAIL_REPO)),
    ):
        outcome = await _on_the_rail(
            service, _bare_rail_intent(RENAME, TITLE_ARGS), RENAME, "s-2492-none", AsyncMock()
        )
    assert outcome.result.message == RENAME_QUESTION
    resolve.assert_not_awaited()


@pytest.mark.asyncio
async def test_the_one_reader():
    from services.intent_service.repo_clarification import named_repository_in

    assert await named_repository_in("rename #1 to Fix login again", _USER) == (None, None)
    assert await named_repository_in(None, _USER) == (None, None)
    resolve = AsyncMock(return_value=_resolution("resolved", RAIL_REPO))
    with patch(REPO_NAME, new=resolve):
        named, resolution = await named_repository_in(RENAME_NAMED, _USER)
    assert named == "piper-test" and resolution.full_name == RAIL_REPO
    assert resolve.await_args.args == (_USER, "piper-test")


def test_the_ask_and_the_handler_read_the_name_through_one_function():
    """Issue 2492's third row. Each calls ``named_repository_in`` and neither calls the
    two functions under it directly."""
    import inspect

    from services.intent_service import write_confirm_words as words

    ask = inspect.getsource(words.update_issue_write_ask)
    handler = chat_path_function_source("_handle_update_issue")
    for source in (ask, handler):
        assert "named_repository_in(" in source
        assert "extract_natural_repo_name" not in source
        assert "resolve_repo_name" not in source


# ── Issue 2492, the "yes" turn (Web served 2026-12-02 on beta 0cc784d2b4; Arch's ruling,
# mails 01M8W40WBZ and 01M8W4NEFH) ───────────────────────────────────────────────────
# "rename #1 to Fix login again in my test repo" got the handler's not-found question,
# which offers the default: "Or say 'yes' to use your default, pipermorgan/piper-test."
# "yes" then got the "not sure" statement. The repository carrier dispatched the held
# update as already confirmed; the title was router-only, so the handler's guard
# (condition 7 above) refused it. The rule now: a request whose TARGET had to be settled
# shows where and what together before it writes. Every held update_issue gets its
# values question after a repository answer, and nothing is written before the "yes" to
# that question. A direct request with a known target is unchanged (the #1509 pin above,
# ``test_a_title_the_person_typed_still_writes_with_no_question``).

DEFAULT_REPO = "services.integrations.github.repo_resolver.get_user_default_repo"
NOT_FOUND_QUESTION = (
    "I looked through your repositories and couldn't find one called 'test'. Give me "
    "the owner/name and I'll take it from there. Or say 'yes' to use your default, "
    "pipermorgan/piper-test."
)
TYPED_UNMATCHED = "change the title of #1 to Fix login again in my test repo"


async def _arm_not_found_question(service, sid, message, args, wrote):
    """Turn one on the rail: the named repository does not resolve, the person's
    default is ``RAIL_REPO``; the handler asks its repository question."""
    with (
        patch(REPO_NAME, new=AsyncMock(return_value=_resolution("not_found"))),
        patch(WRITE_TARGET, new=AsyncMock(return_value=RAIL_REPO)),
        patch(DEFAULT_REPO, new=AsyncMock(return_value=RAIL_REPO)),
    ):
        return await _on_the_rail(service, _bare_rail_intent(message, args), message, sid, wrote)


async def _answer(service, sid, text, wrote, resolution=None):
    """The answer turn at the carrier's own seam (the pop already happened there)."""
    from services.intent_service.repo_clarification import handle_repo_question_turn

    offers = service.workflow_offer_service
    pending = offers.get_and_clear_pending_offer(sid, user_id=_USER)
    with (
        patch(f"{ROUTER}.initialize", new=AsyncMock()),
        patch(f"{ROUTER}.is_available", new=AsyncMock(return_value=True)),
        patch(f"{ROUTER}.update_issue", new=wrote),
        patch(REPO_NAME, new=AsyncMock(return_value=resolution or _resolution("not_found"))),
        patch(DEFAULT_REPO, new=AsyncMock(return_value=RAIL_REPO)),
    ):
        return await handle_repo_question_turn(
            pending, text, session_id=sid, user_id=_USER, intent_service=service
        )


def _bound(service, sid):
    pending = service.workflow_offer_service.peek_pending_offer(sid, user_id=_USER)
    return pending["pending_action"]["intent"].context[WRITE_ASK_BOUND_KEY]


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "answer,resolution",
    [
        ("yes", None),
        ("use the default", None),
        (RAIL_REPO, None),
        ("piper-test", ("resolved", RAIL_REPO)),
    ],
    ids=["yes", "use-the-default", "owner-and-name", "bare-name-that-resolves"],
)
async def test_a_repository_answer_shows_the_values_question_and_writes_nothing(
    boundary, answer, resolution
):
    """The served shape: the title comes from the router's args only (the slot-fill
    reads none from this sentence). Every answer form ends at the named confirm."""
    from services.intent.intent_service import IntentService

    assert IntentService._slotfill_issue_request(RENAME_UNMATCHED) == {}
    service = _service(action="update_issue")
    wrote = AsyncMock()
    sid = f"s-2492-answer-{answer[:6].replace(' ', '-').replace('/', '-')}"
    outcome = await _arm_not_found_question(service, sid, RENAME_UNMATCHED, TITLE_ARGS, wrote)
    assert outcome.result.message == NOT_FOUND_QUESTION

    reply = await _answer(
        service, sid, answer, wrote, _resolution(*resolution) if resolution else None
    )
    assert reply is not None
    assert reply["message"] == RENAME_QUESTION
    assert reply["message"] != NOT_SURE_STATEMENT
    assert reply["requires_clarification"] is True
    wrote.assert_not_awaited()
    bound = _bound(service, sid)
    assert (bound["op"], bound["issue_number"], bound["repository"], bound["title"]) == (
        "update_issue",
        1,
        RAIL_REPO,
        "Fix login again",
    )


@pytest.mark.asyncio
async def test_the_second_yes_writes_exactly_what_the_question_showed(boundary):
    from services.intent_service.workflow_entries import run_confirm_pending_action_workflow

    service = _service(action="update_issue")
    sid = "s-2492-second-yes"
    await _arm_not_found_question(service, sid, RENAME_UNMATCHED, TITLE_ARGS, AsyncMock())
    not_yet = AsyncMock()
    await _answer(service, sid, "yes", not_yet)
    not_yet.assert_not_awaited()
    pending = service.workflow_offer_service.peek_pending_offer(sid, user_id=_USER)
    wrote = AsyncMock(return_value={"number": 1, "title": "Fix login again"})
    with (
        patch(f"{ROUTER}.initialize", new=AsyncMock()),
        patch(f"{ROUTER}.is_available", new=AsyncMock(return_value=True)),
        patch(f"{ROUTER}.update_issue", new=wrote),
    ):
        await run_confirm_pending_action_workflow(
            sid,
            _USER,
            context={"pending_action": pending["pending_action"], "intent_service": service},
        )
    kwargs = wrote.await_args.kwargs
    assert (kwargs["issue_number"], kwargs["owner"], kwargs["repo_name"]) == (
        1,
        "pipermorgan",
        "piper-test",
    )
    assert kwargs["title"] == "Fix login again"
    assert [kwargs[k] for k in ("body", "state", "labels", "assignees")] == [None] * 4


@pytest.mark.asyncio
async def test_the_armed_question_declines_in_its_own_words(boundary):
    """ "no" to the values question drops it: the record the answer armed is the rail's
    own confirm record, carrying the decline the rail's question carries."""
    service = _service(action="update_issue")
    wrote = AsyncMock()
    sid = "s-2492-no"
    await _arm_not_found_question(service, sid, RENAME_UNMATCHED, TITLE_ARGS, wrote)
    await _answer(service, sid, "yes", wrote)
    answered = service.workflow_offer_service.peek_pending_offer(sid, user_id=_USER)

    direct = _service(action="update_issue")
    await _on_the_rail(direct, _rail_intent(RENAME, RENAME_ARGS), RENAME, "s-2492-direct", wrote)
    asked = direct.workflow_offer_service.peek_pending_offer("s-2492-direct", user_id=_USER)

    for key in ("workflow_type", "question", "decline_message"):
        assert answered[key] == asked[key], key
    assert answered["pending_action"]["kind"] == asked["pending_action"]["kind"]
    assert "Nothing has been changed" in answered["decline_message"]
    wrote.assert_not_awaited()


@pytest.mark.asyncio
async def test_a_typed_title_whose_repository_had_to_be_asked_shows_the_values_question(boundary):
    """Beside the #1509 pin (a typed title with a known repository writes with no
    question): the same kind of request, when the repository had to be settled, shows
    where and what together and writes nothing on the repository answer. The two pins
    together state the rule (Arch, mail 01M8W4NEFH)."""
    from services.intent.intent_service import IntentService

    assert IntentService._slotfill_issue_request(TYPED_UNMATCHED)["title"] == "Fix login again"
    service = _service(action="update_issue")
    wrote = AsyncMock()
    sid = "s-2492-typed"
    # The router's args repeat the person's title, so nothing here is router-filled.
    args = {"issue": "#1", "title": "Fix login again"}
    outcome = await _arm_not_found_question(service, sid, TYPED_UNMATCHED, args, wrote)
    assert outcome.result.message == NOT_FOUND_QUESTION

    reply = await _answer(service, sid, "yes", wrote)
    assert reply["message"] == RENAME_QUESTION
    wrote.assert_not_awaited()
    assert _bound(service, sid)["repository"] == RAIL_REPO


def test_only_a_held_update_issue_takes_the_new_step():
    """Arch's bound: at the one place, for a held update_issue. Every other operation
    the repository carrier holds returns None from the step and dispatches as before."""
    import inspect

    from services.intent_service import repo_clarification as rc
    from services.intent_service import write_confirm_words as words

    register_default_workflows()
    takes = sorted(
        action
        for action, entry in get_action_workflows().items()
        if getattr(entry, "write_ask", None) is words.update_issue_write_ask
    )
    # update_issue and its three aliases, one entry.
    assert takes == ["modify_issue", "update_github_issue", "update_issue", "update_ticket"], takes
    src = inspect.getsource(rc._arm_update_values_question)
    assert 'getattr(entry, "write_ask", None) is not _words.update_issue_write_ask' in src
    assert "run_confirm_pending_action_workflow" not in src
    dispatch = inspect.getsource(rc._bind_and_dispatch)
    assert dispatch.count("_arm_update_values_question(") == 1
    # Issue 2501 widened the confirm-first arm to every held close or reopen; the old
    # dispatch still runs only when no arm claimed the turn and it is not confirm-first.
    assert "if result is None and not confirm_first and not hold_dispatch:" in dispatch
    assert 'confirm_first = bool(payload.get("then_confirm")) or _is_close_or_reopen(intent)' in (
        dispatch
    )


# Arch's pin (mail 01M8W6R7RT): where the step stands aside for a held update_issue (the
# ask names nothing, or passes through), the old dispatch runs, and it is still "as
# confirmed". On every such path the handler writes nothing, with a router-filled title
# and with a typed one, so the fallback cannot become a write path later.
_STANDS_ASIDE = [
    # (id, message, router args, the issue number the carrier holds)
    (
        "passes-through-router-filled",
        "rename #1 and #2 to Fix login again in my test repo",
        {"title": "Fix login again"},
        None,
    ),
    (
        "passes-through-typed",
        "change the title of #1 and #2 to Fix login again in my test repo",
        {},
        None,
    ),
    (
        "names-nothing-router-filled",
        "rename it to Fix login again in my test repo",
        {"title": "Fix login again"},
        None,
    ),
    ("names-nothing-typed", "update issue #1 in my test repo", {}, 1),
]


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "message,args,number", [c[1:] for c in _STANDS_ASIDE], ids=[c[0] for c in _STANDS_ASIDE]
)
async def test_where_the_step_stands_aside_the_dispatched_handler_writes_nothing(
    boundary, message, args, number
):
    from services.intent_service import repo_clarification as rc

    service = _service(action="update_issue")
    sid = f"s-2492-aside-{abs(hash(message)) % 10000}"
    intent = _bare_rail_intent(message, args)
    with patch(DEFAULT_REPO, new=AsyncMock(return_value=RAIL_REPO)):
        asked = await service._ask_for_repository(
            intent, number, sid, _USER, asked_name="test", resolution=_resolution("not_found")
        )
    assert asked is not None and "couldn't find one called 'test'" in asked.message

    returned = []
    real = rc._arm_update_values_question

    async def spy(*a, **k):
        out = await real(*a, **k)
        returned.append(out)
        return out

    wrote = AsyncMock()
    with patch.object(rc, "_arm_update_values_question", spy):
        reply = await _answer(service, sid, "yes", wrote)

    # The step ran once, for this held update, and stood aside.
    assert returned == [None]
    # The old dispatch ran; whatever the handler said, nothing was written.
    wrote.assert_not_awaited()
    assert reply is not None
    assert "Updated issue" not in reply["message"]
    assert reply["message"] != RENAME_QUESTION
