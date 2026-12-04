"""The one place a test builds the local database's URL.

Until 2026-12-04, 27 places in 26 test files spelled the main local database out in
full (``postgresql+asyncpg://piper:...@localhost:5433/piper_morgan``). A suite pointed
at the second test database (scripts/ensure-test-db-2.sh) then ran those tests against
the MAIN database anyway: the first two-suites-at-once run failed 30 tests and errored
18 on exactly these files (a user made in one database, a login checked in the other),
and the second suite was not isolated from the first.

The values come from the same variables the application and ``tests/conftest.py`` read,
with the same defaults, so an unset environment gives the URL those files used to spell.
"""

import os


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
