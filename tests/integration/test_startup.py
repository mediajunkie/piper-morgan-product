"""
Integration test for application startup
Verifies that main.py starts without hanging and serves basic endpoints
"""

import asyncio
import os
import subprocess
import sys
import time
from pathlib import Path

import pytest
import requests


class TestStartupIntegration:
    """Test that the application starts successfully"""

    def test_main_py_startup_no_hanging(self, app_child_env):
        """Test that python main.py starts without hanging"""
        # Start the application in a subprocess
        # sys.executable, not bare "python": hosts without a `python` shim on
        # PATH (e.g. Amber, homebrew python3 only) FileNotFoundError otherwise;
        # sys.executable is also the interpreter actually running the tests.
        process = subprocess.Popen(
            [sys.executable, "main.py"],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            cwd=Path(__file__).parent.parent.parent,  # Project root
            env=app_child_env(),  # #2338: never the developer's login keychain
        )

        try:
            # Wait for startup (max 30 seconds)
            startup_timeout = 30
            start_time = time.time()

            while time.time() - start_time < startup_timeout:
                # Check if process is still running
                if process.poll() is not None:
                    stdout, stderr = process.communicate()
                    pytest.fail(f"Process exited unexpectedly. STDOUT: {stdout}, STDERR: {stderr}")

                # Try to connect to health endpoint
                try:
                    # The port main.py itself reads (PIPER_PORT, default 8001). A suite on
                    # the second test database sets its own, so two suites running at
                    # once do not both start a server on 8001 (found 2026-12-04: the
                    # two-suites run failed this test in one of them).
                    port = os.environ.get("PIPER_PORT", "8001")
                    response = requests.get(f"http://localhost:{port}/health", timeout=2)
                    if response.status_code == 200:
                        # Success! Application started
                        return
                except requests.exceptions.RequestException:
                    # Expected during startup, continue waiting
                    pass

                time.sleep(1)

            # If we get here, startup timed out
            stdout, stderr = process.communicate(timeout=5)
            pytest.fail(
                f"Startup timed out after {startup_timeout}s. STDOUT: {stdout}, STDERR: {stderr}"
            )

        finally:
            # Clean up: terminate the process
            if process.poll() is None:
                process.terminate()
                try:
                    process.wait(timeout=10)
                except subprocess.TimeoutExpired:
                    process.kill()
                    process.wait()
