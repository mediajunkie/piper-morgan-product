"""2775 (2026-12-21): a failed promotion dispatch of fly-deploy.yml is not a red on main.

On 12-21 run 50963460092 failed before changing anything, and as the latest completed `Fly deploy`
run on main it turned main-ci-status red, which locked the promote precheck and every code push.
For fly-deploy.yml the verdict now comes from push runs only, and a failed latest dispatch is
printed on the same line, not counted. Other workflows are read as before.
"""

import json
import os
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
SCRIPT = ROOT / "scripts" / "main-ci-status.sh"
PUSH_WORKFLOW = (
    "name: {name}\non:\n  push:\n    branches: [main]\n  workflow_dispatch: {{}}\njobs: {{}}\n"
)


def _run(tmp_path, file, name, runs):
    wf = tmp_path / ".github" / "workflows"
    wf.mkdir(parents=True)
    (wf / file).write_text(PUSH_WORKFLOW.format(name=name))
    fixture = tmp_path / "runs.json"
    fixture.write_text(json.dumps(runs))
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    gh = bin_dir / "gh"
    gh.write_text(
        '#!/bin/bash\nif [ "$1 $2" = "run list" ]; then cat "$GH_FIXTURE"; '
        'elif [ "$1 $2" = "run view" ]; then echo 1; fi\n'
    )
    gh.chmod(0o755)
    env = dict(
        os.environ,
        PATH=f"{bin_dir}:{os.environ['PATH']}",
        GH_FIXTURE=str(fixture),
        GUARD_ROOT=str(tmp_path),
    )
    return subprocess.run(
        ["bash", str(SCRIPT)], cwd=ROOT, env=env, capture_output=True, text=True, timeout=120
    )


def _r(event, conclusion, created, rid):
    return {
        "event": event,
        "conclusion": conclusion,
        "status": "completed",
        "createdAt": created,
        "startedAt": created,
        "databaseId": rid,
    }


PUSH_OK = _r("push", "success", "2026-12-21T23:57:13Z", 1)
DISPATCH_FAILED = _r("workflow_dispatch", "failure", "2026-12-22T03:29:00Z", 50963460092)


def test_a_failed_dispatch_after_a_green_push_is_not_red(tmp_path):
    out = _run(tmp_path, "fly-deploy.yml", "Fly deploy", [DISPATCH_FAILED, PUSH_OK])
    assert out.returncode == 0, out.stdout + out.stderr
    line = next(ln for ln in out.stdout.splitlines() if ln.startswith("Fly deploy"))
    assert "SUCCESS 2026-12-21T23:57:13Z" in line
    assert (
        "last promotion dispatch FAILED 2026-12-22T03:29:00Z (run 50963460092), not counted red"
        in line
    )
    assert "1 green, 0 red" in out.stdout


def test_a_failed_push_deploy_is_still_red(tmp_path):
    runs = [
        _r("workflow_dispatch", "success", "2026-12-22T04:00:00Z", 3),
        _r("push", "failure", "2026-12-22T01:00:00Z", 2),
        PUSH_OK,
    ]
    out = _run(tmp_path, "fly-deploy.yml", "Fly deploy", runs)
    assert out.returncode == 1
    assert "0 green, 1 red" in out.stdout
    assert "dispatch FAILED" not in out.stdout


def test_a_dispatch_that_succeeded_last_prints_no_note(tmp_path):
    runs = [_r("workflow_dispatch", "success", "2026-12-22T04:00:00Z", 3), DISPATCH_FAILED, PUSH_OK]
    out = _run(tmp_path, "fly-deploy.yml", "Fly deploy", runs)
    assert out.returncode == 0
    assert "dispatch FAILED" not in out.stdout


def test_only_dispatches_is_unmeasured_not_green(tmp_path):
    out = _run(tmp_path, "fly-deploy.yml", "Fly deploy", [DISPATCH_FAILED])
    assert "UNMEASURED" in out.stdout and "dispatch FAILED" in out.stdout
    assert "0 green, 0 red, 1 unmeasured" in out.stdout


def test_another_workflows_failed_dispatch_still_counts(tmp_path):
    out = _run(
        tmp_path,
        "lint.yml",
        "Code Quality",
        [
            _r("workflow_dispatch", "failure", "2026-12-22T03:00:00Z", 9),
            _r("push", "success", "2026-12-22T02:00:00Z", 8),
        ],
    )
    assert out.returncode == 1
    assert "0 green, 1 red" in out.stdout


def test_the_precheck_shows_the_failed_dispatch_as_a_note():
    text = (ROOT / "scripts" / "promote_precheck.sh").read_text()
    assert "grep -F 'last promotion dispatch FAILED'" in text
    assert 'ok "note, not a block:' in text
