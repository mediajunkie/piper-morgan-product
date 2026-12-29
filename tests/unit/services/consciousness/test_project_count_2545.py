"""Issue 2545: ``show my projects`` states its count; it never says "I think".

Found in issue 2543's measure (2026-12-05): on the ``list_projects`` route the reply was
``I think I'm tracking 1 project for you.``, while the manage_portfolio list branch said
``You have 3 active projects:`` for the same question. CXO's words and bar: the count is
named without hedging and each project is listed, for 0, 1 and 2 projects, on both routes.

LAYER: the formatter, and the other route's rendering read at source. No model, no turn.
DENOMINATOR: 0, 1, 2 and 3 projects; an inactive project; the two routes' shapes compared
for the same data; no hedge and no question for any count; the gap-fixer is no longer
called for the project list.
"""

import inspect

import pytest

from services.consciousness import files_consciousness as fc


def _active(*names):
    return [{"name": n, "active": True} for n in names]


@pytest.mark.parametrize(
    "names,expected",
    [
        ((), "You have no active projects."),
        (("Launch",), "You have 1 active project:\n\n- Launch"),
        (("Launch", "Harbor"), "You have 2 active projects:\n\n- Launch\n- Harbor"),
        (
            ("Empty", "Harbor", "Launch"),
            "You have 3 active projects:\n\n- Empty\n- Harbor\n- Launch",
        ),
    ],
)
def test_the_count_is_stated_and_each_project_is_listed(names, expected):
    assert fc.format_projects_conscious(_active(*names)) == expected


@pytest.mark.parametrize("count", [0, 1, 2, 7])
def test_no_hedge_and_no_question_for_any_count(count):
    out = fc.format_projects_conscious(_active(*[f"P{n}" for n in range(count)]))
    for hedge in ("I think", "I believe", "It looks like", "might", "tracking", "?"):
        assert hedge not in out, hedge


def test_an_inactive_project_is_listed_after_and_not_counted():
    out = fc.format_projects_conscious(
        [{"name": "Old", "active": False}, {"name": "Launch", "active": True}]
    )
    assert out == "You have 1 active project:\n\n- Launch\n- Old (inactive)"
    only_inactive = fc.format_projects_conscious([{"name": "Old", "active": False}])
    assert only_inactive == "You have no active projects.\n\n- Old (inactive)"


def test_both_routes_give_the_same_answer_for_the_same_data():
    """The manage_portfolio list branch builds its reply inline; its shape is pinned here
    against this formatter so the two cannot drift."""
    from services.intent_service import canonical_handlers

    src = inspect.getsource(canonical_handlers)
    assert (
        "f\"You have {len(projects)} active project{'s' if len(projects) != 1 else ''}:\\n\\n\""
        in src
    )
    # Issue 2894: each name is written escaped on both routes; the shape is unchanged.
    # The pin was ``f"- {name}" for name in project_names``.
    assert 'f"- {markdown_literal(name)}" for name in project_names' in src
    names = ["Empty", "Harbor", "Launch"]
    other_route = (
        f"You have {len(names)} active project{'s' if len(names) != 1 else ''}:\n\n"
        + "\n".join(f"- {name}" for name in names)
    )
    assert fc.format_projects_conscious(_active(*names)) == other_route


def test_the_project_list_no_longer_goes_through_the_gap_fixer():
    src = inspect.getsource(fc.format_projects_conscious)
    assert "_fix_mvc_gaps" not in src and "validate_mvc" not in src


def test_the_armed_empty_state_is_unchanged():
    """#2010: the empty state with its offer is the callers' to render and arm."""
    assert fc.empty_projects_message() == (
        "You don't have any active projects yet. Would you like to add a project?"
    )
