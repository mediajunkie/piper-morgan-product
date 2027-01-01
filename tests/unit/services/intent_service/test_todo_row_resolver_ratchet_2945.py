"""Issue 2945: a shrink-only ratchet on where the to-do area decides "which row".

Until one shared row resolver exists (sprint 7 candidate, Arch's refactor list
2027-01-01, item 1), the number of places that make this decision may fall but
never rise, and the largest of them may shrink but never grow.

How it counts (exact, not a loose grep):
- files: the six modules below, under ``services/intent_service/``;
- a "row-resolving function" is every ``def`` or ``async def`` in those files,
  at any depth (methods and nested functions included), whose name contains one
  of ``resolve``, ``pick``, ``match``, ``target``, ``pool`` or ``select``;
- a function's size is its code lines: the lines from ``lineno`` to ``end_lineno``
  that are neither blank nor comment-only (a docstring counts). An explanatory
  comment is never what fails this test.

Hand-checked on origin/main 2027-01-01 against the per-file counts below.

Known limits, stated so the numbers aren't over-read:
- a new resolver under a name with none of the six words slips past;
- a resolver added in a file not listed slips past;
- due-date decisions are NOT counted here. Step 0's own ratchet
  (``services/todo/create_due.py`` and its route tests) covers them.

To lower a ceiling: change the number in the same commit that makes it smaller,
and say so in the subject. Never raise one (rule: decisions.log 2027-01-01).

Both ceilings are tight ON PURPOSE (Arch, on Lead's review 01MB9FQTVM). A fix
that adds a code line to the largest function fails CI. That is the point: the
to-do row decisions are "in design" under the family rule, so a fix there either
takes out as much as it adds (a helper that is itself counted, if its name says
what it does) or comes to Arch first as a stop-gap. It is not a broken test.
"""

import ast
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4] / "services" / "intent_service"

FILES = (
    "todo_handlers.py",
    "delete_todo_pick.py",
    "clear_todos.py",
    "todo_line_pick.py",
    "todo_select_resolve.py",
    "grouped_confirm_ordinal.py",
)

NAME_WORDS = re.compile(r"resolve|pick|match|target|pool|select")

# Baseline, origin/main 2027-01-01. Shrink-only.
MAX_ROW_RESOLVING_FUNCTIONS = 42
# handle_delete_todo_pick_turn (delete_todo_pick.py) is the largest today: 654 lines
# from def to end, 556 of them code (comments and blanks excluded).
MAX_LARGEST_FUNCTION_LINES = 556


def _row_resolving_functions():
    found = []
    for name in FILES:
        path = ROOT / name
        if not path.exists():
            continue
        source = path.read_text(encoding="utf-8")
        tree = ast.parse(source)
        lines = source.splitlines()
        for node in ast.walk(tree):
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and NAME_WORDS.search(
                node.name
            ):
                body = lines[node.lineno - 1 : node.end_lineno]
                size = sum(1 for ln in body if ln.strip() and not ln.strip().startswith("#"))
                found.append((name, node.name, size))
    return found


def test_the_listed_files_exist_or_were_removed_on_purpose():
    # A renamed file would silently drop its functions from the count.
    missing = [n for n in FILES if not (ROOT / n).exists()]
    assert not missing, (
        f"{missing} no longer exist. If a file was renamed, list its new name here; "
        "if it was merged into a shared resolver, remove it from FILES in the same commit."
    )


def test_row_resolving_function_count_does_not_grow():
    found = _row_resolving_functions()
    assert len(found) <= MAX_ROW_RESOLVING_FUNCTIONS, (
        f"{len(found)} row-resolving functions, ceiling {MAX_ROW_RESOLVING_FUNCTIONS}. "
        "A new 'which row' decision belongs in the shared resolver (issue 2945), "
        "not a new function. Listing: " + ", ".join(f"{f}:{n}" for f, n, _ in found)
    )


def test_largest_row_resolving_function_does_not_grow():
    found = _row_resolving_functions()
    largest = max(found, key=lambda x: x[2])
    assert largest[2] <= MAX_LARGEST_FUNCTION_LINES, (
        f"{largest[0]}:{largest[1]} is {largest[2]} lines, ceiling "
        f"{MAX_LARGEST_FUNCTION_LINES}. The count can't fall by moving the decisions "
        "into one bigger function (CXO 01MB9DBN5G). A fix inside this function "
        "holds or lowers the ceiling, never raises it: take out as much as you add, "
        "or bring the fault to Arch as a stop-gap first (HOST 01MB9G27JT, Arch 2945)."
    )


def test_ceilings_are_tight():
    # A ceiling left above the real value lets the count grow back unnoticed.
    found = _row_resolving_functions()
    largest = max(x[2] for x in found)
    assert len(found) == MAX_ROW_RESOLVING_FUNCTIONS and largest == MAX_LARGEST_FUNCTION_LINES, (
        f"measured {len(found)} functions and {largest} lines; lower the ceilings to "
        "match in this commit."
    )
