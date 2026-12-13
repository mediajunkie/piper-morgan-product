"""Issue 2653: the per-address counts, through the real routes.

Real database, real routes and the real app's handlers, as the 2646 file. The counters'
store is the in-memory stand-in, so nothing here touches the shared Redis.
"""

from contextlib import asynccontextmanager
from uuid import uuid4

import pytest

from services.api.errors import (
    CODE_COULD_NOT_BE_CHECKED_MESSAGE,
    CODE_TRIES_LIMITED_MESSAGE,
    SIGN_IN_COULD_NOT_BE_CHECKED_MESSAGE,
    SIGN_IN_LIMITED_MESSAGE,
)
from services.auth import sign_in_limit
from services.auth.password_service import PasswordService
from services.database.models import User
from tests.db_url import local_db_url
from tests.unit.services.auth.test_sign_in_limit_2653 import DownStore
from web.api.routes.auth import BAD_CREDENTIALS_DETAIL, RESET_CODE_NOT_VALID_LINE

_DB_URL = local_db_url()
_PASSWORD = "TestPass123!"
_PER_ADDRESS = sign_in_limit.FAILURES_PER_ADDRESS
_CODES = sign_in_limit.CODE_FAILURES_PER_ADDRESS


@pytest.fixture
def store(monkeypatch):
    fake = DownStore()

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
        username=f"limit2653_{uid}",
        email=f"limit2653_{uid}@example.com",
        password_hash=PasswordService().hash_password(_PASSWORD),
    )
    db_session.add(row)
    await db_session.commit()
    await db_session.refresh(row)
    yield row
    await delete_test_user_fully(db_session, row.id)
    await db_session.commit()


def _made_up_name() -> str:
    return f"nobody2653_{uuid4().hex[:10]}"


async def _sign_in(client, name, password="wrong-one", **headers):
    return await client.post(
        "/api/v1/auth/login", data={"username": name, "password": password}, headers=headers
    )


def _limit_keys(store):
    """The limit's own keys. The stand-in is shared with the usage cap, which also counts."""
    return {k: v for k, v in store.values.items() if k.startswith("sign_in_limit:")}


def _count(store, prefix):
    return sum(int(v) for k, v in store.values.items() if k.startswith(prefix))


# --- sign-in, per address ---------------------------------------------------------


@pytest.mark.integration
@pytest.mark.asyncio
async def test_thirty_failures_across_many_names_then_the_address_is_refused(real_client, store):
    """One address trying a different name each time: no name's own count is reached."""
    for _ in range(_PER_ADDRESS):
        response = await _sign_in(real_client, _made_up_name())
        assert response.status_code == 401
        assert response.json()["detail"] == BAD_CREDENTIALS_DETAIL
    response = await _sign_in(real_client, _made_up_name())
    assert response.status_code == 429, response.text
    assert response.json()["detail"] == SIGN_IN_LIMITED_MESSAGE
    assert 0 < int(response.headers["retry-after"]) <= sign_in_limit.WINDOW_SECONDS


@pytest.mark.integration
@pytest.mark.asyncio
async def test_a_refused_address_adds_nothing_to_a_names_count(real_client, user, store):
    for _ in range(_PER_ADDRESS):
        await _sign_in(real_client, _made_up_name())
    before = _count(store, sign_in_limit.KEY_PREFIX)
    response = await _sign_in(real_client, user.username, _PASSWORD)
    assert response.status_code == 429
    assert _count(store, sign_in_limit.KEY_PREFIX) == before


@pytest.mark.integration
@pytest.mark.asyncio
async def test_a_success_gives_the_address_its_try_back_and_keeps_the_rest(
    real_client, user, store
):
    for _ in range(5):
        await _sign_in(real_client, _made_up_name())
    assert _count(store, sign_in_limit.ADDRESS_KEY_PREFIX) == 5
    response = await _sign_in(real_client, user.username, _PASSWORD)
    assert response.status_code == 200, response.text
    assert _count(store, sign_in_limit.ADDRESS_KEY_PREFIX) == 5


@pytest.mark.integration
@pytest.mark.asyncio
async def test_a_forwarded_for_value_does_not_change_the_address(real_client, store):
    for i in range(_PER_ADDRESS):
        response = await _sign_in(
            real_client, _made_up_name(), **{"X-Forwarded-For": f"203.0.113.{i + 1}"}
        )
        assert response.status_code == 401
    response = await _sign_in(real_client, _made_up_name(), **{"X-Forwarded-For": "203.0.113.250"})
    assert response.status_code == 429
    assert len([k for k in store.values if k.startswith(sign_in_limit.ADDRESS_KEY_PREFIX)]) == 1


@pytest.mark.integration
@pytest.mark.asyncio
async def test_with_the_store_down_sign_in_refuses_before_any_count(real_client, user, store):
    store.fail = True
    response = await _sign_in(real_client, user.username, _PASSWORD)
    assert response.status_code == 503, response.text
    assert response.json()["detail"] == SIGN_IN_COULD_NOT_BE_CHECKED_MESSAGE
    assert _limit_keys(store) == {}


# --- reset codes ------------------------------------------------------------------


async def _reset(client, code):
    return await client.post(
        "/api/v1/auth/reset-password",
        json={
            "reset_token": code,
            "new_password": "A-new-Passw0rd-2653!",
            "new_password_confirm": "A-new-Passw0rd-2653!",
        },
    )


