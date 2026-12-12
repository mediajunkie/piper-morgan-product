"""Issue 2644: one rule for where a caller's address is read from.

The limit's key is tested in tests/web/middleware/test_usage_cap_middleware_1370.py. These
cover the shared function and the sign-in log lines that use it.
"""

from unittest.mock import Mock

import pytest
from starlette.requests import Request

from services.api.client_address import client_address
from services.auth.auth_middleware import AuthMiddleware


def _request(socket="9.8.7.6", platform=None, forwarded_for=None, no_client=False):
    request = Mock(spec=Request)
    request.client = None if no_client else Mock(host=socket)
    headers = {}
    if platform is not None:
        headers["fly-client-ip"] = platform
    if forwarded_for is not None:
        headers["x-forwarded-for"] = forwarded_for
    request.headers = headers
    return request


@pytest.fixture
def on_platform(monkeypatch):
    monkeypatch.setenv("FLY_APP_NAME", "some-app")


@pytest.fixture
def off_platform(monkeypatch):
    monkeypatch.delenv("FLY_APP_NAME", raising=False)


def test_on_the_platform_it_is_the_platforms_header(on_platform):
    assert client_address(_request(platform=" 5.5.5.5 ")) == ("5.5.5.5", False)


@pytest.mark.parametrize("sent", [None, "", "  "])
def test_on_the_platform_without_the_header_it_is_the_socket_and_says_so(on_platform, sent):
    assert client_address(_request(platform=sent)) == ("9.8.7.6", True)


def test_off_the_platform_the_header_is_ignored(off_platform):
    assert client_address(_request(platform="5.5.5.5")) == ("9.8.7.6", False)


def test_no_socket_peer_reads_unknown(off_platform):
    assert client_address(_request(no_client=True)) == ("unknown", False)


@pytest.mark.parametrize("platform_set", [True, False])
def test_the_sign_in_log_address_ignores_a_forwarded_for_value(monkeypatch, platform_set):
    """``AuthMiddleware._get_client_ip`` feeds five sign-in log lines. It took the first
    forwarded-for value, so a caller could write any address into them."""
    if platform_set:
        monkeypatch.setenv("FLY_APP_NAME", "some-app")
    else:
        monkeypatch.delenv("FLY_APP_NAME", raising=False)
    forged = _request(platform="5.5.5.5", forwarded_for="1.1.1.1, 2.2.2.2")
    logged = AuthMiddleware._get_client_ip(Mock(), forged)
    assert logged == ("5.5.5.5" if platform_set else "9.8.7.6")
