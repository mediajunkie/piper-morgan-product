"""Issue 2636's follow-up (CXO and HOST, 2026-12-12): a failed Slack channel load answers one
sentence of ours. Slack's own error text and an exception's text go to the log, never to the
reply.

Layer: the route function, called directly with the Slack client replaced. Not a browser and
not a call to Slack.
"""

from __future__ import annotations

from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

import pytest
from fastapi import HTTPException

from web.api.routes import settings_integrations as routes

LINE = (
    "Piper couldn't load your Slack channels. Nothing was changed. "
    "Reload to try again, and if it keeps happening, reconnect Slack."
)
THEIR_TEXT = "invalid_auth <b>xoxb</b> https://slack.example/api?token=abc"
_CLIENT = "services.integrations.slack.slack_client.SlackClient"
_USER = SimpleNamespace(sub="11111111-1111-4111-8111-111111111111")


def test_the_sentence_is_the_one_cxo_wrote():
    assert routes.SLACK_CHANNELS_LOAD_FAILED == LINE


@pytest.mark.asyncio
async def test_slack_refusing_the_call_answers_the_sentence_and_not_slacks_text():
    refused = SimpleNamespace(success=False, error=SimpleNamespace(message=THEIR_TEXT), data={})
    with patch(_CLIENT) as client:
        client.return_value.list_channels = AsyncMock(return_value=refused)
        with pytest.raises(HTTPException) as caught:
            await routes.get_slack_channels(current_user=_USER)
    assert caught.value.status_code == 502
    assert caught.value.detail == LINE


@pytest.mark.asyncio
async def test_an_exception_answers_the_sentence_and_not_the_exceptions_text():
    with patch(_CLIENT) as client:
        client.return_value.list_channels = AsyncMock(side_effect=RuntimeError(THEIR_TEXT))
        with pytest.raises(HTTPException) as caught:
            await routes.get_slack_channels(current_user=_USER)
    assert caught.value.status_code == 500
    assert caught.value.detail == LINE


def test_the_page_holds_the_same_sentence():
    from pathlib import Path

    page = (Path(__file__).resolve().parents[5] / "templates/settings_slack.html").read_text(
        encoding="utf-8"
    )
    joined = page.replace('" +\n        "', "")
    assert LINE in joined
    assert "Failed to load channels:" not in page
