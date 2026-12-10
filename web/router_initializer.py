"""
Router Initialization Factory for web/app.py

Purpose: Centralize and consolidate router mounting logic to eliminate code duplication.
Previously, each router required 5-10 lines of try/catch boilerplate.
This module provides a clean factory interface.

Issue #385 - INFR-MAINT-REFACTOR (original), #719 (dead code cleanup)
"""

import structlog

logger = structlog.get_logger()


def router_key(router) -> tuple:
    """What a router mounts, as a value: its prefix and each route's path and methods.
    Two routers with the same key would add the same routes."""
    return (
        getattr(router, "prefix", ""),
        tuple(
            sorted(
                (getattr(route, "path", ""), tuple(sorted(getattr(route, "methods", None) or ())))
                for route in router.routes
            )
        ),
    )


def include_router_once(app, router) -> bool:
    """Include ``router`` in ``app`` unless a router with the same routes was already
    included through this function. Returns True when it was included now.

    Issue 2585. Some routers are mounted from the app's lifespan, which runs every time
    the app starts, and ``include_router`` both appends the router's routes and wraps
    the app's lifespan in one more layer. A second start of the same app (every
    ``with TestClient(app)`` in the test suite) used to add the routes again and nest
    the lifespan one level deeper per router, until start-up hit Python's recursion
    limit after about sixty starts in one process. The record lives on ``app.state``,
    which outlives a lifespan, so a restart of the same app adds nothing.

    The key is the router's prefix and each route's path and methods. It does NOT
    include a route's dependencies. A rebuilt router with the same routes and
    different auth dependencies is therefore skipped, and the first one stays
    mounted: do not rely on this function to re-mount a router with stronger auth
    (HOST, 2026-12-09).
    """
    seen = getattr(app.state, "mounted_router_keys", None)
    if seen is None:
        seen = set()
        app.state.mounted_router_keys = seen
    key = router_key(router)
    if key in seen:
        return False
    app.include_router(router)
    seen.add(key)
    return True


class RouterInitializer:
    """Factory for mounting API routers with consistent error handling.

    Usage: RouterInitializer.mount_router(app, "web.api.routes.auth", "router", "Auth API")

    Routers are mounted individually in web/app.py and web/startup.py.
    """

    @staticmethod
    def mount_router(app, import_path: str, router_var_name: str, description: str) -> bool:
        """
        Mount a single router with consistent error handling.

        Args:
            app: FastAPI application instance
            import_path: Module path (e.g., "web.api.routes.auth")
            router_var_name: Variable name in module (e.g., "router")
            description: Human-readable description for logging

        Returns:
            True if mounted successfully, False otherwise
        """
        try:
            # Import the module
            module = __import__(import_path, fromlist=[router_var_name])

            # Get the router from the module
            router = getattr(module, router_var_name)

            # Mount the router, once per app (issue 2585: this is also called from the
            # lifespan, which runs on every start).
            if include_router_once(app, router):
                logger.info(f"✅ {description} router mounted", module=import_path)
            else:
                logger.debug(f"{description} router already mounted", module=import_path)
            return True

        except Exception as e:
            logger.error(
                f"⚠️ Failed to mount {description} router",
                module=import_path,
                error=str(e),
            )
            return False
