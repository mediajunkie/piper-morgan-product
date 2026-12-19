"""Item 10 step 4(a): a guard change must name its custody read.

Concept: docs/internal/operations/guard-install-route-setup-2026-12-11.md (step 4)
"""

import importlib.util
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
spec = importlib.util.spec_from_file_location("cct", ROOT / "scripts/check_custody_trailer.py")
cct = importlib.util.module_from_spec(spec)
spec.loader.exec_module(cct)

GOOD = "01M9M48D9DW2G8QF5G7DA8NAN3"
LISTED = {"scripts/main-ci-status.sh"}


def test_guard_commit_with_trailer_passes():
    msg = f"guards: x\n\nCustody-Read: {GOOD}\n"
    assert cct.offenders([("a" * 40, msg, ["scripts/git-hooks/pre-push"])], LISTED) == []


def test_guard_commit_without_trailer_is_listed():
    bad = cct.offenders(
        [("b" * 40, "guards: x\n", ["scripts/main-ci-status.sh", "README.md"])], LISTED
    )
    assert bad == [("b" * 40, ["scripts/main-ci-status.sh"])]


def test_non_guard_commit_needs_nothing():
    assert cct.offenders([("c" * 40, "docs: x\n", ["docs/a.md"])], LISTED) == []


def test_elided_or_misshapen_ids_do_not_count():
    for bad_id in (
        "01M9M48D9D...",
        "01M9M48D9D…",
        GOOD[:-1],
        GOOD + "X",
        GOOD.replace("W", "I"),
        "<id>",
    ):
        msg = f"guards: x\n\nCustody-Read: {bad_id}\n"
        assert cct.offenders([("d" * 40, msg, ["scripts/git-hooks/commit-msg"])], LISTED), bad_id


def test_trailer_in_prose_does_not_count():
    msg = f"guards: x mentions Custody-Read: {GOOD} inline\n"
    assert cct.offenders([("e" * 40, msg, ["scripts/git-hooks/commit-msg"])], LISTED)


def test_listed_paths_exist():
    listed = cct.guard_paths(cct.LIST.read_text())
    assert listed, "guard-files.txt is empty"
    missing = sorted(p for p in listed if not (ROOT / p).exists())
    assert not missing, f"guard-files.txt names missing paths: {missing}"


def _glob_re(glob):
    out = ""
    i = 0
    while i < len(glob):
        if glob.startswith("**", i):
            out += ".*"
            i += 2
        elif glob[i] == "*":
            out += "[^/]*"
            i += 1
        else:
            out += re.escape(glob[i])
            i += 1
    return re.compile(out + "$")


def test_every_guard_path_triggers_the_workflow():
    """The workflow's path globs cover every guard path, so no guard change skips the check."""
    wf = (ROOT / ".github/workflows/guard-custody.yml").read_text()
    block = wf.split("paths:", 1)[1].split("permissions:", 1)[0]
    globs = [_glob_re(g) for g in re.findall(r'^\s*-\s*"([^"]+)"\s*$', block, re.M)]
    guards = cct.all_guards(cct.LIST.read_text(), (ROOT / cct.LINT).read_text())
    guards |= {"scripts/git-hooks/pre-push", ".token-lint-baseline.txt"}
    uncovered = sorted(g for g in guards if not any(r.match(g) for r in globs))
    assert uncovered == []


def test_push_gates_are_guards():
    """Arch 01M9M4E6FF: the gates and their data need a custody read too."""
    guards = cct.all_guards(cct.LIST.read_text(), (ROOT / cct.LINT).read_text())
    for p in (
        "scripts/run-push-gates.sh",
        "scripts/ratchet_ceilings.json",
        "scripts/token_lint.py",
    ):
        assert cct.is_guard(p, guards), p
    assert cct.is_guard(".token-lint-baseline.txt", guards)
    assert not cct.is_guard("docs/x.md", guards)
    assert not cct.is_guard("scripts/some_new_tool.py", guards)


