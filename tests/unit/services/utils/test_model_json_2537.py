"""Issue 2537: one helper unwraps a model's JSON from a code fence, and every caller uses it.

Seven places each unwrapped a fenced reply in their own way. Some dropped every fence line
anywhere in the reply; one took only a ``json`` tag; the strictest (issue 2536) took only a reply
that is one whole fence. Now ``services/utils/model_json.py`` holds that strict rule, six callers
use it, and the last test here fails if a fence literal turns up beside ``json.loads`` anywhere
else in ``services/`` or ``web/``.

One caller is left as it was, by name and on purpose: the ethics detector. See ``KEPT``.
"""

from __future__ import annotations

import ast
import json
from pathlib import Path

import pytest

from services.utils.model_json import closes_with_fence, opens_with_fence, without_code_fence

ROOT = Path(__file__).resolve().parents[4]
FENCE = "`" * 3
OBJ = {"a": 1, "b": ["x", "y"]}
PLAIN = json.dumps(OBJ)


def fenced(body: str, tag: str = "json") -> str:
    return f"{FENCE}{tag}\n{body}\n{FENCE}"


# --- the rule ----------------------------------------------------------------------------------


@pytest.mark.parametrize(
    "reply",
    [
        fenced(PLAIN),
        fenced(PLAIN, tag=""),
        fenced(PLAIN, tag="JSON"),
        fenced(PLAIN, tag=" json "),
        fenced(PLAIN) + "\n\n",
        f"{FENCE}json\n\n{PLAIN}\n\n{FENCE}",
    ],
)
def test_a_reply_that_is_one_whole_fence_is_unwrapped(reply):
    assert json.loads(without_code_fence(reply)) == OBJ


@pytest.mark.parametrize(
    "reply",
    [
        PLAIN,
        "",
        FENCE,
        f"{FENCE}json",
        f"{FENCE}json\n{PLAIN}",  # no closing fence: a reply cut short
        fenced(PLAIN, tag="yaml"),
        fenced(PLAIN, tag="javascript"),
        f"{FENCE}json {PLAIN}{FENCE}",  # all on one line
        f"Here you go:\n{fenced(PLAIN)}",  # words before the fence
        f"{PLAIN}\n{FENCE}",  # a stray closing fence only
    ],
)
def test_anything_else_is_returned_unchanged(reply):
    assert without_code_fence(reply) == reply


def test_words_after_the_closing_fence_do_not_parse():
    """The fence is not closed at the end of the reply, so nothing is unwrapped."""
    reply = fenced(PLAIN) + "\nHope this helps."
    assert without_code_fence(reply) == reply


def test_the_two_shape_reads_ignore_surrounding_space():
    assert opens_with_fence(f"  \n{FENCE}json\n{{}}") and not opens_with_fence("{}")
    assert closes_with_fence(f"{{}}\n{FENCE}\n ") and not closes_with_fence("{}")
    assert not opens_with_fence("") and not closes_with_fence("")


# --- each caller: bare, fenced with and without the tag, and the shapes it no longer takes -------
# The old copies in four of these dropped every line that starts with a fence, anywhere in the
# reply, and took any tag. No existing pin relied on that: every fenced pin in the tree before
# this change used the whole-fence ``json`` shape. The shapes below are the ones that changed.

NO_LONGER_UNWRAPPED = [
    pytest.param(lambda body: fenced(body, tag="python"), id="another-tag"),
    pytest.param(lambda body: f"{FENCE}json\n{body}", id="no-closing-fence"),
    pytest.param(lambda body: f"{FENCE}json\n{body}\n{FENCE}\n{FENCE}\n", id="a-second-fence-line"),
]


def _summary(reply):
    from services.analysis.summary_parser import SummaryParser

    return json.loads(SummaryParser._without_code_fence(reply.strip()))


def _work_item(reply):
    from services.domain.work_item_extractor import WorkItemExtractor

    return WorkItemExtractor.__new__(WorkItemExtractor)._parse_json_response(reply)


def _milestone(reply):
    from services.intent_service import milestone_resolve

    return milestone_resolve._json_object(reply)


def _todo(reply):
    from services.intent_service import todo_select_resolve

    return todo_select_resolve._json_object(reply)


CALLERS_THAT_RAISE = [
    pytest.param(_summary, id="summary_parser"),
    pytest.param(_work_item, id="work_item_extractor"),
    pytest.param(_milestone, id="milestone_resolve"),
    pytest.param(_todo, id="todo_select_resolve"),
]


@pytest.mark.parametrize("read", CALLERS_THAT_RAISE)
def test_each_caller_reads_bare_and_whole_fence_replies(read):
    assert read(PLAIN) == OBJ
    assert read(fenced(PLAIN)) == OBJ
    assert read(fenced(PLAIN, tag="")) == OBJ
    assert read("  " + fenced(PLAIN) + "\n") == OBJ


@pytest.mark.parametrize("read", CALLERS_THAT_RAISE)
@pytest.mark.parametrize("shape", NO_LONGER_UNWRAPPED)
def test_each_caller_refuses_the_shapes_the_rule_does_not_take(read, shape):
    with pytest.raises(ValueError):  # json.JSONDecodeError is a ValueError
        read(shape(PLAIN))


