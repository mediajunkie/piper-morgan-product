"""Issue 2536 follow-up (Arch, 2026-12-05): no code comment inside a prompt string.

Two prompts in ``document_handlers.py`` were f-strings with a ``#`` comment written
after an interpolated slice, inside the string:

    {text_content[:4000]}  # Limit to avoid token overflow
    {text_content[:3000]}  # Limit document content

Inside a string that is not a comment. The model received those words after the
document's text, on every document question and every document reference. Found while
reading the question path for the tier change's before and after; removed in a change
of its own, after CXO's read, because it changes the model's input.

LAYER: source. An AST walk over every f-string in the file: the literal text that follows
an interpolated value on the same line must not start a ``#`` comment.
"""

import ast
from pathlib import Path

PATH = Path(__file__).resolve().parents[4] / "services" / "intent_service" / "document_handlers.py"


def _comment_like_tails(source: str):
    """(line, text) for each literal piece of an f-string that follows an interpolated
    value and begins, after spaces, with ``#`` before its first line break."""
    found = []
    for node in ast.walk(ast.parse(source)):
        if not isinstance(node, ast.JoinedStr):
            continue
        for before, piece in zip(node.values, node.values[1:]):
            if not isinstance(before, ast.FormattedValue):
                continue
            if isinstance(piece, ast.Constant) and isinstance(piece.value, str):
                first_line = piece.value.split("\n", 1)[0]
                if first_line.strip().startswith("#"):
                    found.append((piece.lineno, first_line.strip()))
    return found


def test_no_prompt_in_the_file_carries_a_code_comment():
    assert _comment_like_tails(PATH.read_text(encoding="utf-8")) == []


def test_the_two_removed_comments_are_gone_and_the_slices_stay():
    src = PATH.read_text(encoding="utf-8")
    assert "# Limit to avoid token overflow" not in src.replace(
        "# Limit to 5 docs to avoid token overflow", ""
    )
    assert "# Limit document content" not in src
    # Issue 2541 replaced the question prompt's 4,000-character slice: a question now
    # reads the first PIECE of the file (the length-only splitter the summary uses), so
    # this pin follows it. The other prompt, with its 3,000-character slice, went with
    # its handler (handle_reference_in_conversation, issue 2819), so its slice is no
    # longer pinned as present; it must not come back with a comment either.
    assert "{text_content[:4000]}" not in src
    assert "pieces = split_pieces(text_content)" in src and "content = pieces[0]" in src
    assert "{text_content[:3000]}" not in src


def test_the_check_sees_the_shape_it_guards_against():
    bad = 'x = 1\nprompt = f"""Document:\n{x}  # a note to myself\n\nQuestion"""\n'
    assert [text for _line, text in _comment_like_tails(bad)] == ["# a note to myself"]
    fine = 'x = 1\nprompt = f"""Issue #{x} is open\n# Heading\n{x}\n"""  # a real comment\n'
    assert _comment_like_tails(fine) == []
