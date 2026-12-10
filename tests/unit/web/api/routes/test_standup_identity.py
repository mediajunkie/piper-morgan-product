"""The standup is always the signed-in account's own.

`POST /api/v1/standup/generate` takes its identity from the session and from nowhere
else. A body `user_id` is accepted only when it names the session's account; with no
session there is no standup, whatever the route's REQUIRE_AUTH test flag says. The
standup prefix is not on the middleware's exempt list.

Conditions: HOST and Arch, 2026-12-08.
"""

from __future__ import annotations

from types import SimpleNamespace
from unittest.mock import AsyncMock, patch
from uuid import UUID

import pytest

from services.api.errors import APIError
from services.auth import auth_middleware
from web.api.routes import standup
from web.api.routes.standup import StandupRequest, generate_standup

MINE = UUID("11111111-1111-4111-8111-111111111111")
THEIRS = UUID("22222222-2222-4222-8222-222222222222")


class _Refused(Exception):
    """Stops the route right after the service is asked, so no formatting runs."""


def _service():
    service = SimpleNamespace()
    service.orchestrate_standup_workflow = AsyncMock(side_effect=_Refused())
    return service


def _session(user_id=MINE):
    return SimpleNamespace(user_id=user_id, sub=str(user_id))


async def _asked_for(request: StandupRequest, current_user) -> str:
    """The user_id the service was asked for. The route turns the stand-in's error
    into its 500 answer, which is fine: only the call is read here."""
    service = _service()
    await generate_standup(request=request, service=service, current_user=current_user)
    service.orchestrate_standup_workflow.assert_awaited_once()
    return service.orchestrate_standup_workflow.await_args.kwargs["user_id"]


async def test_no_body_id_uses_the_sessions_account():
    assert await _asked_for(StandupRequest(), _session()) == str(MINE)


async def test_the_same_id_in_the_body_passes():
    assert await _asked_for(StandupRequest(user_id=str(MINE)), _session()) == str(MINE)


@pytest.mark.parametrize("named", [str(THEIRS), "default", "", "admin"])
async def test_another_id_in_the_body_is_refused_and_the_service_is_never_asked(named):
    service = _service()
    with pytest.raises(APIError) as refused:
        await generate_standup(
            request=StandupRequest(user_id=named), service=service, current_user=_session()
        )
    assert refused.value.status_code == 403
    assert refused.value.error_code == "PERMISSION_DENIED"
    service.orchestrate_standup_workflow.assert_not_awaited()
    # the refusal carries neither account's id
    assert str(THEIRS) not in str(refused.value.details)
    assert str(MINE) not in str(refused.value.details)


@pytest.mark.parametrize("body_id", [None, str(THEIRS), str(MINE)])
async def test_no_session_is_401_and_the_body_id_is_never_used(body_id):
    service = _service()
    with pytest.raises(APIError) as refused:
        await generate_standup(
            request=StandupRequest(user_id=body_id), service=service, current_user=None
        )
    assert refused.value.status_code == 401
    assert refused.value.error_code == "AUTHENTICATION_REQUIRED"
    service.orchestrate_standup_workflow.assert_not_awaited()


async def test_the_test_flag_cannot_choose_an_identity():
    """With REQUIRE_AUTH off the dependency hands the route no session. The route must
    then refuse; it used to take the body's id."""
    with patch.object(standup, "REQUIRE_AUTH", False):
        session = await standup.get_current_user_optional(
            request=SimpleNamespace(cookies={}), credentials=None
        )
        assert session is None
        service = _service()
        with pytest.raises(APIError) as refused:
            await generate_standup(
                request=StandupRequest(user_id=str(THEIRS)), service=service, current_user=session
            )
    assert refused.value.status_code == 401
    service.orchestrate_standup_workflow.assert_not_awaited()


def test_the_route_reads_no_identity_from_the_body():
    """Source pin: the only read of `request.user_id` is the comparison that refuses."""
    import inspect

    source = inspect.getsource(generate_standup)
    reads = [line.strip() for line in source.splitlines() if "request.user_id" in line]
    assert reads == ["if request.user_id is not None and str(request.user_id) != user_id:"], reads
    assert "user_id = str(current_user.user_id)" in source


@pytest.mark.parametrize(
    "path",
    [
        "/api/v1/standup/generate",
        "/api/v1/standup/today",
        "/api/v1/standup/modes",
        "/api/v1/standup/formats",
        "/api/v1/standup/health",
        "/api/v1/standup",
        "/api/v1/standup/anything-added-later",
    ],
)
def test_no_standup_path_is_exempt_from_the_middleware(path):
    assert not any(path.startswith(prefix) for prefix in auth_middleware.DEFAULT_EXCLUDE_PATHS)
    assert "/api/v1/standup" not in auth_middleware.EXEMPT_OPTIONAL_AUTH_PATHS
    assert not any(
        key.startswith("/api/v1/standup") for key in auth_middleware.AUTH_EXEMPT_JUSTIFIED
    )


def test_every_standup_route_that_reads_an_account_depends_on_the_session():
    """A route on this router that takes an account must take it from the session
    dependency. The three descriptive routes take nothing."""
    takes_session = set()
    for route in standup.router.routes:
        names = {dep.call.__name__ for dep in route.dependant.dependencies if dep.call}
        if "get_current_user_optional" in names:
            takes_session.add(route.path)
    assert takes_session == {"/api/v1/standup/generate", "/api/v1/standup/today"}
    assert {route.path for route in standup.router.routes} == takes_session | {
        "/api/v1/standup/modes",
        "/api/v1/standup/formats",
        "/api/v1/standup/health",
    }
