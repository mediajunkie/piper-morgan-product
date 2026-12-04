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


#: The only names the settings file can set. ``DATABASE_URL`` is deliberately not one:
#: it would win over every other name here, and so would let the file choose the host.
DEFAULT_TEST_SETTING_NAMES = (
    "POSTGRES_DB",
    "POSTGRES_USER",
    "POSTGRES_PASSWORD",
    "POSTGRES_PORT",
    "REDIS_URL",
    "PIPER_PORT",
)


def _settings_file_problem(path: Path) -> str:
    """Why the settings file must not be read, or "" when it may be: a regular file (no
    symbolic link), owned by this user, mode 600."""
    import stat

    try:
        info = path.lstat()
    except OSError as exc:
        return f"it could not be examined ({type(exc).__name__})"
    if stat.S_ISLNK(info.st_mode):
        return "it is a symbolic link"
    if not stat.S_ISREG(info.st_mode):
        return "it is not a regular file"
    if hasattr(os, "getuid") and info.st_uid != os.getuid():
        return "it belongs to another user"
    if stat.S_IMODE(info.st_mode) != 0o600:
        return f"its mode is {stat.S_IMODE(info.st_mode):o}, not 600"
    return ""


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
    - Otherwise six named settings from the file (database, role, password, port, Redis
      index, server port) are put into the environment before anything connects. A
      variable that is already set is left alone, any other line is ignored, and
      nothing from the file is printed. If the file is missing, or is not a regular
      file of this user's with mode 600, the run stops and says so.

    Returns which of the three happened: ``"deliberate"``, ``"named"`` or ``"suite1"``.
    """
    env = os.environ if environ is None else environ
    path = DEFAULT_TEST_SETTINGS if settings is None else settings
    if main_database_is_deliberate(env):
        return "deliberate"
    if env.get("DATABASE_URL") or env.get("POSTGRES_DB"):
        return "named"
    if not path.exists() and not path.is_symlink():
        raise NoTestDatabase(
            "no test database is named and the first test database is not set up on this "
            f"machine ({path} is missing). Run scripts/ensure-test-db.sh 1 once (it needs the "
            "local piper-postgres container), or name a database with POSTGRES_DB. To use "
            f"the main local database on purpose, set {MAIN_DATABASE_VARIABLE}="
            f"{MAIN_DATABASE_DELIBERATE}: the suite deletes every account in the database "
            "it points at."
        )
    # HOST's conditions (2026-12-04, mail 01M91FT3AA): this process reads a file outside
    # the repository, so the file must be one only this user could have written, and it
    # may set only the six names below.
    problem = _settings_file_problem(path)
    if problem:
        raise NoTestDatabase(
            f"refusing to read the test database settings at {path}: {problem}. "
            "Run scripts/ensure-test-db.sh 1 to write it again."
        )
    for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        key, sep, value = line.partition("=")
        key = key.strip()
        if not sep or not key:
            # The line's number, never its content.
            raise NoTestDatabase(
                f"refusing to read the test database settings at {path}: line {number} is "
                "not NAME=value. Run scripts/ensure-test-db.sh 1 to write it again."
            )
        if key not in DEFAULT_TEST_SETTING_NAMES:
            continue  # nothing else can be set into a test process from this file
        if key not in env:
            env[key] = value  # a variable already set is never overridden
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
