"""Issue 2479 (CXO; Arch's second literal, mail 01M8J1EQB0).

The getting-started checklist told every person to connect "Slack for notifications",
which this beta does not offer, and to "Edit your PIPER.md file", a file on the server
that a hosted person cannot reach. The integrations guidance's empty state typed
"GitHub, Slack, Google Calendar and Notion".

Both texts now take their connector names from ``offered_connectors()`` (the one
predicate, 2475), and the PIPER.md step is said only where the person runs Piper.

Layer: the two texts as the handler builds them. Not the router (which wordings reach
the checklist is issue 2478), not a served read.
"""

from pathlib import Path

import pytest

from services.integrations import integration_status_service as status_service
from services.intent_service import canonical_handlers as handlers
from services.intent_service.capability_legibility import INTEGRATION_DISPLAY

ROOT = Path(__file__).resolve().parents[4]
HOSTED_SIGNALS = ("FLY_APP_NAME", "PIPER_ENVIRONMENT")


def _checklist() -> str:
    handler = handlers.CanonicalHandlers.__new__(handlers.CanonicalHandlers)
    return handler._format_general_setup_guidance()["message"]


def _not_offered_names() -> list:
    offered = set(status_service.offered_connectors())
    return [name for key, name in INTEGRATION_DISPLAY.items() if key not in offered]


@pytest.fixture
def beta(monkeypatch):
    """Beta's process: the Fly app that is not staging."""
    monkeypatch.setenv("FLY_APP_NAME", "piper-morgan")


@pytest.fixture
def local(monkeypatch):
    for name in HOSTED_SIGNALS:
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setattr(handlers, "is_hosted_deployment", lambda: False)


def test_on_beta_neither_text_names_a_connector_that_is_not_offered(beta):
    """Arch's pin: render both texts on the beta set and find no not-offered name."""
    assert _not_offered_names() == ["Slack", "Notion"]
    for text in (_checklist(), handlers.nothing_connected_line()):
        for name in _not_offered_names():
            assert name not in text, (name, text)


def test_on_beta_the_checklist_lists_what_beta_offers(beta):
    text = _checklist()
    assert "   - GitHub for issue tracking\n   - Google Calendar for meeting awareness\n" in text
    assert handlers.nothing_connected_line() == (
        "Nothing is connected yet. You can connect GitHub and Google Calendar "
        "in **Settings → Integrations** (/settings/integrations)."
    )


def test_staging_gets_its_extra_connector_in_both_texts(monkeypatch):
    monkeypatch.setenv("FLY_APP_NAME", status_service.STAGING_APP_NAME)
    assert "   - Notion\n" in _checklist()
    assert "GitHub, Google Calendar and Notion" in handlers.nothing_connected_line()


def test_a_hosted_person_is_not_told_to_edit_a_file_on_the_server(beta):
    text = _checklist()
    assert "PIPER.md" not in text and "Define your priorities" not in text
    assert "3. **Connect integrations**" in text and "4. " not in text
    assert "\n\n\n" not in text


def test_a_person_running_piper_themselves_still_gets_the_priorities_step(local):
    text = _checklist()
    assert "4. **Define your priorities** 🎯\n   Edit your PIPER.md file" in text
    assert "\n\n\n" not in text


def test_the_names_phrase_follows_the_offered_set(monkeypatch):
    monkeypatch.setattr(status_service, "offered_connectors", lambda: {"github": "GitHub"})
    assert status_service.offered_connector_names() == "GitHub"
    monkeypatch.setattr(status_service, "offered_connectors", lambda: {})
    assert status_service.offered_connector_names() == ""


def test_the_purposes_are_not_a_second_list_of_connectors(monkeypatch):
    """A purpose for a connector this host does not offer is never said."""
    monkeypatch.setitem(handlers._SETUP_CHECKLIST_PURPOSE, "slack", "for notifications")
    monkeypatch.delenv("FLY_APP_NAME", raising=False)
    assert handlers.setup_checklist_connector_lines() == [
        "GitHub for issue tracking",
        "Google Calendar for meeting awareness",
    ]


def test_neither_formatter_types_a_connector_name():
    source = (ROOT / "services/intent_service/canonical_handlers.py").read_text()
    general = source[source.index("def _format_general_setup_guidance") :]
    general = general[: general.index("\n    def ", 10)]
    for name in INTEGRATION_DISPLAY.values():
        assert name not in general, name
    assert "You can connect GitHub, Slack" not in source
