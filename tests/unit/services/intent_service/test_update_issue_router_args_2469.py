"""Issue 2469: the update-issue path reads the router's args, and shows them first.

`set the title of 7 to Fix login` reached nothing on beta: the router reads all three
title phrasings as `update_issue` with the title in its args, and no code read them.
Arch's conditions (mails 01M8FWBQ9F and 01M8G6HNZ3), the ones this file holds:

1. The handler and the confirm question read `title`, `body`, `state`, `labels` and
   `assignees` from `inversion_args` when the context and the slot-fill lack them, through
   one resolver, with the #1943/#1976 family's honesty guard.
2. The number gate is unchanged: a number the router filled and the person did not mark
   is refused; a marked `#7` goes on to the confirm.
7. A router-filled value reaches the write only through a confirm that shows it. The
   bound values are the ones shown. Nothing is written before "yes" or on "no".

The words of the values-shown question are CXO's (mail 01M8G767YA part B).

Layer: the real write-ask builder, the real confirm carrier and the real handler; only
the GitHub seam below the handler is replaced. Not the router (its args are handed in as
it writes them), not a served turn.
"""

from unittest.mock import AsyncMock, patch

import pytest

from services.intent_service.issue_write_gate import (
    resolve_update_issue_values,
    router_update_issue_args,
)
from services.intent_service.workflow_dispatcher import get_action_workflows
from services.intent_service.workflow_entries import register_default_workflows
from services.intent_service.write_confirm_words import (
    NOT_SURE_STATEMENT,
    WRITE_ASK_BOUND_KEY,
    WriteAskRequest,
    resolve_write_ask,
    update_issue_values_question,
)
from tests.unit.services.intent_service.test_floor_category_write_2219 import (  # noqa: F401
    _USER,
    _service,
    boundary,
)
from tests.unit.services.intent_service.test_write_ask_binding_2304 import (
    ROUTER,
    _ask_then_yes,
    _intent,
)

# "rename" is the phrasing whose title only the router reads: the message's own
# slot-fill reads "set the title of … to X" and "change the title of … to X" itself.
MARKED = "rename #7 in acme/web to Fix login"
BARE = "rename 7 in acme/web to Fix login"
ARGS = {"issue_number": "7", "title": "Fix login"}


# --- the reader (condition 1) ---------------------------------------------------------


def test_the_reader_takes_a_title_the_person_said():
    assert router_update_issue_args({"title": "Fix login"}, MARKED) == {"title": "Fix login"}


def test_the_reader_drops_a_title_with_a_word_the_person_did_not_say():
    """The honesty guard: a value the model wrote is never stored."""
    assert router_update_issue_args({"title": "Fix the login page"}, MARKED) == {}


def test_the_reader_never_returns_the_number():
    """The gate decides the number (2459); the router's is not read here."""
    out = router_update_issue_args({"issue_number": "7", "issue": 7, "number": 7}, MARKED)
    assert out == {}


def test_the_reader_takes_only_the_two_states():
    assert router_update_issue_args({"state": "Closed"}, "close it") == {"state": "closed"}
    assert router_update_issue_args({"state": "done"}, "mark it done") == {}


def test_the_reader_takes_labels_and_assignees_as_a_list_or_one_string():
    message = "label #7 bug and ui, assign it to @octo-example"
    out = router_update_issue_args(
        {"labels": "bug, ui", "assignees": ["@octo-example", "someone-else"]}, message
    )
    assert out == {"labels": ["bug", "ui"], "assignees": ["octo-example"]}


def test_the_reader_reads_description_as_the_body():
    out = router_update_issue_args({"description": "Steps to reproduce"}, "Steps to reproduce")
    assert out == {"body": "Steps to reproduce"}


@pytest.mark.parametrize("args", (None, "title", ["title"], 7))
def test_the_reader_takes_nothing_from_a_value_that_is_not_a_mapping(args):
    assert router_update_issue_args(args, MARKED) == {}


def test_the_resolver_prefers_the_context_then_the_slots_then_the_router():
    ctx = {"title": "From context", "inversion_args": {"title": "Fix login", "state": "closed"}}
    values, filled = resolve_update_issue_values(ctx, {"title": "From slots"}, MARKED)
    assert values["title"] == "From context" and values["state"] == "closed"
    assert filled == ("state",)
    values, filled = resolve_update_issue_values(
        {"inversion_args": {"title": "Fix login"}}, {"title": "From slots"}, MARKED
    )
    assert values["title"] == "From slots" and filled == ()
    values, filled = resolve_update_issue_values(
        {"inversion_args": {"title": "Fix login"}}, {}, MARKED
    )
    assert values["title"] == "Fix login" and filled == ("title",)


def test_rename_is_the_phrasing_only_the_router_reads():
    """Why the tests below use it: the slot-fill takes no title from "rename"."""
    from services.intent.intent_service import IntentService

    assert "title" not in IntentService._slotfill_issue_request(MARKED)
    assert IntentService._slotfill_issue_request(
        "set the title of #7 in acme/web to Fix login"
    ) == {"repository": "acme/web", "title": "Fix login"}


def test_the_handler_and_the_question_share_the_one_resolver():
    """No second read of the fields: both call ``resolve_update_issue_values``."""
    from pathlib import Path

    root = Path(__file__).resolve().parents[4]
    # Issue 2580 step 1: the update handler moved out of the chat module, so the file that must
    # call the resolver is the handlers module. The two "never" lines read the whole chat path.
    for path in (
        "services/intent_service/handlers/github_issues.py",
        "services/intent_service/write_confirm_words.py",
    ):
        source = (root / path).read_text()
        assert "resolve_update_issue_values(" in source, path
        assert 'ctx.get("title") or slots.get("title")' not in source
        assert 'intent.context.get("title") or slots.get("title")' not in source
    from tests.utils.chat_path_source import chat_path_source

    whole = chat_path_source()
    assert 'ctx.get("title") or slots.get("title")' not in whole
    assert 'intent.context.get("title") or slots.get("title")' not in whole


