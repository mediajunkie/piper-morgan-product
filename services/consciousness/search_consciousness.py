"""
Consciousness Wrapper for Search Results

Transforms search output into conscious narrative expression.
Issue: #634 CONSCIOUSNESS-TRANSFORM: Search Results

This module transforms data-driven search results into conscious narrative
that feels like interaction with an embodied AI. It follows the MVC
(Mindful, Voice-consistent, Connected) pattern.

Key transformations:
- Identity voice: "I searched..." instead of "Found..."
- Source attribution: Where the results came from
- Dialogue invitation: Questions that continue conversation
"""

from typing import Any, Dict, List

# Issue 2517 (CXO's words): chat's search turn looks in Notion only. Both of its replies
# say so once, so a person who uploaded a file does not read "no results" as "your file
# does not contain that". The line goes when search over uploads exists.
UPLOADS_NOT_SEARCHED_LINE = "I don't search the files you've uploaded yet."


def format_search_results_conscious(
    query: str,
    results: List[Dict[str, Any]],
    source: str = "your documents",
    *,
    notion_only: bool = False,
) -> str:
    """
    Format search results with consciousness.

    Transforms from:
        "Found 3 documents matching 'auth':
         1. Auth Guide
         2. JWT Docs
         3. Security Overview"

    To:
        "I searched through your Notion workspace for 'auth' and found 3 results.
         The top match is **Auth Guide**.
         ...
         Tell me which one to summarize, or ask for something more specific."

    Args:
        query: The search query that was performed
        results: List of result dicts with at least 'title' key, optionally 'url'
        source: Description of where the search was performed

    Returns:
        Conscious narrative string with identity, attribution, and invitation
    """
    from services.intent_service.reminder_copy import markdown_literal

    count = len(results)

    if count == 0:
        return format_no_results_conscious(query)

    # Build conscious narrative
    sections = []

    # Opening with identity and source attribution
    sections.append(
        f'I searched through {source} for "{query}" and found {count} '
        f"{'result' if count == 1 else 'results'}."
        + (f" {UPLOADS_NOT_SEARCHED_LINE}" if notion_only else "")
    )

    # Highlight top result(s)
    if count >= 1:
        top = results[0]
        top_title = top.get("title", "Untitled")
        sections.append(f"\nThe top match is **{top_title}**.")

        if count >= 2:
            second = results[1]
            second_title = second.get("title", "Untitled")
            sections.append(f"I also found **{second_title}** which might be relevant.")

    # List all results (capped at 10 for readability)
    if count > 0:
        sections.append("\nHere's what I found:")
        display_count = min(count, 10)
        for i, result in enumerate(results[:display_count], 1):
            title = result.get("title", "Untitled")
            url = result.get("url", "")
            if url:
                sections.append(f"{i}. **{markdown_literal(title)}**\n   {url}")
            else:
                sections.append(f"{i}. **{markdown_literal(title)}**")

        # Note if there are more results
        if count > 10:
            sections.append(f"\n...and {count - 10} more results.")

    # Dialogue invitation
    sections.append("\nTell me which one to summarize, or ask for something more specific.")

    return "\n".join(sections)


def format_no_results_conscious(query: str, *, notion_only: bool = False) -> str:
    """
    Format no-results message with consciousness.

    Transforms from:
        "No documents found matching 'obscure query'."

    To:
        "I searched but didn't find any documents matching 'obscure query'.
         Try a different search term, or name a specific place to look."

    Args:
        query: The search query that returned no results

    Returns:
        Conscious narrative with identity and invitation
    """
    if notion_only:
        # Issue 2517: name where Piper looked. "name a specific place to look" is left out
        # here: this turn has no other place to look.
        return (
            f'I searched your Notion for "{query}" and didn\'t find anything. '
            f"{UPLOADS_NOT_SEARCHED_LINE} Try a different search term."
        )
    return (
        f'I searched but didn\'t find any documents matching "{query}". '
        "Try a different search term, or name a specific place to look."
    )


def format_search_error_conscious(error: str) -> str:
    """
    Format search error with consciousness and invitation.

    Transforms from:
        "Unable to search documents: Connection timeout"

    To:
        "I ran into a problem while searching: Connection timeout.
         Try again in a moment, or ask me something else."

    Args:
        error: The error message or description

    Returns:
        Conscious error message with identity and invitation
    """
    return (
        f"I ran into a problem while searching: {error}. "
        "Try again in a moment, or ask me something else."
    )
