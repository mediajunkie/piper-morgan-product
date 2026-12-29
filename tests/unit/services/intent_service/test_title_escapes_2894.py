"""Issue 2894, slice A: a to-do or reminder title quoted back in a reply reads as typed.

Concept: docs/internal/architecture/current/intent-routing-stack.md (section "A person's
own text is escaped where a reply is written")

Each builder here writes the title through ``reminder_copy.markdown_literal`` at the line
that writes the reply. The pins use one title holding emphasis and a link; the census
ratchet (``tests/test_completion_ratchets.py``) covers the sites not sampled here.
"""

from __future__ import annotations

from types import SimpleNamespace

import pytest

from services.consciousness.todo_consciousness import (
    format_todo_completed_conscious,
    format_todo_created_conscious,
)
from services.intent_service import dropped_confirm, floor_write_ask
from services.intent_service.overdue_copy_complete import (
    dated_completed_line,
    grouped_overdue_complete_confirm_question,
)
from services.intent_service.reminder_copy import markdown_literal
from services.intent_service.todo_handlers import completed_line_naming_its_line

TITLE = "*urgent* call, see [notes](https://x.test)"
SHOWN = markdown_literal(TITLE)


def test_the_sample_title_is_one_the_escape_changes():
    assert SHOWN != TITLE
    assert SHOWN.startswith("\\*urgent\\*")
    assert "\\[notes\\]" in SHOWN


@pytest.mark.parametrize(
    "builder",
    [
        floor_write_ask.complete_confirm_question,
        floor_write_ask.one_item_completed_line,
        floor_write_ask.one_item_declined_line,
        floor_write_ask.one_item_gone_line,
        floor_write_ask.complete_not_found_statement,
        dropped_confirm.not_deleted_line,
        dropped_confirm.not_marked_done_line,
        dropped_confirm.set_aside_line,
    ],
)
def test_a_one_title_reply_writes_the_title_escaped_once(builder):
    reply = builder(TITLE)
    assert f'"{SHOWN}"' in reply
    assert TITLE not in reply
    assert "\\\\" not in reply  # escaped once, never twice


def test_the_grouped_overdue_question_escapes_its_title():
    reply = grouped_overdue_complete_confirm_question(TITLE, 2, "todo")
    assert f'"{SHOWN}"' in reply and TITLE not in reply


def _todo(text: str = TITLE):
    return SimpleNamespace(text=text, priority=None, due_date=None)


def test_the_completed_and_created_lines_escape_the_title():
    done = format_todo_completed_conscious(_todo())
    assert f"'{SHOWN}'" in done and TITLE not in done


def test_a_tag_is_still_placed_after_a_title_that_holds_markdown():
    """Two builders find the quoted title inside the already-written completed line and
    put a tag after it. The line is written escaped, so the fragment they look for is
    escaped the same way; with a raw fragment the tag would silently be dropped."""
    todo = _todo()
    assert (
        completed_line_naming_its_line(todo, "no due date").count(f"'{SHOWN}' (no due date)") == 1
    )
    assert dated_completed_line(todo, "Dec 19").count(f"'{SHOWN}' (due Dec 19)") == 1


def test_a_plain_title_is_written_as_it_was():
    assert (
        floor_write_ask.complete_confirm_question("call mom") == 'Mark "call mom" as done? (yes/no)'
    )
    assert "'call mom'" in format_todo_completed_conscious(_todo("call mom"))


def test_the_re_ask_pick_list_writes_bare_titles_escaped():
    """Web's served finding on issue 2886 (mail 01MAZXK19REBZHT5S8DD9R17P6): the re-ask
    list ``Still not sure which to-do you mean — you have:`` showed ``*urgent* call`` as
    ``urgent call`` and turned ``[notes](…)`` into a link. Its lines are bare titles, no
    quotation marks, so the census cannot see them; they are pinned here instead."""
    from services.intent_service.delete_todo_pick import (
        _reading_conflict_question,
        render_pick_question,
    )

    titles = ["renew passport", "*urgent* call", "see [notes](https://x.test)"]
    for kwargs in ({"reasked": True}, {}, {"labels": [2, 5, 9]}):
        question = render_pick_question("todo", titles, **kwargs)
        assert markdown_literal("*urgent* call") in question
        assert markdown_literal("see [notes](https://x.test)") in question
        assert "*urgent* call" not in question
        assert "renew passport" in question
    conflict = _reading_conflict_question([0, 1], None, titles, 3)
    assert markdown_literal("*urgent* call") in conflict and "*urgent* call" not in conflict


def test_every_numbered_pick_list_is_handed_escaped_lines():
    """The net for titles written bare, with no quotation marks, which the census
    cannot see (Arch, mail 01MAZYJP6RHRDMGWW540V067S6). ``numbered_pick_lines`` joins
    the lines it is given, so each caller escapes them: every call under services and
    web passes lines built with ``markdown_literal``. The other list helper,
    ``reminder_copy.listed``, escapes its items itself (issue 2885's pins)."""
    import ast
    from pathlib import Path

    root = Path(__file__).resolve().parents[4]
    calls = []
    for top in ("services", "web"):
        for path in sorted((root / top).rglob("*.py")):
            if "__pycache__" in path.parts:
                continue
            for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
                if (
                    isinstance(node, ast.Call)
                    and isinstance(node.func, ast.Name)
                    and node.func.id == "numbered_pick_lines"
                ):
                    lines = ast.unparse(node.args[1]) if len(node.args) > 1 else ""
                    calls.append((path.relative_to(root).as_posix(), node.lineno, lines))
    assert len(calls) == 3, calls
    raw = [call for call in calls if "markdown_literal(" not in call[2]]
    assert raw == [], raw


def test_the_to_do_list_reply_writes_each_title_escaped():
    """Web's served finding (2026-12-29): "show my to-dos" showed `*urgent* call` as
    "urgent call" in italics and a link title as link text. The list line has no
    quotation marks, so it is escaped where it is written, and the page shows the
    title as typed."""
    from services.consciousness.todo_consciousness import format_todo_list_conscious
    from services.domain.models import Todo
    from services.intent_service.reminder_copy import plain_text

    rows = [
        Todo(id="t-1", text=TITLE, priority="medium", status="pending", completed=False),
        Todo(id="t-2", text="a_b_c file", priority="medium", status="pending", completed=False),
        Todo(id="t-3", text="buy milk", priority="medium", status="pending", completed=False),
    ]
    lines = format_todo_list_conscious(rows).split("\n")
    assert f"1. {SHOWN}" in lines
    assert "2. a\\_b\\_c file" in lines
    assert "3. buy milk" in lines
    assert not any(TITLE in line for line in lines)
    assert f"1. {TITLE}" in plain_text("\n".join(lines)).split("\n")
