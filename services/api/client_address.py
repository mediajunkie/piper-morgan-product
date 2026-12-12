"""Where a request's client address is read from (issue 2644, Arch and HOST, 2026-12-12).

One rule, used by everything that keys on or records a caller's address:

- On the hosting platform (``FLY_APP_NAME`` set, read at call time) it is the header the
  platform's proxy adds, ``Fly-Client-IP``.
- Anywhere else (a local run, tests, another host) it is the socket's peer address, and
  that header is ignored.
- On the platform with the header missing or blank it is the socket's peer address, and
  the second value returned says so.
- No forwarded-for value is ever read.

The socket's peer address is trustworthy only because the server does not rewrite it from
request headers: uvicorn's proxy-header handling trusts 127.0.0.1 alone unless told
otherwise. Never set ``FORWARDED_ALLOW_IPS="*"`` (or ``forwarded_allow_ips``); that would
let a caller choose this address again (Arch, 2026-12-12).
"""

import os
from typing import Tuple

from starlette.requests import Request

# Starlette's header lookup ignores case.
PLATFORM_CLIENT_ADDRESS_HEADER = "fly-client-ip"


def client_address(request: Request) -> Tuple[str, bool]:
    """Return ``(address, platform_header_missing)`` for this request.

    ``platform_header_missing`` is True only on the platform when its header is absent or
    blank; the address is then the socket's peer address.
    """
    socket_address = request.client.host if request.client else "unknown"
    if not os.environ.get("FLY_APP_NAME"):
        return socket_address, False
    platform_address = (request.headers.get(PLATFORM_CLIENT_ADDRESS_HEADER) or "").strip()
    if not platform_address:
        return socket_address, True
    return platform_address, False
