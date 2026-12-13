"""The pre-push bearer lint reads only what the push changes (churn 1b, 2026-12-04).

Under ``--hook``, ``scripts/run-push-gates.sh`` passes the mailbox bearer lint the files the
push adds, copies, modifies or renames under ``mailboxes/``, ``docs/`` and ``dev/``
(``git diff --diff-filter=ACMR origin/main...HEAD``), instead of the whole-tree scan, which had
grown to 24 of a cached attempt's 31 seconds. The whole-tree scan stays in CI. Arch's pins
(01M912J0HR) with HOST's conditions (01M912HSVM), each run against a throwaway repository with
an origin:

- a pushed log line with a bearer shape is refused on the narrowed path;
- when the push's diff can't be read, the full scan runs (an unknown never passes) and still
  catches a credential the narrowed path would not read;
- a push that only deletes lints nothing and passes.
"""

import shutil
import subprocess
from pathlib import Path

import pytest

from tests.utils.made_up_credentials import invite_code

ROOT = Path(__file__).resolve().parents[3]
COPIED = [
    "scripts/run-push-gates.sh",
    "scripts/mailbox_bearer_lint.py",
    "scripts/secret_shapes.py",  # 2640: the bearer lint reads its shapes from here
    "scripts/mailbox_filename_lint.py",
    "scripts/windows_filename_lint.py",
    ".github/workflows/lint.yml",
]
TOKEN = invite_code("never minted: the push-narrowing fixture")


def _git(repo: Path, *args: str) -> str:
    return subprocess.run(
        ["git", "-C", str(repo), *args], check=True, capture_output=True, text=True
    ).stdout


def _gates(repo: Path) -> subprocess.CompletedProcess:
    return subprocess.run(
        ["bash", "scripts/run-push-gates.sh", "--hook", "--logs-and-mail"],
        cwd=repo,
        capture_output=True,
        text=True,
    )


@pytest.fixture
def repo(tmp_path):
    origin = tmp_path / "origin.git"
    work = tmp_path / "work"
    subprocess.run(["git", "init", "-q", "--bare", str(origin)], check=True)
    work.mkdir()
    _git(work, "init", "-q", "-b", "main")
    _git(work, "config", "user.email", "test@example.invalid")
    _git(work, "config", "user.name", "test")
    for rel in COPIED:
        dest = work / rel
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(ROOT / rel, dest)
    for baseline in [".mailbox-bearer-lint-baseline.txt", ".mailbox-filename-lint-baseline.txt"]:
        (work / baseline).write_text("")
    for rel in ["dev/2026/12/04/log.md", "docs/a.md", "mailboxes/x/inbox/m.md"]:
        f = work / rel
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text("nothing secret\n")
    _git(work, "add", "-A")
    _git(work, "commit", "-q", "-m", "base")
    _git(work, "remote", "add", "origin", str(origin))
    _git(work, "push", "-q", "origin", "main")
    _git(work, "fetch", "-q", "origin")
    return work


def test_the_clean_base_passes_and_reads_no_files(repo):
    r = _gates(repo)
    assert r.returncode == 0, r.stdout + r.stderr
    assert "mailbox_bearer_lint.py --files (0 changed" in r.stdout


def test_a_pushed_log_line_with_a_bearer_shape_is_refused(repo):
    log = repo / "dev/2026/12/04/log.md"
    log.write_text(log.read_text() + f"pasted by mistake: {TOKEN}\n")
    _git(repo, "commit", "-q", "-am", "log entry")
    r = _gates(repo)
    assert r.returncode != 0, r.stdout
    assert "FAIL  scripts/mailbox_bearer_lint.py --files (1 changed" in r.stdout


def test_a_failed_diff_falls_back_to_the_full_scan(repo):
    # A credential already on main: the narrowed path would not read it, the full scan does.
    doc = repo / "docs/a.md"
    doc.write_text(doc.read_text() + f"{TOKEN}\n")
    _git(repo, "commit", "-q", "-am", "doc")
    _git(repo, "push", "-q", "origin", "main")
    _git(repo, "fetch", "-q", "origin")
    assert "--files (0 changed" in _gates(repo).stdout  # narrowed: nothing changed
    _git(repo, "update-ref", "-d", "refs/remotes/origin/main")  # the diff base is gone
    r = _gates(repo)
    assert "the full scan ran" in r.stdout, r.stdout
    assert r.returncode != 0, r.stdout


