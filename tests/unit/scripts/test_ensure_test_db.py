"""Amber's two test databases (xian approved 2026-12-04; Arch 01M916EADN, 01M91FJH1C;
HOST 01M917MCMK).

``scripts/ensure-test-db.sh N`` makes a role and a database inside the existing local
Postgres and a settings file. A plain test run loads suite 1's by itself; a second
suite sources suite 2's. HOST ruled the password a FIXTURE, not a
credential: what protects anything is the role's limits. These pins hold the limits,
the file's name, and the guard that refuses a test run against any other database.
"""

import os
import shutil
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[3]
SCRIPT = ROOT / "scripts" / "ensure-test-db.sh"
SETTINGS = Path.home() / ".piper-shared" / "test-db-2.env"
SETTINGS_1 = Path.home() / ".piper-shared" / "test-db-1.env"
WORKFLOWS = ROOT / ".github" / "workflows"


def _text() -> str:
    return SCRIPT.read_text(encoding="utf-8")


def test_the_names_are_the_ruled_ones():
    text = _text()
    assert 'DB_NAME="piper_morgan_suite$suite"' in text
    assert 'DB_ROLE="piper_suite$suite"' in text
    assert 'SETTINGS_FILE="$SETTINGS_DIR/test-db-$suite.env"' in text
    # Only 1 and 2 exist; anything else is a usage error, so the names are closed.
    assert '1|2) suite="$arg" ;;' in text


def test_each_suite_gets_its_own_redis_index_and_server_port():
    """Two suites at once must not share the usage-cap key or a server port: the
    2026-12-04 two-suites run failed the startup test in one of them on port 8001."""
    text = _text()
    assert '1) REDIS_INDEX_URL="redis://localhost:6379/2"; SUITE_PORT="8012" ;;' in text
    assert '2) REDIS_INDEX_URL="redis://localhost:6379/1"; SUITE_PORT="8011" ;;' in text
    # Index 0 and port 8001 are a person's own local server's; no suite takes them.
    assert "6379/0" not in text and 'SUITE_PORT="8001"' not in text
    assert "PIPER_PORT=%s" in text


def test_the_settings_file_name_carries_no_denied_word():
    """The fleet's Read deny matches ``credential``, ``token`` and ``secret`` in a name.
    This file is readable by design (HOST's ruling, the same entry as the spend ledger),
    and a session refuses a shell command that names a ``*credential*`` path, so a
    rename to one would also stop every seat from sourcing it."""
    for path in (SETTINGS, SETTINGS_1):
        name = path.name.lower()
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
    assert "usage: $0 [--check|--recreate] <1|2>" in text


# --- the guard in tests/conftest.py (HOST's line 4) ----------------------------------


def test_a_test_run_refuses_a_database_off_the_list():
    from tests.conftest import TEST_DATABASE_ALLOW_LIST, refuse_unknown_test_database

    assert TEST_DATABASE_ALLOW_LIST == ("piper_morgan_suite1", "piper_morgan_suite2")
    for name in TEST_DATABASE_ALLOW_LIST:
        refuse_unknown_test_database({"POSTGRES_DB": name})
    for name in ("piper", "postgres", "piper_morgan_prod", "piper_morgan_suite3", ""):
        with pytest.raises(pytest.UsageError) as exc:
            refuse_unknown_test_database({"POSTGRES_DB": name})
        assert "deletes every account" in str(exc.value)


def test_the_main_local_database_is_refused_unless_the_run_says_it_is_deliberate():
    """Arch (01M91FJH1C): tests never default to a database a person uses. The suite's
    fixtures delete every account in the database they point at."""
    from tests.conftest import refuse_unknown_test_database

    for environ in ({}, {"POSTGRES_DB": "piper_morgan"}, {"POSTGRES_HOST": "localhost"}):
        with pytest.raises(pytest.UsageError) as exc:
            refuse_unknown_test_database(environ)
        assert "PIPER_TESTS_MAIN_DATABASE=deliberate" in str(exc.value)
    refuse_unknown_test_database({"PIPER_TESTS_MAIN_DATABASE": "deliberate"})
    refuse_unknown_test_database(
        {"PIPER_TESTS_MAIN_DATABASE": "deliberate", "POSTGRES_DB": "piper_morgan"}
    )
    # Only the exact word counts, and it opens nothing but that one name.
    for value in ("1", "true", "yes", "Deliberate"):
        with pytest.raises(pytest.UsageError):
            refuse_unknown_test_database({"PIPER_TESTS_MAIN_DATABASE": value})
    with pytest.raises(pytest.UsageError):
        refuse_unknown_test_database(
            {"PIPER_TESTS_MAIN_DATABASE": "deliberate", "POSTGRES_DB": "postgres"}
        )
    # A place is still a place: deliberate does not make another host acceptable.
    with pytest.raises(pytest.UsageError) as exc:
        refuse_unknown_test_database(
            {"PIPER_TESTS_MAIN_DATABASE": "deliberate", "POSTGRES_HOST": "some-host"}
        )
    assert "on host" in str(exc.value)


