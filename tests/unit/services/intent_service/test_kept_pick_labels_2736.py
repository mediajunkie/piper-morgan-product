"""Issue 2736: the number a person sees on a pick line is the label the binder reads.

A reply is rendered as Markdown. A pick that keeps the numbers of an earlier list was written
``1. pay rent`` / ``3. file taxes``, an ordered list, and a renderer numbers an ordered list
from its first item: the page showed 1 and 2 while the binder read 3 (Web's read of the page's
own renderer, mail 01MAA7EFP41TRXDB5G8K1KA2FA).

CXO's form (mail 01MAA80FFE0QYCSKPVZZCG2SEM): labels that are exactly 1..n stay as they are;
any other labels are written ``(3) file taxes``, a paragraph each. Arch's placement
(01MAA7K2GGZVYEW92NCDNW3GZV): server-side, for every labelled pick, so every surface agrees.

LAYER: the three functions that write labelled pick lines, and the label binder. The render
pin uses a CommonMark renderer in Python, not the page's own library; the served read is Web's.
"""

from __future__ import annotations

import re

import pytest

from services.intent_service import delete_todo_pick as dtp

TAIL = "Say the number or the name, or 'never mind' to leave them alone."

# A line a Markdown renderer would take as an ordered-list item.
_LIST_MARKER = re.compile(r"^\s*\d+[.)]\s")


def _list_lines(text: str) -> list:
    return [line for line in text.split("\n") if _LIST_MARKER.match(line)]


# --------------------------------------------------------------------------- no gap: unchanged


def test_labels_one_to_n_are_written_as_before():
    assert dtp.render_pick_question("todo", ["pay rent", "file taxes"]) == (
        "Which to-do should I delete?\n1. pay rent\n2. file taxes\n\n" + TAIL
    )
    # Explicit labels that happen to be 1..n are the same list.
    assert dtp.render_pick_question(
        "todo", ["pay rent", "file taxes"], labels=[1, 2]
    ) == dtp.render_pick_question("todo", ["pay rent", "file taxes"])


def test_the_capped_question_with_one_to_n_is_written_as_before():
    assert dtp.capped_pick_question(["a", "b"], copies=[1, 2]) == (
        "I can delete one to-do at a time for now. You asked about these:\n"
        '1. "a"\n2. "b" (×2)\n\n' + dtp.CAPPED_PICK_QUESTION_TAIL
    )


def test_the_reading_conflict_with_the_first_two_lines_is_written_as_before():
    assert dtp._reading_conflict_question([0, 1], None, ["x", "y"], 2) == (
        "That could mean two different to-dos:\n1. x\n2. y\n"
        "Which one? Say the number shown next to it, or 'never mind' to leave them alone."
    )


# --------------------------------------------------------------------------- a gap: CXO's form


def test_the_subset_pick_over_labels_one_and_three_keeps_both_numbers_visible():
    text = dtp.render_pick_question(
        "todo", ["pay rent", "file taxes"], labels=[1, 3], overdue_subset=True
    )
    assert text == (
        "More than one of these is overdue:\n\n(1) pay rent\n\n(3) file taxes\n\n" + TAIL
    )
    assert _list_lines(text) == []  # nothing a renderer would renumber


@pytest.mark.parametrize(
    "labels",
    [[1, 3], [2, 3], [2, 4, 6], [5], [3, 1]],
    ids=["gap", "starts-past-one", "even", "single-past-one", "out-of-order"],
)
def test_any_labels_that_are_not_one_to_n_take_the_parenthesis_form(labels):
    texts = [f"row {n}" for n in labels]
    text = dtp.render_pick_question("todo", texts, labels=labels)
    for n in labels:
        assert f"({n}) row {n}" in text.split("\n")
    assert _list_lines(text) == []
    assert text.endswith("\n\n" + TAIL)  # the words around the list are unchanged


def test_the_words_around_the_lines_do_not_change_with_the_form():
    plain = dtp.render_pick_question("todo", ["a", "b"], more=4, reasked=True)
    kept = dtp.render_pick_question("todo", ["a", "b"], more=4, reasked=True, labels=[2, 5])
    assert plain.split("\n")[0] == kept.split("\n")[0]  # the same head
    assert plain.split("\n")[-1] == kept.split("\n")[-1]  # the same tail, "+4 more" included


def test_the_capped_question_with_kept_labels():
    text = dtp.capped_pick_question(["a", "b"], labels=[2, 5], copies=[1, 2])
    assert text == (
        "I can delete one to-do at a time for now. You asked about these:\n\n"
        '(2) "a"\n\n(5) "b" (×2)\n\n' + dtp.CAPPED_PICK_QUESTION_TAIL
    )
    assert _list_lines(text) == []


def test_the_reading_conflict_names_the_numbers_shown_next_to_the_lines():
    # Lines 2 and 4 of an unlabelled pick: "2." and "4." would render as 2 and 3.
    text = dtp._reading_conflict_question([1, 3], None, ["w", "x", "y", "z"], 4)
    assert text == (
        "That could mean two different to-dos:\n\n(2) x\n\n(4) z\n\n"
        "Which one? Say the number shown next to it, or 'never mind' to leave them alone."
    )
    # And with labels kept from a shown list.
    kept = dtp._reading_conflict_question([0, 1], [2, 6], ["x", "z"], 2)
    assert "(2) x" in kept.split("\n") and "(6) z" in kept.split("\n")
    assert _list_lines(kept) == []


# --------------------------------------------------------------------------- the binder agrees


def test_the_number_shown_is_the_number_that_binds():
    labels = [1, 3]
    text = dtp.render_pick_question("todo", ["pay rent", "file taxes"], labels=labels)
    assert "(3) file taxes" in text
    assert dtp._label_bind("3", labels) == ("bound", 1)  # the row shown as (3)
    assert dtp._label_bind("1", labels) == ("bound", 0)
    status, idx = dtp._label_bind("2", labels)  # no line shows a 2
    assert status != "bound" and idx is None


# --------------------------------------------------------------------------- through a renderer


def test_a_markdown_renderer_shows_the_kept_numbers_and_makes_no_list():
    markdown_it = pytest.importorskip("markdown_it")
    render = markdown_it.MarkdownIt("commonmark").render

    kept = render(dtp.render_pick_question("todo", ["pay rent", "file taxes"], labels=[1, 3]))
    assert "<ol" not in kept and "<li" not in kept
    assert "<p>(1) pay rent</p>" in kept and "<p>(3) file taxes</p>" in kept

    # The form this replaces, to show what the renderer does with it: two items, and the
    # second one's own number is gone.
    old = render("More than one of these is overdue:\n1. pay rent\n3. file taxes\n\n" + TAIL)
    assert old.count("<li>") == 2 and "3" not in old

    # 1..n still renders as the list it always was.
    plain = render(dtp.render_pick_question("todo", ["pay rent", "file taxes"]))
    assert plain.count("<li>") == 2
