"""2595: the server does not start if the usage-cap middleware cannot register.

LAYER: a real ``import web.app`` in a fresh Python process, so a broken import cannot leak into
other tests. The failing case replaces ``web.middleware.usage_cap_middleware`` with a module that
raises on import, which is the realistic way registration fails; the control imports normally.
Before 2595 the failing case logged "Failed to register UsageCapMiddleware" and the app booted
with no usage cap.
"""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]

PROBE = r"""
import sys, types
if sys.argv[1] == "broken":
    class _Broken(types.ModuleType):
        def __getattr__(self, name):
            raise ImportError("usage cap middleware unavailable (2595 probe)")
    sys.modules["web.middleware.usage_cap_middleware"] = _Broken("web.middleware.usage_cap_middleware")
import web.app as app_module
names = [m.cls.__name__ for m in app_module.app.user_middleware]
print("REGISTERED" if "UsageCapMiddleware" in names else "NOT-REGISTERED")
"""


def _run(mode: str) -> subprocess.CompletedProcess:
    env = dict(os.environ)
    env.setdefault("JWT_SECRET_KEY", "test-2595-" + "x" * 40)
    env["PYTHONPATH"] = str(ROOT)
    return subprocess.run(
        [sys.executable, "-c", PROBE, mode],
        cwd=ROOT,
        env=env,
        capture_output=True,
        text=True,
        timeout=180,
    )


def test_the_app_registers_the_usage_cap():
    out = _run("normal")
    assert out.returncode == 0, out.stderr[-2000:]
    assert out.stdout.strip().splitlines()[-1] == "REGISTERED"


def test_a_usage_cap_that_cannot_register_stops_start_up():
    out = _run("broken")
    assert out.returncode != 0, "the app imported with no usage cap: " + out.stdout[-500:]
    assert "usage cap middleware unavailable (2595 probe)" in out.stderr
    assert "REGISTERED" not in out.stdout