# --- CXO's words (condition 7) --------------------------------------------------------


def test_one_field_shows_its_value():
    assert update_issue_values_question(7, "pipermorgan/piper-test", {"title": "Fix login"}) == (
        'Change the title of issue #7 in pipermorgan/piper-test to "Fix login"? (yes/no)'
    )


def test_several_fields_are_listed_with_semicolons():
    values = {"title": "Fix login", "labels": ["bug", "ui"], "assignees": ["mediajunkie"]}
    assert update_issue_values_question(7, "pipermorgan/piper-test", values) == (
        'Change issue #7 in pipermorgan/piper-test: title to "Fix login"; '
        'labels to "bug", "ui"; assignee to "mediajunkie"? (yes/no)'
    )


def test_a_body_is_shown_whole():
    body = "word " * 400
    question = update_issue_values_question(7, "acme/web", {"body": body.strip()})
    assert f'to "{body.strip()}"? (yes/no)' in question


# --- through the confirm and the handler ----------------------------------------------


async def _ask(service, message, sid, **context):
    register_default_workflows()
    intent = _intent("update_issue", message, **context)
    ask = await resolve_write_ask(
        get_action_workflows()["update_issue"],
        WriteAskRequest(
            intent=intent,
            message=message,
            intent_service=service,
            principal=_USER,
            session_id=sid,
            user_id=_USER,
        ),
    )
    return intent, ask


@pytest.mark.asyncio
async def test_a_router_filled_title_is_shown_and_yes_writes_exactly_it(boundary):
    updated = AsyncMock(return_value={"number": 7, "title": "Fix login"})
    with (
        patch(f"{ROUTER}.initialize", new=AsyncMock()),
        patch(f"{ROUTER}.is_available", new=AsyncMock(return_value=True)),
        patch(f"{ROUTER}.update_issue", new=updated),
    ):
        shown = await _ask_then_yes(
            _service(action="update_issue"),
            "update_issue",
            MARKED,
            "rename #9 in foo/bar to Something else",
            "s-2469-yes",
            inversion_args=dict(ARGS),
        )
    assert shown == 'Change the title of issue #7 in acme/web to "Fix login"? (yes/no)'
    kwargs = updated.await_args.kwargs
    assert (kwargs["issue_number"], kwargs["owner"], kwargs["repo_name"]) == (7, "acme", "web")
    assert kwargs["title"] == "Fix login"


@pytest.mark.asyncio
async def test_nothing_is_written_before_yes(boundary):
    updated = AsyncMock()
    with (
        patch(f"{ROUTER}.initialize", new=AsyncMock()),
        patch(f"{ROUTER}.is_available", new=AsyncMock(return_value=True)),
        patch(f"{ROUTER}.update_issue", new=updated),
    ):
        intent, ask = await _ask(
            _service(action="update_issue"), MARKED, "s-2469-ask", inversion_args=dict(ARGS)
        )
    assert ask.words is not None and '"Fix login"' in ask.words.question
    assert intent.context[WRITE_ASK_BOUND_KEY]["title"] == "Fix login"
    updated.assert_not_awaited()


@pytest.mark.asyncio
async def test_a_router_number_the_person_did_not_mark_is_refused_by_the_gate(boundary):
    """Condition 2: the gate is unchanged. The router filled 7; the person typed a bare
    7 beside a title, which 2460 does not count. No question is armed; nothing is bound."""
    updated = AsyncMock()
    with (
        patch(f"{ROUTER}.initialize", new=AsyncMock()),
        patch(f"{ROUTER}.is_available", new=AsyncMock(return_value=True)),
        patch(f"{ROUTER}.update_issue", new=updated),
    ):
        intent, ask = await _ask(
            _service(action="update_issue"), BARE, "s-2469-bare", inversion_args=dict(ARGS)
        )
    assert ask.words is None
    assert WRITE_ASK_BOUND_KEY not in intent.context
    updated.assert_not_awaited()


@pytest.mark.asyncio
async def test_the_handler_refuses_to_write_a_router_value_it_was_not_handed_back_bound(boundary):
    """The backstop under condition 7: a turn that reaches the handler with a
    router-filled value and no confirmed "yes" writes nothing."""
    updated = AsyncMock()
    service = _service(action="update_issue")
    intent = _intent("update_issue", MARKED, inversion_args=dict(ARGS))
    with (
        patch(f"{ROUTER}.initialize", new=AsyncMock()),
        patch(f"{ROUTER}.is_available", new=AsyncMock(return_value=True)),
        patch(f"{ROUTER}.update_issue", new=updated),
    ):
        result = await service._handle_update_issue(intent, "wf-2469", "s-2469-direct", _USER)
    assert result.success is False and result.message == NOT_SURE_STATEMENT
    updated.assert_not_awaited()


@pytest.mark.asyncio
async def test_a_title_the_person_typed_in_quotes_keeps_the_shorter_question(boundary):
    """CXO: the values-shown form only when a value came from the router."""
    message = 'set the title of issue #108 in acme/roadmap to "Q3 roadmap"'
    _intent_, ask = await _ask(
        _service(action="update_issue"),
        message,
        "s-2469-typed",
        inversion_args={"title": "Q3 roadmap"},
    )
    assert ask.words.question == "Change the title of issue #108 in acme/roadmap? (yes/no)"
