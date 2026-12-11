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


def _points_at(rev: str, cwd: Path, rel: str) -> set[str]:
    out = _git("show", f"{rev}:{rel}", cwd=cwd)
    if out.returncode != 0:
        return set()
    return {
        line.split()[0]
        for line in out.stdout.splitlines()
        if line.strip() and not line.lstrip().startswith("#")
    }


def unexplained_removals(cwd: Path = ROOT, rel: str = "ops/forward-only.txt") -> list[str]:
    """Commits that removed a forward-only point without a ``forward-only-removed: <sha> <reason>``
    trailer naming it (HOST and Arch, 12-11: the file only grows; a removal also goes to both by
    mail). Needs full history."""
    commits = _git("log", "--format=%H", "--", rel, cwd=cwd).stdout.split()
    found = []
    for c in commits:
        removed = _points_at(f"{c}^", cwd, rel) - _points_at(c, cwd, rel)
        if not removed:
            continue
        body = _git("log", "-1", "--format=%B", c, cwd=cwd).stdout
        named = {
            line.split(":", 1)[1].split()[0]
            for line in body.splitlines()
            if line.startswith("forward-only-removed:") and line.split(":", 1)[1].split()
        }
        found += [f"{c[:10]} removed {sha[:10]}" for sha in sorted(removed) if sha not in named]
    return found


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


DONE_STATES = {"complete", "completed", "succeeded", "success"}


def _strings(value) -> list[str]:
    if isinstance(value, str):
        return [value]
    if isinstance(value, dict):
        return [s for v in value.values() for s in _strings(v)]
    if isinstance(value, list):
        return [s for v in value for s in _strings(v)]
    return []


def served_in_release_history(releases: object, digest: str) -> bool:
    """Arch's rule (a), 12-11: True only if a finished release of beta ran the image ``digest``.

    The ``promote-<sha12>`` tag is written BEFORE the promote job deploys and attests, so a failed
    promotion still leaves one; the release history is what proves beta served the image. flyctl's
    JSON shape is read defensively: the digest may sit in any string field of the release (its
    image reference), and a field named like "status" must read one of DONE_STATES.
    """
    if "@sha256:" in digest:
        digest = digest.split("@", 1)[1]
    if not digest.startswith("sha256:") or not isinstance(releases, list):
        return False
    for release in releases:
        if not isinstance(release, dict):
            continue
        if not any(digest in s for s in _strings(release)):
            continue
        states = {
            v.strip().lower()
            for k, v in release.items()
            if "status" in str(k).lower() and isinstance(v, str)
        }
        if states & DONE_STATES:
            return True
    return False


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(
        description="Refuse a rollback that crosses a migration or a forward-only point"
    )
    ap.add_argument("--target")
    ap.add_argument("--served")
    ap.add_argument("--releases-json", help="flyctl releases --image --json output (rule a)")
    ap.add_argument("--digest", help="the image digest resolved for the target (rule a)")
    args = ap.parse_args(argv)
    try:
        if args.releases_json:
            import json

            releases = json.loads(Path(args.releases_json).read_text())
            if not served_in_release_history(releases, args.digest or ""):
                raise Refused(
                    "no finished release of beta ran that image, so it was never served "
                    "(a promotion that failed still leaves its promote- tag). Refusing (rule a)."
                )
            print(f"OK: a finished release of beta ran {args.digest}")
            return 0
        if not (args.target and args.served):
            ap.error("--target and --served are required")
        print(check(args.target, args.served))
        return 0
    except (Refused, ValueError) as exc:
        print(f"REFUSED: {exc}")
        return 1


if __name__ == "__main__":
    sys.exit(main())
