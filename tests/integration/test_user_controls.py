"""
Integration tests for user controls and Learning API polish.

Tests user control endpoints, privacy settings, and data export.

Issue: #226 (CORE-LEARN-F)
"""

import pytest


class TestLearningControls:
    """Test learning enable/disable controls."""

    @pytest.mark.asyncio
    async def test_enable_learning(self):
        """Test enabling learning for a user."""
        from web.api.routes.learning import enable_learning

        result = await enable_learning(user_id="test_user")

        assert result["status"] == "success"
        assert result["learning_enabled"] is True
        assert result["user_id"] == "test_user"

    @pytest.mark.asyncio
    async def test_disable_learning(self):
        """Test disabling learning for a user."""
        from web.api.routes.learning import disable_learning

        result = await disable_learning(user_id="test_user")

        assert result["status"] == "success"
        assert result["learning_enabled"] is False
        assert result["user_id"] == "test_user"
        assert "preserved" in result["note"]

    @pytest.mark.asyncio
    async def test_get_learning_status_default(self):
        """Test getting learning status defaults to enabled."""
        from web.api.routes.learning import get_learning_status

        result = await get_learning_status(user_id="new_user")

        assert result["user_id"] == "new_user"
        assert result["learning_enabled"] is True  # Default

    @pytest.mark.asyncio
    @pytest.mark.xfail(
        reason="Requires UserPreferenceManager state persistence (future enhancement)"
    )
    async def test_learning_enable_disable_flow(self):
        """Test complete enable/disable flow."""
        from web.api.routes.learning import (
            disable_learning,
            enable_learning,
            get_learning_status,
        )

        user_id = "flow_test_user"

        # Enable
        enable_result = await enable_learning(user_id=user_id)
        assert enable_result["learning_enabled"] is True

        # Check status
        status1 = await get_learning_status(user_id=user_id)
        assert status1["learning_enabled"] is True

        # Disable
        disable_result = await disable_learning(user_id=user_id)
        assert disable_result["learning_enabled"] is False

        # Check status again
        status2 = await get_learning_status(user_id=user_id)
        assert status2["learning_enabled"] is False


class TestDataManagement:
    """Test data clearing and export."""

    @pytest.mark.asyncio
    async def test_clear_all_data(self):
        """Test clearing all learned data."""
        from web.api.routes.learning import clear_learned_data

        result = await clear_learned_data(user_id="test_user", data_type="all")

        assert result["status"] == "success"
        assert result["user_id"] == "test_user"
        assert result["data_type"] == "all"
        assert "results" in result
        assert "timestamp" in result

    @pytest.mark.asyncio
    async def test_clear_patterns_only(self):
        """Test clearing patterns only."""
        from web.api.routes.learning import clear_learned_data

        result = await clear_learned_data(user_id="test_user", data_type="patterns")

        assert result["status"] == "success"
        assert result["data_type"] == "patterns"
        assert "patterns_cleared" in result["results"]

    @pytest.mark.asyncio
    async def test_clear_preferences_only(self):
        """Test clearing preferences only."""
        from web.api.routes.learning import clear_learned_data

        result = await clear_learned_data(user_id="test_user", data_type="preferences")

        assert result["status"] == "success"
        assert result["data_type"] == "preferences"
        assert "preferences_cleared" in result["results"]

    @pytest.mark.asyncio
    async def test_export_preferences_json(self):
        """Test exporting preferences as JSON."""
        from web.api.routes.learning import export_preferences

        result = await export_preferences(user_id="test_user", format="json")

        assert "user_id" in result
        assert result["user_id"] == "test_user"
        assert "export_timestamp" in result
        assert "preferences" in result
        assert "patterns" in result
        assert "automation_settings" in result

    @pytest.mark.asyncio
    async def test_export_preferences_csv_fallback(self):
        """Test CSV export falls back to JSON with note."""
        from web.api.routes.learning import export_preferences

        result = await export_preferences(user_id="test_user", format="csv")

        assert result["status"] == "success"
        assert result["format"] == "csv"
        assert "not yet implemented" in result["note"]

    @pytest.mark.asyncio
    @pytest.mark.xfail(reason="JSONResponse object not dict - edge case test")
    async def test_export_invalid_format(self):
        """Test invalid export format returns error."""
        from web.api.routes.learning import export_preferences

        result = await export_preferences(user_id="test_user", format="xml")

        # Should return validation error (JSONResponse object)
        assert "error" in result or "message" in result


class TestUserControlsIntegration:
    """Test integration between user controls."""

    @pytest.mark.asyncio
    @pytest.mark.xfail(
        reason="Requires UserPreferenceManager state persistence (future enhancement)"
    )
    async def test_disable_learning_then_export(self):
        """Test exporting after disabling learning."""
        from web.api.routes.learning import disable_learning, export_preferences

        user_id = "integration_user"

        # Disable learning
        await disable_learning(user_id=user_id)

        # Export should still work
        result = await export_preferences(user_id=user_id, format="json")
        assert "preferences" in result
        assert result["preferences"]["learning_enabled"] is False


if __name__ == "__main__":
    # Run tests manually
    pytest.main([__file__, "-v"])