def test_every_lint_gate_step_is_found():
    """HOST 01M9M5NSNC: the gates found equal the gate steps in lint.yml, counted by step."""
    text = (ROOT / cct.LINT).read_text()
    steps = re.split(r"^\s+- name:", text, flags=re.M)[1:]
    gate_steps = [
        st
        for st in steps
        if re.search(r"^\s+(python scripts/|\./scripts/|python -m pytest tests/)", st, re.M)
    ]
    found = cct.lint_gates(text)
    assert len(found) == len(gate_steps), (sorted(found), len(gate_steps))
    assert "scripts/check-deploy-trigger-parity.sh" in found
    assert "tests/unit/scripts/test_site_internal_children_reviewed.py" in found


def test_checker_files_are_guards():
    """HOST 01M9M5NSNC: a commit weakening the checker must not pass itself."""
    guards = cct.all_guards(cct.LIST.read_text(), (ROOT / cct.LINT).read_text())
    for p in (
        "scripts/check_custody_trailer.py",
        ".github/workflows/guard-custody.yml",
        "tests/unit/scripts/test_check_custody_trailer.py",
        "tests/unit/scripts/test_git_hooks_offline.py",
    ):
        assert cct.is_guard(p, guards), p


def test_lint_gates_read_from_lint_yml():
    text = "jobs:\n  x:\n    steps:\n      - run: |\n          python scripts/a_lint.py --all\n"
    assert cct.lint_gates(text) == {"scripts/a_lint.py"}


def test_bad_range_cannot_measure():
    assert cct.main(["x", "no-range"]) == 3


def _repo(tmp_path, message):
    """A throwaway repo whose second commit touches a hook file with `message`."""
    import os
    import subprocess

    env = {
        k: v
        for k, v in os.environ.items()
        if not k.startswith("GIT_")  # a hook's GIT_DIR must not point these calls at the real repo
    }
    env.update(
        GIT_CONFIG_GLOBAL="/dev/null",
        GIT_CONFIG_NOSYSTEM="1",
        GIT_CEILING_DIRECTORIES=str(tmp_path),
    )

    def run(*a):
        subprocess.run(["git", *a], cwd=tmp_path, env=env, check=True, capture_output=True)

    run("init", "-q")
    run("-c", "user.name=t", "-c", "user.email=t@t", "commit", "-q", "--allow-empty", "-m", "base")
    hooks = tmp_path / "scripts/git-hooks"
    hooks.mkdir(parents=True)
    (hooks / "pre-push").write_text("x\n")
    run("add", "scripts")
    run("-c", "user.name=t", "-c", "user.email=t@t", "commit", "-q", "-m", message)
    return tmp_path


def test_repo_flag_reads_commits_from_the_pushing_tree(tmp_path, monkeypatch):
    # The hook loads this script from the guard clone, which lacks the pushed commits (12-18).
    monkeypatch.setattr(cct, "GIT_CWD", cct.GIT_CWD)
    repo = _repo(tmp_path, "hook change, no trailer")
    assert cct.main(["x", "--repo", str(repo), "HEAD~1..HEAD"]) == 1


def test_repo_flag_passes_a_trailered_commit(tmp_path, monkeypatch):
    monkeypatch.setattr(cct, "GIT_CWD", cct.GIT_CWD)
    repo = _repo(tmp_path, f"hook change\n\nCustody-Read: {GOOD}\n")
    assert cct.main(["x", "--repo", str(repo), "HEAD~1..HEAD"]) == 0


def test_repo_flag_unreadable_repo_cannot_measure(tmp_path, monkeypatch):
    monkeypatch.setattr(cct, "GIT_CWD", cct.GIT_CWD)
    assert cct.main(["x", "--repo", str(tmp_path / "nowhere"), "HEAD~1..HEAD"]) == 3
