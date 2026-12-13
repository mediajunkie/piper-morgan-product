"""One rule for "is this path on an exempt list" (2610).

Three middlewares keep a list of paths they let through: the auth middleware
(no session needed), the usage cap (not counted against the rate limit) and the
intent monitor (not natural-language input). Each list is matched here, so an
entry means the same thing in all three and in the lints that read them.
"""

from typing import Iterable


def path_is_exempt(path: str, entries: Iterable[str]) -> bool:
    """True when `path` is one of `entries` or sits under one.

    An entry matches itself and any path below it at a "/" boundary: "/setup"
    matches "/setup" and "/setup/step", never "/setupx". The entry "/" matches
    the root page alone. A caller and the test
    that checks its list both call this, so the list that is checked is the list
    that is enforced.
    """
    for entry in entries:
        if path == entry:
            return True
        folder = entry.rstrip("/")
        # A bare "/" entry means the root page only. Without this it would read as
        # "everything under the root" and exempt every path.
        if folder and path.startswith(folder + "/"):
            return True
    return False
