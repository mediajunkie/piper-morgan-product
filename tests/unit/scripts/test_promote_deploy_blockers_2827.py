"""Issue 2827: the precheck's deploy row passes over a staging deploy that cannot change staging.

Every push to main starts a staging deploy, a session-log push included, and the precheck
refused while any was queued or running. The judgement lives in
``scripts/promote_deploy_blockers.py``: a changed file is passed over only when it is
outside Tests' trigger paths (the precheck's own regex, handed in) and the image never
contains it (the deploy head's own ``.dockerignore``). Everything else blocks.
"""

import importlib.util
import os
import re
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[3]
HELPER = ROOT / "scripts" / "promote_deploy_blockers.py"
PRECHECK = ROOT / "scripts" / "promote_precheck.sh"

spec = importlib.util.spec_from_file_location("promote_deploy_blockers", HELPER)
blockers = importlib.util.module_from_spec(spec)
spec.loader.exec_module(blockers)


def _tested_paths_re() -> str:
    found = re.findall(r"TESTED_PATHS_RE='([^']+)'", PRECHECK.read_text(encoding="utf-8"))
    assert len(found) == 1
    return found[0]


IGNORE = "# comment\n.git\ndev/\nmailboxes/\ntests/\n*.log\nconfig/*.user.md\n"


@pytest.mark.parametrize(
    "path",
    [
        "dev/2026/12/25/2026-12-25-0417-lead-code-log.md",
        "mailboxes/lead/inbox/a-memo.md",
        "dev/active/lead-carry-forward.md",
        # A script under dev/ is outside the image, and Tests' regex names only top-level
        # .py files, so by the gate's own rule it changes nothing staging serves.
        "dev/2026/12/21/released-whole-turn/run.py",
    ],
)
def test_a_file_outside_the_image_and_outside_tests_paths_does_not_block(path):
    assert blockers.blocking_paths([path], _tested_paths_re(), IGNORE) == []


@pytest.mark.parametrize(
    "path",
    [
        "services/intent_service/clear_todos.py",  # runtime and tested
        "templates/files.html",
        "static/js/chat.js",  # in the image, not on Tests' trigger paths
        "Dockerfile",
        "fly.toml",
        "config/PIPER.md",
        "docs/briefing/PROJECT.md",  # nothing reads it, but the image contains it
        "tests/unit/test_x.py",  # outside the image, on Tests' trigger paths
        "main.py",  # a top-level .py file is on Tests' trigger paths
        "debug.log",  # only a wildcard entry names it, and wildcards leave nothing out
        "config/PIPER.user.md",
        "developer-notes.md",  # "dev/" is a folder, not a prefix of a name
    ],
)
def test_any_other_file_blocks(path):
    assert blockers.blocking_paths([path], _tested_paths_re(), IGNORE) == [path]


def test_one_blocking_file_among_log_files_blocks():
    changed = ["dev/2026/12/25/a-log.md", "web/app.py", "mailboxes/lead/inbox/m.md"]
    assert blockers.blocking_paths(changed, _tested_paths_re(), IGNORE) == ["web/app.py"]


def test_no_ignore_file_means_every_file_blocks():
    assert blockers.blocking_paths(["dev/a-log.md"], _tested_paths_re(), "") == ["dev/a-log.md"]


def test_an_ignore_file_with_an_exception_line_is_not_trusted():
    text = "dev/\n!dev/keep.md\n"
    assert blockers.left_out_of_image(text) == []
    assert blockers.blocking_paths(["dev/a-log.md"], _tested_paths_re(), text) == ["dev/a-log.md"]


def test_the_repos_own_ignore_file_leaves_the_log_and_mail_folders_out():
    """The row is only useful while the real ignore file names these two folders plainly."""
    left_out = blockers.left_out_of_image((ROOT / ".dockerignore").read_text(encoding="utf-8"))
    assert "dev" in left_out and "mailboxes" in left_out


def _git(repo, *args):
    subprocess.run(["git", *args], cwd=repo, check=True, capture_output=True)


