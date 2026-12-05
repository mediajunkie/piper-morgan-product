"""Issue 2536: a summary the model wrapped in a Markdown code fence is still a summary.

Found by the before-and-after read for the tier change (2026-12-05). The summary prompt
asks for JSON, and on Anthropic nothing enforces it; the model sometimes answers with
three backticks and ``json`` on the first line and three backticks on the last.
``SummaryParser.parse_json`` passed that straight to ``json.loads``, which failed on the
first character, and the person was shown a document titled "Parsing Error" with the
finding "JSON parsing failed: Expecting value: line 1 column 1 (char 0)".

LAYER: the parser called directly with the reply shapes that were recorded. No model call.
DENOMINATOR: plain JSON (unchanged); the fenced shape with and without the language tag;
surrounding whitespace; text that only starts like a fence; text that is not JSON at all
(still the error summary); a fence around something that is not JSON.
"""

import json

import pytest

from services.analysis.summary_parser import SummaryParser

PAYLOAD = {
    "title": "What Exactly Does a Product Manager Do?",
    "document_type": "Book chapter",
    "key_findings": ["Every product manager shares one core responsibility: value."],
    "sections": [],
}
PLAIN = json.dumps(PAYLOAD, indent=2)


@pytest.mark.parametrize(
    "reply",
    [
        PLAIN,
        f"  \n{PLAIN}\n ",
        f"```json\n{PLAIN}\n```",
        f"```JSON\n{PLAIN}\n```\n",
        f"```\n{PLAIN}\n```",
        f"\n```json\n{PLAIN}\n```  \n",
        f"``` json\n{PLAIN}\n```",
    ],
)
def test_the_summary_is_read_whether_or_not_it_is_fenced(reply):
    summary = SummaryParser().parse_json(reply)
    assert summary.title == PAYLOAD["title"]
    assert summary.document_type == "Book chapter"
    assert summary.key_findings == PAYLOAD["key_findings"]
    assert "Parsing Error" not in summary.to_markdown()


@pytest.mark.parametrize(
    "reply",
    [
        "Here is the summary you asked for.",
        "```json\nthis is not json\n```",
        f"```python\n{PLAIN}\n```",  # a fence with another language is left alone
        f"```json\n{PLAIN}",  # no closing fence
        f"Sure!\n```json\n{PLAIN}\n```",  # not the whole reply
        "",
    ],
)
def test_anything_else_still_fails_loudly(reply):
    """Issue 2542 changed HOW it fails: it raises, where it used to return a summary
    titled "Parsing Error" that the person was shown."""
    from services.analysis.summary_parser import SummaryUnreadable

    with pytest.raises(SummaryUnreadable):
        SummaryParser().parse_json(reply)


def test_only_the_exact_shape_is_unwrapped():
    unwrap = SummaryParser._without_code_fence
    assert unwrap(PLAIN) == PLAIN
    assert unwrap(f"```json\n{PLAIN}\n```") == PLAIN
    assert unwrap("```json") == "```json"
    assert unwrap(f"```json\n{PLAIN}") == f"```json\n{PLAIN}"
    assert unwrap(f"```yaml\n{PLAIN}\n```") == f"```yaml\n{PLAIN}\n```"
