#!/usr/bin/env python3
"""Issue 2582 step 3: count the uses of ``session_scope_fresh`` in services/ and web/.

``session_scope_fresh()`` builds a database engine per call. It exists as a workaround
for the global engine being used from a second event loop (issue 442). Steps 1 and 2 of
2582 gave the server one loop and a lifespan-owned engine, so the workaround is being
removed family by family. This is the shrink-only ratchet's detector.

Concept: docs/internal/architecture/plan-2582-one-event-loop-2026-12-09.md (step 3)

A USE is a reference to the name in the syntax tree: ``X.session_scope_fresh`` (called,
or taken by reference) or a bare ``session_scope_fresh`` name. The definition itself is
a function definition, not a reference, so it is not counted. Comments and docstrings
are not counted: a line count would move when a comment is edited (Arch, mail
01MAAF66KM8SAZ2TJTPA73W2M8).

Two more forms are uses, so the number cannot fall without a site moving (HOST, mail
01MAAM2E2QKZ64Z74PQYJ1HZMP; Arch, mail 01MAAM5JENYXMN863Z651VST32):
- an import alias: after ``from x import session_scope_fresh as y``, each ``y`` name in
  that file (the import line itself is not a reference, as before);
- a string constant equal to the name, as in ``getattr(obj, "session_scope_fresh")``.

Usage:
    scripts/check_session_scope_fresh_calls.py            # the uses, one per line
    scripts/check_session_scope_fresh_calls.py --count    # the number only
    scripts/check_session_scope_fresh_calls.py --report   # uses by file, and the
                                                          # line count beside it

Exemptions (scripts/session_scope_fresh_exemptions.json): sites that STAY on the fresh
scope by ruling, each with its reason: a site reachable from a pre-serve
``asyncio.run`` (main.py's setup, status, preferences, migration and setup-complete
paths, scripts/setup_wizard.py, cli/) runs on a loop that is not the serving loop. They
are still counted; the list is what the final floor is checked against, and
``--check-exemptions`` fails when a listed site no longer exists.
"""

import ast
import json
import sys
from pathlib import Path
from typing import Dict, List, Tuple

REPO_ROOT = Path(__file__).resolve().parent.parent
ROOTS = ("services", "web")
NAME = "session_scope_fresh"
EXEMPTIONS = REPO_ROOT / "scripts" / "session_scope_fresh_exemptions.json"


def _enclosing(tree: ast.AST) -> Dict[int, str]:
    """Line -> the innermost function that holds it ("<module>" outside any)."""
    owner: Dict[int, str] = {}

    def walk(node: ast.AST, name: str) -> None:
        for child in ast.iter_child_nodes(node):
            inner = name
            if isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef)):
                inner = child.name
            if hasattr(child, "lineno"):
                owner[child.lineno] = inner
            walk(child, inner)

    walk(tree, "<module>")
    return owner


def uses_in_source(source: str) -> List[Tuple[int, str]]:
    """Every use in one file's source as (line, enclosing function)."""
    tree = ast.parse(source)
    owner = _enclosing(tree)
    aliases = {
        alias.asname
        for node in ast.walk(tree)
        if isinstance(node, ast.ImportFrom)
        for alias in node.names
        if alias.name == NAME and alias.asname and alias.asname != NAME
    }
    found: List[Tuple[int, str]] = []
    for node in ast.walk(tree):
        hit = (
            (isinstance(node, ast.Attribute) and node.attr == NAME)
            or (isinstance(node, ast.Name) and (node.id == NAME or node.id in aliases))
            or (isinstance(node, ast.Constant) and node.value == NAME)
        )
        if hit:
            found.append((node.lineno, owner.get(node.lineno, "<module>")))
    return found


def uses() -> List[Tuple[str, int, str]]:
    """Every use as (repo-relative file, line, enclosing function), sorted."""
    found: List[Tuple[str, int, str]] = []
    for root in ROOTS:
        for path in sorted((REPO_ROOT / root).rglob("*.py")):
            source = path.read_text(encoding="utf-8")
            if NAME not in source:
                continue
            rel = str(path.relative_to(REPO_ROOT))
            found.extend((rel, line, fn) for line, fn in uses_in_source(source))
    return sorted(found)


def lines_naming_it() -> int:
    """What ``git grep -c`` would total: every line that names it, comments included."""
    total = 0
    for root in ROOTS:
        for path in (REPO_ROOT / root).rglob("*.py"):
            total += sum(
                1 for line in path.read_text(encoding="utf-8").splitlines() if NAME in line
            )
    return total


def stale_exemptions() -> List[str]:
    """Exemptions that name a file and function with no use left in it."""
    listed = json.loads(EXEMPTIONS.read_text()) if EXEMPTIONS.exists() else []
    live = {(f, fn) for f, _, fn in uses()}
    return [
        f"{e.get('file')}::{e.get('function')}"
        for e in listed
        if (e.get("file"), e.get("function")) not in live or not e.get("reason")
    ]


def main() -> int:
    found = uses()
    if "--count" in sys.argv:
        print(len(found))
        return 0
    if "--check-exemptions" in sys.argv:
        stale = stale_exemptions()
        for s in stale:
            print(f"stale or reasonless exemption: {s}")
        return 1 if stale else 0
    if "--report" in sys.argv:
        by_file: Dict[str, int] = {}
        for f, _, _ in found:
            by_file[f] = by_file.get(f, 0) + 1
        for f, n in sorted(by_file.items(), key=lambda kv: (-kv[1], kv[0])):
            print(f"{n:4d}  {f}")
        print(f"uses (syntax tree): {len(found)} in {len(by_file)} files")
        print(
            f"lines naming it (comments, docstrings and the definition included): {lines_naming_it()}"
        )
        return 0
    for f, line, fn in found:
        print(f"{f}:{line}: {fn}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
