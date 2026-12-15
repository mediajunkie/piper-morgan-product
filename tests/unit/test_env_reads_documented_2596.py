"""Issue 2596: every environment variable the code reads is documented, and the number of
read sites only goes down.

Arch's ruling (2026-12-09): no settings-class rewrite now. These two checks hold the line until
there is one. The scan is ``scripts/env_reads.py``, which finds read sites with the credential
lint's own functions, so the two cannot disagree about what a read is.

The documented list is the table under "Every variable the code reads" in
``docs/internal/operations/environment-variables.md``.
"""

from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]

_spec = importlib.util.spec_from_file_location("env_reads", ROOT / "scripts" / "env_reads.py")
env_reads = importlib.util.module_from_spec(_spec)
sys.modules.setdefault("env_reads", env_reads)
_spec.loader.exec_module(env_reads)

CEILINGS = json.loads((ROOT / "scripts" / "ratchet_ceilings.json").read_text())


@pytest.fixture(scope="module")
def reads():
    return env_reads.scan()


@pytest.fixture(scope="module")
def documented():
    return env_reads.documented_names()


# --- the two acceptance rows -------------------------------------------------------------------


def test_the_scan_reached_the_tree(reads, documented):
    """The denominator. A scan that found nothing would pass every check below."""
    assert reads.files > 500
    assert len(reads.names) > 100
    assert len(documented) > 100


def test_every_name_the_code_reads_is_documented(reads, documented):
    missing = {name: sorted(files) for name, files in reads.names.items() if name not in documented}
    assert missing == {}, (
        "\nRead from the environment and not in the table under "
        f'"{env_reads.FULL_LIST_HEADING[3:]}" in {env_reads.DOCUMENT}. '
        "Add a row for each, saying what it sets, in this same change."
    )


def test_no_row_is_left_for_a_name_nothing_reads(reads, documented):
    stale = sorted(documented - set(reads.names))
    assert (
        stale == []
    ), f"\nRows in {env_reads.DOCUMENT} for names the code no longer reads. Remove them."


def test_read_sites_only_go_down(reads):
    """A shrink-only count, "at most" like the chat module's line count: it moves with edits by
    any seat, so an exact number would only make the ceilings file a conflict point. A change
    that removes reads lowers the ceiling in the same commit. It is never raised: a new setting
    is read through a site that already exists, or replaces one."""
    ceiling = CEILINGS["env_read_sites"]
    assert reads.sites <= ceiling, (
        f"\nenv_read_sites: {reads.sites} environment reads in services/, web/ and the root "
        f"files, over the ceiling of {ceiling} (issue 2596). Read the new value where its "
        "neighbours are read (a config service or a module constant), not at a new site."
    )


def test_unresolved_read_sites_only_go_down(reads):
    """A site whose name sits in a variable is not in the documented table, so these are the
    reads the name check cannot see. Their count may not grow."""
    ceiling = CEILINGS["env_read_sites_unresolved"]
    assert reads.unresolved <= ceiling, (
        f"\nenv_read_sites_unresolved: {reads.unresolved} reads take their name from a "
        f"variable, over the ceiling of {ceiling} (issue 2596). Write the name at the site, "
        "or as a module-level constant."
    )


# --- the scan sees each way of reading, and a new name fails -----------------------------------


@pytest.mark.parametrize(
    "line",
    [
        'x = os.getenv("NEW_NAME_2596")',
        'x = os.getenv("NEW_NAME_2596", "default")',
        'x = os.environ.get("NEW_NAME_2596")',
        'x = os.environ["NEW_NAME_2596"]',
        'x = environ.get("NEW_NAME_2596")',
        'x = getenv("NEW_NAME_2596")',
        'x = "NEW_NAME_2596" in os.environ',
        'x = "NEW_NAME_2596" not in os.environ',
        'x = os.environ.pop("NEW_NAME_2596", None)',
        'x = os.environ.setdefault("NEW_NAME_2596", "v")',
        'os.environ["NEW_NAME_2596"] = "v"',
        'SETTING = "NEW_NAME_2596"\nx = os.getenv(SETTING)',
        'def f():\n    return os.getenv("NEW_NAME_2596")',
    ],
)
def test_each_way_of_reading_is_seen_and_a_new_name_is_undocumented(line, documented):
    names = env_reads.reads_in("import os\n" + line + "\n")
    assert names == ["NEW_NAME_2596"]
    assert "NEW_NAME_2596" not in documented


def test_a_name_held_in_a_variable_is_counted_as_unresolved():
    source = "import os\nfor key in KEYS:\n    v = os.getenv(key)\nw = os.environ[make()]\n"
    assert env_reads.reads_in(source) == [None, None]


def test_things_that_are_not_reads_are_left_alone():
    source = (
        "import os\n"
        'a = config.get("NOT_ENV")\n'
        'b = {"X": 1}["X"]\n'
        'c = "NAME" in names\n'
        'd = os.path.join("A", "B")\n'
    )
    assert env_reads.reads_in(source) == []


def test_the_documented_list_is_only_the_full_table(tmp_path):
    doc = tmp_path / env_reads.DOCUMENT
    doc.parent.mkdir(parents=True)
    doc.write_text(
        "### `ABOVE_THE_TABLE`\n\n"
        "| `IN_ANOTHER_TABLE` | no |\n\n"
        f"{env_reads.FULL_LIST_HEADING}\n\n"
        "| Variable | What it sets |\n|---|---|\n"
        "| `FIRST_NAME` | one |\n"
        "| `SECOND_NAME` | two, mentions `NOT_A_ROW` |\n\n"
        "## Coverage note\n\n"
        "| `AFTER_THE_SECTION` | no |\n"
    )
    assert env_reads.documented_names(tmp_path) == {"FIRST_NAME", "SECOND_NAME"}


def test_a_document_without_the_table_documents_nothing(tmp_path):
    doc = tmp_path / env_reads.DOCUMENT
    doc.parent.mkdir(parents=True)
    doc.write_text("### `SOME_NAME`\n")
    assert env_reads.documented_names(tmp_path) == set()
