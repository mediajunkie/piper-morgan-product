"""Issue 2523: the staging deploy retries once, on exactly one Fly-side failure shape.

xian's yes, 2026-12-05 (Exec's relay, mail 01M94F52AV): one retry, only on Fly's "machine
exited with non-zero status of -1" right after the release command finished clean, and
only for staging. A real migration failure is never retried.

LAYER: the step's own shell script (``scripts/staging_deploy_with_one_retry.sh``) run for
real with a stand-in ``flyctl`` first on PATH that plays back scripted attempts and counts
its calls; and the workflow file read as YAML. No Fly call, no token.
DENOMINATOR: an ordinary success (one call); the retried shape then success (two calls, a
notice); the retried shape twice (two calls, fails); a real release failure (one call,
fails); a failure holding only one of the two lines, each way (one call); a build failure
(one call); the arguments flyctl is given on both attempts; a missing GITHUB_SHA; the
workflow uses the script in the staging job and nowhere else; the step keeps its id, its
condition and its time limit.
"""

import os
import stat
import subprocess
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[3]
SCRIPT = ROOT / "scripts" / "staging_deploy_with_one_retry.sh"
WORKFLOW = ROOT / ".github" / "workflows" / "fly-deploy.yml"

CLEAN = "Main child exited normally with code: 0"
MINUS_ONE = "Error: release command failed - aborting deployment. machine 1857 exited with non-zero status of -1"
FLY_SIDE = f"INFO  [alembic.runtime.migration] Context impl PostgresqlImpl.\n{CLEAN}\n{MINUS_ONE}\n"
REAL_MIGRATION_FAILURE = (
    "sqlalchemy.exc.ProgrammingError: relation already exists\n"
    "Main child exited normally with code: 1\n"
    "Error: release command failed - aborting deployment. machine 1857 exited with non-zero status of 1\n"
)
OK = "Visit your newly deployed app at https://piper-morgan-staging.fly.dev/\n"


def _run(tmp_path, attempts, sha="abc123"):
    """Run the script with a stand-in flyctl. ``attempts`` is [(output, exit code), ...]:
    what flyctl prints and returns on its first, second, ... call."""
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    state = tmp_path / "state"
    state.mkdir()
    for n, (output, code) in enumerate(attempts, 1):
        (state / f"out{n}").write_text(output)
        (state / f"code{n}").write_text(str(code))
    stub = bin_dir / "flyctl"
    stub.write_text(
        "#!/usr/bin/env bash\n"
        f'S="{state}"\n'
        'n=$(( $(cat "$S/calls" 2>/dev/null || echo 0) + 1 ))\n'
        'echo "$n" > "$S/calls"\n'
        'echo "$*" >> "$S/args"\n'
        'if [ ! -f "$S/out$n" ]; then echo "stub flyctl: unexpected call $n" >&2; exit 97; fi\n'
        'cat "$S/out$n"\n'
        'exit "$(cat "$S/code$n")"\n'
    )
    stub.chmod(stub.stat().st_mode | stat.S_IEXEC)
    env = {"PATH": f"{bin_dir}:{os.environ['PATH']}", "HOME": str(tmp_path)}
    if sha is not None:
        env["GITHUB_SHA"] = sha
    done = subprocess.run(
        ["bash", str(SCRIPT)], capture_output=True, text=True, env=env, timeout=60, cwd=tmp_path
    )
    calls = int((state / "calls").read_text()) if (state / "calls").exists() else 0
    args = (state / "args").read_text().splitlines() if (state / "args").exists() else []
    return done, calls, args


def test_an_ordinary_success_runs_once(tmp_path):
    done, calls, _args = _run(tmp_path, [(OK, 0)])
    assert done.returncode == 0 and calls == 1
    assert "retried" not in done.stdout


def test_the_fly_side_shape_retries_once_and_passes(tmp_path):
    done, calls, _args = _run(tmp_path, [(FLY_SIDE, 1), (OK, 0)])
    assert done.returncode == 0 and calls == 2
    assert "::notice title=Staging deploy retried once (issue 2523)::" in done.stdout
    # Both attempts' output stays in the log.
    assert MINUS_ONE in done.stdout and OK.strip() in done.stdout


def test_the_same_shape_twice_fails_and_is_not_tried_a_third_time(tmp_path):
    done, calls, _args = _run(tmp_path, [(FLY_SIDE, 1), (FLY_SIDE, 1), (OK, 0)])
    assert done.returncode == 1 and calls == 2
    assert "::error title=Staging deploy failed twice::" in done.stdout


def test_a_retry_that_fails_another_way_fails_with_its_own_status(tmp_path):
    done, calls, _args = _run(tmp_path, [(FLY_SIDE, 1), ("Error: failed to fetch an image\n", 7)])
    assert done.returncode == 7 and calls == 2


def test_a_real_migration_failure_is_never_retried(tmp_path):
    done, calls, _args = _run(tmp_path, [(REAL_MIGRATION_FAILURE, 1), (OK, 0)])
    assert done.returncode == 1 and calls == 1
    assert "it is not retried" in done.stdout and "::notice" not in done.stdout


