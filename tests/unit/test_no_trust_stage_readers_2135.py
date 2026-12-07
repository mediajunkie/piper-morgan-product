"""Issue 2135, ADR-086 decision 3: nothing outside ``services/trust/`` reads the trust stage.

Arch's reader ruling (2026-12-06, mail 01M979683J) moved the six readers of
``get_trust_stage``: the floor's soft offers and push mode and the home page's
"Recently" insights read a grant through ``has_grant``; the calendar setup offer
reads nothing; the radar feed, the home page's hardness and greeting, and the
insights page hold the level every account was always served. The stage machine
itself stays, dormant, until its deletion is ruled separately.
"""

import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]


def _grep(pattern, *paths):
    out = subprocess.run(
        ["git", "grep", "-n", "-E", pattern, "--", *paths],
        cwd=ROOT,
        capture_output=True,
        text=True,
        check=False,
    ).stdout
    return [line for line in out.splitlines() if line]


def test_the_search_itself_finds_the_stage_machine():
    """Guard for the pins below: the same search does find the callee where it lives."""
    assert _grep(r"def get_trust_stage\(", "services/trust")


def test_no_code_outside_the_trust_package_calls_get_trust_stage():
    calls = [
        line
        for line in _grep(r"get_trust_stage\(", "services", "web", "cli", "main.py")
        if not line.startswith("services/trust/")
    ]
    assert calls == []


def test_no_code_outside_the_trust_package_builds_the_stage_service():
    builders = [
        line
        for line in _grep(r"TrustComputationService\(", "services", "web", "cli", "main.py")
        if not line.startswith("services/trust/")
    ]
    assert builders == []


def test_no_template_falls_back_to_a_stage_above_one():
    """``window.trustStage || N``: a missing value must read as 1, the least. One
    template read ``|| 4`` (fail open) until this unit."""
    fallbacks = _grep(r"trustStage \|\| [0-9]", "templates", "web/static")
    assert fallbacks, "the search found no fallback at all; the pattern has gone stale"
    for line in fallbacks:
        number = re.search(r"trustStage \|\| ([0-9]+)", line)
        assert number is not None and number.group(1) == "1", line