def _repo(tmp_path):
    repo = tmp_path / "repo"
    repo.mkdir()
    _git(repo, "init", "-q")
    _git(repo, "config", "user.email", "seat@example.invalid")
    _git(repo, "config", "user.name", "seat")
    (repo / ".dockerignore").write_text(IGNORE)
    (repo / "services").mkdir()
    (repo / "services" / "a.py").write_text("x = 1\n")
    (repo / "dev").mkdir()
    (repo / "dev" / "log.md").write_text("one\n")
    _git(repo, "add", ".")
    _git(repo, "commit", "-q", "-m", "base")
    return repo


def _head(repo):
    return subprocess.run(
        ["git", "rev-parse", "HEAD"], cwd=repo, check=True, capture_output=True, text=True
    ).stdout.strip()


def _run(repo, staging, head, regex=None):
    env = dict(os.environ, TESTED_PATHS_RE=_tested_paths_re() if regex is None else regex)
    return subprocess.run(
        [sys.executable, str(HELPER), staging, head],
        cwd=repo,
        env=env,
        capture_output=True,
        text=True,
    )


def test_the_script_passes_over_a_log_only_commit(tmp_path):
    repo = _repo(tmp_path)
    staging = _head(repo)
    (repo / "dev" / "log.md").write_text("two\n")
    _git(repo, "commit", "-q", "-am", "log")
    out = _run(repo, staging, _head(repo))
    assert out.returncode == 0 and out.stdout == ""


def test_the_script_names_a_runtime_file(tmp_path):
    repo = _repo(tmp_path)
    staging = _head(repo)
    (repo / "dev" / "log.md").write_text("two\n")
    (repo / "services" / "a.py").write_text("x = 2\n")
    _git(repo, "commit", "-q", "-am", "code")
    out = _run(repo, staging, _head(repo))
    assert out.returncode == 0 and out.stdout.split() == ["services/a.py"]


def test_the_script_reads_the_deploy_heads_ignore_file_not_stagings(tmp_path):
    """A head that stops ignoring a folder puts it in the image: its files block."""
    repo = _repo(tmp_path)
    staging = _head(repo)
    (repo / ".dockerignore").write_text(".git\n")
    (repo / "dev" / "log.md").write_text("two\n")
    _git(repo, "commit", "-q", "-am", "ignore file changed")
    out = _run(repo, staging, _head(repo))
    assert out.returncode == 0 and set(out.stdout.split()) == {".dockerignore", "dev/log.md"}


def test_the_script_fails_closed_on_a_commit_it_cannot_read(tmp_path):
    repo = _repo(tmp_path)
    out = _run(repo, _head(repo), "0" * 40)
    assert out.returncode == 3


def test_the_script_fails_closed_without_the_regex(tmp_path):
    repo = _repo(tmp_path)
    out = _run(repo, _head(repo), _head(repo), regex="")
    assert out.returncode == 3


def test_the_precheck_hands_the_helper_its_own_regex_and_blocks_on_a_failed_read():
    """No second list of paths: the row calls the helper with the script's TESTED_PATHS_RE,
    and a helper that fails or prints a path counts as blocking."""
    text = PRECHECK.read_text(encoding="utf-8")
    block = text.split("# 5. No fly-deploy run", 1)[1].split("# 6. Beta", 1)[0]
    assert 'TESTED_PATHS_RE="$TESTED_PATHS_RE" python3' in block
    assert 'promote_deploy_blockers.py" "$sha" "$head"' in block
    assert 'if [ "$could_rc" -ne 0 ] || [ -n "$could" ]; then' in block
    assert 'if [ -z "$sha" ] || [ -z "$heads" ]; then' in block
    assert "TESTED_PATHS_RE" not in HELPER.read_text(encoding="utf-8").split('"""', 2)[2].replace(
        'os.environ.get("TESTED_PATHS_RE", "")', ""
    ).replace("TESTED_PATHS_RE=…", "")


# --- The row itself, run: the precheck's step 5 with a stand-in ``gh`` ---------------