# --- a run that names no database lands on the first test database -------------------


def _settings(tmp_path, text, mode=0o600):
    path = tmp_path / "test-db-1.env"
    path.write_text(text, encoding="utf-8")
    path.chmod(mode)
    return path


FILE = (
    "POSTGRES_DB=piper_morgan_suite1\nPOSTGRES_USER=piper_suite1\n"
    "POSTGRES_PASSWORD=made-up-not-a-real-one\nPOSTGRES_PORT=5433\n"
    "REDIS_URL=redis://localhost:6379/2\nPIPER_PORT=8012\n"
)


def test_a_bare_run_lands_on_the_first_test_database(tmp_path):
    from tests.db_url import use_default_test_database

    environ = {"POSTGRES_PORT": "5433", "HOME": "/somewhere"}
    assert use_default_test_database(environ, _settings(tmp_path, FILE)) == "suite1"
    assert environ["POSTGRES_DB"] == "piper_morgan_suite1"
    assert environ["POSTGRES_USER"] == "piper_suite1"
    assert environ["REDIS_URL"] == "redis://localhost:6379/2"
    assert environ["PIPER_PORT"] == "8012"


@pytest.mark.parametrize(
    "named",
    [{"POSTGRES_DB": "piper_morgan_suite2"}, {"DATABASE_URL": "postgresql://u:p@localhost/x"}],
)
def test_an_explicit_database_wins_and_nothing_is_loaded(tmp_path, named):
    from tests.db_url import use_default_test_database

    environ = dict(named)
    assert use_default_test_database(environ, _settings(tmp_path, FILE)) == "named"
    assert environ == named


def test_a_deliberate_run_loads_nothing(tmp_path):
    from tests.db_url import use_default_test_database

    environ = {"PIPER_TESTS_MAIN_DATABASE": "deliberate"}
    assert use_default_test_database(environ, _settings(tmp_path, FILE)) == "deliberate"
    assert "POSTGRES_DB" not in environ


def test_a_missing_settings_file_points_at_the_test_database_and_says_so(tmp_path):
    """Arch (01M91G9C27): "not set up" must not stop a run. A stop would refuse every
    push from a machine whose pre-push hook runs the smoke tests. The run is pointed at
    the first test database's name: nothing resolves to piper_morgan, tests that need no
    database run, and tests that need one fail to connect."""
    from tests.conftest import refuse_unknown_test_database, resolved_test_database
    from tests.db_url import NOT_SET_UP_LINE, use_default_test_database

    environ = {}
    assert use_default_test_database(environ, tmp_path / "absent.env") == "not-set-up"
    assert environ == {"POSTGRES_DB": "piper_morgan_suite1"}
    refuse_unknown_test_database(environ)  # the guard accepts where it now points
    from unittest.mock import patch

    with patch.dict(os.environ, environ, clear=True):
        assert resolved_test_database() == ("localhost", "piper_morgan_suite1")
    assert "scripts/ensure-test-db.sh 1" in NOT_SET_UP_LINE
    conftest = (ROOT / "tests" / "conftest.py").read_text(encoding="utf-8")
    assert "def pytest_report_header" in conftest and "NOT_SET_UP_LINE" in conftest


def test_missing_and_tampered_are_different_outcomes(tmp_path):
    """HOST's first exact (01M91GGFJS): a file that is not there is "not set up" and
    the run goes on; a file that is there but is not a regular 600 file of this user's
    is a tampering signal and the run stops. One must never fall into the other."""
    from tests.db_url import NoTestDatabase, use_default_test_database

    absent = tmp_path / "test-db-1.env"
    assert use_default_test_database({}, absent) == "not-set-up"
    absent.write_text(FILE, encoding="utf-8")
    absent.chmod(0o644)
    with pytest.raises(NoTestDatabase):
        use_default_test_database({}, absent)
    # A link to nothing is a link, not an absence.
    dangling = tmp_path / "dangling.env"
    dangling.symlink_to(tmp_path / "nowhere")
    with pytest.raises(NoTestDatabase) as exc:
        use_default_test_database({}, dangling)
    assert "symbolic link" in str(exc.value)


