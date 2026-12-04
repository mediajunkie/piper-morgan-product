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


def test_the_second_suite_gets_its_own_redis_index_and_server_port():
    """Two suites at once must not share the usage-cap key or a server port: the
    2026-12-04 two-suites run failed the startup test in one of them on port 8001."""
    text = _text()
    assert 'REDIS_INDEX_URL="redis://localhost:6379/1"' in text
    assert 'SUITE_PORT="8011"' in text
    assert "PIPER_PORT=%s" in text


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


def test_the_guard_reads_what_the_connection_reads():
    """HOST's gap (2026-12-04): the application honours an explicit DATABASE_URL before
    the POSTGRES_* variables, so a guard that read only POSTGRES_DB let any URL through.
    The guard resolves the address with the application's own function."""
    from tests.conftest import refuse_unknown_test_database, resolved_test_database

    src = __import__("inspect").getsource(resolved_test_database)
    assert "_get_database_url" in src
    ok = "postgresql://u:p@localhost:5433/piper_morgan_suite2"
    refuse_unknown_test_database({"DATABASE_URL": ok})
    # DATABASE_URL wins over POSTGRES_DB, as it does for the connection.
    with pytest.raises(pytest.UsageError):
        refuse_unknown_test_database(
            {"DATABASE_URL": "postgresql://u:p@localhost:5433/other", "POSTGRES_DB": "piper_morgan"}
        )


@pytest.mark.parametrize(
    "environ",
    [
        {"DATABASE_URL": "postgresql://u:p@some-host/piper_morgan"},
        {"DATABASE_URL": "postgres://u:p@piper-morgan-db.flycast:5432/piper_morgan"},
        {"POSTGRES_HOST": "some-host"},
        {"POSTGRES_HOST": "10.0.0.5", "POSTGRES_DB": "piper_morgan_suite2"},
    ],
)
def test_a_database_that_is_not_on_this_machine_is_refused_whatever_its_name(environ):
    """The hosted database is named piper_morgan too. A name is not a place."""
    from tests.conftest import refuse_unknown_test_database

    with pytest.raises(pytest.UsageError) as exc:
        refuse_unknown_test_database(environ)
    assert "on host" in str(exc.value)
    # The refusal never repeats the address's password.
    assert ":p@" not in str(exc.value)


@pytest.mark.parametrize(
    "environ",
    [
        {"POSTGRES_HOST": "localhost"},
        {"POSTGRES_HOST": "127.0.0.1"},
        {"DATABASE_URL": "postgresql://u:p@[::1]:5433/piper_morgan"},
    ],
)
def test_the_local_hosts_pass(environ):
    from tests.conftest import refuse_unknown_test_database

    refuse_unknown_test_database(environ)


def test_an_address_that_cannot_be_read_is_refused():
    """An unknown never passes: a bare IPv6 host in POSTGRES_HOST builds an address
    nothing can parse (the application could not connect with it either)."""
    from tests.conftest import refuse_unknown_test_database

    with pytest.raises(pytest.UsageError) as exc:
        refuse_unknown_test_database({"POSTGRES_HOST": "::1"})
    assert "could not be read" in str(exc.value)


def test_cis_own_settings_pass():
    """Every POSTGRES_HOST and POSTGRES_DB a workflow sets is one the guard accepts."""
    import re

    from tests.conftest import TEST_DATABASE_ALLOW_LIST, TEST_DATABASE_LOCAL_HOSTS

    hosts, names = set(), set()
    for wf in (ROOT / ".github" / "workflows").glob("*.yml"):
        text = wf.read_text(encoding="utf-8")
        hosts |= set(re.findall(r"^\s*POSTGRES_HOST:\s*(\S+)\s*$", text, flags=re.M))
        names |= set(re.findall(r"^\s*POSTGRES_DB:\s*(\S+)\s*$", text, flags=re.M))
    assert hosts and names
    assert hosts <= set(TEST_DATABASE_LOCAL_HOSTS), hosts
    assert names <= set(TEST_DATABASE_ALLOW_LIST), names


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
