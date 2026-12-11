"""Issue 2578: the image installs a hashed runtime set; development and CI install the full set.

requirements-runtime.txt and requirements.txt are both compiled by
scripts/compile-requirements.sh. These tests hold the split in place:

- the two files agree on every package they share;
- every runtime pin carries at least one hash, and the Dockerfile installs with --require-hashes;
- the Dockerfile installs the runtime set and nothing else;
- the packages no code imports (torch, transformers, sentence-transformers) stay out;
- every third-party package that app code (services/, web/, cli/, main.py, alembic/) imports is
  in the runtime set, so a test-only package cannot become a silent runtime need.
"""

from __future__ import annotations

import ast
import importlib.metadata as md
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
RUNTIME = ROOT / "requirements-runtime.txt"
FULL = ROOT / "requirements.txt"
DOCKERFILE = ROOT / "Dockerfile"

PIN = re.compile(r"^([A-Za-z0-9][A-Za-z0-9._-]*)==([^\s;\\]+)")
APP_DIRS = ("services", "web", "cli", "alembic")
APP_FILES = ("main.py", "main_mcp.py")  # main_mcp.py: the MCP app's entry (Arch, 2578 review)
DROPPED = {"torch", "transformers", "sentence-transformers"}

# An import of a package that is not installed here has no owner in packages_distributions(),
# so it would pass the runtime check silently. Optional imports guarded by try/except go here,
# each with its reason. None today (Arch's 2578 review: closing that blind spot).
OPTIONAL_UNOWNED: dict[str, str] = {}


def _norm(name: str) -> str:
    return re.sub(r"[-_.]+", "-", name).lower()


def _pins(path: Path) -> dict[str, str]:
    pins: dict[str, str] = {}
    for line in path.read_text().splitlines():
        m = PIN.match(line)
        if m:
            pins[_norm(m.group(1))] = m.group(2)
    return pins


def _blocks(path: Path) -> list[list[str]]:
    """Each pinned requirement with its continuation lines."""
    blocks: list[list[str]] = []
    for line in path.read_text().splitlines():
        if PIN.match(line):
            blocks.append([line])
        elif blocks and line.startswith(" "):
            blocks[-1].append(line)
    return blocks


def test_runtime_and_full_sets_agree_on_every_shared_package():
    runtime, full = _pins(RUNTIME), _pins(FULL)
    assert runtime, "requirements-runtime.txt has no pins"
    missing = sorted(set(runtime) - set(full))
    differ = {k: (v, full[k]) for k, v in runtime.items() if k in full and full[k] != v}
    assert not missing, f"runtime packages absent from requirements.txt: {missing}"
    assert not differ, f"runtime and full pins differ (runtime, full): {differ}"


def test_every_runtime_pin_carries_a_hash():
    unhashed = [b[0] for b in _blocks(RUNTIME) if not any("--hash=sha256:" in x for x in b)]
    assert not unhashed, f"runtime pins without a hash: {unhashed}"


def test_unused_heavy_packages_stay_out():
    for path in (RUNTIME, FULL):
        present = sorted(DROPPED & set(_pins(path)))
        assert not present, f"{path.name} pins {present}, which nothing imports (2578)"


def test_dockerfile_installs_the_hashed_runtime_set_only():
    text = DOCKERFILE.read_text()
    assert "COPY requirements-runtime.txt ." in text
    assert "pip install --require-hashes -r requirements-runtime.txt" in text
    installs = re.findall(r"pip install[^\n]*-r\s+(\S+)", text)
    assert installs == ["requirements-runtime.txt"], installs
    assert "torch" not in re.sub(r"#[^\n]*", "", text)


def _app_files() -> list[Path]:
    files = [ROOT / f for f in APP_FILES if (ROOT / f).exists()]
    for d in APP_DIRS:
        files.extend(p for p in (ROOT / d).rglob("*.py") if "__pycache__" not in p.parts)
    return files


def test_every_package_app_code_imports_is_in_the_runtime_set():
    owners = md.packages_distributions()
    runtime = set(_pins(RUNTIME))
    outside: dict[str, set[str]] = {}
    unowned: dict[str, set[str]] = {}
    for path in _app_files():
        try:
            tree = ast.parse(path.read_text())
        except SyntaxError:
            continue
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                names = [a.name for a in node.names]
            elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
                names = [node.module]
            else:
                continue
            for name in names:
                top = name.split(".")[0]
                if (ROOT / top).is_dir() or (ROOT / f"{top}.py").exists():
                    continue  # first-party (services, web, ...), even when metadata claims it
                if top in sys.stdlib_module_names or top in OPTIONAL_UNOWNED:
                    continue
                dists = owners.get(top, [])
                if not dists:
                    unowned.setdefault(top, set()).add(str(path.relative_to(ROOT)))
                for dist in dists:
                    if _norm(dist) not in runtime:
                        outside.setdefault(_norm(dist), set()).add(str(path.relative_to(ROOT)))
    assert not unowned, (
        "app code imports modules no installed package provides (not first-party, not stdlib): "
        f"{ {k: sorted(v)[:3] for k, v in unowned.items()} }. Pin the package in "
        "requirements-runtime.in, or list a guarded optional import in OPTIONAL_UNOWNED with why."
    )
    assert not outside, (
        "app code imports packages that are not in requirements-runtime.txt; add them to "
        f"requirements-runtime.in and recompile: { {k: sorted(v)[:3] for k, v in outside.items()} }"
    )
