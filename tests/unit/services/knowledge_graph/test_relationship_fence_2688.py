"""Issue 2688: the relationship analysis parse follows the 2537 fence rule.

A reply that is one whole code fence is unwrapped and read; anything that is not JSON
still takes the fallback metadata. Before this, a fenced reply failed a bare
``json.loads`` and the fallback was stored with the uploaded document.
"""

import json
from unittest.mock import AsyncMock, MagicMock, PropertyMock, patch

import pytest

from services.knowledge_graph.ingestion import DocumentIngester

REPLY = {
    "main_concepts": ["launch plan"],
    "document_type": "plan",
    "project_area": "product",
    "hierarchy_level": 3,
    "related_keywords": ["launch"],
    "stakeholder_types": ["product"],
    "complexity_level": "low",
    "urgency_indicators": [],
    "feature_areas": ["api"],
}
FENCE = "`" * 3


async def _analyze(reply: str) -> dict:
    ingester = DocumentIngester.__new__(DocumentIngester)  # no Chroma client is built
    client = MagicMock()
    client.complete = AsyncMock(return_value=reply)
    with patch.object(DocumentIngester, "llm", new_callable=PropertyMock, return_value=client):
        return await ingester._analyze_document_relationships(
            "A launch plan.", {"title": "t"}, user_id="u1"
        )


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "reply",
    [
        json.dumps(REPLY),
        f"{FENCE}json\n{json.dumps(REPLY)}\n{FENCE}",
        f"{FENCE}\n{json.dumps(REPLY)}\n{FENCE}\n",
    ],
    ids=["bare", "fenced-json", "fenced-plain"],
)
async def test_a_bare_or_whole_fence_reply_is_read(reply):
    out = await _analyze(reply)
    assert out["relationship_analysis_version"] == "1.0"
    assert out["document_type"] == "plan"
    assert out["hierarchy_level"] == 3
    assert out["main_concepts"] == ["launch plan"]
    assert out["title"] == "t"


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "reply",
    ["I could not analyse this.", f"Here it is:\n{FENCE}json\n{json.dumps(REPLY)}\n{FENCE}", ""],
    ids=["prose", "fence-after-prose", "empty"],
)
async def test_anything_else_still_takes_the_fallback(reply):
    out = await _analyze(reply)
    assert out["relationship_analysis_version"] == "fallback"
    assert out["document_type"] == "unknown"
    assert out["main_concepts"] == []
