"""gh-limit-flag hook (root-cause proposal item 7, CIO 2026-12-14).

A `gh` listing that returns exactly its limit is probably cut. The hook warns (exit 2, stderr) when
the last pipeline stage is a gh listing and the rows it printed equal the explicit --limit/-L or
gh's default for that listing. It stays silent when a later pipe stage changes the count, when the
count is under the limit, and on input it can't read.
"""

import json
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
HOOK = ROOT / ".claude" / "hooks" / "gh-limit-flag.sh"


def run(command, stdout, response_is_dict=True):
    event = {
        "tool_name": "Bash",
        "tool_input": {"command": command},
        "tool_response": {"stdout": stdout, "stderr": ""} if response_is_dict else stdout,
    }
    r = subprocess.run(["bash", str(HOOK)], input=json.dumps(event), capture_output=True, text=True)
    return r.returncode, r.stderr


def lines(n):
    return "".join(f"{i}\tOPEN\ttitle {i}\n" for i in range(n))


def test_explicit_limit_reached_warns():
    rc, err = run("gh issue list --repo o/r --limit 5", lines(5))
    assert rc == 2 and "TRUNCATED? 5 rows = the limit (5)" in err


def test_short_flag_and_equals_form():
    assert run("gh pr list -L 3", lines(3))[0] == 2
    assert run("gh pr list --limit=3", lines(3))[0] == 2


def test_default_limit_reached_warns():
    assert run("gh issue list --repo o/r", lines(30))[0] == 2
    assert run("gh run list --branch main", lines(20))[0] == 2


def test_under_the_limit_is_silent():
    assert run("gh issue list --limit 50", lines(49)) == (0, "")


def test_json_array_is_counted_by_length():
    out = json.dumps([{"number": i} for i in range(10)])
    assert run("gh issue list --json number --limit 10", out)[0] == 2
    assert run("gh issue list --json number --limit 11", out)[0] == 0


def test_a_later_pipe_stage_is_left_alone():
    assert run("gh issue list --limit 5 | head -5", lines(5))[0] == 0


def test_the_last_command_is_the_one_counted():
    assert run("cd /x && gh issue list --limit 4", lines(4))[0] == 2
    assert run("gh issue list --limit 4; echo done", "done\n")[0] == 0


def test_non_listing_gh_and_non_gh_are_silent():
    assert run("gh issue view 12", lines(30))[0] == 0
    assert run("ls -1", lines(30))[0] == 0


def test_unreadable_input_is_silent():
    r = subprocess.run(["bash", str(HOOK)], input="not json", capture_output=True, text=True)
    assert r.returncode == 0
    assert run("gh issue list --limit 2", lines(2), response_is_dict=False)[0] == 2
    no_response = json.dumps({"tool_input": {"command": "gh issue list --limit 2"}})
    r = subprocess.run(["bash", str(HOOK)], input=no_response, capture_output=True, text=True)
    assert r.returncode == 0


def test_a_quoted_jq_pipe_stays_in_its_word():
    """Arch 01M9TZ1GE2: the cohort's commonest form was silent when split by regex."""
    cmd = "gh issue list --limit 3 --json number -q '.[] | .number'"
    assert run(cmd, "1\n2\n3\n")[0] == 2
    assert run(cmd + " | head -3", "1\n2\n3\n")[0] == 0


def test_a_printed_count_is_read_as_the_count():
    assert run("gh issue list --limit 3 --json number -q length", "3\n")[0] == 2
    assert run("gh issue list --limit 3 --json number -q length", "2\n")[0] == 0


def test_a_limit_inside_quotes_is_not_the_flag():
    assert run("gh search issues 'say --limit 2 here'", lines(2))[0] == 0
    assert run("gh search issues 'say --limit 2 here'", lines(30))[0] == 2


def test_newline_and_and_separate_commands():
    assert run("cd /x\ngh pr list -L 2", lines(2))[0] == 2
    assert run("gh pr list -L 2 && echo ok", "ok\n")[0] == 0


def test_unbalanced_quotes_are_silent():
    assert run("gh issue list --limit 2 -q '.[", lines(2))[0] == 0
