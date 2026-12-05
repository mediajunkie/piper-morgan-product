"""Issue 2533: a self-hosted copy never listens on a network address over plain HTTP.

Until this module, ``main.py`` bound whatever ``PIPER_HOST`` said. Owner setup refuses a
wide bind (issue 2474), but once setup was done nothing did, and the session cookies get
``Secure`` only when the request arrives as HTTPS. So a copy started on a network address
sent its sign-in token in the clear.

The supported way to let other people use a copy (Arch's ruling, 2026-12-05): the app
stays reachable only through an HTTPS front the owner runs, and the owner says so with
``PIPER_HTTPS_FRONT=1`` and a ``PIPER_BASE_URL`` whose scheme is ``https``.

HOST's guard shapes (2026-12-05):

1. On a self-hosted copy (``is_hosted_deployment()`` is False) a bind that is not
   loopback is refused at every start, not only before setup, unless the owner opted in.
   Hosted is untouched: its container binds wide on purpose.
2. The opt-in is two things: ``PIPER_HTTPS_FRONT=1`` AND an https ``PIPER_BASE_URL``. The
   line says which is missing.
3. The opt-in lives in no shipped file, example or default. Nothing here sets it.
4. The guard cannot see whether TLS really ends in front. The opt-in is the owner's
   statement, not a check; the guide says so. The guard also does not run when Piper
   itself runs in a container: ``is_hosted_deployment()`` is True wherever
   ``/.dockerenv`` exists, and HOST ruled (2026-12-05) that hosted keeps its one
   definition. The self-host guide runs Piper with Python on the owner's machine and
   uses Docker only for the data services, so every path the guide describes is
   covered; an owner who puts the app in a container controls exposure by how the port
   is published (on 127.0.0.1 only), and the guide's section says that.
5. With the opt-in set, both session cookies carry ``Secure`` always
   (``secure_cookies_always``; read by ``session_cookies.is_https_request``). A front that
   drops ``X-Forwarded-Proto`` then fails closed: no cookie is kept, plainly broken,
   rather than a cookie without ``Secure``. Consequence: with the opt-in set the owner
   signs in through the HTTPS address too.

No value is ever printed (HOST): not the setting's, not the base URL's. The base URL is
parsed with ``urllib.parse.urlsplit`` and only its scheme is compared, so ``https://``
inside a path or userinfo cannot pass, and a URL that carries a password cannot leak
through a refusal line. The three lines are CXO's final text (2026-12-05).
"""

from __future__ import annotations

import os
from typing import Optional
from urllib.parse import urlsplit

from services.auth.owner_first_signup import is_loopback_bind
from services.infrastructure.deployment import is_hosted_deployment

SETTING = "PIPER_HTTPS_FRONT"
BASE_URL_SETTING = "PIPER_BASE_URL"

# CXO, 2026-12-05 (final). Statements; each says what was refused and what to do.
REFUSED_NO_OPT_IN_LINE = (
    "Piper didn't start: PIPER_HOST is set to a network address, and without HTTPS your "
    "sign-in would cross the network in the clear. To serve it to other people, put an "
    "HTTPS front in front of Piper and set PIPER_HTTPS_FRONT=1. The guide's "
    '"Serving it to a team" section says how. To use Piper only on this machine, remove '
    "PIPER_HOST."
)
REFUSED_BASE_URL_NOT_HTTPS_LINE = (
    "Piper didn't start: PIPER_HTTPS_FRONT says HTTPS ends in front of Piper, but "
    'PIPER_BASE_URL doesn\'t start with "https://". Set PIPER_BASE_URL to the https:// '
    "address people will use."
)
REFUSED_SET_BUT_NOT_ONE_LINE = (
    "Piper didn't start: PIPER_HTTPS_FRONT is set, but only the value 1 turns it on, so "
    "Piper counts it as off. Set it to 1, or remove it."
)


def requested() -> bool:
    """The owner said HTTPS ends in front of Piper: the setting is exactly ``1``.
    Read per call."""
    return (os.getenv(SETTING) or "").strip() == "1"


def set_but_not_one() -> bool:
    """The setting has a value and it is not ``1``: off. The value is never printed."""
    value = (os.getenv(SETTING) or "").strip()
    return bool(value) and value != "1"


def base_url_is_https() -> bool:
    """Whether ``PIPER_BASE_URL``'s PARSED scheme is ``https``. Unset, unparseable or any
    other scheme: False. Only the scheme is looked at; nothing of the value is returned."""
    try:
        return urlsplit((os.getenv(BASE_URL_SETTING) or "").strip()).scheme.lower() == "https"
    except ValueError:
        return False


def startup_refusal(bind_host: Optional[str]) -> Optional[str]:
    """The line to print before exiting, or None when Piper may start.

    None on a hosted deployment and on a loopback bind, whatever the settings say: a
    loopback bind needs nothing, and the three lines fire only on a wide bind.
    """
    if is_hosted_deployment() or is_loopback_bind(bind_host):
        return None
    if set_but_not_one():
        return REFUSED_SET_BUT_NOT_ONE_LINE
    if not requested():
        return REFUSED_NO_OPT_IN_LINE
    if not base_url_is_https():
        return REFUSED_BASE_URL_NOT_HTTPS_LINE
    return None


def secure_cookies_always() -> bool:
    """HOST's point 5: with the opt-in set, session cookies carry ``Secure`` whatever the
    request's scheme or forwarded header says."""
    return requested()
