"""Issue 2504: the MCP deploy refuses when main has a migration beta has not run.

The MCP app shares beta's database and its deploy job runs no migration. Arch's rule
(decisions.log, 2026-12-03): it is deployed only from a commit with no change under
``alembic/versions`` since the commit beta serves, and an unknown never passes.

Two layers, each named in its tests:
- the guard script, run for real against small git repositories made here;
- the workflow file as parsed YAML (where the step sits and what it may do).
Not covered here: a run of the workflow. The first MCP dispatch after this lands is
that test, and the issue records it.
"""

import subprocess
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = ROOT / "scripts" / "mcp_migration_guard.sh"
WORKFLOW = ROOT / ".github" / "workflows" / "fly-deploy.yml"
STEP_NAME = "Refuse when main has a migration beta has not run"


def _git(repo, *args):
    done = subprocess.run(
        ["git", "-c", "user.name=t", "-c", "user.email=t@example.invalid", *args],
        cwd=repo,
        capture_output=True,
        text=True,
        check=True,
    )
    return done.stdout.strip()


def _commit(repo, path, text):
    target = repo / path
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(text, encoding="utf-8")
    _git(repo, "add", path)
    _git(repo, "commit", "-q", "-m", f"change {path}")
    return _git(repo, "rev-parse", "HEAD")


@pytest.fixture
def repo(tmp_path):
    _git(tmp_path, "init", "-q", "-b", "main")
    _commit(tmp_path, "alembic/versions/a_first.py", "revision = 'a'\n")
    return tmp_path


def _guard(repo, *args):
    return subprocess.run(
        ["bash", str(SCRIPT), *args], cwd=repo, capture_output=True, text=True, check=False
    )


def test_it_passes_when_no_migration_differs(repo):
    served = _git(repo, "rev-parse", "HEAD")
    _commit(repo, "services/thing.py", "x = 1\n")
    done = _guard(repo, served)
    assert done.returncode == 0, done.stdout
    assert "No migration differs" in done.stdout
    assert "::error" not in done.stdout


def test_it_passes_when_beta_serves_the_commit_being_deployed(repo):
    served = _git(repo, "rev-parse", "HEAD")
    assert _guard(repo, served, served).returncode == 0


@pytest.mark.parametrize("change", ["added", "edited", "deleted"])
def test_it_refuses_when_a_migration_differs(repo, change):
    served = _git(repo, "rev-parse", "HEAD")
    if change == "added":
        _commit(repo, "alembic/versions/b_second.py", "revision = 'b'\n")
        named = "alembic/versions/b_second.py"
    elif change == "edited":
        _commit(repo, "alembic/versions/a_first.py", "revision = 'a2'\n")
        named = "alembic/versions/a_first.py"
    else:
        _git(repo, "rm", "-q", "alembic/versions/a_first.py")
        _git(repo, "commit", "-q", "-m", "remove a migration")
        named = "alembic/versions/a_first.py"
    done = _guard(repo, served)
    assert done.returncode == 1
    assert "::error title=Main has a migration beta has not run::" in done.stdout
    assert named in done.stdout
    assert "Promote main to beta first" in done.stdout
    assert "Nothing was deployed." in done.stdout


@pytest.mark.parametrize(
    "served",
    [
        "",
        "016b433cf6",  # a short sha
        "016b433cf661acd5d8ed4f606d8e7553d50594a",  # 39 characters
        "016b433cf661acd5d8ed4f606d8e7553d50594adf",  # 41 characters
        "016B433CF661ACD5D8ED4F606D8E7553D50594AD",  # not lower-case hex
        "main",
        "HEAD",
        "null",
        "016b433cf661acd5d8ed4f606d8e7553d50594ad; echo",
    ],
)
def test_it_refuses_a_served_sha_that_is_unread_or_not_a_full_sha(repo, served):
    done = _guard(repo, served)
    assert done.returncode == 1
    assert "::error title=Beta's served commit not read::" in done.stdout
    assert "No migration differs" not in done.stdout


