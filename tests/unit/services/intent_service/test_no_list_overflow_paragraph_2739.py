"""Issue 2739 (CXO, 2026-12-20): in the no-list reply, the overflow words "…and N
more." are their own paragraph after the list.

Served on beta `f0aff03cd3` (Web's DOM read): the words sat inside the tenth list
item, "10. "book the venue" (×2) …and 9 more.", because the chat page renders
Markdown and a line straight after a list item renders inside it.
"""

from services.intent_service.reminder_copy import NO_LIST_MAX_SHOWN, no_list_reply

_TAIL = "Which one should I complete? Say the number or the name."


def _titles(n):
    return [f"todo {i}" for i in range(1, n + 1)]


def test_the_overflow_words_are_a_paragraph_of_their_own_after_the_list():
    reply = no_list_reply(_titles(NO_LIST_MAX_SHOWN + 9), "todo", _TAIL)
    paragraphs = reply.split("\n\n")
    assert paragraphs[-2] == "…and 9 more."
    assert paragraphs[-1] == _TAIL
    items = paragraphs[1].split("\n")
    assert len(items) == NO_LIST_MAX_SHOWN
    assert items[-1] == f'{NO_LIST_MAX_SHOWN}. "todo {NO_LIST_MAX_SHOWN}"'
    assert all("more" not in item for item in items)


def test_the_words_are_unchanged_and_said_once():
    reply = no_list_reply(_titles(NO_LIST_MAX_SHOWN + 1), "todo", _TAIL)
    assert reply.count("…and 1 more.") == 1


def test_a_list_that_fits_has_no_overflow_paragraph_and_the_same_shape_as_before():
    reply = no_list_reply(_titles(3), "todo", _TAIL)
    assert reply == (
        "I haven't shown you a numbered list yet. Here are your to-dos:\n\n"
        '1. "todo 1"\n2. "todo 2"\n3. "todo 3"\n\n' + _TAIL
    )


def test_a_grouped_last_line_keeps_its_count_and_not_the_overflow_words():
    n = NO_LIST_MAX_SHOWN
    reply = no_list_reply(_titles(n + 2), "todo", _TAIL, copies=[1] * (n - 1) + [2])
    assert f'{n}. "todo {n}" (×2)\n\n…and 2 more.\n\n{_TAIL}' in reply


# ── the three sibling replies (CXO, mail 01MAANCY6X8FSPM0SD8BYQABSE: all four) ──
# Complete and delete are pinned where their replies are already driven:
# test_complete_todo_router_targets_1943.py and test_numbered_delete_always_asks_2675.py.


def test_the_shared_overflow_line_starts_a_new_paragraph_when_lines_are_joined():
    from services.intent_service.reminder_copy import overflow_line

    lines = ["You have:", "1. a", "2. b", overflow_line(9)]
    assert "\n".join(lines) + "\n\nWhich one?" == (
        "You have:\n1. a\n2. b\n\n…and 9 more.\n\nWhich one?"
    )


def test_clears_unresolved_reply_puts_the_overflow_words_in_their_own_paragraph():
    from types import SimpleNamespace

    from services.intent_service.clear_todos import _render_unresolved_reply

    pool = [SimpleNamespace(id=str(i), text=f"item {i}") for i in range(12)]
    lines, _, shown = _render_unresolved_reply(pool, "todos", [], "todos", [], ["name:nope"])
    body = "\n".join(lines)
    assert body.endswith("10. item 9\n\n…and 2 more.")
    assert len(shown) == 10


# ── "Nothing has been changed…" (CXO, mail 01MAAQ3YWHBHACY2WCQXJSVNVC): its own paragraph ──
# Complete and delete, with and without overflow: pinned in
# test_complete_todo_router_targets_1943.py and test_delete_todo_router_targets.py.

SAY_AGAIN = "Nothing has been changed. Say it again with the right name or number."


def _clear_lines(count):
    from types import SimpleNamespace

    from services.intent_service.clear_todos import _render_unresolved_reply

    pool = [SimpleNamespace(id=str(i), text=f"item {i}") for i in range(count)]
    lines, _, _ = _render_unresolved_reply(pool, "todos", [], "todos", [pool[0]], ["name:nope"])
    return "\n".join(lines)


def test_clears_say_again_line_is_its_own_paragraph_without_overflow():
    assert _clear_lines(3).endswith("3. item 2\n\n" + SAY_AGAIN)


def test_clears_say_again_line_is_its_own_paragraph_with_overflow():
    assert _clear_lines(12).endswith("10. item 9\n\n…and 2 more.\n\n" + SAY_AGAIN)