@pytest.mark.integration
@pytest.mark.asyncio
async def test_twenty_wrong_reset_codes_then_refused(real_client, store):
    for _ in range(_CODES):
        response = await _reset(real_client, f"not-a-code-{uuid4().hex}")
        assert response.status_code == 400, response.text
        assert response.json()["detail"] == RESET_CODE_NOT_VALID_LINE
    response = await _reset(real_client, f"not-a-code-{uuid4().hex}")
    assert response.status_code == 429, response.text
    assert response.json()["detail"] == CODE_TRIES_LIMITED_MESSAGE
    assert 0 < int(response.headers["retry-after"]) <= sign_in_limit.CODE_WINDOW_SECONDS


@pytest.mark.integration
@pytest.mark.asyncio
async def test_a_password_the_rules_refuse_is_not_a_code_try(real_client, store):
    response = await real_client.post(
        "/api/v1/auth/reset-password",
        json={"reset_token": "x", "new_password": "a", "new_password_confirm": "b"},
    )
    assert response.status_code == 400
    assert _limit_keys(store) == {}


@pytest.mark.integration
@pytest.mark.asyncio
async def test_with_the_store_down_a_reset_refuses_in_its_own_words(real_client, store):
    store.fail = True
    response = await _reset(real_client, f"not-a-code-{uuid4().hex}")
    assert response.status_code == 503, response.text
    assert response.json()["detail"] == CODE_COULD_NOT_BE_CHECKED_MESSAGE


# --- invite codes -----------------------------------------------------------------


async def _check_invite(client, code):
    return await client.post("/api/v1/setup/check-invite", json={"invite_token": code})


@pytest.mark.integration
@pytest.mark.asyncio
async def test_twenty_wrong_invite_codes_then_refused(real_client, store):
    for _ in range(_CODES):
        response = await _check_invite(real_client, f"not-a-code-{uuid4().hex}")
        assert response.status_code == 200, response.text
        assert response.json()["valid"] is False
    response = await _check_invite(real_client, f"not-a-code-{uuid4().hex}")
    assert response.status_code == 429, response.text
    assert response.json()["detail"] == CODE_TRIES_LIMITED_MESSAGE


@pytest.mark.integration
@pytest.mark.asyncio
async def test_with_the_store_down_the_invite_check_says_its_one_line(real_client, store):
    """CXO: one sentence on the setup page for "the check couldn't run", not two."""
    from web.api.routes.setup import INVITE_CHECK_COULD_NOT_RUN_MESSAGE

    store.fail = True
    response = await _check_invite(real_client, f"not-a-code-{uuid4().hex}")
    assert response.status_code == 503, response.text
    assert response.json()["detail"] == INVITE_CHECK_COULD_NOT_RUN_MESSAGE
    assert response.json()["detail"] != CODE_COULD_NOT_BE_CHECKED_MESSAGE


@pytest.mark.integration
@pytest.mark.asyncio
async def test_a_good_invite_code_is_not_counted(real_client, store, monkeypatch):
    from web.api.routes import setup as setup_routes

    async def _good(session, token):
        return True

    monkeypatch.setattr(setup_routes, "check_invite_token", _good)
    for _ in range(3):
        response = await _check_invite(real_client, "a-good-code")
        assert response.status_code == 200 and response.json()["valid"] is True
    assert _limit_keys(store) == {}


@pytest.mark.integration
@pytest.mark.asyncio
async def test_reset_and_invite_codes_share_the_one_code_count(real_client, store):
    for _ in range(_CODES // 2):
        await _reset(real_client, f"not-a-code-{uuid4().hex}")
        await _check_invite(real_client, f"not-a-code-{uuid4().hex}")
    assert (await _check_invite(real_client, "one-more")).status_code == 429
    assert (await _reset(real_client, "one-more")).status_code == 429
    # and sign-in is a separate count
    assert (await _sign_in(real_client, _made_up_name())).status_code == 401


@pytest.mark.integration
@pytest.mark.asyncio
async def test_a_wrong_invite_code_at_account_creation_is_counted(real_client, user, store):
    name = _made_up_name()
    response = await real_client.post(
        "/api/v1/setup/create-user",
        json={
            "username": name,
            "email": f"{name}@example.com",
            "password": "A-new-Passw0rd-2653!",
            "password_confirm": "A-new-Passw0rd-2653!",
            "invite_token": f"not-a-code-{uuid4().hex}",
        },
    )
    assert response.status_code == 400, response.text
    assert _count(store, sign_in_limit.CODE_KEY_PREFIX) == 1


@pytest.mark.asyncio
async def test_a_direct_caller_without_a_request_is_not_counted(store, monkeypatch):
    from web.api.routes import setup as setup_routes

    async def _bad(session, token):
        return False

    class _Scope:
        async def __aenter__(self):
            return None

        async def __aexit__(self, *exc):
            return False

    monkeypatch.setattr(setup_routes, "check_invite_token", _bad)
    monkeypatch.setattr(
        setup_routes.AsyncSessionFactory, "session_scope_fresh", lambda *a, **k: _Scope()
    )
    reply = await setup_routes.check_invite(setup_routes.InviteCheckRequest(invite_token="x"))
    assert reply.valid is False and _limit_keys(store) == {}