def test_the_not_set_up_line_says_what_is_true():
    """HOST's second exact: "not set up" does not mean "tests are off". The run is
    pointed at the test database's name with the application's default user."""
    from tests.db_url import NOT_SET_UP_LINE

    for part in (
        "piper_morgan_suite1",
        "default database user and password",
        "Tests still run",
        "fail to connect",
        "scripts/ensure-test-db.sh 1",
    ):
        assert part in NOT_SET_UP_LINE, part


def test_a_database_that_was_never_made_cannot_be_connected_to():
    """The other half of "not set up": a test that needs a database fails to connect.
    Asked of the live server where there is one, with a name nothing has made."""
    if shutil.which("docker") is None or not SETTINGS_1.exists():
        pytest.skip("no local server to ask")
    out = subprocess.run(
        [
            "docker",
            "exec",
            "piper-postgres",
            "psql",
            "-U",
            "piper",
            "-d",
            "piper_morgan_suite_never_made",
            "-c",
            "select 1",
        ],
        capture_output=True,
        text=True,
        timeout=60,
    )
    assert out.returncode != 0 and "does not exist" in out.stderr


# HOST's conditions for a test process that reads a file outside the repository.


def test_only_the_six_named_settings_can_be_set_from_the_file(tmp_path):
    """A planted or edited file cannot put DATABASE_URL, PYTHONPATH or anything else
    into every seat's test process."""
    from tests.db_url import DEFAULT_TEST_SETTING_NAMES, use_default_test_database

    assert "DATABASE_URL" not in DEFAULT_TEST_SETTING_NAMES
    planted = FILE + (
        "DATABASE_URL=postgresql://u:p@some-host/piper_morgan\n"
        "PYTHONPATH=/somewhere/else\nLD_PRELOAD=/x.so\n# a comment\n\n"
    )
    environ = {}
    assert use_default_test_database(environ, _settings(tmp_path, planted)) == "suite1"
    assert set(environ) == set(DEFAULT_TEST_SETTING_NAMES)


def test_a_variable_already_set_is_never_overridden(tmp_path):
    from tests.db_url import use_default_test_database

    environ = {"POSTGRES_PORT": "6543", "REDIS_URL": "redis://localhost:6379/7"}
    use_default_test_database(environ, _settings(tmp_path, FILE))
    assert environ["POSTGRES_PORT"] == "6543"
    assert environ["REDIS_URL"] == "redis://localhost:6379/7"
    assert environ["POSTGRES_DB"] == "piper_morgan_suite1"


def test_the_file_must_be_a_regular_file_of_this_users_with_mode_600(tmp_path):
    from tests.db_url import NoTestDatabase, use_default_test_database

    for mode in (0o644, 0o640, 0o666, 0o700):
        with pytest.raises(NoTestDatabase) as exc:
            use_default_test_database({}, _settings(tmp_path, FILE, mode))
        assert "not 600" in str(exc.value)
    real = _settings(tmp_path, FILE)
    link = tmp_path / "link.env"
    link.symlink_to(real)
    with pytest.raises(NoTestDatabase) as exc:
        use_default_test_database({}, link)
    assert "symbolic link" in str(exc.value)
    folder = tmp_path / "a-folder.env"
    folder.mkdir()
    with pytest.raises(NoTestDatabase) as exc:
        use_default_test_database({}, folder)
    assert "not a regular file" in str(exc.value)


def test_a_bad_line_is_named_by_number_and_nothing_from_the_file_is_repeated(tmp_path):
    from tests.db_url import NoTestDatabase, use_default_test_database

    bad = "POSTGRES_DB=piper_morgan_suite1\nthis-line-holds-a-made-up-value-9f3c\n"
    with pytest.raises(NoTestDatabase) as exc:
        use_default_test_database({}, _settings(tmp_path, bad))
    assert "line 2" in str(exc.value)
    assert "9f3c" not in str(exc.value) and "piper_morgan_suite1" not in str(exc.value)


