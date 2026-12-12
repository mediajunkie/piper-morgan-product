"""Issue 2646: the login route refuses after too many failed sign-ins for one name.

Real database, real login route and the real app's handlers (the 2267 file's idiom). The
counters' store is the in-memory stand-in from the unit file, so the counts here never
touch the shared Redis and a run leaves nothing behind.
"""

from contextlib import asynccontextmanager
from uuid import uuid4

import pytest

from services.api.errors import SIGN_IN_COULD_NOT_BE_CHECKED_MESSAGE, SIGN_IN_LIMITED_MESSAGE
from services.auth import sign_in_limit
from services.auth.password_service import PasswordService
from services.database.models import User
from tests.db_url import local_db_url
from tests.unit.services.auth.test_sign_in_limit_2646 import CountingRedis
from web.api.routes.auth import BAD_CREDENTIALS_DETAIL

_DB_URL = local_db_url()
_PASSWORD = "TestPass123!"
_LIMIT = sign_in_limit.FAILURES_PER_ACCOUNT


@pytest.fixture
def store(monkeypatch):
    fake = CountingRedis()

    @asynccontextmanager
    async def _scope():
        yield fake

    monkeypatch.setattr(sign_in_limit.RedisFactory, "redis_scope", _scope)
    return fake


@pytest.fixture
async def db_session():
    from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine
    from sqlalchemy.orm import sessionmaker

    engine = create_async_engine(_DB_URL)
    maker = sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
    async with maker() as session:
        yield session
    await engine.dispose()


@pytest.fixture
async def user(db_session):
    from tests.conftest import delete_test_user_fully

    uid = uuid4().hex[:8]
    row = User(
        username=f"limit2646_{uid}",
        email=f"limit2646_{uid}@example.com",
        password_hash=PasswordService().hash_password(_PASSWORD),
    )
    db_session.add(row)
    await db_session.commit()
    await db_session.refresh(row)
    yield row
    await delete_test_user_fully(db_session, row.id)
    await db_session.commit()


async def _try(client, name, password="wrong-one", **headers):
    return await client.post(
        "/api/v1/auth/login", data={"username": name, "password": password}, headers=headers
    )


def _is_the_refusal(response):
    assert response.status_code == 429, response.text
    assert response.json()["detail"] == SIGN_IN_LIMITED_MESSAGE
    assert 0 < int(response.headers["retry-after"]) <= sign_in_limit.WINDOW_SECONDS


@pytest.mark.integration
@pytest.mark.asyncio
async def test_ten_failures_then_refused_even_with_the_right_password(real_client, user, store):
    for _ in range(_LIMIT):
        response = await _try(real_client, user.username)
        assert response.status_code == 401
        assert response.json()["detail"] == BAD_CREDENTIALS_DETAIL
    _is_the_refusal(await _try(real_client, user.username))
    _is_the_refusal(await _try(real_client, user.username, _PASSWORD))


@pytest.mark.integration
@pytest.mark.asyncio
async def test_thirty_tries_sent_together_get_at_most_ten_password_checks(
    real_client, user, store, monkeypatch
):
    """Arch, 2026-12-12. Reading the count before the password check and adding to it
    after let every try in flight through; the count is now taken first."""
    import asyncio

    checks = []
    real_verify = PasswordService.verify_password

    def _counted(self, password, password_hash):
        checks.append(1)
        return real_verify(self, password, password_hash)

    monkeypatch.setattr(PasswordService, "verify_password", _counted)
    replies = await asyncio.gather(*(_try(real_client, user.username) for _ in range(30)))
    assert len(checks) <= _LIMIT, f"{len(checks)} password checks for 30 tries sent together"
    assert sorted({r.status_code for r in replies}) == [401, 429]
    assert sum(1 for r in replies if r.status_code == 429) == 30 - _LIMIT


@pytest.mark.integration
@pytest.mark.asyncio
async def test_an_unknown_name_counts_and_is_refused_in_the_same_words(real_client, store):
    name = f"nobody_{uuid4().hex[:8]}@example.com"
    for _ in range(_LIMIT):
        assert (await _try(real_client, name)).status_code == 401
    _is_the_refusal(await _try(real_client, name))


