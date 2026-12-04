"""The second test database (xian approved 2026-12-04; Arch 01M916EADN; HOST 01M917MCMK).

``scripts/ensure-test-db-2.sh`` makes a role and a database inside the existing local
Postgres and a settings file a suite sources. HOST ruled the password a FIXTURE, not a
credential: what protects anything is the role's limits. These pins hold the limits,
the file's name, and the guard that refuses a test run against any other database.
"""

import os
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[3]
SCRIPT = ROOT / "scripts" / "ensure-test-db-2.sh"
SETTINGS = Path.home() / ".piper-shared" / "test-db-2.env"


def _text() -> str:
    return SCRIPT.read_text(encoding="utf-8")


def test_the_names_are_the_ruled_ones():
    text = _text()
    assert 'DB_NAME="piper_morgan_suite2"' in text
    assert 'DB_ROLE="piper_suite2"' in text
    assert 'SETTINGS_FILE="$SETTINGS_DIR/test-db-2.env"' in text


def test_the_settings_file_name_carries_no_denied_word():
    """The fleet's Read deny matches ``credential``, ``token`` and ``secret`` in a name.
    This file is readable by design (HOST's ruling, the same entry as the spend ledger),
    and a session refuses a shell command that names a ``*credential*`` path, so a
    rename to one would also stop every seat from sourcing it."""
    name = SETTINGS.name.lower()
    assert not any(word in name for word in ("credential", "token", "secret"))


def test_the_role_is_made_with_no_privilege_beyond_login():
    text = _text()
    flags = "LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE"
    assert f"CREATE ROLE %s {flags} PASSWORD" in text
    assert f"ALTER ROLE %s {flags} PASSWORD" in text
    assert "SUPERUSER PASSWORD" not in text.replace("NOSUPERUSER", "")
    # It verifies what it made: the flags, and a refused read of the main database.
    assert '"0,0,0,1"' in text
    assert "select count(*) from users" in text and "permission denied" in text


def test_the_password_never_rides_a_command_line_and_is_never_printed():
    text = _text()
    # Generated here; reaches psql on standard input; written under umask 077.
    assert "secrets.token_hex(24)" in text
    assert "| admin_sql postgres" in text
    assert "umask 077" in text and "chmod 600" in text
    # No argument carries it and no line echoes it.
    for line in text.splitlines():
        stripped = line.strip()
        if stripped.startswith("#"):
            continue
        assert not (stripped.startswith("echo") and "$pw" in stripped), line
        assert '-c "ALTER ROLE' not in stripped and '-c "CREATE ROLE' not in stripped, line
    assert "set -x" not in text


def test_it_takes_no_path_or_password_argument():
    text = _text()
    assert "usage: $0 [--check|--recreate]" in text


# --- the guard in tests/conftest.py (HOST's line 4) ----------------------------------


def test_a_test_run_refuses_a_database_off_the_list():
    from tests.conftest import TEST_DATABASE_ALLOW_LIST, refuse_unknown_test_database

    assert TEST_DATABASE_ALLOW_LIST == ("piper_morgan", "piper_morgan_suite2")
    refuse_unknown_test_database({})  # unset means the default
    for name in TEST_DATABASE_ALLOW_LIST:
        refuse_unknown_test_database({"POSTGRES_DB": name})
    for name in ("piper", "postgres", "piper_morgan_prod", "piper_morgan_suite3", ""):
        with pytest.raises(pytest.UsageError) as exc:
            refuse_unknown_test_database({"POSTGRES_DB": name})
        assert "deletes every account" in str(exc.value)


def test_the_guard_runs_before_any_test():
    conftest = (ROOT / "tests" / "conftest.py").read_text(encoding="utf-8")
    configure = conftest.split("def pytest_configure(config):", 1)[1].split("\ndef ", 1)[0]
    assert "refuse_unknown_test_database()" in configure


# --- the live database, where it exists (Amber) --------------------------------------


@pytest.mark.skipif(
    not SETTINGS.exists() or shutil.which("docker") is None,
    reason="the second test database is not set up on this machine",
)
def test_the_live_database_passes_its_own_check():
    """Every limit, read from the server itself: the role's flags, the owner, the
    file's mode, the refused read of ``piper_morgan.users`` and the migration head."""
    out = subprocess.run(
        ["bash", str(SCRIPT), "--check"], cwd=ROOT, capture_output=True, text=True, timeout=120
    )
    assert out.returncode == 0, out.stdout + out.stderr
    assert out.stdout.rstrip().endswith("READY")
    assert "is refused a read of piper_morgan.users" in out.stdout
    assert (os.stat(SETTINGS).st_mode & 0o777) == 0o600