def test_a_bad_value_in_the_file_is_still_judged_by_the_guard(tmp_path):
    """The guard runs after the load and judges the address that results."""
    from tests.conftest import refuse_unknown_test_database
    from tests.db_url import use_default_test_database

    environ = {}
    use_default_test_database(
        environ, _settings(tmp_path, "POSTGRES_DB=postgres\nPOSTGRES_USER=piper\n")
    )
    with pytest.raises(pytest.UsageError):
        refuse_unknown_test_database(environ)


def test_the_loader_runs_before_anything_in_the_test_setup_can_connect():
    conftest = (ROOT / "tests" / "conftest.py").read_text(encoding="utf-8")
    load = conftest.index("TEST_DATABASE_SOURCE = use_default_test_database()")
    for later in ("def _1452_db_url", "def pytest_configure", "create_async_engine("):
        assert load < conftest.index(later), later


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
        {"POSTGRES_HOST": "localhost", "POSTGRES_DB": "piper_morgan_suite1"},
        {"POSTGRES_HOST": "127.0.0.1", "POSTGRES_DB": "piper_morgan_suite2"},
        {"DATABASE_URL": "postgresql://u:p@[::1]:5433/piper_morgan_suite1"},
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


def _workflows_running_pytest():
    return sorted(
        wf for wf in WORKFLOWS.glob("*.yml") if "pytest" in wf.read_text(encoding="utf-8")
    )


def test_cis_own_settings_pass():
    """Every POSTGRES_HOST a workflow sets is local, every POSTGRES_DB is the name CI's
    service container carries, and every workflow that runs tests says that use is
    deliberate. Without the last, the first sync after this change would turn CI red."""
    import re

    from tests.conftest import MAIN_DATABASE_NAME, TEST_DATABASE_LOCAL_HOSTS

    hosts, names = set(), set()
    for wf in WORKFLOWS.glob("*.yml"):
        text = wf.read_text(encoding="utf-8")
        hosts |= set(re.findall(r"^\s*POSTGRES_HOST:\s*(\S+)\s*$", text, flags=re.M))
        names |= set(re.findall(r"^\s*POSTGRES_DB:\s*(\S+)\s*$", text, flags=re.M))
    assert hosts and names
    assert hosts <= set(TEST_DATABASE_LOCAL_HOSTS), hosts
    assert names == {MAIN_DATABASE_NAME}, names
    running = _workflows_running_pytest()
    assert len(running) >= 9
    missing = [
        wf.name
        for wf in running
        if not re.search(
            r"^env:\n(?:  .*\n)*?  PIPER_TESTS_MAIN_DATABASE: deliberate$",
            wf.read_text(encoding="utf-8"),
            flags=re.M,
        )
    ]
    assert not missing, f"these workflows run tests and do not set the variable: {missing}"


def test_no_deploy_workflow_sets_the_variable():
    """Arch's pin: the variable belongs to test workflows. The deploy path never says a
    database is fair game."""
    for wf in WORKFLOWS.glob("*.yml"):
        text = wf.read_text(encoding="utf-8")
        if "flyctl" in text or "fly deploy" in text:
            assert "PIPER_TESTS_MAIN_DATABASE" not in text, wf.name
    assert "PIPER_TESTS_MAIN_DATABASE" not in (WORKFLOWS / "fly-deploy.yml").read_text(
        encoding="utf-8"
    )


def test_the_guard_runs_before_any_test():
    conftest = (ROOT / "tests" / "conftest.py").read_text(encoding="utf-8")
    configure = conftest.split("def pytest_configure(config):", 1)[1].split("\ndef ", 1)[0]
    assert "refuse_unknown_test_database()" in configure


# --- the live database, where it exists (Amber) --------------------------------------


@pytest.mark.skipif(
    not (SETTINGS.exists() and SETTINGS_1.exists()) or shutil.which("docker") is None,
    reason="the test databases are not set up on this machine",
)
@pytest.mark.parametrize("suite, settings", [("1", SETTINGS_1), ("2", SETTINGS)])
def test_each_live_database_passes_its_own_check(suite, settings):
    """Every limit, read from the server itself: the role's flags, the owner, the
    file's mode, the refused read of ``piper_morgan.users`` and the migration head."""
    out = subprocess.run(
        ["bash", str(SCRIPT), "--check", suite],
        cwd=ROOT,
        capture_output=True,
        text=True,
        timeout=120,
    )
    assert out.returncode == 0, out.stdout + out.stderr
    assert out.stdout.rstrip().endswith("READY")
    assert "is refused a read of piper_morgan.users" in out.stdout
    assert (os.stat(settings).st_mode & 0o777) == 0o600
