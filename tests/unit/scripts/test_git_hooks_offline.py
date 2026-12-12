"""Item 10 step 4(b): the hooks and the guard files they load stay offline.

Concept: docs/internal/operations/guard-install-route-setup-2026-12-11.md (step 4)

No network call and no credential read in a hook or a guard file, except the reads named in
ALLOWED, each with its reason and its ruling. A new outbound call or secret read fails here
and goes to HOST.
"""

import ast
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
HOOKS = ["pre-commit", "commit-msg", "post-commit", "pre-push"]

NETWORK = re.compile(
    r"(^|[^A-Za-z_])(curl|wget|nc|ssh|scp|rsync|gh\s+(api|run|issue|pr|release|repo|auth|secret))\b"
    r"|requests\.|urllib|http\.client|socket\."
)
CREDENTIAL = re.compile(r"security\s+(find|dump)|keychain|\.piper-shared|(^|[/\s\"'])\.env\b", re.I)

# (path, substring of the line) -> why it is allowed. HOST rules on each.
ALLOWED = {
    (
        "scripts/git-hooks/pre-push",
        "gh run list --repo mediajunkie/piper-morgan-product --workflow test.yml",
    ): (
        "red-main verdict (2603): a read of public CI state with the seat's own gh login; HOST 01M9M48D9D"
    ),
    ("scripts/main-ci-status.sh", "gh run list --repo"): (
        "the same red-main and CI status read; HOST 01M9M48D9D"
    ),
    (
        "scripts/roster_name_check.py",
        'DEFAULT_FILE = Path.home() / ".piper-shared" / "roster-name-hashes-secret.json"',
    ): (
        "the roster guard (hard rule 8) reads HOST's name-hash file locally and prints no name; "
        "allowed by this exact line only, HOST 01M9M5NSNC"
    ),
}


def files():
    listed = [
        line.strip()
        for line in (ROOT / "scripts/git-hooks/guard-files.txt").read_text().splitlines()
        if line.strip() and not line.strip().startswith("#")
    ]
    return [f"scripts/git-hooks/{h}" for h in HOOKS] + listed


def _docstring_lines(text):
    """Line numbers inside Python docstrings: prose about a path is not a read of it."""
    skip = set()
    for node in ast.walk(ast.parse(text)):
        body = getattr(node, "body", None)
        if isinstance(body, list) and body and isinstance(body[0], ast.Expr):
            value = body[0].value
            if isinstance(value, ast.Constant) and isinstance(value.value, str):
                skip.update(range(body[0].lineno, body[0].end_lineno + 1))
    return skip


def code_lines(path):
    text = (ROOT / path).read_text()
    skip = _docstring_lines(text) if path.endswith(".py") else set()
    for n, line in enumerate(text.splitlines(), 1):
        stripped = line.strip()
        if n in skip or stripped.startswith("#") or not stripped:
            continue
        yield n, line


def test_every_scanned_file_exists():
    assert [p for p in files() if not (ROOT / p).is_file()] == []


def test_no_unlisted_network_or_credential_read():
    found = []
    for path in files():
        if path.endswith(".txt"):
            continue
        for n, line in code_lines(path):
            if NETWORK.search(line) or CREDENTIAL.search(line):
                if not any(p == path and s in line for (p, s) in ALLOWED):
                    found.append(f"{path}:{n}: {line.strip()[:120]}")
    assert found == [], (
        "outbound call or secret read not on the allowlist (HOST rules):\n" + "\n".join(found)
    )


def test_each_allowance_still_matches_something():
    """A stale allowance would let a later line through unread."""
    stale = []
    for path, sub in ALLOWED:
        if not any(sub in line for _, line in code_lines(path)):
            stale.append((path, sub))
    assert stale == []
