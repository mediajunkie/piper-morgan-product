"""guard-issue-say hook (root-cause proposal item 8, CIO 2026-12-14): raw gh issue comment/close refused."""

import json
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
HOOK = ROOT / ".claude" / "hooks" / "guard-issue-say.sh"


def run(command):
    event = {"tool_name": "Bash", "tool_input": {"command": command}}
    r = subprocess.run(["bash", str(HOOK)], input=json.dumps(event), capture_output=True, text=True)
    return r.returncode, r.stderr


@pytest.mark.parametrize(
    "cmd",
    [
        "gh issue comment 2660 --body-file /tmp/b.md",
        "gh issue close 2660 --comment 'done'",
        "gh -R mediajunkie/piper-morgan-product issue close 12",
        "gh --repo mediajunkie/piper-morgan-product issue comment 12 -b hi",
        "gh --repo=mediajunkie/piper-morgan-product issue close 12",
        "gh -Rmediajunkie/piper-morgan-product issue comment 12 -b hi",
        "cd /x && GH_PAGER= gh issue comment 1 -F f.md",
        "env GH_TOKEN=x gh issue close 3",
        "cat > b.md <<'EOF'\nbody\nEOF\ngh issue comment 4 --body-file b.md",
    ],
)
def test_raw_comment_and_close_are_refused(cmd):
    rc, err = run(cmd)
    assert rc == 2 and "scripts/issue-say.py" in err


@pytest.mark.parametrize(
    "cmd",
    [
        "python3 scripts/issue-say.py comment 2660 --body-file /tmp/b.md",
        "gh issue view 2660 --json state",
        "gh issue list --limit 5",
        "gh issue create --title t --body-file b.md",
        "gh pr comment 5 --body hi",
        "git commit -m 'never run gh issue close 3 by hand'",
        "cat >> log.md <<'EOF'\nI ran gh issue comment 4 once.\nEOF",
        "grep -n 'gh issue close' .claude/skills/close-issue-properly/SKILL.md",
    ],
)
def test_allowed(cmd):
    assert run(cmd) == (0, "")


def test_unparseable_fails_open():
    assert run("gh issue close 3 --comment 'unbalanced")[0] == 0


def test_the_hook_does_no_io():
    src = (ROOT / ".claude" / "hooks" / "guard_issue_say.py").read_text()
    for word in ("open(", "subprocess", "os.environ", "urllib", "socket", "import os"):
        assert word not in src
