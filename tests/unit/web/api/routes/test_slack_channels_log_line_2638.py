"""Issue 2638 (HOST, 2026-12-12): the Slack channels route's two failure log lines pass
through the log redaction filter, and a ``token=`` value in the failure text comes out
masked.

Layer: the route function with the Slack client replaced, the app's own structlog
configuration, and one handler carrying the filter. Not the served process's handlers.
"""

from __future__ import annotations

import io
import logging
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

import pytest
from fastapi import HTTPException

import services.infrastructure.logging.config  # noqa: F401  (routes structlog through logging)
from services.infrastructure.logging.url_redaction import URLRedactionFilter
from web.api.routes import settings_integrations as routes

MADE_UP = "made-up-value-2638"
THEIR_TEXT = f"GET https://slack.invalid/api/conversations.list?token={MADE_UP} failed"
_CLIENT = "services.integrations.slack.slack_client.SlackClient"
_USER = SimpleNamespace(sub="11111111-1111-4111-8111-111111111111")


@pytest.fixture
def log_text():
    stream = io.StringIO()
    handler = logging.StreamHandler(stream)
    handler.setFormatter(logging.Formatter("%(message)s"))
    handler.addFilter(URLRedactionFilter())
    root = logging.getLogger()
    root.addHandler(handler)
    yield stream
    root.removeHandler(handler)


@pytest.mark.asyncio
async def test_slacks_refusal_is_logged_with_the_token_value_masked(log_text):
    refused = SimpleNamespace(success=False, error=SimpleNamespace(message=THEIR_TEXT), data={})
    with patch(_CLIENT) as client:
        client.return_value.list_channels = AsyncMock(return_value=refused)
        with pytest.raises(HTTPException):
            await routes.get_slack_channels(current_user=_USER)
    text = log_text.getvalue()
    assert "slack_channels_fetch_failed" in text
    assert "token=[REDACTED]" in text
    assert MADE_UP not in text


@pytest.mark.asyncio
async def test_an_exception_is_logged_with_the_token_value_masked_traceback_included(log_text):
    with patch(_CLIENT) as client:
        client.return_value.list_channels = AsyncMock(side_effect=RuntimeError(THEIR_TEXT))
        with pytest.raises(HTTPException):
            await routes.get_slack_channels(current_user=_USER)
    text = log_text.getvalue()
    assert "slack_channels_fetch_error" in text
    assert "Traceback" in text
    assert "token=[REDACTED]" in text
    assert MADE_UP not in text