@pytest.mark.integration
@pytest.mark.asyncio
async def test_a_success_resets_the_count(real_client, user, store):
    for _ in range(_LIMIT - 1):
        assert (await _try(real_client, user.username)).status_code == 401
    assert (await _try(real_client, user.username, _PASSWORD)).status_code == 200
    assert not [k for k in store.values if k.startswith(sign_in_limit.KEY_PREFIX)]
    for _ in range(_LIMIT - 1):
        assert (await _try(real_client, user.username)).status_code == 401
    assert (await _try(real_client, user.username, _PASSWORD)).status_code == 200


@pytest.mark.integration
@pytest.mark.asyncio
async def test_the_username_and_the_email_of_one_account_share_one_count(real_client, user, store):
    for i in range(_LIMIT):
        name = user.username if i % 2 else user.email
        assert (await _try(real_client, name)).status_code == 401
    _is_the_refusal(await _try(real_client, user.username, _PASSWORD))
    _is_the_refusal(await _try(real_client, user.email, _PASSWORD))


@pytest.mark.integration
@pytest.mark.asyncio
async def test_a_forwarded_for_value_does_not_change_the_count(real_client, user, store):
    for i in range(_LIMIT):
        response = await _try(
            real_client, user.username, **{"X-Forwarded-For": f"203.0.113.{i + 1}"}
        )
        assert response.status_code == 401
    _is_the_refusal(await _try(real_client, user.username, **{"X-Forwarded-For": "203.0.113.99"}))


@pytest.mark.integration
@pytest.mark.asyncio
async def test_with_the_store_down_sign_in_refuses_in_its_own_words(real_client, user, store):
    store.fail = True
    response = await _try(real_client, user.username, _PASSWORD)
    assert response.status_code == 503, response.text
    assert response.json()["detail"] == SIGN_IN_COULD_NOT_BE_CHECKED_MESSAGE
    assert response.json()["detail"] != SIGN_IN_LIMITED_MESSAGE


# --- xian, 2026-12-12: sign-in does not reveal whether an account exists ---


def _count_password_checks(monkeypatch):
    checks = []
    real_verify = PasswordService.verify_password

    def _counted(self, password, password_hash):
        checks.append(password_hash)
        return real_verify(self, password, password_hash)

    monkeypatch.setattr(PasswordService, "verify_password", _counted)
    return checks


async def _same_as_a_wrong_password(response):
    assert response.status_code == 401, response.text
    assert response.json()["detail"] == BAD_CREDENTIALS_DETAIL


@pytest.mark.integration
@pytest.mark.asyncio
async def test_an_inactive_account_answers_the_wrong_credentials_line(
    real_client, user, db_session, store, monkeypatch
):
    user.is_active = False
    await db_session.commit()
    checks = _count_password_checks(monkeypatch)
    # Even the right password: the reply must not say the account exists.
    await _same_as_a_wrong_password(await _try(real_client, user.username, _PASSWORD))
    assert len(checks) == 1, "one password comparison, as for any failed try"
    assert [k for k in store.values if k.startswith(sign_in_limit.KEY_PREFIX)], "it counts"


@pytest.mark.integration
@pytest.mark.asyncio
async def test_an_account_with_no_password_answers_the_wrong_credentials_line(
    real_client, user, db_session, store, monkeypatch
):
    user.password_hash = None
    await db_session.commit()
    checks = _count_password_checks(monkeypatch)
    await _same_as_a_wrong_password(await _try(real_client, user.username, _PASSWORD))
    assert len(checks) == 1 and checks[0], "compared against the stand-in hash"
    assert [k for k in store.values if k.startswith(sign_in_limit.KEY_PREFIX)], "it counts"


@pytest.mark.integration
@pytest.mark.asyncio
async def test_an_unknown_name_also_spends_one_password_comparison(real_client, store, monkeypatch):
    checks = _count_password_checks(monkeypatch)
    name = f"nobody_{uuid4().hex[:8]}@example.com"
    await _same_as_a_wrong_password(await _try(real_client, name))
    assert len(checks) == 1 and checks[0]
