"""The one place that unwraps a model's JSON from a Markdown code fence (issue 2537).

Models are asked for JSON and sometimes wrap it: a first line of three backticks (with or
without ``json``) and a last line of three backticks. Seven callers each unwrapped that in their
own way, some dropping every fence line anywhere in the reply, so one reply shape passed in one
place and failed in another. This is the strict shape from issue 2536, and every caller uses it.

``tests/unit/services/utils/test_model_json_2537.py`` fails if a fence literal appears beside
``json.loads`` anywhere else in ``services/`` or ``web/``.
"""

from __future__ import annotations

_FENCE = "```"
_ALLOWED_TAGS = ("", "json")


def opens_with_fence(text: str) -> bool:
    """Whether the reply, leading space aside, starts with a code fence."""
    return (text or "").lstrip().startswith(_FENCE)


def closes_with_fence(text: str) -> bool:
    """Whether the reply, trailing space aside, ends with a code fence."""
    return (text or "").rstrip().endswith(_FENCE)


def without_code_fence(text: str) -> str:
    """The JSON inside a code fence, when the whole reply is one fence.

    Only that exact shape is unwrapped: the text starts with a fence line whose tag is empty or
    ``json`` (any case), and ends with a closing fence. Anything else is returned unchanged, so
    a reply that is not JSON still fails in the caller's ``json.loads`` as before. No pattern;
    two line checks. The caller strips surrounding space first.
    """
    if not text.startswith(_FENCE):
        return text
    first_line, newline, rest = text.partition("\n")
    if not newline or first_line.strip("`").strip().lower() not in _ALLOWED_TAGS:
        return text
    body = rest.rstrip()
    if not body.endswith(_FENCE):
        return text
    return body[:-3].strip()
