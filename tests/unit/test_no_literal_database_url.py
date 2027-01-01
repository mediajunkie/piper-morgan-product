"""No test spells out a local database address (Arch, 2026-12-04).

26 test files used to write ``postgresql+asyncpg://piper:...@localhost:5433/piper_morgan``
in full. They went around the guard in ``tests/conftest.py`` and around the second test
database: a suite pointed elsewhere still ran them against the main local database.
They now build the address with ``tests.db_url.local_db_url()``. This test keeps the
next one from being written the old way.

A file may hold such a literal only if it is listed here with what the literal is for.
None of the listed uses is a connection to the suite's database.
"""

import re
from pathlib import Path

TESTS = Path(__file__).resolve().parents[1]

#: scheme://...@<a local host>...  (any driver, any credentials or none before the @)
LOCAL_DB_URL = re.compile(
    r"postgres(?:ql)?(?:\+[a-z0-9]+)?://[^\"'\s]*@(?:localhost|127\.0\.0\.1|\[::1\])"
)

ALLOWED = {
    "db_url.py": "the helper's own docstring, quoting what the files used to spell",
    "unit/test_no_literal_database_url.py": "this file's docstring",
    "unit/services/database/test_database_url_normalization_1278.py": (
        "asserts the application's DEFAULT address with the environment cleared"
    ),
    "unit/services/database/test_sync_migration_url_1299.py": (
        "asserts the application's DEFAULT migration address with the environment cleared"
    ),
    "unit/scripts/test_ensure_test_db.py": (
        "addresses handed to the guard as inputs; nothing connects to them"
    ),
    "unit/scripts/test_tone_test_run_2904.py": (
        "addresses handed to the tone-test script's local-database guard as inputs "
        "(issue 2904); nothing connects to them"
    ),
    "unit/scripts/test_guide_keyed_steps_run_2404.py": (
        "values in a made-up environment for a test of what a started process inherits; "
        "nothing connects to them"
    ),
    "integration/test_pm033d_database_integration.py": (
        "a 2025 probe that tries SELECT 1 on port 5432's own 'postgres' database and "
        "records a failure; it is not the suite's database and it writes nothing"
    ),
}


def _files_with_a_literal():
    found = {}
    for path in sorted(TESTS.rglob("*.py")):
        rel = path.relative_to(TESTS).as_posix()
        if rel.startswith("archive/"):
            continue
        hits = LOCAL_DB_URL.findall(path.read_text(encoding="utf-8", errors="ignore"))
        if hits:
            found[rel] = len(hits)
    return found


def test_no_test_file_spells_out_a_local_database_address():
    found = _files_with_a_literal()
    new = sorted(set(found) - set(ALLOWED))
    assert not new, (
        "these test files spell out a local database address; build it with "
        f"tests.db_url.local_db_url() so the guard and the second test database apply: {new}"
    )


def test_every_allowed_file_still_needs_its_entry():
    """A stale entry is a hole waiting for a new literal."""
    found = _files_with_a_literal()
    stale = sorted(set(ALLOWED) - set(found))
    assert not stale, f"no literal left in these; remove them from ALLOWED: {stale}"


def test_the_pattern_sees_the_shape_that_was_swept():
    old = "postgresql+asyncpg://piper:dev_changeme_in_production@localhost:5433/piper_morgan"
    assert LOCAL_DB_URL.search(old)
    assert LOCAL_DB_URL.search("postgres://u@127.0.0.1/x")
    assert not LOCAL_DB_URL.search("postgresql://u:p@piper-morgan-db.flycast:5432/piper_morgan")
    assert not LOCAL_DB_URL.search("redis://localhost:6379/1")
