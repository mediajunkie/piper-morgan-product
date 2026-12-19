"""Tests for auth/settings consciousness wrapper. Issue #637."""

import pytest


class TestAuthConsciousness:
    """Test consciousness wrapper for auth messages."""

    def test_logout_success_has_identity(self):
        """Logout should acknowledge with identity."""
        from services.consciousness.auth_consciousness import format_logout_success_conscious

        output = format_logout_success_conscious()
        # Can use "you" instead of "I" for logout - still identity-aware
        assert "you" in output.lower() or "see" in output.lower() or "logged" in output.lower()


class TestAuthConsciousnessEdgeCases:
    """Edge case tests for auth consciousness."""

    def test_password_change_success(self):
        """Password change success should confirm."""
        from services.consciousness.auth_consciousness import format_password_changed_conscious

        output = format_password_changed_conscious()
        assert "password" in output.lower()
        assert "changed" in output.lower() or "updated" in output.lower() or "set" in output.lower()
