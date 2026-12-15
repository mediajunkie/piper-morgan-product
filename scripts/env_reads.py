#!/usr/bin/env python3
"""Every environment variable the running code reads, by name (issue 2596).

Arch's ruling (2026-12-09): no settings-class rewrite now. Two checks hold the line:
every name read is in the documented list, and the number of read sites only goes down.
``tests/unit/test_env_reads_documented_2596.py`` runs both from this module.

What is scanned: ``services/``, ``web/`` and the Python files at the repo root (``main.py``
and its neighbours). Not tests, scripts or docs.

What is a read site: what ``scripts/env_credential_read_lint.py`` already calls one
(``os.environ[...]``, ``os.environ.get(...)``, ``os.getenv(...)``, ``environ.get(...)``,
``getenv(...)``), found with that lint's own functions so the two cannot disagree, plus three
shapes it does not look for: ``NAME in os.environ``, ``os.environ.pop(NAME)`` and
``os.environ.setdefault(NAME, ...)``. A site whose subscript is being assigned to counts too:
a name the code sets is a name someone has to know about.

A name is resolved when it is written at the site or is a module-level string constant, in the
same file or imported by name (the lint's rule). A site whose name sits in a variable is
``unresolved``: it is counted, and the lint already pins how many each file may have.

Usage:
    python scripts/env_reads.py            # the three numbers
    python scripts/env_reads.py --names    # every name with its files
    python scripts/env_reads.py --missing  # names read that the document does not list

Concept: docs/internal/operations/environment-variables.md
"""

from __future__ import annotations

import ast
import importlib.util
import re
import sys
from collections import defaultdict
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List, Optional, Set

ROOT = Path(__file__).resolve().parents[1]
DOCUMENT = "docs/internal/operations/environment-variables.md"
FULL_LIST_HEADING = "## Every variable the code reads"

_spec = importlib.util.spec_from_file_location(
    "env_credential_read_lint", ROOT / "scripts" / "env_credential_read_lint.py"
)
assert _spec is not None and _spec.loader is not None
_lint = importlib.util.module_from_spec(_spec)
sys.modules.setdefault("env_credential_read_lint", _lint)
_spec.loader.exec_module(_lint)


def _is_environ(node: ast.AST) -> bool:
    return (isinstance(node, ast.Attribute) and node.attr == "environ") or (
        isinstance(node, ast.Name) and node.id == "environ"
    )


def _other_read(node: ast.AST) -> Optional[ast.AST]:
    """The name argument for the three shapes the lint does not look for, else None."""
    if isinstance(node, ast.Call) and node.args and isinstance(node.func, ast.Attribute):
        if node.func.attr in ("pop", "setdefault") and _is_environ(node.func.value):
            return node.args[0]
    if isinstance(node, ast.Compare) and len(node.ops) == 1:
        if isinstance(node.ops[0], (ast.In, ast.NotIn)) and _is_environ(node.comparators[0]):
            return node.left
    return None


@dataclass
class Reads:
    sites: int = 0
    unresolved: int = 0
    names: Dict[str, Set[str]] = field(default_factory=lambda: defaultdict(set))
    files: int = 0


def scanned_files(root: Path = ROOT) -> List[Path]:
    files = [p for top in ("services", "web") for p in sorted((root / top).rglob("*.py"))]
    files += sorted(root.glob("*.py"))
    return [p for p in files if "__pycache__" not in p.parts]


def reads_in(text: str) -> List[Optional[str]]:
    """One entry per read site in a file's source: the name, or None when unresolved."""
    try:
        tree = ast.parse(text)
    except SyntaxError:
        return []
    constants = _lint._module_constants(tree)
    out: List[Optional[str]] = []
    for node in ast.walk(tree):
        arg = _lint._is_env_read(node)
        if arg is None:
            arg = _other_read(node)
        if arg is not None:
            out.append(_lint._env_name(arg, constants))
    return out


def scan(root: Path = ROOT) -> Reads:
    import os

    reads = Reads()
    here = Path.cwd()
    os.chdir(root)  # the lint resolves an imported constant's module from the repo root
    try:
        for path in scanned_files(root):
            reads.files += 1
            rel = path.relative_to(root).as_posix()
            for name in reads_in(path.read_text(encoding="utf-8", errors="replace")):
                reads.sites += 1
                if name is None:
                    reads.unresolved += 1
                else:
                    reads.names[name].add(rel)
    finally:
        os.chdir(here)
    return reads


_ROW = re.compile(r"^\| `([A-Za-z_][A-Za-z0-9_]*)` \|")


def documented_names(root: Path = ROOT) -> Set[str]:
    """Names in the first column of the full list's table in the document."""
    text = (root / DOCUMENT).read_text(encoding="utf-8")
    if FULL_LIST_HEADING not in text:
        return set()
    section = text.split(FULL_LIST_HEADING, 1)[1]
    names: Set[str] = set()
    for line in section.splitlines():
        if line.startswith("## "):
            break
        match = _ROW.match(line)
        if match:
            names.add(match.group(1))
    return names


def main(argv: List[str]) -> int:
    reads = scan()
    documented = documented_names()
    missing = sorted(set(reads.names) - documented)
    if "--names" in argv:
        for name in sorted(reads.names):
            print(f"{name}\t{', '.join(sorted(reads.names[name]))}")
        return 0
    if "--missing" in argv:
        for name in missing:
            print(f"{name}\t{', '.join(sorted(reads.names[name]))}")
        return 1 if missing else 0
    print(
        f"env_reads: {reads.files} files; {reads.sites} read sites; "
        f"{len(reads.names)} names; {reads.unresolved} sites unresolved; "
        f"{len(documented)} names documented; {len(missing)} read and not documented"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
