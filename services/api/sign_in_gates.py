"""The per-address gates in front of sign-in and of invite and reset codes (issue 2653).

The counting is ``services/auth/sign_in_limit.py``; this file turns its answers into the
replies a person reads. Each ``reserve_*`` here counts the try BEFORE the password or code
is looked at and returns the address it counted against, which the caller hands back to
the matching ``release_*`` when the password or code was good.

Refusals are CXO's lines, the same whether or not any account or code exists. The store
being unreachable refuses too (fail closed), with its own line.
"""

import structlog
from fastapi import status
from starlette.requests import Request

from services.api.client_address import client_address
from services.api.errors import (
    CODE_COULD_NOT_BE_CHECKED_MESSAGE,
    CODE_TRIES_LIMITED_MESSAGE,
    SIGN_IN_COULD_NOT_BE_CHECKED_MESSAGE,
    SIGN_IN_LIMITED_MESSAGE,
    UserFacingHTTPException,
)
from services.auth import sign_in_limit

logger = structlog.get_logger(__name__)


def address_for_limit(request: Request) -> str:
    """The caller's address by the one rule (issue 2644). On the platform with its header
    missing this is the socket's peer address, as the usage cap does it; one line says so,
    with no address in it."""
    address, platform_header_missing = client_address(request)
    if platform_header_missing:
        logger.warning("sign_in_limit_address_header_missing")
    return address


async def reserve_sign_in_address(request: Request) -> str:
    """Count this sign-in try against the caller's address. Raises CXO's 429 when the
    address has had too many, and the 503 when the count cannot be kept."""
    address = address_for_limit(request)
    try:
        wait = await sign_in_limit.reserve_address(address)
    except sign_in_limit.SignInLimitUnavailable:
        raise UserFacingHTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=SIGN_IN_COULD_NOT_BE_CHECKED_MESSAGE,
            headers={"Retry-After": "120"},
        )
    if wait > 0:
        raise UserFacingHTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail=SIGN_IN_LIMITED_MESSAGE,
            headers={"Retry-After": str(wait)},
        )
    return address


async def reserve_code_try(request: Request) -> str:
    """Count this invite-code or reset-code try against the caller's address. Raises
    CXO's 429 when the address has had too many, and the 503 when the count cannot be
    kept. (The setup page's invite check swaps the 503's line for its own older one, so
    that page has one sentence for "the check couldn't run": CXO, mail 01M9PSFH7S.)"""
    address = address_for_limit(request)
    try:
        wait = await sign_in_limit.reserve_code_try(address)
    except sign_in_limit.SignInLimitUnavailable:
        raise UserFacingHTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=CODE_COULD_NOT_BE_CHECKED_MESSAGE,
            headers={"Retry-After": "120"},
        )
    if wait > 0:
        raise UserFacingHTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail=CODE_TRIES_LIMITED_MESSAGE,
            headers={"Retry-After": str(wait)},
        )
    return address
