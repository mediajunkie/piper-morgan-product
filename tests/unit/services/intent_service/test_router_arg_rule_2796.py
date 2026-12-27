"""Issue 2796: the router prompt's argument rule names dates, and keeps a date or time
out of a title or text argument.

Concept: the router's own instructions are the one place that says how arguments are
split. Measured 2026-12-26: `add a to-do to review prs today` came back with the date
word inside the title argument in 12 of 12 samples. Arch ruled the lever (mail
01MATCY706P72ZE8SH4CZXVFJ5): this one sentence, measured under rule 7 before it lands.
These pins hold the words; the measurement holds the behaviour.
"""

from services.intent_service.inversion_router import _SYSTEM_PROMPT

RULE = (
    "- Extract obvious arguments (issue numbers, project names, dates, times, "
    "repo names) into args as simple key/value strings. A date or time the "
    "user gave goes in its own argument, never inside a title or text "
    "argument.\n"
)


def test_the_argument_rule_names_dates_and_keeps_them_out_of_a_title():
    assert RULE in _SYSTEM_PROMPT
    assert _SYSTEM_PROMPT.count("Extract obvious arguments") == 1


def test_the_rule_names_no_operation_and_no_key():
    """It is a rule for every route, so it names no operation and no argument key: the
    12-23 wordings that named keys on one operation's line moved unrelated rows."""
    for word in ("create_todo", "to-do", "todo", '"due"', "due_date", "reminder"):
        assert word not in RULE
