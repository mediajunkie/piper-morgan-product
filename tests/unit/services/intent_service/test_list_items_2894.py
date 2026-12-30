"""Issue 2894: names written as list items read as typed, and prompt lists stay raw.

Concept: docs/internal/architecture/current/intent-routing-stack.md (section "A person's
own text is escaped where a reply is written")

The list-item count (``scripts/check_unescaped_quoted_values.py --count-list-items``)
holds two kinds of line: replies, which are escaped, and lists written for a model,
which must not be. The second kind is on ``NOT_A_PERSONS_LIST_ITEM`` as prompt text;
the pins here say that every site on it sits inside a prompt builder and that no
prompt builder calls the escape.
"""

from __future__ import annotations

import ast
import sys
from pathlib import Path

import pytest

from services.consciousness.files_consciousness import format_projects_conscious
from services.intent_service import project_archive_pick, repo_clarification
from services.intent_service.handlers.changes import _grouped_activity_lines
from services.intent_service.reminder_copy import markdown_literal, plain_text

pytestmark = pytest.mark.unit

REPO_ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(REPO_ROOT / "scripts"))
import check_unescaped_quoted_values as census  # noqa: E402

#: The functions that write a list for a model to read. A list-item site may be
#: allow-listed as prompt text only if it is inside one of them.
PROMPT_BUILDERS = {
    "services/intent_service/conversational_floor.py": {
        "_format_domain_context",
        "_render_recent_activity",
    },
    "services/intent_service/floor_shown_list.py": {"render_shown_list"},
    "services/intent_service/inversion_router.py": {"build_routing_prompt"},
    "services/slot_filling/slot_extractor.py": {"_build_extraction_prompt"},
}

NAME = "*zeta* q_r_s"
SHOWN = markdown_literal(NAME)


def _builder_spans(rel: str):
    tree = ast.parse((REPO_ROOT / rel).read_text(encoding="utf-8"))
    return {
        node.name: (node.lineno, node.end_lineno, node)
        for node in ast.walk(tree)
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
        and node.name in PROMPT_BUILDERS[rel]
    }


def test_every_allow_listed_list_item_is_inside_a_prompt_builder():
    listed = census.NOT_A_PERSONS_LIST_ITEM
    assert sum(n for n, _why in listed.values()) == 19
    assert {key.split("::")[0] for key in listed} == set(PROMPT_BUILDERS)
    for key in listed:
        rel, expression = key.split("::")
        spans = _builder_spans(rel)
        assert set(spans) == PROMPT_BUILDERS[rel], rel
        sites = [
            line
            for line, expr in census.list_item_sites_in(
                (REPO_ROOT / rel).read_text(encoding="utf-8")
            )
            if expr == expression
        ]
        assert sites, key
        outside = [
            line for line in sites if not any(lo <= line <= hi for lo, hi, _node in spans.values())
        ]
        assert outside == [], f"{key}: line {outside} is not in a prompt builder"


def test_no_prompt_builder_calls_the_escape():
    """A backslash in a prompt is what issue 2896 exists to prevent."""
    for rel in PROMPT_BUILDERS:
        for name, (_lo, _hi, node) in _builder_spans(rel).items():
            assert "markdown_literal" not in ast.unparse(node), f"{rel}::{name}"


def test_the_project_list_names_each_project_as_typed():
    reply = format_projects_conscious([{"name": NAME, "is_active": True}, {"name": "Home"}])
    assert f"- {SHOWN}" in reply
    assert f"- {NAME}" not in reply
    assert f"- {NAME}" in plain_text(reply)


def test_a_numbered_pick_of_projects_or_repositories_escapes_each_name():
    several = project_archive_pick.render_several([NAME, "Home"])
    assert f"1. {SHOWN}" in several and "2. Home" in several
    repos = repo_clarification.listed_repo_question(["o/my_repo_x", "o/plain"])
    assert "1. o/my\\_repo\\_x" in repos and "2. o/plain" in repos


def test_the_grouped_activity_lines_escape_the_item_text_and_keep_the_count():
    lines = _grouped_activity_lines([{"text": NAME}, {"text": NAME}, {"text": "plain"}])
    assert lines == [f"    - {SHOWN} (×2)", "    - plain"]
