"""Tests for files/projects consciousness wrapper. Issue #635."""


class TestProjectsConsciousness:
    """Test consciousness wrapper for project listings."""

    def test_projects_list_states_the_count_without_hedging(self):
        """Issue 2545 (CXO, 2026-12-05): the count is the person's own data, so it is a
        fact. This test used to require an "I" in the output (identity voice); the reply
        was "I think I'm tracking 1 project for you.", an exact count hedged."""
        from services.consciousness.files_consciousness import format_projects_conscious

        projects = [
            {"name": "piper-morgan", "active": True},
            {"name": "side-project", "active": False},
        ]
        output = format_projects_conscious(projects)
        assert output == "You have 1 active project:\n\n- piper-morgan\n- side-project (inactive)"
        assert "I think" not in output and "tracking" not in output

    def test_projects_list_has_no_unarmed_invitation(self):
        """#2010: the list ends plainly; a closing offer nothing keeps is a broken promise."""
        from services.consciousness.files_consciousness import format_projects_conscious

        projects = [{"name": "project1", "active": True}]
        output = format_projects_conscious(projects)
        assert "?" not in output, "closing question dropped (#2010)"

    def test_projects_highlights_active(self):
        """Active project should be emphasized."""
        from services.consciousness.files_consciousness import format_projects_conscious

        projects = [
            {"name": "active-one", "active": True},
            {"name": "inactive", "active": False},
        ]
        output = format_projects_conscious(projects)
        assert "active-one" in output

    def test_no_projects_has_identity(self):
        """No projects message should have identity."""
        from services.consciousness.files_consciousness import (
            empty_projects_message,
            format_projects_conscious,
        )

        # #2010: the empty state is the shared #852 string (one source),
        # rendered by callers that arm it; the formatter itself never asks.
        assert (
            empty_projects_message()
            == "You don't have any active projects yet. Would you like to add a project?"
        )
        assert "?" not in format_projects_conscious([])


class TestMVCCompliance:
    """Test MVC (Minimum Viable Consciousness) compliance."""

    def test_projects_list_is_a_plain_fact_with_no_question(self):
        """Issue 2545: the project list no longer goes through the MVC gap-fixer, which
        is what put "I think" in front of an exact count. It ends plainly (#2010)."""
        from services.consciousness.files_consciousness import format_projects_conscious

        output = format_projects_conscious([{"name": "test-project", "active": True}])
        assert output == "You have 1 active project:\n\n- test-project"
        assert "?" not in output
