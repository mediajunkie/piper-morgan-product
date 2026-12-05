"""The smoke's docs-free remembered pass in the pre-push hook (CIO, 2026-12-05; Lead 01M93PGTPJ).

The smoke has a second remembered pass, kind=smoke-nodocs, under smoke_key: pass_key without
docs/ except docs/internal/architecture/current/, which the smoke reads (the inversion deletion
gate's score files). A pass is recorded under it only when the run's own audit
(scripts/git-hooks/smoke-docs-audit/sitecustomize.py) saw no docs/ read outside that prefix.

Pins:
- smoke_key, run against a throwaway repository: a change under docs/ outside the kept prefix,
  or under the paths pass_key leaves out, keeps the key; a change under the kept prefix, the code
  or dev/state gives a new one;
- the audit: in a parent and a Python child process it records reads outside the kept prefix
  and only those, and it writes nothing (and creates no file) when it isn't switched on;
- the wiring: the hook records smoke-nodocs only after an empty audit, and looks it up only
  after the plain smoke key misses.
"""

import os
import re
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[3]
HOOK = ROOT / "scripts" / "git-hooks" / "pre-push"
AUDIT_DIR = ROOT / "scripts" / "git-hooks" / "smoke-docs-audit"
KEPT = "docs/internal/architecture/current"


def _function(name: str) -> str:
    text = HOOK.read_text()
    m = re.search(rf"^{name}\(\) \{{\n.*?^\}}\n", text, re.S | re.M)
    assert m, f"{name}() not found in the hook"
    return m.group(0)


def _kept_in_hook() -> str:
    m = re.search(r'^smoke_docs_kept="([^"]+)"$', HOOK.read_text(), re.M)
    assert m, "smoke_docs_kept not found in the hook"
    return m.group(1)


def test_the_kept_prefix_is_the_one_the_smoke_reads():
    assert _kept_in_hook() == KEPT


def _git(repo: Path, *args: str) -> str:
    return subprocess.run(
        ["git", "-C", str(repo), *args], check=True, capture_output=True, text=True
    ).stdout.strip()


@pytest.fixture
def repo(tmp_path):
    _git(tmp_path, "init", "-q")
    _git(tmp_path, "config", "user.email", "test@example.invalid")
    _git(tmp_path, "config", "user.name", "test")
    for rel in [
        "services/a.py",
        "docs/a.md",
        "docs/internal/operations/b.md",
        "docs/internal/architecture/decisions/decisions.log",
        f"{KEPT}/score.md",
        "dev/2026/12/05/log.md",
        "dev/active/cf.md",
        "dev/state/s.txt",
        "mailboxes/x/inbox/m.md",
    ]:
        f = tmp_path / rel
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text("one\n")
    _git(tmp_path, "add", "-A")
    _git(tmp_path, "commit", "-q", "-m", "base")
    return tmp_path


def _skey(repo: Path) -> str:
    script = (
        f'smoke_docs_kept="{_kept_in_hook()}"\n'
        + _function("smoke_key")
        + 'smoke_key "$(git rev-parse HEAD)"\n'
    )
    out = subprocess.run(
        ["bash", "-c", script], cwd=repo, check=True, capture_output=True, text=True
    ).stdout.strip()
    assert re.fullmatch(r"[0-9a-f]{40}", out), out
    return out


def _change(repo: Path, rel: str) -> None:
    f = repo / rel
    f.write_text(f.read_text() + "two\n")
    _git(repo, "commit", "-q", "-am", f"change {rel}")


@pytest.mark.parametrize(
    "rel",
    [
        "docs/a.md",
        "docs/internal/operations/b.md",
        "docs/internal/architecture/decisions/decisions.log",
        "dev/2026/12/05/log.md",
        "dev/active/cf.md",
        "mailboxes/x/inbox/m.md",
    ],
)
def test_a_change_the_smoke_key_leaves_out_keeps_it(repo, rel):
    before = _skey(repo)
    _change(repo, rel)
    assert _skey(repo) == before


@pytest.mark.parametrize("rel", [f"{KEPT}/score.md", "services/a.py", "dev/state/s.txt"])
def test_a_change_the_smoke_key_keeps_gives_a_new_one(repo, rel):
    before = _skey(repo)
    _change(repo, rel)
    assert _skey(repo) != before


def _run_audited(tmp_path: Path, code: str, on: bool = True) -> Path:
    out = tmp_path / "reads.txt"
    env = dict(os.environ)
    env["PYTHONPATH"] = str(AUDIT_DIR)
    env["PIPER_SMOKE_DOCS_ROOT"] = str(tmp_path)
    env["PIPER_SMOKE_DOCS_KEPT"] = KEPT
    if on:
        env["PIPER_SMOKE_DOCS_OUT"] = str(out)
    else:
        env.pop("PIPER_SMOKE_DOCS_OUT", None)
    subprocess.run([sys.executable, "-c", code], cwd=tmp_path, env=env, check=True)
    return out


