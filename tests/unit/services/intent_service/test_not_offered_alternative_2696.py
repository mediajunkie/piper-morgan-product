"""Issue 2696: after "{name} isn't available in this beta yet.", the second sentence reads
the person's own state for each offered connector (CXO's words, 2026-12-17).

Served on beta 5fa78bfd1947 (Web, 12-17): on an account whose GitHub needs reconnecting,
"is notion connected?" said "You can connect GitHub or Google Calendar in Settings →
Integrations." The sentence was one fixed string.

LAYER: (1) the renderer ``not_offered_alternative`` alone; (2) the handler through its
public method with the status service replaced at its one seam, as test 2093.
DENOMINATOR: CXO's five rendered states, plus both needing reconnecting, one connector's
check failed, a key outside the offered set, the staging host's third connector; at the
handler, the five states for a Notion ask, the Slack ask, and the "connect my slack" ask.
No model call, no database.
"""

from unittest.mock import AsyncMock, patch

import pytest

from services.integrations import integration_status_service as iss
from services.integrations.integration_status_service import (
    ALTERNATIVE_CONNECT as C,
)
from services.integrations.integration_status_service import (
    ALTERNATIVE_RECONNECT as R,
)
from services.integrations.integration_status_service import not_offered_alternative
from services.intent_service.canonical_handlers import CanonicalHandlers
from tests.unit.services.intent_service.test_integration_status_answer_2093 import (
    ALL_FOUR,
    SEAM,
    _off,
    _ok,
    _stale,
)

FIRST = "Notion isn't available in this beta yet."
BOTH_UNCONNECTED = "You can connect GitHub or Google Calendar in Settings → Integrations."
MIXED = "You can reconnect GitHub or connect Google Calendar in Settings → Integrations."
CALENDAR_ONLY = "You can connect Google Calendar in Settings → Integrations."


class TestTheSentence:
    @pytest.mark.parametrize(
        "verbs, expected",
        [
            # CXO's five, in the issue's order.
            ({"github": R, "calendar": C}, MIXED),
            ({"github": C, "calendar": C}, BOTH_UNCONNECTED),
            ({"github": None, "calendar": C}, CALENDAR_ONLY),
            ({"github": None, "calendar": None}, ""),
            ({}, ""),  # the state read failed: nothing is claimed
            # Not among CXO's five; they follow the same rule.
            (
                {"github": R, "calendar": R},
                "You can reconnect GitHub or Google Calendar in Settings → Integrations.",
            ),
            (
                {"github": C, "calendar": R},
                "You can connect GitHub or reconnect Google Calendar in Settings → Integrations.",
            ),
            ({"github": R}, "You can reconnect GitHub in Settings → Integrations."),
        ],
    )
    def test_each_state(self, verbs, expected):
        assert not_offered_alternative(verbs) == expected

    def test_a_connector_outside_the_offered_set_is_never_named(self):
        assert not_offered_alternative({"slack": C, "notion": R, "calendar": C}) == CALENDAR_ONLY

    def test_an_unknown_verb_claims_nothing(self):
        assert not_offered_alternative({"github": "enable", "calendar": C}) == CALENDAR_ONLY

    def test_the_staging_hosts_third_connector_joins_in_set_order(self, monkeypatch):
        monkeypatch.setenv("FLY_APP_NAME", iss.STAGING_APP_NAME)
        assert not_offered_alternative({"github": C, "calendar": C, "notion": C}) == (
            "You can connect GitHub, Google Calendar or Notion in Settings → Integrations."
        )
        assert not_offered_alternative({"github": R, "calendar": C, "notion": C}) == (
            "You can reconnect GitHub or connect Google Calendar or Notion "
            "in Settings → Integrations."
        )


@pytest.fixture
def handlers():
    return CanonicalHandlers()


async def _ask(handlers, statuses, message):
    with patch(SEAM, new=AsyncMock(return_value=statuses)):
        return await handlers._format_integration_setup_guidance("u1", original_message=message)


def _state(github, calendar):
    return dict(ALL_FOUR, notion=_off(), slack=_off(), github=github, calendar=calendar)


class TestTheReply:
    @pytest.mark.asyncio
    @pytest.mark.parametrize(
        "github, calendar, second",
        [
            (_stale(), _off(), MIXED),  # the served account of 12-17
            (_off(), _off(), BOTH_UNCONNECTED),
            (_ok("oauth_binding"), _off(), CALENDAR_ONLY),
            (_ok("oauth_binding"), _ok(), ""),
        ],
    )
    async def test_is_notion_connected_in_each_state(self, handlers, github, calendar, second):
        out = await _ask(handlers, _state(github, calendar), "is notion connected?")
        assert out["message"] == (f"{FIRST} {second}" if second else FIRST)

    @pytest.mark.asyncio
    async def test_a_connector_whose_check_failed_is_left_out(self, handlers):
        failed = dict(_off(), check_failed=True)
        out = await _ask(handlers, _state(failed, _off()), "is notion connected?")
        assert out["message"] == f"{FIRST} {CALENDAR_ONLY}"

    @pytest.mark.asyncio
    @pytest.mark.parametrize("ask", ["is slack connected?", "connect my slack"])
    async def test_the_slack_asks_read_the_same_state(self, handlers, ask):
        out = await _ask(handlers, _state(_stale(), _off()), ask)
        assert out["message"] == f"Slack isn't available in this beta yet. {MIXED}"

    @pytest.mark.asyncio
    async def test_no_line_carries_a_grant_token_or_account_detail(self, handlers):
        out = await _ask(handlers, _state(_stale(), _off()), "is notion connected?")
        for word in ("token", "scope", "grant", "oauth", "@", "u1"):
            assert word not in out["message"].lower()
