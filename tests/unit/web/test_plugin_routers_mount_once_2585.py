"""Issue 2585: a router is mounted once per app, however often the app starts.

Two start-up phases run every time the app's lifespan starts: the plugin phase and
the API-router phase (standup, learning, health, API keys). Each used to call
``include_router`` on every start, which appended the routes again and wrapped the
app's lifespan one level deeper each time: eight levels and 24 routes per start. In the full suite the
one shared app starts many times, and start-up eventually hit Python's recursion limit:
ten integration tests errored in set-up under coverage, and about sixty starts in one
process reproduce it with no coverage at all.
"""

from __future__ import annotations

import sys

from fastapi import APIRouter, FastAPI
from fastapi.testclient import TestClient

from web.router_initializer import RouterInitializer, include_router_once
from web.router_initializer import router_key as _plugin_router_key
from web.startup import APIRouterMountingPhase, _mount_plugin_routers_once


def _router(prefix: str, *paths: str) -> APIRouter:
    router = APIRouter(prefix=prefix)
    for path in paths:

        @router.get(path)
        async def handler():  # pragma: no cover - never called
            return {}

    return router


def _paths(app: FastAPI) -> list[str]:
    return sorted(route.path for route in app.router.routes if route.path.startswith("/api/"))


def test_a_second_start_adds_no_routes_and_does_not_wrap_the_lifespan_again():
    app = FastAPI()
    routers = [
        _router("/api/v1/integrations/one", "/status"),
        _router("/api/v1/integrations/two", "/status", "/sync"),
    ]

    assert _mount_plugin_routers_once(app, routers) == 2
    paths_after_first = _paths(app)
    lifespan_after_first = app.router.lifespan_context
    assert paths_after_first == [
        "/api/v1/integrations/one/status",
        "/api/v1/integrations/two/status",
        "/api/v1/integrations/two/sync",
    ]

    for _ in range(5):
        assert _mount_plugin_routers_once(app, routers) == 0
    assert _paths(app) == paths_after_first
    assert app.router.lifespan_context is lifespan_after_first


def test_a_rebuilt_router_with_the_same_routes_counts_as_mounted():
    """A plugin may hand back a new router object after a reload. Same routes, same
    key: it is not mounted twice."""
    app = FastAPI()
    assert _mount_plugin_routers_once(app, [_router("/api/v1/integrations/one", "/status")]) == 1
    rebuilt = _router("/api/v1/integrations/one", "/status")
    assert _plugin_router_key(rebuilt) == _plugin_router_key(
        _router("/api/v1/integrations/one", "/status")
    )
    assert _mount_plugin_routers_once(app, [rebuilt]) == 0
    assert _paths(app) == ["/api/v1/integrations/one/status"]


def test_a_router_with_new_routes_is_still_mounted():
    app = FastAPI()
    assert _mount_plugin_routers_once(app, [_router("/api/v1/integrations/one", "/status")]) == 1
    assert (
        _mount_plugin_routers_once(app, [_router("/api/v1/integrations/one", "/status", "/sync")])
        == 1
    )
    assert "/api/v1/integrations/one/sync" in _paths(app)


def test_an_empty_router_is_mounted_once_too():
    """`include_router` wraps the lifespan even for a router with no routes."""
    app = FastAPI()
    empty = APIRouter(prefix="/api/v1/integrations/none")
    assert _mount_plugin_routers_once(app, [empty]) == 1
    wrapped = app.router.lifespan_context
    assert _mount_plugin_routers_once(app, [empty]) == 0
    assert app.router.lifespan_context is wrapped


def test_two_apps_keep_separate_records():
    first, second = FastAPI(), FastAPI()
    router = _router("/api/v1/integrations/one", "/status")
    assert _mount_plugin_routers_once(first, [router]) == 1
    assert _mount_plugin_routers_once(second, [router]) == 1


def test_many_starts_of_one_app_stay_far_from_the_recursion_limit():
    """The failure itself, in small: start one app's lifespan many more times than the
    old code survived, with a recursion limit low enough that the old nesting (one
    level per router per start) would have crossed it within a few starts."""
    from contextlib import asynccontextmanager

    routers = [_router(f"/api/v1/integrations/p{i}", "/status") for i in range(4)]

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        _mount_plugin_routers_once(app, routers)
        yield

    app = FastAPI(lifespan=lifespan)
    limit = sys.getrecursionlimit()
    sys.setrecursionlimit(400)
    try:
        for _ in range(120):
            with TestClient(app):
                pass
    finally:
        sys.setrecursionlimit(limit)
    assert len(_paths(app)) == 4


def test_mount_router_by_name_is_once_per_app_too():
    app = FastAPI()
    assert RouterInitializer.mount_router(app, "web.api.routes.health", "router", "Health API")
    routes, lifespan = len(app.router.routes), app.router.lifespan_context
    for _ in range(3):
        assert RouterInitializer.mount_router(app, "web.api.routes.health", "router", "Health API")
    assert len(app.router.routes) == routes
    assert app.router.lifespan_context is lifespan


async def test_the_api_router_phase_adds_nothing_on_a_second_start():
    """The phase that mounts standup, learning, health and API keys from the lifespan."""
    app = FastAPI()
    await APIRouterMountingPhase.startup(app)
    routes, lifespan = len(app.router.routes), app.router.lifespan_context
    assert routes > 4
    for _ in range(3):
        await APIRouterMountingPhase.startup(app)
    assert len(app.router.routes) == routes
    assert app.router.lifespan_context is lifespan


def test_include_router_once_says_whether_it_included():
    app = FastAPI()
    router = _router("/api/v1/integrations/one", "/status")
    assert include_router_once(app, router) is True
    assert include_router_once(app, router) is False
