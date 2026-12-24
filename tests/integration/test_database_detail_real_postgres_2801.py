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


async def _failing_statement(sql):
    engine = create_async_engine(local_db_url(), hide_parameters=True)
    caught = None
    try:
        async with engine.connect() as conn:
            try:
                await conn.execute(text(sql), {"v": SECRET})
            except DBAPIError as error:
                caught = error
            await conn.rollback()
    finally:
        await engine.dispose()
    assert caught is not None
    return caught


def _logged(caught):
    stream = io.StringIO()
    handler = logging.StreamHandler(stream)
    handler.setFormatter(logging.Formatter("%(levelname)s %(message)s"))
    handler.addFilter(URLRedactionFilter())
    logger = logging.Logger("test_2801_first_line")
    logger.addHandler(handler)
    try:
        raise caught
    except DBAPIError as error:
        logger.error("save failed: %s", error, exc_info=True)
    return stream.getvalue()


@pytest.mark.asyncio
@pytest.mark.parametrize(
    "sql,words",
    [
        # The server reads the text and refuses the cast.
        ("SELECT CAST(CAST(:v AS text) AS uuid)", "invalid input syntax for type uuid"),
        ("SELECT CAST(CAST(:v AS text) AS integer)", "invalid input syntax for type integer"),
        # The driver refuses the argument before the query is sent.
        ("SELECT CAST(:v AS uuid)", "invalid input for query argument $1"),
    ],
)
async def test_a_real_first_line_value_reaches_the_log_cut(sql, words):
    """Row 1c: the premise first (the error's first line does quote the value, with
    parameters hidden), then the logged text without it."""
    caught = await _failing_statement(sql)
    raw = str(caught)
    assert words in raw and SECRET in raw, "premise: the first line quotes the value"

    out = _logged(caught)
    assert "save failed" in out
    assert words in out
    assert "[SQL: SELECT CAST(" in out
    assert SECRET not in out
    assert URLRedactionFilter.DATABASE_DETAIL_MARKER in out
