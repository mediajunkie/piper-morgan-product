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
