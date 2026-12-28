"""Issue 2875: two repositories in one default-repo message ask, and write nothing.

Concept: a write never stores a value the person did not mean as that value.

Measured before the change (2026-12-27, whole turn through ``process_intent``):
``change my default repo from a/b to a/c`` answered ``Done — your default repo is now
**a/b**.`` and stored a/b, the repository the person was leaving. The check that the
repository exists passed, because the old default usually does exist.

Arch (issue 2854's rule): ask, write nothing, and add no reader that guesses which
one was meant. CXO's words (mail 01MAX8S1DVT9S4WVN48DJ0VRSX): a statement, with an
example that names neither repository. No pending question is armed, so the next
message is a fresh request.

Layer: the real ``IntentService.process_intent``. Replaced: the classifier's result
(``set_default_repo``, no router arguments), GitHub's existence check, and the config
writer, which is the outermost write. No model and no GitHub call.
"""

from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, patch
from uuid import uuid4

import pytest

from services.domain.models import Intent
from services.infrastructure.github_repo_validator import RepoValidationResult
from services.intent_service.handlers.settings import _owner_name_tokens, two_repositories_line
from services.shared_types import IntentCategory
from tests.unit.services.intent_service.test_floor_category_write_2219 import _USER as _GATE_USER
from tests.unit.services.intent_service.test_floor_category_write_2219 import (  # noqa: F401
    _service,
    boundary,
)
from tests.unit.services.intent_service.test_numbered_delete_always_asks_2675 import (  # noqa: F401
    _USER,
    service,
)

CXO_LINE = (
    'I see two repositories in that: "a/b" and "a/c". I haven\'t changed your default. '
    'Tell me which one it should be, like "set my default repo to owner/name".'
)


async def _say(monkeypatch, service, message, then=()):
    """One whole turn (and any follow-ups in the same chat). Returns the replies, what
    GitHub's check was asked, and what the writer was given."""
    checked, written = [], []

    async def _classify_multiple(msg, context=None, user_id=None, session_id=None):
        if msg == message:
            category, action = IntentCategory.QUERY, "set_default_repo"
        else:
            category, action = IntentCategory.CONVERSATION, "chat"
        intent = Intent(
            category=category,
            action=action,
            original_message=msg,
            confidence=0.95,
            context={"original_message": msg},
        )
        return SimpleNamespace(
            intents=[intent],
            is_multi_intent=False,
            has_greeting=False,
            has_substantive_intent=True,
            primary_intent=intent,
            secondary_intents=[],
        )

    async def _exists(full_name, user_id, *args, **kwargs):
        checked.append(full_name)
        return RepoValidationResult(validated=True, exists=True, accessible=True, status_code=200)

    async def _set(user_id, full_name, source=None):
        written.append(full_name)

    writer = MagicMock()
    writer.set_default_repo = _set
    monkeypatch.setattr(service.intent_classifier, "classify_multiple", _classify_multiple)
    sid = f"s-2875-{uuid4()}"
    replies = []
    with (
        patch(
            "services.infrastructure.github_repo_validator.validate_github_repo_for_account",
            _exists,
        ),
        patch("services.connectors.config_service.ConnectorConfigService", return_value=writer),
        patch("services.database.session_factory.AsyncSessionFactory.session_scope") as scope,
    ):
        scope.return_value.__aenter__ = AsyncMock(return_value=MagicMock())
        scope.return_value.__aexit__ = AsyncMock(return_value=False)
        for msg in (message, *then):
            out = await service.process_intent(message=msg, session_id=sid, user_id=_USER)
            replies.append(out.message)
    return replies, checked, written


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "message",
    [
        "change my default repo from a/b to a/c",
        "change my default repo from a/b to a/c.",
        "set my default repo from a/b to a/c",
    ],
)
async def test_from_one_repository_to_another_asks_and_writes_nothing(
    monkeypatch, service, message
):
    """Fails before the change: the reply was ``Done — your default repo is now
    **a/b**.`` and a/b was written."""
    replies, checked, written = await _say(monkeypatch, service, message)

    assert replies == [CXO_LINE]
    assert written == []
    assert checked == []  # no GitHub call for a value nobody chose


