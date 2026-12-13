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
    assert "self_host_update: 25 passed, 0 failed" in result.stdout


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


def test_everything_that_runs_after_the_checkout_is_inside_main():
    """Arch, 12-12: the checkout replaces this file while bash is reading it.

    Bash parses a whole function before running it, so the body lives in main() and the
    file ends by calling it and exiting. Nothing may run at top level after main() closes
    except that call. The harness's own self-replacement case passes with or without the
    wrapper (it depends on bash's read buffer), so this is the pin for the wrapper.
    """
    lines = SCRIPT.read_text().splitlines()
    start = lines.index("main() {")
    end = max(i for i, line in enumerate(lines) if line == "}")
    assert start < end
    tail = [line for line in lines[end + 1 :] if line.strip()]
    assert tail == ['main "$@"', "exit $?"], tail
    body = "\n".join(lines[start:end])
    for step in ("git fetch", "git checkout --quiet", "pip install", "alembic upgrade head"):
        assert step in body, step
    head = "\n".join(line for line in lines[:start] if not line.lstrip().startswith("#"))
    for step in ("git fetch", "git checkout", "pip install", "alembic"):
        assert step not in head, step
