"""The one place a test builds the local database's URL.

Until 2026-12-04, 27 places in 26 test files spelled the main local database out in
full (``postgresql+asyncpg://piper:...@localhost:5433/piper_morgan``). A suite pointed
at the second test database (scripts/ensure-test-db.sh 2) then ran those tests against
the MAIN database anyway: the first two-suites-at-once run failed 30 tests and errored
18 on exactly these files (a user made in one database, a login checked in the other),
and the second suite was not isolated from the first.

The values come from the same variables the application and ``tests/conftest.py`` read,
with the same defaults, so an unset environment gives the URL those files used to spell.
"""

import os
from pathlib import Path
from typing import MutableMapping, Optional

#: A run that means to use ``piper_morgan`` says so with this variable set to
#: ``deliberate``. CI does (its database is a throwaway service container that happens
#: to carry that name); a seat does only when it means it.
MAIN_DATABASE_VARIABLE = "PIPER_TESTS_MAIN_DATABASE"
MAIN_DATABASE_DELIBERATE = "deliberate"
#: The first test database's settings, written by ``scripts/ensure-test-db.sh 1``.
DEFAULT_TEST_SETTINGS = Path.home() / ".piper-shared" / "test-db-1.env"


class NoTestDatabase(RuntimeError):
    """No database was named and the first test database is not set up here."""


def main_database_is_deliberate(environ: Optional[MutableMapping[str, str]] = None) -> bool:
    env = os.environ if environ is None else environ
    return env.get(MAIN_DATABASE_VARIABLE) == MAIN_DATABASE_DELIBERATE


def use_default_test_database(
    environ: Optional[MutableMapping[str, str]] = None, settings: Optional[Path] = None
) -> str:
    """Point a test run that names no database at the first test database.

    Arch's ruling (2026-12-04, mail 01M91FJH1C): tests never default to a database a
    person uses. Until then a plain ``python -m pytest`` used ``piper_morgan``, the
    shared local database, and the suite's fixtures delete every account in it.

    - ``PIPER_TESTS_MAIN_DATABASE=deliberate``: nothing is loaded; the run uses what the
      environment says (the application's default when it says nothing).
    - ``DATABASE_URL`` or ``POSTGRES_DB`` set: nothing is loaded; an explicit name wins.
    - Otherwise the settings file's lines are put into the environment (database, role,
      password, port, Redis index, server port) before anything connects. It prints
      nothing. If the file is missing the run stops and says how to make it.

    Returns which of the three happened: ``"deliberate"``, ``"named"`` or ``"suite1"``.
    """
    env = os.environ if environ is None else environ
    path = DEFAULT_TEST_SETTINGS if settings is None else settings
    if main_database_is_deliberate(env):
        return "deliberate"
    if env.get("DATABASE_URL") or env.get("POSTGRES_DB"):
        return "named"
    if not path.is_file():
        raise NoTestDatabase(
            "no test database is named and the first test database is not set up on this "
            f"machine ({path} is missing). Run scripts/ensure-test-db.sh 1 once (it needs the "
            "local piper-postgres container), or name a database with POSTGRES_DB. To use "
            f"the main local database on purpose, set {MAIN_DATABASE_VARIABLE}="
            f"{MAIN_DATABASE_DELIBERATE}: the suite deletes every account in the database "
            "it points at."
        )
    for line in path.read_text(encoding="utf-8").splitlines():
        key, sep, value = line.partition("=")
        if sep and key.strip() and not key.lstrip().startswith("#"):
            env[key.strip()] = value
    return "suite1"


def local_db_url(driver: str = "postgresql+asyncpg") -> str:
    """The URL of the database this run uses, with ``driver``. It follows the
    application's own order: an explicit ``DATABASE_URL`` first, else ``POSTGRES_*``.
    ``tests/conftest.py`` has already refused any database that is not local and on the
    allow list before a test can call this."""
    explicit = os.getenv("DATABASE_URL")
    if explicit:
        from sqlalchemy.engine import make_url

        return make_url(explicit).set(drivername=driver).render_as_string(hide_password=False)
    user = os.getenv("POSTGRES_USER", "piper")
    password = os.getenv("POSTGRES_PASSWORD", "dev_changeme_in_production")
    host = os.getenv("POSTGRES_HOST", "localhost")
    port = os.getenv("POSTGRES_PORT", "5433")
    name = os.getenv("POSTGRES_DB", "piper_morgan")
    return f"{driver}://{user}:{password}@{host}:{port}/{name}"
