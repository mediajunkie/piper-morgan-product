#!/usr/bin/env python3
"""Which files of a staging deploy could change what staging serves (issue 2827).

Concept: docs/internal/operations/canonical-ops-recipes.md ("Its running-deploys row").

``scripts/promote_precheck.sh`` refuses while a staging deploy is queued or running. Every
push to main starts one, a session-log push included, so a promotion could wait on
deploys that cannot change the image. This answers, for one deploy: of the files that
differ between the commit staging serves and the deploy's head, which could matter.

A changed file is passed over only when both are true:

1. it is outside Tests' trigger paths, by the precheck's own ``TESTED_PATHS_RE``, handed
   in through the environment (no second list of paths lives here);
2. the image never contains it: the deploy head's own ``.dockerignore`` leaves it out.
   The image is built with ``COPY . .``, so a file the ignore file does not name is in
   the image whether or not anything reads it (``config/``, ``docs/``, ``fly.toml``).

Refusing by default: only plain entries of ``.dockerignore`` count (a folder or a name,
no wildcard). A wildcard entry leaves nothing out as far as this script is concerned,
and an ignore file with a ``!`` line is not read at all, so every file blocks.

Usage: TESTED_PATHS_RE='…' promote_deploy_blockers.py <staging_sha> <deploy_head_sha>
Prints one blocking path a line. Exit 0: read (no lines means the deploy cannot change
staging). Exit 3: could not read the two commits; the caller treats that as blocking.
"""

from __future__ import annotations

import os
import re
import subprocess
import sys
from typing import Iterable, List

_WILDCARD = re.compile(r"[*?\[\]]")


def left_out_of_image(dockerignore_text: str) -> List[str]:
    """The plain entries of a ``.dockerignore``: paths the image never contains."""
    entries = [
        line.strip()
        for line in dockerignore_text.splitlines()
        if line.strip() and not line.lstrip().startswith("#")
    ]
    if any(entry.startswith("!") for entry in entries):
        return []  # an exception line: this script does not work out what it re-includes
    return [entry.strip("/") for entry in entries if not _WILDCARD.search(entry)]


def blocking_paths(
    changed: Iterable[str], tested_paths_re: str, dockerignore_text: str
) -> List[str]:
    """The changed paths that could change what staging serves or what Tests covered."""
    tested = re.compile(tested_paths_re)
    left_out = left_out_of_image(dockerignore_text)
    blocking = []
    for path in changed:
        if not path:
            continue
        out_of_image = any(path == entry or path.startswith(entry + "/") for entry in left_out)
        if tested.search(path) or not out_of_image:
            blocking.append(path)
    return blocking


def _git(*args: str) -> str:
    return subprocess.run(["git", *args], check=True, capture_output=True, text=True).stdout


def main(argv: List[str]) -> int:
    tested_paths_re = os.environ.get("TESTED_PATHS_RE", "")
    if len(argv) != 3 or not tested_paths_re:
        print(
            "usage: TESTED_PATHS_RE=… promote_deploy_blockers.py <staging_sha> <head_sha>",
            file=sys.stderr,
        )
        return 3
    staging, head = argv[1], argv[2]
    try:
        changed = _git("diff", "--name-only", staging, head).splitlines()
    except subprocess.CalledProcessError:
        return 3
    try:
        dockerignore = _git("show", f"{head}:.dockerignore")
    except subprocess.CalledProcessError:
        dockerignore = ""  # no ignore file: everything is in the image, everything blocks
    for path in blocking_paths(changed, tested_paths_re, dockerignore):
        print(path)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
