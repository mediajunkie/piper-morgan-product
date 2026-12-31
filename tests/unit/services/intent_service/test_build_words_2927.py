"""Issue 2927 (CXO): two replies used words that belong to the build.

- The slot-filling manager's reply to a turn that arrives after a guided setup has
  finished said "This slot-filling session has already ended." A person never set up
  a "slot-filling session". CXO's words: "That setup is already closed."
- A count of projects read "project(s)" in the detailed status report's summary, and
  "1 projects" in its breakdown. A count reads "1 project" or "N projects".
- The project setup reply ("You have N projects in your portfolio") already reads a
  plain plural; pinned here at 1 and at 2. With no project that reply is not reached:
  the person gets the setup guidance instead.

LAYER: the functions that build the strings. No LLM, no DB. Not a served turn.
"""

from __future__ import annotations

import pytest

from services.intent_service.canonical_handlers import CanonicalHandlers, _n_projects
from services.slot_filling.slot_filling_manager import _SLOT_MESSAGES


def _report(healthy: int, at_risk: int, stalled: int, unknown: int = 0) -> dict:
    return {
        "total_projects": healthy + at_risk + stalled + unknown,
        "health_summary": {
            "healthy": healthy,
            "at-risk": at_risk,
            "stalled": stalled,
            "unknown": unknown,
        },
        "open_todos": 0,
    }


@pytest.mark.parametrize(
    "count, describing, expected",
    [
        (0, "", "0 projects"),
        (1, "", "1 project"),
        (2, "", "2 projects"),
        (1, "stalled ", "1 stalled project"),
        (3, "stalled ", "3 stalled projects"),
    ],
)
def test_a_count_of_projects_reads_as_a_person_says_it(count, describing, expected):
    assert _n_projects(count, describing) == expected


class TestTheDetailedStatusReport:
    def _text(self, **counts: int) -> str:
        return CanonicalHandlers()._format_status_report_granular(_report(**counts))

    def test_one_stalled_project_is_singular(self):
        text = self._text(healthy=2, at_risk=0, stalled=1)
        assert "⚠️ Attention needed: 1 stalled project" in text.splitlines()

    def test_two_stalled_projects_are_plural(self):
        text = self._text(healthy=1, at_risk=0, stalled=2)
        assert "⚠️ Attention needed: 2 stalled projects" in text.splitlines()

    def test_one_project_at_risk_is_singular(self):
        text = self._text(healthy=2, at_risk=1, stalled=0)
        assert "⚠️ Watch: 1 project at risk" in text.splitlines()

    def test_two_projects_at_risk_are_plural(self):
        text = self._text(healthy=1, at_risk=2, stalled=0)
        assert "⚠️ Watch: 2 projects at risk" in text.splitlines()

    def test_the_breakdown_counts_read_singular_and_plural(self):
        lines = self._text(healthy=1, at_risk=2, stalled=0, unknown=1).splitlines()
        assert "✅ **Healthy**: 1 project" in lines
        assert "⚠️ **At Risk**: 2 projects" in lines
        assert "🛑 **Stalled**: 0 projects" in lines
        assert "❓ **Unknown**: 1 project" in lines

    @pytest.mark.parametrize(
        "counts",
        [
            dict(healthy=1, at_risk=0, stalled=1),
            dict(healthy=0, at_risk=1, stalled=0),
            dict(healthy=3, at_risk=2, stalled=2, unknown=1),
            dict(healthy=1, at_risk=0, stalled=0),
        ],
    )
    def test_no_line_holds_the_template_form(self, counts):
        text = self._text(**counts)
        assert "(s)" not in text
        assert "1 projects" not in text


class TestTheSlotFillingLine:
    def test_the_ended_line_is_cxos_words(self):
        # "Closed", not "finished": the line is also the reply after a cancel (CXO).
        assert _SLOT_MESSAGES["session_ended"] == "That setup is already closed."

    def test_no_slot_message_holds_the_build_word(self):
        for key, line in _SLOT_MESSAGES.items():
            assert "slot" not in line.lower(), key
            assert "session" not in line.lower(), key
