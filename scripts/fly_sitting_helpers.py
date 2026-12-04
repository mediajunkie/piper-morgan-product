"""Small helpers shared by the sitting scripts that drive ``fly`` from a terminal.

Moved out of ``scripts/github_app_cutover_sitting.py`` (issue 2503) when the GitHub App
cutover was retired; ``scripts/redis_password_rotate.py`` is the remaining user.

Concept: docs/internal/operations/canonical-ops-recipes.md (section 12)
"""

from __future__ import annotations

import http.client
import json
import os
import subprocess  # noqa: S404 - runs flyctl and git with fixed argv
import sys
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Callable, Dict, List, Optional, Tuple

ROOT = Path(__file__).resolve().parent.parent
HEALTH_URL = "https://beta.pipermorgan.ai/health"

#: (argv, standard input or None) -> (exit code, output). The seam the tests replace.
Runner = Callable[[List[str], Optional[str]], Tuple[int, str]]


class Stop(Exception):
    """A step failed. The message is what to print; nothing after it runs."""


def now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def run(argv: List[str], stdin: Optional[str] = None, timeout: float = 600.0) -> Tuple[int, str]:
    """Run a fixed command. A value reaches it only through ``stdin``."""
    env = dict(os.environ, FLY_NO_UPDATE_CHECK="1")
    try:
        # ``input`` and ``stdin`` cannot both be given. With no value to pass, the
        # child gets an empty standard input so it can never wait on the terminal.
        feed = {"input": stdin} if stdin is not None else {"stdin": subprocess.DEVNULL}
        done = subprocess.run(  # noqa: S603 - fixed argv, no secret in it
            argv,
            capture_output=True,
            text=True,
            env=env,
            cwd=str(ROOT),
            timeout=timeout,
            **feed,
        )
    except FileNotFoundError:
        return 127, f"{argv[0]}: not found on PATH"
    except subprocess.TimeoutExpired:
        return 124, f"{' '.join(argv[:3])}: no answer in {timeout:.0f} s"
    return done.returncode, (done.stdout or "") + (done.stderr or "")


def scrub(text: str, held: List[str]) -> str:
    """No value this run holds can appear in what is printed."""
    for value in sorted((v for v in held if v), key=len, reverse=True):
        text = text.replace(value, "[hidden]")
    return text


def read_health(url: str = HEALTH_URL) -> Dict[str, object]:
    req = urllib.request.Request(  # noqa: S310 - fixed https endpoint
        url, headers={"User-Agent": "fly-sitting"}
    )
    try:
        with urllib.request.urlopen(req, timeout=20) as resp:  # noqa: S310
            body = json.loads(resp.read().decode() or "{}")
    except (urllib.error.URLError, http.client.HTTPException, ValueError, OSError):
        return {}
    return body if isinstance(body, dict) else {}


def has_terminal() -> bool:
    """True when standard input is a terminal, so a hidden prompt cannot echo."""
    try:
        return bool(sys.stdin.isatty())
    except (AttributeError, ValueError):
        return False
