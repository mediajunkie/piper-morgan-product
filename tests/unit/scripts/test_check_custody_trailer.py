"""Item 10 step 4(a): a guard change must name its custody read.

Concept: docs/internal/operations/guard-install-route-setup-2026-12-11.md (step 4)
"""

import importlib.util
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
spec = importlib.util.spec_from_file_location("cct", ROOT / "scripts/check_custody_trailer.py")
cct = importlib.util.module_from_spec(spec)
spec.loader.exec_module(cct)

GOOD = "01M9M48D9DW2G8QF5G7DA8NAN3"
LISTED = {"scripts/main-ci-status.sh"}


def test_guard_commit_with_trailer_passes():
    msg = f"guards: x\n\nCustody-Read: {GOOD}\n"
    assert cct.offenders([("a" * 40, msg, ["scripts/git-hooks/pre-push"])], LISTED) == []


def test_guard_commit_without_trailer_is_listed():
    bad = cct.offenders(
        [("b" * 40, "guards: x\n", ["scripts/main-ci-status.sh", "README.md"])], LISTED
    )
    assert bad == [("b" * 40, ["scripts/main-ci-status.sh"])]


def test_non_guard_commit_needs_nothing():
    assert cct.offenders([("c" * 40, "docs: x\n", ["docs/a.md"])], LISTED) == []


def test_elided_or_misshapen_ids_do_not_count():
    for bad_id in (
        "01M9M48D9D...",
        "01M9M48D9D…",
        GOOD[:-1],
        GOOD + "X",
        GOOD.replace("W", "I"),
        "<id>",
    ):
        msg = f"guards: x\n\nCustody-Read: {bad_id}\n"
        assert cct.offenders([("d" * 40, msg, ["scripts/git-hooks/commit-msg"])], LISTED), bad_id


def test_trailer_in_prose_does_not_count():
    msg = f"guards: x mentions Custody-Read: {GOOD} inline\n"
    assert cct.offenders([("e" * 40, msg, ["scripts/git-hooks/commit-msg"])], LISTED)


def test_listed_paths_exist():
    listed = cct.guard_paths(cct.LIST.read_text())
    assert listed, "guard-files.txt is empty"
    missing = sorted(p for p in listed if not (ROOT / p).exists())
    assert not missing, f"guard-files.txt names missing paths: {missing}"


def test_workflow_paths_match_the_list():
    """The workflow's path filter is the list plus the folder, never typed apart from it."""
    wf = (ROOT / ".github/workflows/guard-custody.yml").read_text()
    block = wf.split("paths:", 1)[1].split("permissions:", 1)[0]
    in_wf = set(re.findall(r'^\s*-\s*"([^"]+)"\s*$', block, re.M))
    listed = cct.guard_paths(cct.LIST.read_text())
    assert in_wf == listed | {"scripts/git-hooks/**"}


def test_bad_range_cannot_measure():
    assert cct.main(["x", "no-range"]) == 3