def test_it_refuses_with_no_argument_at_all(repo):
    done = _guard(repo)
    assert done.returncode == 1
    assert "::error title=Beta's served commit not read::" in done.stdout


def test_it_refuses_a_sha_this_checkout_does_not_have(repo):
    done = _guard(repo, "0" * 40)
    assert done.returncode == 1
    assert "::error title=Beta's served commit is not in this checkout::" in done.stdout


def test_it_refuses_a_served_commit_that_is_not_an_ancestor(repo):
    base = _git(repo, "rev-parse", "HEAD")
    _git(repo, "checkout", "-q", "-b", "side")
    served = _commit(repo, "services/side.py", "y = 1\n")
    _git(repo, "checkout", "-q", "main")
    _commit(repo, "services/thing.py", "x = 1\n")
    assert served != base
    done = _guard(repo, served)
    assert done.returncode == 1
    assert "::error title=Beta's served commit is not in main's history::" in done.stdout


def test_it_refuses_in_a_shallow_checkout_where_history_is_missing(repo, tmp_path_factory):
    served = _git(repo, "rev-parse", "HEAD")
    _commit(repo, "services/thing.py", "x = 1\n")
    shallow = tmp_path_factory.mktemp("shallow")
    subprocess.run(
        ["git", "clone", "-q", "--depth", "1", f"file://{repo}", str(shallow)],
        check=True,
        capture_output=True,
    )
    done = _guard(shallow, served)
    assert done.returncode == 1
    assert "is not in this checkout" in done.stdout


def test_the_script_runs_no_flyctl_and_names_no_secret():
    code = [
        line
        for line in SCRIPT.read_text(encoding="utf-8").splitlines()
        if not line.lstrip().startswith("#")
    ]
    text = "\n".join(code)
    for word in ("flyctl", "fly ", "secrets", "TOKEN", "curl", "eval"):
        assert word not in text, word


# --- the workflow file, as parsed YAML ---


@pytest.fixture(scope="module")
def steps():
    doc = yaml.safe_load(WORKFLOW.read_text(encoding="utf-8"))
    return doc["jobs"]["deploy-mcp"]["steps"]


def test_the_step_sits_before_the_token_gate_and_before_any_flyctl(steps):
    names = [s.get("name") or s.get("uses") for s in steps]
    guard = names.index(STEP_NAME)
    gate = next(i for i, s in enumerate(steps) if s.get("id") == "mcp_gate")
    first_fly = next(
        i for i, s in enumerate(steps) if "flyctl" in (str(s.get("uses", "")) + s.get("run", ""))
    )
    assert guard < gate < first_fly


def test_the_step_always_runs_and_cannot_be_passed_over(steps):
    step = next(s for s in steps if s.get("name") == STEP_NAME)
    assert "if" not in step
    assert "continue-on-error" not in step
    run = step["run"]
    assert 'bash scripts/mcp_migration_guard.sh "${beta_sha}" "${GITHUB_SHA}"' in run
    assert run.rstrip().endswith(
        'bash scripts/mcp_migration_guard.sh "${beta_sha}" "${GITHUB_SHA}"'
    )
    assert "https://alpha.pipermorgan.ai/health" in run  # the app beta.pipermorgan.ai serves
    assert 'get("git_sha","")' in run
    assert "flyctl" not in run and "secrets." not in run and "|| exit 0" not in run


def test_the_checkout_has_full_history_for_the_comparison(steps):
    checkout = next(s for s in steps if str(s.get("uses", "")).startswith("actions/checkout"))
    assert checkout.get("with") == {"fetch-depth": 0}


def test_the_guard_is_in_the_mcp_job_only():
    doc = yaml.safe_load(WORKFLOW.read_text(encoding="utf-8"))
    holders = [
        name
        for name, job in doc["jobs"].items()
        if any("mcp_migration_guard.sh" in s.get("run", "") for s in job["steps"])
    ]
    assert holders == ["deploy-mcp"]