def test_document_mode_reads_the_same_shapes():
    from services.intent_service import document_mode_resolve as dm

    reply = json.dumps({"mode": "fact"})
    assert dm.parse_mode(reply).is_fact
    assert dm.parse_mode(fenced(reply)).is_fact
    assert dm.parse_mode(fenced(reply, tag="")).is_fact
    for shape in NO_LONGER_UNWRAPPED:
        with pytest.raises(ValueError):
            dm.parse_mode(shape.values[0](reply))


def test_the_document_question_reply_reads_the_same_shapes():
    from services.intent_service import document_handlers as dh

    reply = json.dumps({"answer": "28 bags.", "found": True})
    assert dh._read_question_reply(reply) == ("28 bags.", True)
    assert dh._read_question_reply(fenced(reply)) == ("28 bags.", True)
    assert dh._read_question_reply(fenced(reply, tag="")) == ("28 bags.", True)
    # It opens with a fence, so it set out to be JSON; unread, it is unreadable, never the answer.
    for shape in NO_LONGER_UNWRAPPED:
        with pytest.raises(dh.QuestionReplyUnreadable):
            dh._read_question_reply(shape.values[0](reply))


def test_the_slot_extractor_reads_the_same_shapes_and_fails_to_no_slots():
    from services.slot_filling.slot_extractor import _parse_extraction_response
    from services.slot_filling.slot_template import MEETING_TEMPLATE as template

    reply = json.dumps({"attendee": "Sarah"})
    assert _parse_extraction_response(reply, template) == {"attendee": "Sarah"}
    assert _parse_extraction_response(fenced(reply), template) == {"attendee": "Sarah"}
    assert _parse_extraction_response(fenced(reply, tag=""), template) == {"attendee": "Sarah"}
    for shape in NO_LONGER_UNWRAPPED:
        assert _parse_extraction_response(shape.values[0](reply), template) == {}


# --- it does not grow back ---------------------------------------------------------------------

HELPER = "services/utils/model_json.py"

# Left as it was, on purpose. When this detector cannot read a reply, the result means "the
# semantic layer did not run", not a refusal. Its own unwrap takes more shapes than the shared
# rule (any tag, a missing closing fence), so moving it to the rule would make that layer run on
# fewer replies. That is a change to a safety check, and it is HOST's to rule, not a tidy-up.
KEPT = {("services/ethics/semantic_boundary_detector.py", "_parse_response")}


def fence_beside_json_loads(source: str) -> list[str]:
    """Names of functions that hold a fence literal in code and also call ``json.loads``."""
    found = []
    for fn in ast.walk(ast.parse(source)):
        if not isinstance(fn, (ast.FunctionDef, ast.AsyncFunctionDef)):
            continue
        docstring = None
        first = fn.body[0] if fn.body else None
        if isinstance(first, ast.Expr) and isinstance(first.value, ast.Constant):
            docstring = first.value
        has_fence = any(
            isinstance(n, ast.Constant)
            and isinstance(n.value, str)
            and FENCE in n.value
            and n is not docstring
            for n in ast.walk(fn)
        )
        loads = any(
            isinstance(n, ast.Call)
            and isinstance(n.func, ast.Attribute)
            and n.func.attr == "loads"
            and isinstance(n.func.value, ast.Name)
            and n.func.value.id == "json"
            for n in ast.walk(fn)
        )
        if has_fence and loads:
            found.append(fn.name)
    return found


def _runtime_files():
    files = [p for top in ("services", "web") for p in sorted((ROOT / top).rglob("*.py"))]
    return [p for p in files if "__pycache__" not in p.parts]


def test_no_fence_unwrap_beside_json_loads_outside_the_helper():
    files = _runtime_files()
    assert len(files) > 500, "the search did not reach the tree"
    seen = set()
    for path in files:
        rel = path.relative_to(ROOT).as_posix()
        if rel == HELPER:
            continue
        for name in fence_beside_json_loads(path.read_text()):
            seen.add((rel, name))
    assert (
        seen - KEPT == set()
    ), "a code-fence unwrap beside json.loads: use services.utils.model_json.without_code_fence"
    assert KEPT - seen == set(), "a kept entry no longer matches; remove it from KEPT"


OLD_COPIES = {
    "drop-every-fence-line": """
def _json_object(text):
    body = (text or "").strip()
    if body.startswith("```"):
        kept = [ln for ln in body.split("\\n") if not ln.strip().startswith("```")]
        body = "\\n".join(kept).strip()
    return json.loads(body)
""",
    "json-tag-prefix": """
class X:
    def _parse_json_response(self, response):
        cleaned = response.strip()
        if cleaned.startswith("```json"):
            cleaned = cleaned[7:]
        if cleaned.endswith("```"):
            cleaned = cleaned[:-3]
        return json.loads(cleaned.strip())
""",
    "a-pattern": '''
async def read(reply):
    """Docstring with a ``` fence in it."""
    m = re.search(r"```(?:json)?\\n(.*?)```", reply, re.S)
    return json.loads(m.group(1) if m else reply)
''',
}


@pytest.mark.parametrize("name", sorted(OLD_COPIES))
def test_the_search_sees_each_old_way_of_doing_it(name):
    assert len(fence_beside_json_loads(OLD_COPIES[name])) == 1


def test_the_search_leaves_a_docstring_and_a_bare_parse_alone():
    clean = '''
def a(reply):
    """Unwraps ``` fences through the helper."""
    return json.loads(without_code_fence(reply))

def b(text):
    return text.startswith("```")
'''
    assert fence_beside_json_loads(clean) == []