def test_a_deletion_only_push_lints_nothing_and_passes(repo):
    _git(repo, "rm", "-q", "docs/a.md")
    _git(repo, "commit", "-q", "-m", "delete")
    r = _gates(repo)
    assert r.returncode == 0, r.stdout + r.stderr
    assert "--files (0 changed" in r.stdout


def test_a_run_by_hand_still_scans_the_whole_tree(repo):
    r = subprocess.run(
        ["bash", "scripts/run-push-gates.sh", "--logs-and-mail"],
        cwd=repo,
        capture_output=True,
        text=True,
    )
    assert "--roots mailboxes docs dev" in r.stdout, r.stdout


def test_the_narrowed_command_uses_the_workflows_baseline(repo):
    # Lead 01M913JBD9: the narrowed line is built from lint.yml's own line, so a baseline renamed
    # there is the one used here. A hardcoded path would miss this entry and fail.
    log = repo / "dev/2026/12/04/log.md"
    log.write_text(log.read_text() + f"historical: {TOKEN}\n")
    subprocess.run(
        [
            "python3",
            "scripts/mailbox_bearer_lint.py",
            "--files",
            "dev/2026/12/04/log.md",
            "--write-baseline",
            ".alt-baseline.txt",
        ],
        cwd=repo,
        check=True,
        capture_output=True,
    )
    workflow = repo / ".github/workflows/lint.yml"
    workflow.write_text(
        workflow.read_text().replace(".mailbox-bearer-lint-baseline.txt", ".alt-baseline.txt")
    )
    _git(repo, "add", "-A")
    _git(repo, "commit", "-q", "-m", "a baselined historical hit, under a renamed baseline")
    r = _gates(repo)
    assert r.returncode == 0, r.stdout + r.stderr
    assert "--files (1 changed" in r.stdout


def test_a_path_with_a_space_and_non_ascii_is_read(repo):
    # HOST 01M913JSWX: git diff without -z quotes such names; the lint must get the real path.
    f = repo / "mailboxes/xian (ceo)/inbox/café note.md"
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(f"{TOKEN}\n")
    _git(repo, "add", "-A")
    _git(repo, "commit", "-q", "-m", "odd name")
    r = _gates(repo)
    assert r.returncode != 0, r.stdout
    assert "--files (1 changed" in r.stdout


def _edit_workflow(repo: Path, old: str, new: str) -> None:
    workflow = repo / ".github/workflows/lint.yml"
    text = workflow.read_text()
    assert old in text
    workflow.write_text(text.replace(old, new))


def test_a_root_added_in_the_workflow_is_read_on_a_push(repo):
    # Arch 01M913WD7F: the diff's pathspec comes from the line's --roots, so a root CI adds is
    # read here too.
    _edit_workflow(repo, "--roots mailboxes docs dev", "--roots mailboxes docs dev extra")
    _git(repo, "commit", "-q", "-am", "a fourth root")
    _git(repo, "push", "-q", "origin", "main")
    _git(repo, "fetch", "-q", "origin")
    f = repo / "extra/new.md"
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(f"{TOKEN}\n")
    _git(repo, "add", "-A")
    _git(repo, "commit", "-q", "-m", "a file under the new root")
    r = _gates(repo)
    assert r.returncode != 0, r.stdout
    assert "--files (1 changed under mailboxes docs dev extra)" in r.stdout


def test_a_line_with_no_roots_is_not_narrowed(repo):
    _edit_workflow(repo, "--roots mailboxes docs dev ", "")
    _git(repo, "commit", "-q", "-am", "no roots")
    r = _gates(repo)
    assert "no --roots on the workflow line, so the full command ran" in r.stdout, r.stdout


def test_the_real_workflow_line_still_names_its_roots():
    # The narrowing reads its pathspec from this line; if --roots goes, it stops narrowing.
    line = next(
        ln
        for ln in (ROOT / ".github/workflows/lint.yml").read_text().splitlines()
        if "scripts/mailbox_bearer_lint.py" in ln and ln.strip().startswith("python ")
    )
    assert "--roots mailboxes docs dev" in line, line
