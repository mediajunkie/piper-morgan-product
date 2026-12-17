"""Issue 2698: 2683's reply must not say "all your pending to-dos" over a cut of the list.

Served 12-17 on beta: an account with 17 open to-dos got "These are all your pending
to-dos, across every project:" over five. The gather hands the floor five items and the
true count; the 2683 directive called those five the whole list.

Arch's ruling (mail 01MA2K2W0CAXYNF0SCNAH4SV8D): when the count exceeds the items listed,
the directive takes a partial form that names both numbers; when they are equal, 2683's
line stands. Code compares two counts and reads nothing from the message.
"""

import pytest

from services.intent_service import conversational_floor as cf
from services.intent_service import unrun_query_action as unrun


def _todos(n):
    return [{"text": f"todo {i}", "deadline_proximity": "none"} for i in range(n)]


def _render(domain_context):
    return cf.ConversationalFloor()._format_domain_context(domain_context)


class TestWhichForm:
    @pytest.mark.parametrize("shown,total", [(2, 2), (5, 5), (0, 0), (0, 17), (5, 3)])
    def test_the_whole_list_keeps_2683s_directive(self, shown, total):
        assert unrun.directive_for(shown, total) == unrun.DIRECTIVE

    def test_a_cut_names_both_numbers_and_drops_all(self):
        text = unrun.directive_for(5, 17)
        assert unrun.PARTIAL_ASK_LINE.format(shown=5, total=17) in text
        assert "These are 5 of your 17 pending to-dos, across every project:" in text
        assert unrun.SCOPED_ASK_LINE not in text
        assert "These are all your pending to-dos" not in text
        assert "are the user's whole pending list" not in text
        assert "give that whole list" not in text
        assert "give the 5 listed" in text

    def test_a_cut_names_the_two_numbers_and_nothing_about_the_rest(self):
        """Two screens on 12-17: a premise that said "only" and "not the whole list"
        brought back the ask-another-way closing (11 of 24; main 0 of 24), and a sentence
        forbidding an offer of the rest still got one on OpenAI (5 of 12). So the partial
        form never mentions a rest, even to forbid it."""
        text = unrun.directive_for(5, 17)
        for word in ("other to-dos", "the rest", "remain", "the others", "only 5", "more"):
            assert word not in text, word
        assert "not the whole list" not in text
        assert "offer no way" not in text
        case_1, _, rest = text.partition("(2)")
        case_3 = rest.partition("(3)")[2].partition("(4)")[0]
        assert "give the 5 listed, do not ask the user which project or list they mean" in case_1
        assert "do not suggest another way to ask" in case_1
        assert case_3.strip().endswith("give the 5 listed and say they are 5 of 17;")

    def test_case_1_is_mains_text_but_for_the_line_and_the_count(self):
        whole = unrun.DIRECTIVE.partition("(1)")[2].partition("(2)")[0]
        part = unrun.directive_for(5, 17).partition("(1)")[2].partition("(2)")[0]
        back = part.replace(
            unrun.PARTIAL_ASK_LINE.format(shown=5, total=17), unrun.SCOPED_ASK_LINE
        ).replace(
            "give the 5 listed, do not ask the user which project or list they mean, and",
            "give that whole list, and",
        )
        assert back == whole

    def test_a_cut_keeps_every_other_rule_of_2683(self):
        text = unrun.directive_for(5, 17)
        assert unrun.NO_LIST_LINE in text
        assert "Never present them, or any other list here, as the contents of one" in text
        assert "do not suggest another way to ask" in text
        for case in ("(1)", "(2)", "(3)", "(4)"):
            assert case in text

    def test_the_first_sentence_is_the_same_in_both_lines(self):
        first = "I didn't look up that project's to-dos. "
        assert unrun.SCOPED_ASK_LINE.startswith(first)
        assert unrun.PARTIAL_ASK_LINE.startswith(first)

    def test_the_partial_line_is_pinned(self):
        assert unrun.PARTIAL_ASK_LINE == (
            "I didn't look up that project's to-dos. "
            "These are {shown} of your {total} pending to-dos, across every project:"
        )


class TestCounts:
    def test_listed_and_total_from_the_gather(self):
        ctx = {"pending_todos": _todos(5), "pending_todo_count": 17}
        assert unrun.listed_and_total(ctx) == (5, 17)

    def test_no_count_means_what_is_listed(self):
        assert unrun.listed_and_total({"pending_todos": _todos(3)}) == (3, 3)

    def test_no_list(self):
        assert unrun.listed_and_total({}) == (0, 0)

    def test_todos_moved_to_reminders_count_on_neither_side(self):
        ctx = {"pending_todos": _todos(3), "pending_todo_count": 5, "pending_todos_in_reminders": 2}
        assert unrun.listed_and_total(ctx) == (3, 3)
        ctx = {
            "pending_todos": _todos(4),
            "pending_todo_count": 17,
            "pending_todos_in_reminders": 1,
        }
        assert unrun.listed_and_total(ctx) == (4, 16)


class TestWhatTheFloorIsTold:
    def test_seventeen_with_five_listed(self):
        text = _render({unrun.MARKER: True, "pending_todos": _todos(5), "pending_todo_count": 17})
        assert "These are 5 of your 17 pending to-dos, across every project:" in text
        assert "These are all your pending to-dos" not in text
        assert "PENDING TODOS (17)" in text
        assert text.index("LOOKUP NOT RUN THIS TURN") < text.index("PENDING TODOS (17)")
        assert text.count("• Pending todo: todo ") == 5

    def test_five_of_five_is_2683_unchanged(self):
        text = _render({unrun.MARKER: True, "pending_todos": _todos(5), "pending_todo_count": 5})
        assert unrun.DIRECTIVE in text

    def test_no_marker_no_directive_at_any_count(self):
        text = _render({"pending_todos": _todos(5), "pending_todo_count": 17})
        assert "LOOKUP NOT RUN THIS TURN" not in text


class TestTheHeaderOnEveryFloorTurn:
    """Arch's item 1: with or without 2683's marker, the list's header says when it is
    a cut. The same comparison as the directive's."""

    NOTE = "(that is the first 5 of 17 — do not present it as all of them)"

    def test_a_cut_is_said_without_the_marker(self):
        text = _render({"pending_todos": _todos(5), "pending_todo_count": 17})
        assert (
            f"- PENDING TODOS (17) — from the user's todo list; call each one a 'todo' {self.NOTE}:"
            in text
        )

    def test_a_cut_is_said_with_the_marker(self):
        text = _render({unrun.MARKER: True, "pending_todos": _todos(5), "pending_todo_count": 17})
        assert self.NOTE in text

    @pytest.mark.parametrize("n", [1, 3, 5])
    def test_a_whole_list_has_no_note(self, n):
        text = _render({"pending_todos": _todos(n), "pending_todo_count": n})
        assert "do not present it as all of them" not in text
        assert f"- PENDING TODOS ({n}) — from the user's todo list; call each one a 'todo':" in text

    def test_todos_moved_to_reminders_are_not_a_cut(self):
        text = _render(
            {
                "pending_todos": _todos(3),
                "pending_todo_count": 5,
                "pending_todos_in_reminders": 2,
                "due_reminders": ["a", "b"],
            }
        )
        assert "do not present it as all of them" not in text