@pytest.fixture
def tree(tmp_path):
    for rel in ["docs/a.md", "docs/sub/b.md", f"{KEPT}/score.md", "services/c.py"]:
        f = tmp_path / rel
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text("x\n")
    return tmp_path


def test_the_audit_records_reads_outside_the_kept_prefix_in_parent_and_child(tree):
    code = (
        "import os, subprocess, sys\n"
        "open('docs/a.md').read()\n"
        f"open('{KEPT}/score.md').read()\n"
        "open('services/c.py').read()\n"
        "os.listdir('docs/sub')\n"
        "subprocess.run([sys.executable, '-c', \"open('docs/sub/b.md').read()\"], check=True)\n"
    )
    out = _run_audited(tree, code)
    assert sorted(set(out.read_text().split())) == ["docs/a.md", "docs/sub", "docs/sub/b.md"]


def test_the_audit_file_exists_and_is_empty_when_nothing_outside_is_read(tree):
    out = _run_audited(tree, f"open('{KEPT}/score.md').read()\n")
    assert out.exists() and out.read_text() == ""


def test_the_audit_does_nothing_when_not_switched_on(tree):
    out = _run_audited(tree, "open('docs/a.md').read()\n", on=False)
    assert not out.exists()


def test_the_hook_records_a_docs_free_pass_only_after_an_empty_audit():
    text = HOOK.read_text()
    records = [ln.strip() for ln in text.splitlines() if "pass_record smoke-nodocs" in ln]
    assert records == ['[ "${n_docs:-0}" = "0" ] && pass_record smoke-nodocs "$skey" "$push_sha"']
    block = text[text.index('docs_note="docs_audit=absent"') :]
    assert block.index('[ -f "$docs_reads" ]') < block.index("pass_record smoke-nodocs")


def test_the_hook_looks_up_the_docs_free_pass_only_after_the_plain_one():
    text = HOOK.read_text()
    plain = text.index('if when="$(pass_remembered smoke "$key")"')
    nodocs = text.index('if when="$(pass_remembered smoke-nodocs "$skey")"')
    run = text.index('"$py" -m pytest -m smoke')
    assert plain < nodocs < run


def test_the_smoke_runs_with_the_audit_on():
    text = HOOK.read_text()
    run = text[text.index('docs_audit_dir="$top/scripts/git-hooks/smoke-docs-audit"') :]
    run = run[: run.index('"$py" -m pytest -m smoke')]
    for needed in (
        "PYTHONPATH=",
        "PIPER_SMOKE_DOCS_OUT=",
        "PIPER_SMOKE_DOCS_ROOT=",
        "PIPER_SMOKE_DOCS_KEPT=",
    ):
        assert needed in run, needed


def test_a_read_that_cannot_be_written_makes_the_run_ineligible(tree):
    # Lead's condition (01M93R1CZ9): with the out file unwritable after the audit loaded, a
    # docs/ read must not leave an empty file that reads as "nothing read".
    code = (
        "import os\n"
        "out = os.environ['PIPER_SMOKE_DOCS_OUT']\n"
        "os.chmod(out, 0o444)\n"
        "open('docs/a.md').read()\n"
    )
    out = _run_audited(tree, code)
    failed = Path(str(out) + ".failed")
    assert failed.exists() or not out.exists()
    assert not (out.exists() and out.read_text() == "" and not failed.exists())


def test_the_hook_treats_a_failed_write_as_ineligible_before_reading_the_file():
    text = HOOK.read_text()
    block = text[text.index('docs_note="docs_audit=absent"') :]
    failed = block.index('[ -e "$docs_reads.failed" ]')
    assert failed < block.index('[ -f "$docs_reads" ]') < block.index("pass_record smoke-nodocs")
    assert 'docs_note="docs_audit=write-failed"' in block[: block.index("elif")]


def test_the_audit_file_lives_in_a_private_directory():
    # HOST 01M93RCTJK: a bare mktemp name, deleted and re-created, could be taken first by
    # another local user in a shared temp folder; mktemp -d is mode 0700.
    text = HOOK.read_text()
    assert 'docs_reads_dir="$(mktemp -d ' in text
    assert 'docs_reads="$docs_reads_dir/reads"' in text
    assert not re.search(r'docs_reads="\$\(mktemp ', text)


def test_the_smoke_gets_a_fresh_basetemp_inside_the_private_directory():
    # Found on the first end-to-end run (12-05): pytest's startup cleanup of old numbered temp
    # folders opens a folder named docs by a name relative to a directory handle, which the
    # audit can't see, so it read as the repo's docs/. A fresh basetemp has nothing to clean.
    text = HOOK.read_text()
    assert '"$py" -m pytest -m smoke ${docs_reads_dir:+--basetemp="$docs_reads_dir/tmp"}' in text
    assert '"${TMPDIR:-/tmp}"/piper-smoke-docs.*) rm -rf "$docs_reads_dir" ;;' in text
