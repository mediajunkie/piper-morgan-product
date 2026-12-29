"""
Comprehensive Testing Framework for Error Message Enhancement

This test suite validates that error message improvements don't create regressions
while ensuring user experience enhancements are effective.

Test Categories:
1. Regression Prevention - Ensure existing functionality is preserved
2. User Experience Validation - Verify improvements provide value
3. Integration Testing - Test error handling across the system
4. Performance Validation - Ensure error handling doesn't impact performance
"""

import json
from typing import Any, Dict
from unittest.mock import AsyncMock, patch

import pytest
from fastapi.testclient import TestClient

from services.api.errors import (
    APIError,
    AuthenticationRequiredError,
    IntentClassificationFailedError,
    PermissionDeniedError,
    ServiceUnavailableError,
    SlackAuthFailedError,
)

# Issue 2884, item 4 (Arch, mail 01MAZ3M5A71BDCPS35VXBRC23W): the ``ERROR_MESSAGES`` table
# is deleted. No reply used its text; the error service's message is what a person is
# sent. Eight tests that read only the table went with it: the consistency check, issue
# 2850's address pin and its pattern test, the context-validation entry check, the
# clarity, length and tone checks, and the documentation check.
#
# Issue 2884: the classes these tests once sampled (low confidence, workflow timeout,
# task failed, GitHub auth) had no raise site and are gone. The samples are now the
# five classes the app does raise.
RAISED_CLASSES = [
    IntentClassificationFailedError,
    SlackAuthFailedError,
    AuthenticationRequiredError,
    PermissionDeniedError,
    ServiceUnavailableError,
]
from web.app import app


class TestErrorMessageRegression:
    """Ensure error message changes don't break functionality"""

    @pytest.fixture
    def test_client(self):
        """Test client for API testing"""
        return TestClient(app)

    def test_error_codes_preserved(self):
        """Ensure HTTP status codes remain correct after message enhancement"""

        # Test all APIError subclasses maintain correct status codes
        error_tests = [
            (IntentClassificationFailedError(), 500),
            (SlackAuthFailedError(), 502),
            (AuthenticationRequiredError(), 401),
            (PermissionDeniedError(), 403),
            (ServiceUnavailableError(), 503),
        ]

        for error, expected_status in error_tests:
            assert (
                error.status_code == expected_status
            ), f"Status code mismatch for {type(error).__name__}"


def test_the_second_message_table_and_its_log_field_are_gone():
    """Issue 2884, item 4: one source of error words. The API error reply's text comes
    from the error service; the middleware reads no second table and logs no
    ``user_message`` field built from one."""
    import inspect

    import services.api.errors as errors
    from web.middleware import enhanced_error_middleware

    assert not hasattr(errors, "ERROR_MESSAGES")
    source = inspect.getsource(enhanced_error_middleware)
    assert "user_message=" not in source
    assert "enhanced_message=" in source


