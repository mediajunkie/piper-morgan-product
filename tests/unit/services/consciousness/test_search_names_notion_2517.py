"""Issue 2517 (CXO's words): chat's search replies name Notion and say uploads aren't searched.

The no-results reply used to say "I searched but didn't find any documents", which a
person who had uploaded a file reads as "your file does not contain that". Piper's chat
search looks in Notion only. Both replies are code-built strings; no model call.
"""

import inspect

from services.consciousness.search_consciousness import (
    UPLOADS_NOT_SEARCHED_LINE,
    format_no_results_conscious,
    format_search_results_conscious,
)


def test_the_line_is_cxos_words():
    assert UPLOADS_NOT_SEARCHED_LINE == "I don't search the files you've uploaded yet."


def test_no_results_reply_whole():
    assert format_no_results_conscious("roadmap", notion_only=True) == (
        'I searched your Notion for "roadmap" and didn\'t find anything. '
        "I don't search the files you've uploaded yet. Try a different search term."
    )


def test_with_results_reply_opens_with_the_source_and_the_line():
    out = format_search_results_conscious(
        "roadmap",
        [{"title": "Q1 roadmap"}, {"title": "Old roadmap"}],
        "your Notion workspace",
        notion_only=True,
    )
    assert out.splitlines()[0] == (
        'I searched through your Notion workspace for "roadmap" and found 2 results. '
        "I don't search the files you've uploaded yet."
    )
    assert out.count(UPLOADS_NOT_SEARCHED_LINE) == 1


def test_other_callers_are_unchanged_by_default():
    assert UPLOADS_NOT_SEARCHED_LINE not in format_no_results_conscious("roadmap")
    assert UPLOADS_NOT_SEARCHED_LINE not in format_search_results_conscious(
        "roadmap", [{"title": "Q1 roadmap"}], "Notion"
    )


def test_the_notion_search_turn_asks_for_both_lines():
    from services.intent.intent_service import IntentService

    src = inspect.getsource(IntentService._handle_search_documents_notion)
    assert "format_no_results_conscious(search_query, notion_only=True)" in src
    assert src.count("notion_only=True") == 2
    assert 'connector_offered("notion")' in src


# --- The offered set comes before the stored key (Arch's ruling on xian's question) ---

NOT_CONNECTED_LINE = (
    "I can't search your documents from chat yet, and I can't read your Notion pages "
    "in chat yet. If you paste the text here, I can work with it."
)


def _search_intent():
    from services.domain.models import Intent
    from services.shared_types import IntentCategory

    return Intent(
        original_message="search our docs for the roadmap",
        category=IntentCategory.ANALYSIS,
        action="search_documents",
        confidence=0.9,
        context={"search_query": "roadmap", "user_id": "694d8f4e-0000-0000-0000-000000000042"},
    )


async def test_a_stored_notion_key_is_not_read_where_notion_is_not_offered(monkeypatch):
    """Beta does not offer Notion. An account that saved a Notion key before the
    connector was hidden gets the not-connected reply, whole, and nothing is read."""
    from unittest.mock import AsyncMock, patch

    from services.intent.intent_service import IntentService

    monkeypatch.delenv("FLY_APP_NAME", raising=False)
    router = "services.integrations.notion.notion_integration_router.NotionIntegrationRouter"
    with (
        patch(f"{router}.ais_available", new=AsyncMock(return_value=True)) as stored,
        patch(f"{router}.connect_for_user", new=AsyncMock(return_value=True)) as connect,
        patch(f"{router}.search_notion", new=AsyncMock(return_value=[{"title": "x"}])) as search,
    ):
        result = await IntentService()._handle_search_documents_notion(
            _search_intent(), "wf-1", "sess-1"
        )
    assert result.message == NOT_CONNECTED_LINE
    stored.assert_not_awaited()
    connect.assert_not_awaited()
    search.assert_not_awaited()


async def test_the_same_account_is_searched_where_notion_is_offered(monkeypatch):
    from unittest.mock import AsyncMock, patch

    from services.intent.intent_service import IntentService

    monkeypatch.setattr(
        "services.integrations.integration_status_service.connector_offered", lambda name: True
    )
    router = "services.integrations.notion.notion_integration_router.NotionIntegrationRouter"
    with (
        patch(f"{router}.ais_available", new=AsyncMock(return_value=True)),
        patch(f"{router}.connect_for_user", new=AsyncMock(return_value=True)),
        patch(f"{router}.search_notion", new=AsyncMock(return_value=[])) as search,
    ):
        result = await IntentService()._handle_search_documents_notion(
            _search_intent(), "wf-1", "sess-1"
        )
    search.assert_awaited_once()
    assert result.message == (
        'I searched your Notion for "roadmap" and didn\'t find anything. '
        "I don't search the files you've uploaded yet. Try a different search term."
    )
