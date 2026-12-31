"""Issue 2914: the Documents page says only what a person can do today, and says up front
how much of a long document Piper reads.

CXO's words (issue comment, 2026-12-30):
- the empty state, in both places it is drawn: "Upload a document here, then ask me about it
  in chat, for example to summarize it." Nothing about Notion (hosted beta does not offer it;
  issue 2238) and nothing about remembering pasted text (the trace on the issue: pasted chat
  text is kept only as that chat's own turn).
- one quiet line under the upload button, always shown: "When you ask a question about a
  document, I read about its first four pages. For a summary, I read about the first thirty."

LAYER: a real ``template.render()`` of ``templates/files.html`` (the page ``/files`` serves,
which ``/documents`` redirects to), and the two code constants the second line describes.
NOT covered: a browser running ``renderFiles([])`` (the second empty state is checked in the
rendered script text), and the served page (Web reads it on beta).
"""

from pathlib import Path

import pytest
from jinja2 import Environment, FileSystemLoader

TEMPLATES = Path(__file__).resolve().parents[3] / "templates"

EMPTY_LINE = "Upload a document here, then ask me about it in chat, for example to summarize it."
READING_NOTE = (
    "When you ask a question about a document, I read about its first four pages. "
    "For a summary, I read about the first thirty."
)
OLD_PROMISES = ("connect Notion", "remember it for later", "paste content into our chat")


@pytest.fixture(scope="module")
def page() -> str:
    env = Environment(loader=FileSystemLoader(str(TEMPLATES)), autoescape=True)
    return env.get_template("files.html").render(
        trust_stage=1,
        user={"username": "seat", "user_id": "u1", "is_admin": False},
        readable_accept=".txt",
        readable_types_hint="Text files.",
    )


def test_the_empty_state_line_is_in_both_places_it_is_drawn(page):
    assert page.count(EMPTY_LINE) == 2
    # Place 1: the server's own empty state, inside the list container.
    container = page.index('id="files-container"')
    first = page.index(EMPTY_LINE)
    assert container < first < page.index("<script", container)
    assert '<p class="empty-state-message">' + EMPTY_LINE + "</p>" in page
    # Place 2: the script's empty branch, which replaces the container when the list is empty.
    branch = page.index("if (files.length === 0) {")
    second = page.index(EMPTY_LINE, first + 1)
    assert branch < second < page.index("return;", branch)


def test_neither_old_promise_is_on_the_page(page):
    for words in OLD_PROMISES:
        assert words not in page, words
    # The page's own template says nothing about Notion or remembering at all (the comment
    # lines that explain this change are template comments and are not in its text below).
    # The shell around it has its own words, so this reads the template, not the render.
    import re

    own = re.sub(r"\{#.*?#\}", "", (TEMPLATES / "files.html").read_text(), flags=re.DOTALL)
    assert "Notion" not in own
    assert "remember" not in own.lower()


def test_the_reading_note_is_shown_once_and_not_only_when_the_page_is_empty(page):
    assert page.count(READING_NOTE) == 1
    note = page.index(READING_NOTE)
    # Under the header's upload button and outside the list container, so it stays on screen
    # when renderFiles() redraws the container with a person's documents.
    assert page.index("+ Add a document") < note < page.index('id="files-container"')
    assert '<p id="documents-reading-note" class="documents-reading-note">' in page


def test_the_words_are_safe_inside_the_scripts_template_literal():
    """Arch, 12-30: the empty line is also written into a JS template literal, so it must
    hold no backtick, no ``${`` and no quote. New words that break this fail here."""
    for words in (EMPTY_LINE, READING_NOTE):
        for bad in ("`", "${", '"', "'"):
            assert bad not in words, (bad, words)


def test_control_the_old_line_would_have_failed_these_checks():
    old = (
        "You can upload documents, connect Notion, or just paste content into our chat"
        "\u2014I'll remember it for later."
    )
    assert any(words in old for words in OLD_PROMISES)
    assert EMPTY_LINE not in old


def test_the_note_matches_what_the_code_reads():
    """ "About four pages" is one piece; "about thirty" is the summary's cap. A page is taken
    as 3,000 characters (an estimate, which is why the words say "about"). If either limit
    changes, these words are wrong and this fails."""
    from services.analysis.document_analyzer import MAX_PIECES_READ
    from services.analysis.text_pieces import PIECE_CHARS

    chars_per_page = 3_000
    assert PIECE_CHARS // chars_per_page == 4
    assert "first four pages" in READING_NOTE
    summary_pages = MAX_PIECES_READ * PIECE_CHARS / chars_per_page
    assert 28 <= summary_pages <= 33  # "about thirty"
    assert "first thirty" in READING_NOTE


def test_a_question_still_reads_the_first_piece_only():
    """The note's first sentence rests on this line of the question handler."""
    source = (TEMPLATES.parent / "services/intent_service/document_handlers.py").read_text()
    assert "pieces = split_pieces(text_content)" in source
    assert 'content = pieces[0] if pieces else ""' in source
