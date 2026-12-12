"""Issue 2532: the self-host update script's harness runs in CI.

`scripts/test-self-host-update.sh` drives `scripts/self_host_update.sh` with real git against a
throwaway origin carrying three release tags and a stub interpreter. This test runs that harness,
so a change that breaks the forward-only refusal, the backup stop or the local-changes refusal
fails the suite, not only a seat who remembers to run the shell file.
"""

from __future__ import annotations

import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[3]
HARNESS = ROOT / "scripts" / "test-self-host-update.sh"
SCRIPT = ROOT / "scripts" / "self_host_update.sh"


@pytest.mark.skipif(shutil.which("git") is None, reason="git is not installed")
def test_the_update_script_passes_its_harness():
    result = subprocess.run(
        ["bash", str(HARNESS)], capture_output=True, text=True, timeout=300, cwd=ROOT
    )
    assert result.returncode == 0, result.stdout[-3000:] + result.stderr[-1000:]
    assert "❌" not in result.stdout
    assert "self_host_update: 19 passed, 0 failed" in result.stdout


def test_the_update_script_never_names_env_files_or_a_downgrade():
    text = SCRIPT.read_text()
    code = [line for line in text.splitlines() if not line.lstrip().startswith("#")]
    joined = "\n".join(code)
    # It may mention .env only in the closing sentence a person reads; it never opens one.
    for forbidden in (
        "source .env",
        "cat .env",
        "< .env",
        "alembic downgrade",
        "git reset --hard",
        "git clean",
    ):
        assert forbidden not in joined, forbidden
    assert "alembic upgrade head" in joined