@pytest.mark.asyncio
async def test_the_other_word_order_names_them_as_typed(monkeypatch, service):
    replies, _checked, written = await _say(
        monkeypatch, service, "make my default repo a/c instead of a/b"
    )

    assert replies == [
        'I see two repositories in that: "a/c" and "a/b". I haven\'t changed your default. '
        'Tell me which one it should be, like "set my default repo to owner/name".'
    ]
    assert written == []


@pytest.mark.asyncio
async def test_the_ask_arms_no_question_a_yes_writes_nothing(monkeypatch, service):
    """CXO: no pending question. A ``yes`` after the ask must not pick one."""
    replies, _checked, written = await _say(
        monkeypatch, service, "change my default repo from a/b to a/c", then=("yes",)
    )

    assert replies[0] == CXO_LINE
    assert written == []
    assert "default repo is now" not in replies[1]


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "message, stored",
    [
        ("set my default repo to a/c", "a/c"),
        ("change my default repo to a/c", "a/c"),
        # The same repository twice is one repository.
        ("set my default repo to a/c, yes a/c", "a/c"),
    ],
)
async def test_one_repository_is_written_as_before(monkeypatch, service, message, stored):
    replies, checked, written = await _say(monkeypatch, service, message)

    assert replies[0].startswith(f"Done — your default repo is now **{stored}**.")
    assert checked == [stored]
    assert written == [stored]


def test_the_line_asks_no_question():
    """Arch (mail 01MAX8GP179CGNS05ZD39M46P0): nothing is armed, so the line must not
    end a sentence in a question the person might answer cold."""
    assert "?" not in two_repositories_line(["a/b", "a/c"])


def test_three_are_listed_with_commas_and_a_last_and():
    assert two_repositories_line(["a/b", "a/c", "d/e"]) == (
        'I see three repositories in that: "a/b", "a/c" and "d/e". I haven\'t changed your '
        'default. Tell me which one it should be, like "set my default repo to owner/name".'
    )


@pytest.mark.parametrize(
    "message, tokens",
    [
        ("change my default repo from a/b to a/c", ["a/b", "a/c"]),
        ('from "Acme/api" to (acme/web).', ["Acme/api", "acme/web"]),
        ("set my default repo to a/c", ["a/c"]),
        ("set it to A/C not a/c", ["A/C"]),
        ("my default repo should be test-piper-morgan", []),
        # Not owner/name: a link has more than one slash.
        ("set my default repo to https://github.com/a/c", []),
        # As it falls: a slash date reads as a second repository, which asks. It only
        # stops a write.
        ("set my default repo to a/c by 12/30", ["a/c", "12/30"]),
    ],
)
def test_the_tokens_are_closed_word_checks(message, tokens):
    assert _owner_name_tokens(message) == tokens


# --- the router's road, through the consent gate ---------------------------------------


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "message, router_args",
    [
        ("change my default repo from a/b to a/c", {}),
        # Whatever the router read, the handler reads the message: it asks.
        ("change my default repo from a/b to a/c", {"repo": "a/c"}),
    ],
    ids=["no arguments", "the router named a/c"],
)
async def test_the_router_road_asks_too(boundary, monkeypatch, message, router_args):  # noqa: F811
    """The router names ``set_default_repo`` and the operation is live, so the consent
    gate runs first. It lets a direct request through, and the handler asks."""
    from services.intent_service import inversion_live
    from services.intent_service import inversion_router as ir
    from services.intent_service.inversion_router import RoutingDecision

    async def _route(msg, session_state=None, **kwargs):
        return RoutingDecision(
            outcome="operation", operation="set_default_repo", confidence=0.95, args=router_args
        )

    written = []

    async def _set(user_id, full_name, source=None):
        written.append(full_name)

    writer = MagicMock()
    writer.set_default_repo = _set
    monkeypatch.setenv(inversion_live.LIVE_CATEGORIES_ENV, "set_default_repo")
    monkeypatch.setattr(ir, "route", _route)
    svc = _service(category="query", action="set_default_repo")
    with (
        patch("services.connectors.config_service.ConnectorConfigService", return_value=writer),
        patch("services.database.session_factory.AsyncSessionFactory.session_scope") as scope,
    ):
        scope.return_value.__aenter__ = AsyncMock(return_value=MagicMock())
        scope.return_value.__aexit__ = AsyncMock(return_value=False)
        out = await svc.process_intent(
            message=message, session_id="s-2875-router", user_id=_GATE_USER
        )

    assert out.message == CXO_LINE
    assert written == []
