#!/usr/bin/env python3
"""tests-naming.py: the test files whose text names a changed file, whatever folder they're in (2637).

On 12-11 two seats ran the tests they expected to matter and each missed one elsewhere that named the
changed file: CIO's hook change (c0c6deb2a5) missed tests/unit/scripts/test_commit_message_shapes_1934.py,
and Lead's template change (d28f75d3d5) missed tests/unit/services/standup/test_standup_page_meta_render_1576.py.
Lead's remedy, "run every test that names it, found by search", is a rule a seat has to remember;
xian's 12-11 ruling is that such rules go into the tool. This is the search.

A changed file is named by its basename (`standup.html`, `commit-msg`, `mail4.py`), and a Python
module also by its dotted path (`services.domain.models`), which is how imports name it. A changed
test file names itself. Too-generic basenames (`__init__.py`, `conftest.py`, `README.md`) and keys
under 4 characters are skipped. tests/archive is never searched.

  scripts/tests-naming.py PATH...              the test files naming PATH..., one per line
  scripts/tests-naming.py --range A..B         the paths changed in A..B
  scripts/tests-naming.py --unit-only ...      only tests/unit/ (some reach the database: pre-push runs them under the smoke lock)

The header line goes to stderr: "tests-naming: N changed path(s), M test file(s) name them
(U under tests/unit)". Exit 0 always when it could search; 3 when git failed (not measured).

Concept: docs/internal/operations/recurring-patterns-root-cause-proposal-2026-12-11.md
"""

import argparse
import subprocess
import sys
from pathlib import PurePosixPath

GENERIC = {"__init__.py", "conftest.py", "README.md", ".gitkeep", "__main__.py"}


def keys_for(path):
    p = PurePosixPath(path)
    keys = []
    if p.name not in GENERIC and len(p.name) >= 4:
        keys.append(p.name)
    if p.suffix == ".py" and p.name not in GENERIC:
        dotted = ".".join(p.with_suffix("").parts)
        if "." in dotted:
            keys.append(dotted)
    return keys


def is_test(path):
    p = PurePosixPath(path)
    return p.parts[:1] == ("tests",) and p.name.startswith("test_") and p.suffix == ".py"


def changed_in(rng):
    r = subprocess.run(["git", "diff", "--name-only", rng], capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError(r.stderr.strip() or "git diff failed")
    return [line for line in r.stdout.splitlines() if line]


def naming(paths):
    """Sorted test files naming any of `paths` (changed test files included)."""
    found = {p for p in paths if is_test(p)}
    for path in paths:
        if path.startswith("tests/archive/"):
            continue
        keys = keys_for(path)
        if not keys:
            continue
        cmd = ["git", "grep", "-l", "-F"]
        for k in keys:
            cmd += ["-e", k]
        cmd += ["--", "tests/", ":!tests/archive"]
        r = subprocess.run(cmd, capture_output=True, text=True)
        if r.returncode not in (0, 1):  # 1 is "no match"
            raise RuntimeError(r.stderr.strip() or "git grep failed")
        found.update(f for f in r.stdout.splitlines() if is_test(f))
    return sorted(found)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("paths", nargs="*")
    ap.add_argument("--range")
    ap.add_argument("--unit-only", action="store_true")
    a = ap.parse_args(argv)
    try:
        paths = list(a.paths) + (changed_in(a.range) if a.range else [])
        files = naming(paths)
    except RuntimeError as e:
        print(f"tests-naming: not measured ({e})", file=sys.stderr)
        return 3
    unit = [f for f in files if f.startswith("tests/unit/")]
    print(
        f"tests-naming: {len(paths)} changed path(s), {len(files)} test file(s) name them "
        f"({len(unit)} under tests/unit)",
        file=sys.stderr,
    )
    for f in unit if a.unit_only else files:
        print(f)
    return 0


if __name__ == "__main__":
    sys.exit(main())
