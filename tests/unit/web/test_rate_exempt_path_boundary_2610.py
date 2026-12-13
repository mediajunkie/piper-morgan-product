"""2610: the usage cap's rate-exempt list matches at a "/" boundary too.

A path that is rate-exempt is not counted against the per-minute limit, so an
entry that matched by its letters alone ("/health" also letting "/healthx"
through) would be a limit that a later route could miss without anyone choosing it.
"""

import pytest

from services.api.exempt_paths import path_is_exempt
from web.middleware.usage_cap_middleware import RATE_EXEMPT_PATHS, UsageCapMiddleware


def _letters_only(path: str) -> bool:
    return any(path.startswith(entry) for entry in RATE_EXEMPT_PATHS)


def _all_paths(routes, prefix=""):
    for route in routes:
        path = getattr(route, "path", None)
        if path is None:
            continue
        full = prefix + path
        yield full
        children = getattr(route, "routes", None)
        if children:
            yield from _all_paths(children, full.rstrip("/"))


def test_the_list_is_the_four_known_entries():
    assert RATE_EXEMPT_PATHS == ["/health", "/api/v1/health", "/static/", "/assets/"]


@pytest.mark.parametrize("entry", RATE_EXEMPT_PATHS)
def test_an_entry_exempts_what_is_under_it(entry):
    middleware = UsageCapMiddleware(app=None)
    assert middleware._is_exempt(entry.rstrip("/") + "/x")
    if not entry.endswith("/"):
        assert middleware._is_exempt(entry)


@pytest.mark.parametrize("entry", RATE_EXEMPT_PATHS)
@pytest.mark.parametrize("tail", ["x", "-x", "_x", ".x", "2"])
def test_an_entry_does_not_exempt_a_path_that_only_starts_with_its_letters(entry, tail):
    middleware = UsageCapMiddleware(app=None)
    assert not middleware._is_exempt(entry.rstrip("/") + tail)


def test_a_list_given_to_the_middleware_is_matched_the_same_way():
    middleware = UsageCapMiddleware(app=None, rate_exempt_paths=["/ping"])
    assert middleware._is_exempt("/ping")
    assert middleware._is_exempt("/ping/deep")
    assert not middleware._is_exempt("/pingpong")
    assert not middleware._is_exempt("/health")


def test_no_served_route_was_rate_exempt_by_its_letters_alone():
    from web.app import app

    paths = sorted(set(_all_paths(app.routes)))
    assert len(paths) > 100, f"the walk found only {len(paths)} paths; it is not reading the app"
    lost = [p for p in paths if _letters_only(p) and not path_is_exempt(p, RATE_EXEMPT_PATHS)]
    assert lost == [], (
        "these served routes skipped the rate limit only because their path begins with "
        f"an exempt entry's letters, and are now counted: {lost}. Decide each one on purpose."
    )
    gained = [p for p in paths if path_is_exempt(p, RATE_EXEMPT_PATHS) and not _letters_only(p)]
    assert gained == []
