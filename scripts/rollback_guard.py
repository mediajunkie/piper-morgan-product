"""Rollback guard for fly-deploy.yml's rollback job (issue 2577). Refuses, or prints OK.

Concept: docs/internal/operations/canonical-ops-recipes.md

Two refusals, both Arch's (12-11), checked against git history only (no network, no Fly):
1. **Forward-only points.** ``ops/forward-only.txt`` lists changes older code cannot read. A target
   that does not descend from every listed sha is refused.
2. **Migrations.** Any difference under ``alembic/`` between the target and the sha beta serves now is
   refused. The first build refuses even an additive one: that is a hand step (Arch reads the
   migration, xian decides). The job never runs a downgrade.

    python3 scripts/rollback_guard.py --target <40-hex> --served <40-hex>

Exit 0 and "OK ..." when the rollback may proceed; exit 1 and one "REFUSED: ..." line when not.
"""

from __future__ import annotations

import argparse
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FORWARD_ONLY = ROOT / "ops" / "forward-only.txt"
SHA = re.compile(r"^[0-9a-f]{40}$")


class Refused(Exception):
    pass


def _git(*args: str, cwd: Path = ROOT) -> subprocess.CompletedProcess:
    return subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True)


def forward_only_points(path: Path = FORWARD_ONLY) -> list[tuple[str, str, str]]:
    """(sha, issue, why) per line; comments and blanks skipped. A malformed line raises."""
    points = []
    for n, line in enumerate(path.read_text().splitlines(), 1):
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        parts = line.split(maxsplit=2)
        if len(parts) < 3 or not SHA.match(parts[0]) or not parts[1].isdigit():
            raise ValueError(f"{path.name} line {n}: expected '<40-hex sha> <issue> <why>'")
        points.append((parts[0], parts[1], parts[2]))
    return points


def is_ancestor(older: str, newer: str, cwd: Path = ROOT) -> bool:
    return _git("merge-base", "--is-ancestor", older, newer, cwd=cwd).returncode == 0


def check(target: str, served: str, cwd: Path = ROOT, points_file: Path = FORWARD_ONLY) -> str:
    for name, sha in (("target", target), ("served", served)):
        if not SHA.match(sha):
            raise Refused(f"the {name} sha is not 40 lowercase hex characters")
        if _git("cat-file", "-e", f"{sha}^{{commit}}", cwd=cwd).returncode != 0:
            raise Refused(f"the {name} sha {sha[:10]} is not a commit in this repository")
    for point, issue, why in forward_only_points(points_file):
        if not is_ancestor(point, target, cwd=cwd):
            raise Refused(
                f"{target[:10]} is behind forward-only point {point[:10]} (issue {issue}: {why}). "
                "Older code cannot read what that change wrote, so recovery is a roll forward."
            )
    changed = _git("diff", "--name-only", target, served, "--", "alembic/", cwd=cwd).stdout.split()
    if changed:
        raise Refused(
            f"{len(changed)} file(s) under alembic/ differ between {target[:10]} and the served "
            f"{served[:10]}. The first build refuses any rollback across a migration; an additive "
            "one is a hand step (Arch reads the migration, xian decides). Nothing was deployed."
        )
    return f"OK: {target[:10]} passes the forward-only points and has the same alembic/ as {served[:10]}"


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(
        description="Refuse a rollback that crosses a migration or a forward-only point"
    )
    ap.add_argument("--target", required=True)
    ap.add_argument("--served", required=True)
    args = ap.parse_args(argv)
    try:
        print(check(args.target, args.served))
        return 0
    except (Refused, ValueError) as exc:
        print(f"REFUSED: {exc}")
        return 1


if __name__ == "__main__":
    sys.exit(main())
