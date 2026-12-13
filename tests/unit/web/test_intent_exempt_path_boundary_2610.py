"""2610: the intent monitor's exempt list matches at a "/" boundary, and "/" is the root page.

This middleware only watches (it logs, and marks natural-language endpoints); it
never blocks. Its exempt list is still read as the statement of which surfaces
are not natural-language input, so it is matched by the same rule as the others.
"""

import pytest

from services.api.exempt_paths import path_is_exempt
from web.middleware.intent_enforcement import IntentEnforcementMiddleware

ENTRIES = IntentEnforcementMiddleware.EXEMPT_PATHS
NOT_ROOT = [entry for entry in ENTRIES if entry != "/"]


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


def test_the_root_entry_is_in_the_list_and_means_the_root_page_alone():
    middleware = IntentEnforcementMiddleware(app=None)
    assert "/" in ENTRIES
    assert middleware._is_exempt("/")
    assert not middleware._is_exempt("/api/v1/todos")
    assert not middleware._is_exempt("/anything")


def test_a_bare_root_entry_never_exempts_every_path():
    assert path_is_exempt("/", ["/"])
    assert not path_is_exempt("/x", ["/"])
    assert not path_is_exempt("/x/y", ["/"])
    assert not path_is_exempt("/x", [""])
    assert not path_is_exempt("/x", ["//"])


@pytest.mark.parametrize("entry", NOT_ROOT)
def test_an_entry_exempts_itself_and_what_is_under_it(entry):
    middleware = IntentEnforcementMiddleware(app=None)
    assert middleware._is_exempt(entry)
    assert middleware._is_exempt(entry.rstrip("/") + "/x")


@pytest.mark.parametrize("entry", NOT_ROOT)
@pytest.mark.parametrize("tail", ["x", "-x", "_x", ".x", "2"])
def test_an_entry_does_not_exempt_a_path_that_only_starts_with_its_letters(entry, tail):
    middleware = IntentEnforcementMiddleware(app=None)
    assert not middleware._is_exempt(entry.rstrip("/") + tail)


def test_the_natural_language_list_still_matches_by_its_letters():
    # A list that enforces, not one that exempts: a wider match is the safe direction (Arch).
    middleware = IntentEnforcementMiddleware(app=None)
    assert middleware._is_nl_endpoint("/api/v1/intent")
    assert middleware._is_nl_endpoint("/api/v1/intentx")


def test_no_served_route_was_exempt_by_its_letters_alone():
    from web.app import app

    paths = sorted(set(_all_paths(app.routes)))
    assert len(paths) > 100, f"the walk found only {len(paths)} paths; it is not reading the app"
    by_letters = [p for p in paths if any(p.startswith(entry) for entry in NOT_ROOT)]
    assert by_letters, "expected some served routes under the exempt entries"
    lost = [p for p in by_letters if not path_is_exempt(p, ENTRIES)]
    assert lost == [], (
        "these served routes read as exempt only because their path begins with an "
        f"entry's letters: {lost}. Decide each one on purpose."
    )
