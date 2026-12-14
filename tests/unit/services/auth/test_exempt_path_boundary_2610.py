"""2610, item 1: an auth-exempt entry matches itself and what sits under it, at a "/".

Before this, the middleware matched with a bare `startswith`, so "/setup" also
exempted any path that merely began with those letters, while the 1308 lint
modelled the narrower "/"-boundary rule. One function now decides for both.
"""

from unittest.mock import MagicMock

import pytest

from services.api.exempt_paths import path_is_exempt
from services.auth.auth_middleware import DEFAULT_EXCLUDE_PATHS, AuthMiddleware


def _letters_only(path: str) -> bool:
    """The old rule: any path beginning with an entry's letters."""
    return any(path.startswith(entry) for entry in DEFAULT_EXCLUDE_PATHS)


def _all_paths(routes, prefix=""):
    """Every route path the app serves, with a mount's prefix joined to its children."""
    for route in routes:
        path = getattr(route, "path", None)
        if path is None:
            continue
        full = prefix + path
        yield full
        children = getattr(route, "routes", None)
        if children:
            yield from _all_paths(children, full.rstrip("/"))


def test_the_list_is_not_empty():
    assert len(DEFAULT_EXCLUDE_PATHS) >= 20


@pytest.mark.parametrize("entry", DEFAULT_EXCLUDE_PATHS)
def test_an_entry_exempts_itself_and_what_is_under_it(entry):
    bare = entry.rstrip("/")
    assert path_is_exempt(bare + "/", DEFAULT_EXCLUDE_PATHS)
    assert path_is_exempt(bare + "/x", DEFAULT_EXCLUDE_PATHS)
    if not entry.endswith("/"):
        assert path_is_exempt(entry, DEFAULT_EXCLUDE_PATHS)


@pytest.mark.parametrize("entry", DEFAULT_EXCLUDE_PATHS)
@pytest.mark.parametrize("tail", ["x", "-x", "_x", ".x", "2"])
def test_an_entry_does_not_exempt_a_path_that_only_starts_with_its_letters(entry, tail):
    assert not path_is_exempt(entry.rstrip("/") + tail, DEFAULT_EXCLUDE_PATHS)


def test_a_folder_entry_does_not_exempt_its_bare_name():
    # "/static/" covers files under it; "/static" alone is not a file and stays behind auth.
    assert not path_is_exempt("/static", ["/static/"])
    assert path_is_exempt("/static/app.css", ["/static/"])


def test_the_matcher_reads_only_the_entries_it_is_given():
    assert path_is_exempt("/a/b", ["/a"])
    assert not path_is_exempt("/ab", ["/a"])
    assert not path_is_exempt("/a", [])
    assert not path_is_exempt("", ["/a"])


@pytest.mark.parametrize(
    "path, exempt",
    [
        ("/setup", True),
        ("/setup/step", True),
        ("/setupx", False),
        ("/health", True),
        ("/health/metrics", True),
        ("/healthz", False),
        ("/docs/oauth2-redirect", True),
        ("/docsearch", False),
        ("/api/v1/intent", True),
        ("/api/v1/intents", False),
        ("/api/v1/workflows/abc", True),
        ("/api/v1/workflows-admin", False),
        ("/api/v1/setup/slack/oauth/callback", True),
        ("/api/v1/setup-reset", False),
        ("/reset-password", True),
        ("/reset-password-admin", False),
        ("/.well-known/oauth-authorization-server/mcp/oauth", True),
        ("/mcp/oauth/authorize", False),
        ("/mcp/oauth/tokens", False),
    ],
)
def test_the_middleware_decides_with_the_same_rule(path, exempt):
    middleware = AuthMiddleware(app=None, jwt_service=MagicMock())
    assert middleware._should_exclude_path(path) is exempt
    assert path_is_exempt(path, DEFAULT_EXCLUDE_PATHS) is exempt


def test_no_served_route_was_exempt_by_its_letters_alone():
    """Walk the route table: the narrower rule takes the exemption from no route that had it."""
    from web.app import app

    paths = sorted(set(_all_paths(app.routes)))
    assert len(paths) > 100, f"the walk found only {len(paths)} paths; it is not reading the app"
    lost = [p for p in paths if _letters_only(p) and not path_is_exempt(p, DEFAULT_EXCLUDE_PATHS)]
    assert lost == [], (
        "these served routes were exempt only because their path begins with an exempt "
        f"entry's letters, and now need a session: {lost}. Decide each one on purpose."
    )
    gained = [p for p in paths if path_is_exempt(p, DEFAULT_EXCLUDE_PATHS) and not _letters_only(p)]
    assert gained == []
