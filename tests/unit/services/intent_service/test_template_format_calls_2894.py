"""Issue 2894: a template constant is escaped where it is filled.

Arch's ruling (mail 01MAZVHE2BKC88P8RG1CVPN78T, Q1 a): a worded constant such as
``'Delete the {noun} "{title}"?'`` cannot call ``markdown_literal`` itself, so each
``.format`` call on it passes the quoted field through the function. The census
(``scripts/check_unescaped_quoted_values.py``) keeps a second list of those
constants, ``ESCAPED_AT_FORMAT``, and takes a listed template off the count only
while its own walk finds every call passing. These tests pin the list to the tree
and the walk to source it has not seen.
"""

from __future__ import annotations

import sys
from collections import Counter
from pathlib import Path

import pytest

from services.intent_service import dropped_confirm
from services.intent_service.link_repo_ask import PROJECT_NOT_FOUND_LINE
from services.intent_service.reminder_copy import (
    delete_confirm_question,
    markdown_literal,
    plain_text,
)
from services.intent_service.todo_project_attach import ATTACHED_LINE

pytestmark = pytest.mark.unit

REPO_ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(REPO_ROOT / "scripts"))
import check_unescaped_quoted_values as census  # noqa: E402

TITLE = "*urgent* [x](http://a.example) a_b_c `code`"


def test_every_listed_template_is_escaped_at_every_format_call():
    uses = census.format_uses()
    assert len(uses) == len(census.ESCAPED_AT_FORMAT) == 33  # 32 until the comment question
    for key, use in uses.items():
        assert use["fields"], f"{key}: the constant or its quoted field was not found"
        assert use["calls"], f"{key}: no .format call found"
        assert use["stray"] == [], f"{key}: read somewhere other than a .format call"
        raw = [(rel, line, missing) for rel, line, missing in use["calls"] if missing]
        assert raw == [], f"{key}: a call fills a quoted field without markdown_literal"


def test_each_entry_names_every_file_that_fills_it():
    """A new ``.format`` call on a listed template has to be named in its entry, with
    the file it is in. The walk covers every file under services and web."""
    for key, use in census.format_uses().items():
        found = dict(Counter(rel for rel, _line, _missing in use["calls"]))
        assert found == census.ESCAPED_AT_FORMAT[key], key


def test_each_template_filled_through_a_parameter_is_escaped_there():
    uses = census.parameter_uses()
    assert set(uses) == set(census.ESCAPED_BY_PARAMETER)
    for key, calls in uses.items():
        assert calls, f"{key}: no .format call on the parameter"
        assert all(not missing for _line, missing in calls), (key, calls)


def _planted(tmp_path, call: str, extra: str = "") -> Path:
    (tmp_path / "services").mkdir()
    (tmp_path / "web").mkdir()
    (tmp_path / "services" / "words.py").write_text("ASK = 'Delete \"{title}\" now?'\n" + extra)
    (tmp_path / "web" / "page.py").write_text(
        "from services.words import ASK\n"
        "from services import words as w\n"
        "def a(title, markdown_literal):\n"
        f"    return {call}\n"
    )
    return tmp_path


@pytest.fixture
def listed(monkeypatch):
    monkeypatch.setattr(census, "ESCAPED_AT_FORMAT", {"services/words.py::ASK": {"web/page.py": 1}})
    monkeypatch.setattr(census, "ESCAPED_BY_PARAMETER", {})
    monkeypatch.setattr(census, "NOT_A_PERSONS_TEXT", {})


def test_a_planted_raw_call_keeps_its_template_on_the_count(tmp_path, listed):
    root = _planted(tmp_path, "ASK.format(title=title)")
    use = census.format_uses(root)["services/words.py::ASK"]
    assert use["calls"] == [("web/page.py", 4, ["title"])]
    counted, _allowed = census.split(census.census(root), root)
    assert counted == [("services/words.py", 1, "{title}")]


def test_a_planted_escaped_call_takes_its_template_off_the_count(tmp_path, listed):
    root = _planted(tmp_path, "w.ASK.format(title=markdown_literal(title))")
    use = census.format_uses(root)["services/words.py::ASK"]
    assert use["calls"] == [("web/page.py", 4, [])]
    assert use["stray"] == []
    counted, _allowed = census.split(census.census(root), root)
    assert counted == []


def test_a_planted_read_that_is_not_a_format_call_keeps_the_template_counted(tmp_path, listed):
    """The template handed on as a value could be filled anywhere, so it counts."""
    root = _planted(tmp_path, "ASK.format(title=markdown_literal(title)) + str(len(ASK))")
    use = census.format_uses(root)["services/words.py::ASK"]
    assert use["stray"] == [("web/page.py", 4)]
    counted, _allowed = census.split(census.census(root), root)
    assert counted == [("services/words.py", 1, "{title}")]


def test_a_planted_call_that_fills_by_position_is_not_read_as_escaped(tmp_path, listed):
    root = _planted(tmp_path, "ASK.format(**{'title': title})")
    use = census.format_uses(root)["services/words.py::ASK"]
    assert use["calls"] == [("web/page.py", 4, ["title"])]


def test_the_delete_question_shows_the_title_as_typed():
    question = delete_confirm_question(TITLE, "todo")
    assert TITLE not in question
    assert plain_text(question) == f'Delete the to-do "{TITLE}"? (yes/no)'
    assert delete_confirm_question("buy milk", "todo") == 'Delete the to-do "buy milk"? (yes/no)'


def test_a_dropped_delete_confirm_still_recovers_the_title_as_typed():
    """The recovery slices the title out of the stored question. The question now
    holds the escaped title; the note names the title once, escaped once."""
    note = dropped_confirm.note_from_ask(delete_confirm_question(TITLE, "todo"))
    assert note is not None
    assert note.titles == (TITLE,)
    assert str(note) == dropped_confirm.not_deleted_line(TITLE)
    assert plain_text(str(note)) == f'I haven\'t deleted "{TITLE}".'


def test_a_project_name_and_a_single_quoted_title_show_as_typed():
    line = PROJECT_NOT_FOUND_LINE.format(name=markdown_literal("my_*big*_project"))
    assert "my_*big*_project" not in line
    assert "my_*big*_project" in plain_text(line)
    attached = ATTACHED_LINE.format(text=markdown_literal(TITLE), project="Home")
    assert plain_text(attached) == f"I've added '{TITLE}' to Home."