def _run_row(tmp_path, repo, staging, runs):
    """Run the precheck's own step 5 text against ``runs`` (run id, head) still active."""
    text = PRECHECK.read_text(encoding="utf-8")
    block = (
        "# 5. No fly-deploy run"
        + text.split("# 5. No fly-deploy run", 1)[1].split("# 6. Beta", 1)[0]
    )
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    gh = bin_dir / "gh"
    lines = "\n".join(f"{run_id} {head}" for run_id, head in runs)
    gh.write_text(
        "#!/bin/bash\n"
        'case "$*" in\n'
        f"  *databaseId*) printf '%s\\n' \"{lines}\" ;;\n"
        f"  *) echo {len(runs)} ;;\n"
        "esac\n"
    )
    gh.chmod(0o755)
    scripts = tmp_path / "scripts"
    scripts.mkdir()
    (scripts / "promote_deploy_blockers.py").write_text(HELPER.read_text(encoding="utf-8"))
    row = scripts / "row.sh"
    row.write_text(
        "not_ready=0\nunmeasured=0\n"
        'ok()   { echo "  ok    $*"; }\n'
        'no()   { echo "  NO    $*"; not_ready=1; }\n'
        'unk()  { echo "  ??    $*"; unmeasured=1; }\n'
        "REPO=owner/repo\n"
        f"sha={staging}\n"
        f"TESTED_PATHS_RE='{_tested_paths_re()}'\n" + block + '\nexit "$not_ready"\n'
    )
    return subprocess.run(
        ["bash", str(row)],
        cwd=repo,
        env=dict(os.environ, PATH=f"{bin_dir}:{os.environ['PATH']}"),
        capture_output=True,
        text=True,
    )


def _commit(repo, path, text, message):
    (repo / path).write_text(text)
    _git(repo, "commit", "-q", "-am", message)
    return _head(repo)


def test_the_row_passes_over_a_log_only_deploy_and_names_it(tmp_path):
    repo = _repo(tmp_path)
    staging = _head(repo)
    head = _commit(repo, "dev/log.md", "two\n", "log")
    out = _run_row(tmp_path, repo, staging, [("7001", head)])
    assert out.returncode == 0, out.stdout + out.stderr
    assert "  ok    1 fly-deploy run(s) in progress, none can change staging" in out.stdout
    assert f"7001 ({head[:10]})" in out.stdout
    assert "outside Tests' trigger paths and outside the image" in out.stdout


def test_the_row_blocks_on_a_deploy_that_changes_a_runtime_file(tmp_path):
    repo = _repo(tmp_path)
    staging = _head(repo)
    head = _commit(repo, "services/a.py", "x = 2\n", "code")
    out = _run_row(tmp_path, repo, staging, [("7002", head)])
    assert out.returncode == 1
    assert (
        "  NO    1 fly-deploy run(s) queued or in progress that could change staging" in out.stdout
    )


def test_the_row_blocks_when_one_of_two_deploys_could_change_staging(tmp_path):
    repo = _repo(tmp_path)
    staging = _head(repo)
    log_head = _commit(repo, "dev/log.md", "two\n", "log")
    code_head = _commit(repo, "services/a.py", "x = 2\n", "code")
    out = _run_row(tmp_path, repo, staging, [("7003", log_head), ("7004", code_head)])
    assert out.returncode == 1
    assert "  NO    1 fly-deploy run(s)" in out.stdout
    assert f"passed over: 7003 ({log_head[:10]})" in out.stdout


def test_the_row_blocks_on_a_deploy_whose_commit_it_cannot_read(tmp_path):
    repo = _repo(tmp_path)
    out = _run_row(tmp_path, repo, _head(repo), [("7005", "0" * 40)])
    assert out.returncode == 1
    assert "  NO    1 fly-deploy run(s)" in out.stdout


def test_the_row_blocks_when_staging_gave_no_commit(tmp_path):
    repo = _repo(tmp_path)
    head = _commit(repo, "dev/log.md", "two\n", "log")
    out = _run_row(tmp_path, repo, "", [("7006", head)])
    assert out.returncode == 1
    assert "  NO    1 fly-deploy run(s)" in out.stdout
