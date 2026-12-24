"""2801 row 1b: a real Postgres not-null error, logged through a real handler.

The premise is checked first: the driver's own text does carry the failing row.
Then the same exception, logged with its traceback through a handler that holds
only our filter, comes out without it.
"""

import io
import logging

import pytest
from sqlalchemy import text
from sqlalchemy.exc import DBAPIError
from sqlalchemy.ext.asyncio import create_async_engine

from services.infrastructure.logging.url_redaction import URLRedactionFilter
from tests.db_url import local_db_url

pytestmark = pytest.mark.integration

SECRET = "buy milk for the 2801 dentist"


@pytest.mark.asyncio
async def test_a_real_not_null_error_reaches_the_log_without_its_failing_row():
    engine = create_async_engine(local_db_url(), hide_parameters=True)
    caught = None
    try:
        async with engine.connect() as conn:
            await conn.execute(
                text("CREATE TEMP TABLE detail_2801 (id int, note text, title text NOT NULL)")
            )
            try:
                await conn.execute(
                    text("INSERT INTO detail_2801 (id, note, title) VALUES (:id, :note, NULL)"),
                    {"id": 2, "note": SECRET},
                )
            except DBAPIError as error:
                caught = error
            await conn.rollback()
    finally:
        await engine.dispose()

    assert caught is not None, "the insert must fail on the not-null column"
    raw = str(caught)
    assert (
        "DETAIL:" in raw and SECRET in raw
    ), "premise: Postgres's detail carries the failing row even with parameters hidden"

    stream = io.StringIO()
    handler = logging.StreamHandler(stream)
    handler.setFormatter(logging.Formatter("%(levelname)s %(message)s"))
    handler.addFilter(URLRedactionFilter())
    logger = logging.Logger("test_2801_real_postgres")
    logger.addHandler(handler)
    try:
        raise caught
    except DBAPIError as error:
        logger.error("save failed: %s", error, exc_info=True)

    out = stream.getvalue()
    assert "save failed" in out
    assert "Traceback (most recent call last)" in out
    assert SECRET not in out
    assert URLRedactionFilter.DATABASE_DETAIL_MARKER in out
