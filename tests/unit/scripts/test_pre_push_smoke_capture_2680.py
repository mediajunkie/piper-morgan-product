"""Issue 2680: on a failed smoke the pre-push hook keeps a record, under HOST's conditions.

The two functions are cut out of the hook's text and run in bash with a fake ``ps`` and a
fake ``tmux`` first on PATH, so no real process is read. What is pinned (Arch's ruling
01M9X3F5B0, HOST's conditions 01M9X3PZH5): the record sits under the git common dir with
mode 0600; it holds this run's own output and, for another seat's pytest process, the
word pytest, a seat and an elapsed time, and nothing from that process's arguments; and
a capture that cannot be written fails open.
"""

import os
import stat
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[3]
HOOK = ROOT / "scripts" / "git-hooks" / "pre-push"

FAKE_PS = """#!/bin/bash
case "$*" in
  "-axo pid=,etime=,comm=,args=")
    echo "  501   03:21 /opt/python/bin/python3.11 python -m pytest tests/ --secret-arg=/Users/seat/private"
    echo "  502   00:07 /bin/zsh zsh -c python -m pytest tests/"
    echo "  503   09:00 /opt/python/bin/Python python main.py"
    echo "  504   00:40 /opt/python/bin/python3.11 python -m pytest -m smoke"
    ;;
  "-o tty= -p 501") echo "??" ;;
  "-o ppid= -p 501") echo "  400" ;;
  "-o tty= -p 400") echo "ttys004" ;;
  "-o tty= -p 504") echo "??" ;;
  "-o ppid= -p 504") echo "    1" ;;
esac
"""
FAKE_TMUX = """#!/bin/bash
echo "/dev/ttys004 arch"
echo "/dev/ttys017 lead"
"""


def _functions() -> str:
    text = HOOK.read_text()
    start = text.index("other_pytest_seats() {")
    end = text.index('echo "pre-push: code path touched', start)
    return text[start:end]


def _run(tmp_path: Path, common: Path) -> subprocess.CompletedProcess:
    fake = tmp_path / "bin"
    fake.mkdir(exist_ok=True)
    for name, body in (("ps", FAKE_PS), ("tmux", FAKE_TMUX)):
        (fake / name).write_text(body)
        (fake / name).chmod(0o755)
    script = (
        _functions()
        + f'\ncommon="{common}"\ntop="/worktree/of/this/seat"\n'
        + 'summary="1 failed, 580 passed"\n'
        + "out=\"tests/x.py:9: AttributeError: 'NoneType' object has no attribute 'completed'\"\n"
        + 'capture_smoke_failure "1765000000"\necho "rc=$?"\n'
    )
    return subprocess.run(
        ["bash", "-c", script],
        capture_output=True,
        text=True,
        env={**os.environ, "PATH": f"{fake}:{os.environ['PATH']}"},
        timeout=30,
    )


def test_the_record_holds_the_output_and_seats_but_no_arguments(tmp_path):
    common = tmp_path / "common"
    common.mkdir()
    done = _run(tmp_path, common)
    kept = [line for line in done.stdout.splitlines() if line.startswith(str(common))]
    assert len(kept) == 1 and "rc=0" in done.stdout
    record = Path(kept[0])
    assert record.parent == common / "piper-prepush-smoke-failures"
    assert stat.S_IMODE(record.stat().st_mode) == 0o600
    assert stat.S_IMODE(record.parent.stat().st_mode) == 0o700
    text = record.read_text()
    assert "'NoneType' object has no attribute 'completed'" in text
    assert "summary=1 failed, 580 passed" in text
    assert "smoke_start=" in text and "smoke_end=" in text
    # Two pytest processes: one whose parent has a terminal tmux knows, one with none.
    assert "pytest seat=arch elapsed=03:21" in text
    assert "pytest seat=unknown elapsed=00:40" in text
    # The shell wrapper and the server are not pytest processes.
    assert text.count("pytest seat=") == 2
    # Nothing from another process's arguments, and no path of it.
    for leaked in ("secret-arg", "/Users/seat", "/opt/python", "main.py", "-m smoke", "501"):
        assert leaked not in text


def test_a_capture_that_cannot_be_written_fails_open(tmp_path):
    blocked = tmp_path / "a-file-not-a-directory"
    blocked.write_text("x")
    done = _run(tmp_path, blocked)
    assert done.returncode == 0
    assert done.stdout.strip() == "rc=0"  # no path printed, status still zero


def test_the_hook_calls_the_capture_only_on_a_failed_smoke():
    text = HOOK.read_text()
    call = 'kept="$(capture_smoke_failure "$smoke_start_ts")"'
    assert text.count(call) == 1
    before = text[: text.index(call)]
    assert before.rstrip().splitlines()[-3].strip() == "if [ $rc -ne 0 ]; then" or (
        "if [ $rc -ne 0 ]; then" in before[-600:]
    )


@pytest.mark.parametrize("word", ["curl", "wget", "ssh ", "lsof", "environ"])
def test_the_capture_opens_nothing_and_calls_nothing_outside(word):
    assert word not in _functions()
