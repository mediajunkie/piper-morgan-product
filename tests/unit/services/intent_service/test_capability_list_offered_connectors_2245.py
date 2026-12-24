"""#2245, then issue 2798: the capability answer suggests no connect prompt at all.

#2245 dropped the connect asks of connectors this beta refuses (Slack, Notion) and
kept the offered ones (GitHub, Calendar), reading ``BETA_OFFERED_CONNECTORS``.
Issue 2798 (CXO 2026-12-24, 01MAMNTCM7; Arch 01MAMP72FW): the answer says what
Piper does and carries no connect ask for any connector. The drop is still by
ledger KEY, never by an utterance's words; nothing is added in a dropped line's
place; and the ledger itself (the #1433 ratchet's denominator) is untouched.
"""

from __future__ import annotations

import pytest

from services.integrations import integration_status_service
from services.intent_service import capability_legibility as legibility
from services.intent_service import chat_pointers
from services.intent_service.chat_pointers import (
    CAPABILITY_OPERATION_LINES,
    CORE_CAPABILITIES,
    POINTER,
    answer_utterances,
    capability_answer_lines,
    connector_of_pointer_key,
    pointer_utterances,
)

SLACK = 'you can ask me: "connect my slack"'
NOTION = 'you can ask me: "connect my notion"'
GITHUB = 'you can ask me: "connect my github"'
CONNECT_ASKS = (
    "connect my github",
    "connect my notion",
    "connect my slack",
    "link my google calendar",
    "connect my calendar",
)


def _renderers():
    return (capability_answer_lines(), legibility.capability_answer_lines_with_outwardness())


class TestNoConnectAskIsSuggested:
    def test_served_shape_carries_no_connect_ask_2798(self):
        """The real ledger: Slack and Notion gone (#2245), and now GitHub and the
        calendar too (issue 2798; before it this test asserted both were present)."""
        for lines in _renderers():
            for ask in CONNECT_ASKS:
                assert not any(ask in line for line in lines), ask
            assert not any("calendar" in line.lower() for line in lines)
            assert not any("github" in line.lower() for line in lines)

    def test_the_offered_set_no_longer_changes_the_answer_2798(self, monkeypatch):
        """Before issue 2798 the answer followed ``BETA_OFFERED_CONNECTORS`` both ways.
        Now no value of it puts a connect ask in the answer."""
        before = _renderers()
        monkeypatch.setattr(
            integration_status_service,
            "BETA_OFFERED_CONNECTORS",
            {"github": "GitHub", "calendar": "Google Calendar", "slack": "Slack"},
        )
        assert _renderers() == before
        monkeypatch.setattr(integration_status_service, "BETA_OFFERED_CONNECTORS", {})
        assert _renderers() == before

    def test_an_ask_a_page_row_also_teaches_is_dropped_by_its_connector_row_2798(self):
        """ "connect my github" is taught by the Integrations PAGE row too, which names
        no connector. Under #2245 that kept it in the answer. Now one connector row
        teaching an utterance drops it."""
        assert chat_pointers.CHAT_POINTERS["page:/settings/integrations"].utterance == (
            "connect my github"
        )
        assert "connect my github" not in answer_utterances()
        ledger = {
            k: v
            for k, v in chat_pointers.CHAT_POINTERS.items()
            if connector_of_pointer_key(k) is None
        }
        assert "connect my github" in answer_utterances(ledger)

    def test_nothing_is_added_in_a_dropped_lines_place(self):
        """The answer is the operation lines, exactly the kept asks in ledger order,
        then CORE_CAPABILITIES."""
        dropped = {
            row.utterance
            for key, row in chat_pointers.CHAT_POINTERS.items()
            if isinstance(row, POINTER) and connector_of_pointer_key(key) is not None
        }
        assert set(CONNECT_ASKS) <= dropped
        expected = [u for u in pointer_utterances() if u not in dropped]
        assert answer_utterances() == expected
        assert capability_answer_lines() == (
            [row.line for row in CAPABILITY_OPERATION_LINES]
            + [f'you can ask me: "{u}"' for u in expected]
            + list(CORE_CAPABILITIES)
        )

    def test_the_ledger_and_the_ratchets_denominator_are_untouched(self):
        """pointer_utterances() still lists every POINTER: the asks stay routable."""
        for ask in CONNECT_ASKS:
            assert ask in pointer_utterances()


class TestTheFilterReadsKeysNotWords:
    @pytest.mark.parametrize(
        "key, connector",
        [
            ("integration:slack", "slack"),
            ("integration:github", "github"),
            ("page:/settings/integrations/notion", "notion"),
            ("page:/settings/integrations/calendar", "calendar"),
            ("page:/settings/integrations/calendar/callback", "calendar"),
            ("page:/settings", None),
            ("capability:post_to_slack", None),
            ("pin:anything", None),
        ],
    )
    def test_connector_of_pointer_key(self, key, connector):
        assert connector_of_pointer_key(key) == connector

    def test_a_row_that_names_no_connector_is_never_dropped_for_its_words(self, monkeypatch):
        """A non-connector row whose utterance mentions slack is not a phrase match."""
        ledger = dict(chat_pointers.CHAT_POINTERS)
        ledger["pin:2245_words"] = POINTER(
            "tell me about slack", expects=("guidance", "get_contextual_guidance")
        )
        assert "tell me about slack" in answer_utterances(ledger)

    def test_an_utterance_shared_with_a_connector_row_is_dropped_2798(self, monkeypatch):
        """Before issue 2798 one offered row kept a shared utterance in the answer.
        Now a row that names no connector does not rescue an ask a connector's row
        teaches."""
        ledger = dict(chat_pointers.CHAT_POINTERS)
        ledger["pin:2245_shared"] = POINTER(
            "connect my slack", expects=("guidance", "get_contextual_guidance")
        )
        assert "connect my slack" not in answer_utterances(ledger)


class TestBothServedSurfaces:
    """Arch 19:11: pin both surfaces. The served #2236 reply renders
    ``capability_answer_lines_with_outwardness()``; the floor's identity context
    (``context_assembler._gather_identity_context``, ``context["capabilities"]``)
    is the same list, so the floor's own "connect my slack" claim goes with it."""

    async def test_floor_identity_context_offers_no_unoffered_connector(self):
        from services.intent_service.context_assembler import ContextAssembler

        result = await ContextAssembler()._gather_identity_context(user_id=None, session_id=None)
        lines = result["capabilities"]
        assert lines == legibility.capability_answer_lines_with_outwardness()
        assert not any(line.startswith(SLACK) or line.startswith(NOTION) for line in lines)
        # Issue 2798: before it, this asserted the GitHub ask was present.
        assert not any(line.startswith(GITHUB) for line in lines)
