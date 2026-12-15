"""Issue 2597: a start through main.py initializes the service container once.

ServiceContainer stopped being a singleton in issue 322. From then on the app's
start-up phase built a fresh container, found it uninitialized and initialized it,
although main.py had just initialized its own: two sets of services per start, the
first dropped. main.py now hands its container to the app, and the phase uses the
one it finds.
"""

from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

import pytest

from services.container import ServiceContainer
from web.startup import ServiceContainerPhase


def _app(**state):
    return SimpleNamespace(state=SimpleNamespace(**state))


def _initialized_container() -> ServiceContainer:
    container = ServiceContainer()
    container._initialized = True
    return container


@pytest.mark.asyncio
async def test_phase_reuses_the_container_main_handed_over():
    handed = _initialized_container()
    app = _app(service_container=handed)

    with (
        patch.object(ServiceContainer, "initialize", new=AsyncMock()) as init,
        patch("services.container.ServiceContainer", wraps=ServiceContainer) as built,
    ):
        await ServiceContainerPhase.startup(app)

    assert app.state.service_container is handed
    init.assert_not_awaited()
    built.assert_not_called()


@pytest.mark.asyncio
async def test_phase_builds_and_initializes_one_when_none_was_handed_over():
    """``uvicorn web.app:app`` and test apps: nothing on app.state."""
    app = _app()

    with patch.object(ServiceContainer, "initialize", new=AsyncMock()) as init:
        await ServiceContainerPhase.startup(app)

    assert isinstance(app.state.service_container, ServiceContainer)
    init.assert_awaited_once()


@pytest.mark.asyncio
async def test_phase_initializes_a_handed_container_that_is_not_initialized():
    handed = ServiceContainer()
    app = _app(service_container=handed)

    with patch.object(ServiceContainer, "initialize", new=AsyncMock()) as init:
        await ServiceContainerPhase.startup(app)

    assert app.state.service_container is handed
    init.assert_awaited_once()


@pytest.mark.asyncio
async def test_a_none_on_app_state_is_treated_as_nothing_handed_over():
    app = _app(service_container=None)

    with patch.object(ServiceContainer, "initialize", new=AsyncMock()) as init:
        await ServiceContainerPhase.startup(app)

    assert isinstance(app.state.service_container, ServiceContainer)
    init.assert_awaited_once()


def test_main_hands_its_container_to_the_app_that_serves():
    import main
    from web.app import app

    marker = object()
    had = hasattr(app.state, "service_container")
    before = getattr(app.state, "service_container", None)
    try:
        main.hand_container_to_app(marker)
        assert app.state.service_container is marker
    finally:
        if had:
            app.state.service_container = before
        else:
            del app.state.service_container