class TestIntegrationErrorScenarios:
    """Test error handling across the system.

    #1452 rewrite (2026-07-23): the originals patched `main.classifier` — an
    attribute gone since the intent stack moved into services — so every test
    died at setup with AttributeError. They also pinned pre-degradation 500/502
    error shapes; the CURRENT /api/v1/intent contract is Pattern-007 graceful
    degradation: service failures return HTTP 200 with a conversational
    message (web/api/routes/intent.py `_create_degradation_response`), and
    only request validation returns 422. The rewrites patch the real seam —
    `app.state.intent_service` — and pin the real contract.
    """

    @pytest.fixture
    def test_client(self):
        """Test client for API testing"""
        return TestClient(app)

    @pytest.fixture
    def failing_intent_service(self):
        """Swap app.state.intent_service for a mock; restore after."""
        original = getattr(app.state, "intent_service", None)
        mock_service = AsyncMock()
        app.state.intent_service = mock_service
        yield mock_service
        app.state.intent_service = original

    def test_invalid_api_request_handling(self, test_client):
        """Malformed requests never crash: the route parses the body itself
        and degrades gracefully (Pattern-007) instead of FastAPI 422s."""
        response = test_client.post("/api/v1/intent", data="invalid json")
        assert response.status_code < 500
        assert response.json().get("message")

        response = test_client.post("/api/v1/intent", json={})
        assert response.status_code < 500
        assert response.json().get("message")

    def test_database_connection_error_handling(self, test_client, failing_intent_service):
        """Service failures degrade gracefully: HTTP 200 + friendly message."""
        failing_intent_service.process_intent.side_effect = Exception("Database connection failed")

        response = test_client.post("/api/v1/intent", json={"message": "test"})

        assert response.status_code == 200
        data = response.json()
        assert data["message"], "degradation response must carry a message"
        # No stack traces or raw driver noise to the user
        assert "Traceback" not in data["message"]

    def test_missing_authentication_handling(self, test_client, failing_intent_service):
        """Integration auth failures degrade to guidance, not a 5xx."""
        failing_intent_service.process_intent.side_effect = SlackAuthFailedError()

        response = test_client.post("/api/v1/intent", json={"message": "post that to Slack"})

        assert response.status_code == 200
        data = response.json()
        assert data["message"]

    def test_malformed_conversation_context_handling(self, test_client):
        """Malformed context must not crash the endpoint (422 or graceful 200)."""
        invalid_context = {
            "session_id": None,
            "conversation_history": "not a list",
        }

        response = test_client.post(
            "/api/v1/intent", json={"message": "test", "context": invalid_context}
        )

        # GREAT-5: graceful handling means validation error or degradation,
        # never an unhandled 500.
        assert response.status_code in (200, 400, 422)

    def test_rate_limiting_error_handling(self, test_client, failing_intent_service):
        """Upstream rate-limit errors degrade without leaking internals."""
        failing_intent_service.process_intent.side_effect = Exception("Rate limit exceeded")

        response = test_client.post("/api/v1/intent", json={"message": "test"})

        assert response.status_code == 200
        data = response.json()
        assert "Traceback" not in data["message"]


class TestPerformanceValidation:
    """Ensure error handling doesn't impact performance"""

    @pytest.fixture
    def test_client(self):
        """Test client for API testing"""
        return TestClient(app)

    def test_error_handling_response_time(self, test_client):
        """Error responses are fast (degradation path does no heavy work)."""
        import time

        original = getattr(app.state, "intent_service", None)
        mock_service = AsyncMock()
        mock_service.process_intent.side_effect = IntentClassificationFailedError()
        app.state.intent_service = mock_service
        try:
            start_time = time.time()
            response = test_client.post("/api/v1/intent", json={"message": "test"})
            elapsed = (time.time() - start_time) * 1000
        finally:
            app.state.intent_service = original

        assert response.status_code == 200
        # Error responses should be fast (< 500ms)
        assert elapsed < 500, f"Error response too slow: {elapsed:.2f}ms"


class TestErrorCategorization:
    """Test error categorization and severity levels"""

    def test_error_severity_classification(self):
        """Test that errors are properly categorized by severity"""

        # Define expected severity levels
        critical_errors = [
            IntentClassificationFailedError,
            SlackAuthFailedError,
            ServiceUnavailableError,
        ]
        client_errors = [AuthenticationRequiredError, PermissionDeniedError]

        for error_class in critical_errors:
            error = error_class()
            assert error.status_code >= 500, f"{error_class.__name__} should be critical"

        for error_class in client_errors:
            error = error_class()
            assert 400 <= error.status_code < 500, f"{error_class.__name__} is the caller's"

    def test_error_context_categorization(self):
        """Test that errors are properly categorized by context"""

        # Test API errors
        for error_class in RAISED_CLASSES:
            error = error_class()
            assert isinstance(
                error, APIError
            ), f"{error_class.__name__} should inherit from APIError"


class TestErrorDocumentation:
    """Test error documentation and user guide integration"""

    def test_user_guide_error_references(self):
        """Test that user guides reference appropriate error handling"""

        # Check that user guides mention error handling
        user_guide_files = [
            "docs/user-guides/getting-started-conversational-ai.md",
            "docs/user-guides/understanding-anaphoric-references.md",
            "docs/user-guides/conversation-memory-guide.md",
            "docs/user-guides/upgrading-from-command-mode.md",
        ]

        import os

        for guide_file in user_guide_files:
            if os.path.exists(guide_file):
                with open(guide_file, "r") as f:
                    content = f.read()
                    # Should mention troubleshooting or error handling
                    assert any(
                        term in content.lower()
                        for term in ["troubleshoot", "error", "problem", "issue", "help"]
                    ), f"User guide {guide_file} should mention error handling"


if __name__ == "__main__":
    # Run the test suite
    pytest.main([__file__, "-v"])