@pytest.mark.parametrize(
    "output",
    [
        f"{CLEAN}\nError: health checks failed\n",  # the release was clean, another failure
        f"{MINUS_ONE}\n",  # status -1 with no clean release line
        "Error: failed to build: exit code 1\n",
        "",
    ],
    ids=[
        "clean-release-other-failure",
        "minus-one-without-clean-release",
        "build-failure",
        "no-output",
    ],
)
def test_only_both_lines_together_are_retried(tmp_path, output):
    done, calls, _args = _run(tmp_path, [(output, 1), (OK, 0)])
    assert done.returncode == 1 and calls == 1


def test_a_failure_status_other_than_one_is_passed_through(tmp_path):
    done, calls, _args = _run(tmp_path, [("Error: timed out\n", 124)])
    assert done.returncode == 124 and calls == 1


def test_flyctl_gets_the_same_arguments_on_both_attempts(tmp_path):
    _done, _calls, args = _run(tmp_path, [(FLY_SIDE, 1), (OK, 0)], sha="feedc0de")
    expected = (
        "deploy --app piper-morgan-staging --remote-only "
        "--build-arg PIPER_GIT_SHA=feedc0de --wait-timeout 600"
    )
    assert args == [expected, expected]


def test_without_the_commit_sha_nothing_is_deployed(tmp_path):
    done, calls, _args = _run(tmp_path, [(OK, 0)], sha=None)
    assert done.returncode != 0 and calls == 0


# ── the workflow ──


@pytest.fixture(scope="module")
def jobs():
    return yaml.safe_load(WORKFLOW.read_text(encoding="utf-8"))["jobs"]


def _steps_running(jobs, needle):
    return [
        (job, step.get("name"))
        for job, body in jobs.items()
        for step in body.get("steps", [])
        if needle in str(step.get("run", ""))
    ]


def test_only_the_staging_job_uses_the_retry(jobs):
    assert _steps_running(jobs, "staging_deploy_with_one_retry.sh") == [
        ("deploy-staging", "Deploy main to piper-morgan-staging")
    ]


def test_the_staging_step_keeps_its_id_condition_token_and_time_limit(jobs):
    step = next(
        s
        for s in jobs["deploy-staging"]["steps"]
        if s.get("name") == "Deploy main to piper-morgan-staging"
    )
    assert step["id"] == "deploy_staging"
    assert step["timeout-minutes"] == 20
    assert (
        step["if"]
        == "steps.gate.outputs.present == 'true' && steps.health.outputs.verdict != 'red'"
    )
    assert list(step["env"]) == ["FLY_API_TOKEN"]
    assert "FLY_API_TOKEN_STAGING" in step["env"]["FLY_API_TOKEN"]
    code = "\n".join(l for l in step["run"].splitlines() if not l.strip().startswith("#"))
    assert code.strip() == "bash scripts/staging_deploy_with_one_retry.sh"


def test_the_promotion_and_the_mcp_deploy_do_not_use_the_retry(jobs):
    for job in ("promote-alpha", "deploy-mcp"):
        runs = "\n".join(str(s.get("run", "")) for s in jobs[job]["steps"])
        assert "staging_deploy_with_one_retry" not in runs
        assert "flyctl deploy" in runs  # each still calls flyctl itself


def test_no_new_secret_and_no_new_permission_came_with_the_change(jobs):
    import re
    from collections import Counter

    text = WORKFLOW.read_text(encoding="utf-8")
    assert Counter(re.findall(r"secrets\.([A-Z_]+)", text)) == {
        "FLY_API_TOKEN_STAGING": 4,
        "FLY_API_TOKEN_ALPHA": 2,
        "FLY_API_TOKEN_MCP": 2,
    }
    assert jobs["deploy-staging"]["permissions"] == {"contents": "read", "actions": "read"}


def test_the_header_says_what_a_real_failure_looks_like():
    head = WORKFLOW.read_text(encoding="utf-8").split("name: Fly deploy", 1)[0]
    assert "ONE RETRY, STAGING ONLY (issue 2523" in head
    assert "Main child exited normally with code: 0" in head
    assert "exited with non-zero status of -1" in head
    assert "A REAL failure does not look like that" in head


def test_the_script_and_the_workflow_say_the_script_is_part_of_the_deploy_path():
    """HOST's ask: nothing mechanical guards the deploy path, the review rule does, so
    the next person to touch the script must not take it for an ordinary one."""
    src = SCRIPT.read_text(encoding="utf-8")
    assert "THIS FILE IS PART OF THE DEPLOY PATH" in src
    assert "deploy-path change under the review" in src and "HOST" in src
    assert "NOT SEEN, AND A CLAIM RATHER THAN A TEST" in src
    head = WORKFLOW.read_text(encoding="utf-8").split("name: Fly deploy", 1)[0]
    assert "it is part of the deploy path" in head


def test_the_script_reads_no_secret_and_touches_only_staging():
    src = SCRIPT.read_text(encoding="utf-8")
    code = "\n".join(l for l in src.splitlines() if not l.strip().startswith("#"))
    assert "FLY_API_TOKEN" not in code and "secrets" not in code
    assert code.count("--app piper-morgan-staging") == 1
    assert "piper-morgan-mcp" not in code and "--app piper-morgan " not in code
    assert code.count("deploy_once ") == 2  # the first attempt and the one retry
