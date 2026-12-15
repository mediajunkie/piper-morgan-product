"""guard-inbox-cut hook (root-cause proposal item 6, CIO 2026-12-14).

Refuses (exit 2, stderr) an inbox listing piped through head or tail in the same pipeline. Quoted
text and heredoc bodies are data, not judged. Fails open on input it can't parse.
"""

import json
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
HOOK = ROOT / ".claude" / "hooks" / "guard-inbox-cut.sh"


def run(command):
    event = {"tool_name": "Bash", "tool_input": {"command": command}}
    r = subprocess.run(["bash", str(HOOK)], input=json.dumps(event), capture_output=True, text=True)
    return r.returncode, r.stderr


@pytest.mark.parametrize(
    "cmd",
    [
        "python3 scripts/mail4.py inbox | tail -1",
        "python3 scripts/mail4.py inbox 2>&1 | tail -3",
        "scripts/mail4.py inbox --role cio | head -5",
        "cd /x && python3 scripts/mail4.py inbox | grep cio | head",
        "ls mailboxes/cio/inbox/ | tail -20",
        "ls -1t mailboxes/exec/inbox | head",
        "find mailboxes/lead/inbox -name '*.md' | head -3",
        "git ls-tree --name-only origin/main mailboxes/cio/inbox/ | head",
        "git fetch -q\npython3 scripts/mail4.py inbox | /usr/bin/tail -2",
        "python3 scripts/mail4.py inbox | sed -n 1,3p",
        "python3 scripts/mail4.py inbox | sed -ne 2p",
        "python3 scripts/mail4.py inbox | awk 'NR<4'",
        "python3 scripts/mail4.py inbox | grep -m1 cio",
        "python3 scripts/mail4.py inbox | grep -m 2 cio",
        "ls mailboxes/cio/inbox | grep --max-count=3 md",
    ],
)
def test_a_cut_listing_is_refused(cmd):
    rc, err = run(cmd)
    assert rc == 2 and "guard-inbox-cut: refused" in err


@pytest.mark.parametrize(
    "cmd",
    [
        "python3 scripts/mail4.py inbox",
        "python3 scripts/mail4.py inbox 2>&1 | grep -c unacked",
        "git ls-tree --name-only origin/main mailboxes/cio/inbox/ | grep -vc MANIFEST",
        "python3 scripts/mail4.py read 01M9 --body-only | head -40",
        "ls mailboxes/cio/read/ | tail -3",
        "python3 scripts/mail4.py inbox; tail -5 dev/log.md",
        "git commit -m 'do not run mail4.py inbox | tail -1'",
        'echo "never: ls mailboxes/x/inbox | head"',
        "cat >> log.md <<'EOF'\nI ran `mail4.py inbox | tail -1` by mistake.\nEOF\ngit add log.md",
        "tail -f /tmp/inbox.log",
        "git log --oneline | head -5",
        "python3 scripts/mail4.py inbox | sed 's/x/y/'",
        "python3 scripts/mail4.py inbox | awk '{print $1}'",
        "python3 scripts/mail4.py inbox | grep -vc MANIFEST",
    ],
)
def test_allowed(cmd):
    assert run(cmd) == (0, "")


def test_after_a_heredoc_the_command_lines_are_still_judged():
    cmd = "cat > a.md <<EOF\nhello\nEOF\npython3 scripts/mail4.py inbox | tail -1"
    assert run(cmd)[0] == 2


def test_unparseable_and_empty_input_fail_open():
    assert run("python3 scripts/mail4.py inbox | tail '-1")[0] == 0
    r = subprocess.run(
        ["bash", str(HOOK)], input="inbox tail not json", capture_output=True, text=True
    )
    assert r.returncode == 0


def test_the_hook_does_no_io():
    """HOST's custody line for hooks: no open, write, process call, network or environment read."""
    src = (ROOT / ".claude" / "hooks" / "guard_inbox_cut.py").read_text()
    for word in ("open(", "subprocess", "os.environ", "urllib", "socket", "import os"):
        assert word not in src


def test_a_here_string_is_not_a_heredoc():
    """Arch 01M9VH4MET: `<<<word` read as a heredoc hid the rest of the command."""
    assert run("cat <<<word\npython3 scripts/mail4.py inbox | tail -1")[0] == 2
