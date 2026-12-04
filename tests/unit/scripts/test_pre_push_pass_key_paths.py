"""The pre-push hook's remembered-pass key, and the paths it leaves out (churn 1, 2026-12-04).

The hook remembers a passing run by a key: the pushed commit's tree with some paths left out,
so another seat's push to those paths does not force a full re-run. Arch's rule (2026-11-16):
a check may be skipped on a remembered pass only if everything it reads is in the key. On
2026-12-04 the key also began to leave out ``dev/active/`` and ``dev/heartbeats/`` (Arch
01M912GDGP), because 199 of 245 pushes to main that morning touched only those and the dated
logs, and each reset Lead's key.

Two pins:
- the guard: nothing the hook skips on a hit (a smoke-marked test, the architecture test, the
  gate scripts) names ``dev/active`` or ``dev/heartbeats``. If one starts to, a cached pass
  would skip a real read, so this fails until the reader joins the ``--logs-and-mail`` re-run
  or the key takes the path back;
- the key itself, run against a throwaway repository: a change under the left-out paths
  keeps the key, and a change anywhere else gives a new one.
"""

import re
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[3]
HOOK = ROOT / "scripts" / "git-hooks" / "pre-push"
LEFT_OUT = ("dev/active", "dev/heartbeats")


def _skipped_on_a_hit() -> list[Path]:
    marker = re.compile(r"pytest\.mark\.smoke\b")
    this = Path(__file__).resolve()
    smoke = [
        p
        for p in (ROOT / "tests").rglob("*.py")
        if p.resolve() != this and marker.search(p.read_text(errors="ignore"))
    ]
    assert len(smoke) > 10, "found too few smoke-marked tests; the search is broken"
    return smoke + [
        ROOT / "tests" / "test_architecture_enforcement.py",
        ROOT / "scripts" / "run-push-gates.sh",
        ROOT / "scripts" / "check-concept-links.py",
    ]


@pytest.mark.parametrize("path", LEFT_OUT)
def test_nothing_skipped_on_a_hit_reads_a_left_out_path(path):
    readers = [
        str(p.relative_to(ROOT))
        for p in _skipped_on_a_hit()
        if path in p.read_text(errors="ignore")
    ]
    assert not readers, (
        f"{readers} name {path}/, which the pre-push pass key leaves out. A cached pass would "
        "skip that read. Add the reader to run-push-gates.sh --logs-and-mail, or take the path "
        "back into pass_key in scripts/git-hooks/pre-push."
    )


def _pass_key_function() -> str:
    text = HOOK.read_text()
    m = re.search(r"^pass_key\(\) \{\n.*?^\}\n", text, re.S | re.M)
    assert m, "pass_key() not found in the hook"
    return m.group(0)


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
        "dev/2026/12/04/log.md",
        "dev/active/cf.md",
        "dev/heartbeats/h.tsv",
        "dev/state/s.txt",
        "mailboxes/x/inbox/m.md",
    ]:
        f = tmp_path / rel
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text("one\n")
    _git(tmp_path, "add", "-A")
    _git(tmp_path, "commit", "-q", "-m", "base")
    return tmp_path


def _key(repo: Path) -> str:
    script = _pass_key_function() + 'pass_key "$(git rev-parse HEAD)"\n'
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
    ["dev/2026/12/04/log.md", "dev/active/cf.md", "dev/heartbeats/h.tsv", "mailboxes/x/inbox/m.md"],
)
def test_a_change_under_a_left_out_path_keeps_the_key(repo, rel):
    before = _key(repo)
    _change(repo, rel)
    assert _key(repo) == before


@pytest.mark.parametrize("rel", ["services/a.py", "docs/a.md", "dev/state/s.txt"])
def test_a_change_anywhere_else_gives_a_new_key(repo, rel):
    before = _key(repo)
    _change(repo, rel)
    assert _key(repo) != before
