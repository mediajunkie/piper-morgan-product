"""Issue 2471: each deploy step in ``.github/workflows/fly-deploy.yml`` has a time limit,
and a failed or timed-out deploy says its state is unknown.

Found on 2026-11-27: the MCP deploy step hung for over 30 minutes with no limit; left
alone it would have run to GitHub's six-hour default and could have rolled out at a
moment nobody chose. Arch read the measured durations and accepted the limits as STEP
limits (mail 01M8G0QNGE, 2026-11-27): staging 20 minutes, the promotion 15, the MCP
deploy 20, each above the longest measured step plus flyctl's own 600-second wait.
xian's yes: 2026-12-02 (Exec's relay, mail 01M8VXF3K2).

A timeout rolls nothing back. So the step after each deploy step says, on a failure or
a timeout, that the state is unknown, to read the served sha and the run's own state
first, and not to re-run.

Layer: the workflow file as parsed YAML. Not a run of the workflow.
"""

from pathlib import Path

import pytest
import yaml

WORKFLOW = Path(__file__).resolve().parents[2] / ".github" / "workflows" / "fly-deploy.yml"

#: job, the deploy step's name, its id, the limit in minutes, longest measured seconds.
DEPLOYS = [
    ("deploy-staging", "Deploy main to piper-morgan-staging", "deploy_staging", 20, 161),
    ("promote-alpha", "Promote that exact image to alpha", "promote", 15, 72),
    ("deploy-mcp", "Deploy main to piper-morgan-mcp", "deploy_mcp", 20, 121),
]
FLYCTL_WAIT_SECONDS = 600


@pytest.fixture(scope="module")
def jobs():
    return yaml.safe_load(WORKFLOW.read_text(encoding="utf-8"))["jobs"]


def _step(jobs, job, name):
    steps = jobs[job]["steps"]
    index = next(i for i, s in enumerate(steps) if s.get("name") == name)
    return steps, index


@pytest.mark.parametrize("job,name,step_id,minutes,measured", DEPLOYS)
def test_each_deploy_step_has_its_ruled_limit(jobs, job, name, step_id, minutes, measured):
    steps, i = _step(jobs, job, name)
    step = steps[i]
    assert step.get("id") == step_id
    assert step.get("timeout-minutes") == minutes
    # Above the longest measured step plus everything flyctl itself waits for, so the
    # limit fires only on a real hang.
    assert minutes * 60 > measured + FLYCTL_WAIT_SECONDS
    # Issue 2523: the staging step runs its flyctl deploy through a script (one retry on
    # one Fly-side failure shape), so the wait flag is read from the script it names.
    run = step["run"]
    if "scripts/staging_deploy_with_one_retry.sh" in run:
        run = (WORKFLOW.parents[2] / "scripts" / "staging_deploy_with_one_retry.sh").read_text(
            encoding="utf-8"
        )
    assert f"--wait-timeout {FLYCTL_WAIT_SECONDS}" in run
    assert "continue-on-error" not in step


@pytest.mark.parametrize("job,name,step_id,minutes,measured", DEPLOYS)
def test_the_next_step_says_the_state_is_unknown(jobs, job, name, step_id, minutes, measured):
    steps, i = _step(jobs, job, name)
    note = steps[i + 1]
    assert "state is UNKNOWN" in note["name"]
    condition = " ".join(str(note["if"]).split())
    assert condition == (
        "${{ failure() && steps." + step_id + ".outcome != 'success' && steps."
        f"{step_id}.outcome != 'skipped' }}}}"
    )
    text = note["run"]
    assert "::error title=" in text
    for must in (
        "failed or reached its time limit",
        "UNKNOWN",
        "Read the served sha at",
        "Do not re-run this job",
        "Fly's releases are read by xian's hands only",
    ):
        assert must in text, must
    # It prints one line and does nothing else: no fly command, no retry.
    assert "flyctl" not in text and text.strip().startswith('echo "::error ')


def test_the_limits_are_on_steps_not_on_jobs(jobs):
    """Arch's condition: the limit goes on the deploy step. A job-level limit would
    also cut the gates and the verify step, which have their own bounds."""
    for job, *_ in DEPLOYS:
        assert "timeout-minutes" not in jobs[job]


def test_exactly_three_steps_carry_a_limit(jobs):
    limited = [
        (job, step.get("name"))
        for job, body in jobs.items()
        for step in body.get("steps", [])
        if "timeout-minutes" in step
    ]
    assert sorted(limited) == sorted((job, name) for job, name, *_ in DEPLOYS)


def test_the_mcp_step_marks_when_its_deploy_started_and_returned(jobs):
    """Its flyctl output is unread by design, so our own timestamps are what show how
    long a hang ran."""
    steps, i = _step(jobs, "deploy-mcp", "Deploy main to piper-morgan-mcp")
    run = steps[i]["run"]
    started = run.index('echo "flyctl deploy started: $(date -u +%Y-%m-%dT%H:%M:%SZ)"')
    call = run.index("if flyctl deploy")
    assert started < call
    assert run.count('echo "flyctl deploy returned: $(date -u +%Y-%m-%dT%H:%M:%SZ)"') == 2
    assert ">/dev/null 2>&1" in run  # the output is still not printed
