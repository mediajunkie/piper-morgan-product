"""Issue 2474: owner-first sign-up on a self-hosted copy.

Arch's ruling (mails 01M8GBYFT7, 01M8GCJRT5), HOST's six conditions (01M8GBZRZY) and
CXO's words (01M8GCK22N, 01M8GD98G9).

LAYERS. The setting, the bind check and the refusals are plain functions, tested here
directly; ``main.py``'s use of them runs in a child process, because ``main.py`` parses
arguments when imported. The decision of who is first runs through the real
``create_user`` on a real PostgreSQL scratch database this file creates and drops (the
shared developer database has accounts, so it can never read as a new copy, and nothing
here touches it). The page is a Jinja render of the real template.

NOT COVERED HERE: a browser following the guide on a fresh copy (the issue's last row).
"""

from __future__ import annotations

import asyncio
import os
import subprocess
import sys
import uuid
from contextlib import asynccontextmanager
from pathlib import Path

import pytest
from fastapi import HTTPException
from jinja2 import Environment, FileSystemLoader
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.pool import NullPool

from services.auth import owner_first_signup as ofs
from services.auth.invite_token_service import generate_invite_token
from services.database.connection import Base
from web.api.routes import setup as setup_routes
from web.api.routes.setup import INVITE_CODE_NOT_VALID_LINE, CreateUserRequest, create_user

REPO_ROOT = Path(__file__).resolve().parents[5]
PASSWORD = "A-fine-passw0rd!"


# --------------------------------------------------------------------------- helpers


@pytest.fixture(autouse=True)
def _never_armed_between_tests(monkeypatch):
    """Every test starts unarmed with the setting off, and leaves it that way."""
    monkeypatch.delenv(ofs.SETTING, raising=False)
    monkeypatch.delenv("FLY_APP_NAME", raising=False)
    monkeypatch.delenv("PIPER_ENVIRONMENT", raising=False)
    monkeypatch.setattr(ofs, "_armed_by_main", False)
    yield
    ofs._armed_by_main = False


@pytest.fixture
def armed(monkeypatch):
    """The state ``main.py`` leaves on an owner's own computer: setting on, armed."""
    monkeypatch.setenv(ofs.SETTING, "1")
    monkeypatch.setattr(ofs, "is_hosted_deployment", lambda: False)
    assert ofs.arm("127.0.0.1") is True


def _server_url(database: str) -> str:
    user = os.getenv("POSTGRES_USER", "piper")
    password = os.getenv("POSTGRES_PASSWORD", "dev_changeme_in_production")
    host = os.getenv("POSTGRES_HOST", "localhost")
    port = os.getenv("POSTGRES_PORT", "5433")
    return f"postgresql+asyncpg://{user}:{password}@{host}:{port}/{database}"


@pytest.fixture
async def new_copy(monkeypatch):
    """A new copy's database: every model's table, no rows. Created and dropped here.
    ``create_user`` is pointed at it for the test, one connection per call, as the
    route's own fresh-session scope gives it."""
    name = f"piper_owner_{uuid.uuid4().hex[:12]}"
    admin = create_async_engine(
        _server_url(os.getenv("POSTGRES_DB", "piper_morgan")),
        poolclass=NullPool,
        isolation_level="AUTOCOMMIT",
    )
    try:
        async with admin.connect() as conn:
            await conn.execute(text(f'CREATE DATABASE "{name}"'))
    except Exception as e:
        await admin.dispose()
        pytest.skip(f"this role cannot create a scratch database ({type(e).__name__})")
    engine = create_async_engine(_server_url(name), poolclass=NullPool)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    factory = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)

    @asynccontextmanager
    async def scope():
        async with factory() as session:
            yield session

    monkeypatch.setattr(
        setup_routes.AsyncSessionFactory, "session_scope_fresh", staticmethod(scope)
    )
    monkeypatch.setattr(
        setup_routes.AsyncSessionFactory, "session_scope_no_autocommit", staticmethod(scope)
    )
    try:
        yield factory
    finally:
        await engine.dispose()
        async with admin.connect() as conn:
            await conn.execute(text(f'DROP DATABASE IF EXISTS "{name}" WITH (FORCE)'))
        await admin.dispose()


def _req(token=None, **extra) -> CreateUserRequest:
    name = f"u_{uuid.uuid4().hex[:10]}"
    fields = dict(
        username=name,
        email=f"{name}@test.invalid",
        password=PASSWORD,
        password_confirm=PASSWORD,
    )
    if token is not None:
        fields["invite_token"] = token
    fields.update(extra)
    return CreateUserRequest(**fields)


async def _scalar(factory, sql: str):
    async with factory() as session:
        return (await session.execute(text(sql))).scalar()


async def _mint(factory) -> str:
    token = generate_invite_token()
    async with factory() as session:
        await session.execute(text("INSERT INTO invite_tokens (token) VALUES (:t)"), {"t": token})
        await session.commit()
    return token


# --------------------------------------------------------- the setting and the bind


@pytest.mark.parametrize("value,on", [("1", True), (" 1 ", True), ("", False), ("0", False)])
def test_the_setting_is_on_only_when_it_is_one(monkeypatch, value, on):
    monkeypatch.setenv(ofs.SETTING, value)
    assert ofs.requested() is on


@pytest.mark.parametrize("value", ["true", "yes", "on", "2"])
def test_any_other_value_is_off(monkeypatch, value):
    monkeypatch.setenv(ofs.SETTING, value)
    assert ofs.requested() is False


@pytest.mark.parametrize(
    "host", ["127.0.0.1", "127.0.0.2", "::1", "[::1]", "localhost", "LOCALHOST"]
)
def test_loopback_addresses(host):
    assert ofs.is_loopback_bind(host) is True


@pytest.mark.parametrize(
    "host", ["0.0.0.0", "::", "", None, "192.168.1.20", "10.0.0.5", "example.test", "my-laptop"]
)
def test_everything_else_is_beyond_this_computer(host):
    assert ofs.is_loopback_bind(host) is False


# ------------------------------------------------------------------ startup refusals


@pytest.mark.parametrize("host", ["127.0.0.1", "0.0.0.0", ""])
def test_setting_off_never_refuses_and_never_arms(monkeypatch, host):
    monkeypatch.setenv("PIPER_ENVIRONMENT", "production")
    assert ofs.startup_refusal(host) is None
    assert ofs.arm(host) is False
    assert ofs.armed() is False


def test_refused_on_fly(monkeypatch):
    monkeypatch.setenv(ofs.SETTING, "1")
    monkeypatch.setenv("FLY_APP_NAME", "some-app")
    assert ofs.startup_refusal("127.0.0.1") == ofs.REFUSED_HOSTED_LINE


def test_refused_on_a_declared_production_environment(monkeypatch):
    monkeypatch.setenv(ofs.SETTING, "1")
    monkeypatch.setenv("PIPER_ENVIRONMENT", "Production")
    assert ofs.startup_refusal("127.0.0.1") == ofs.REFUSED_HOSTED_LINE


def test_refused_in_docker(monkeypatch):
    import services.infrastructure.deployment as deployment

    real_exists = os.path.exists
    monkeypatch.setenv(ofs.SETTING, "1")
    monkeypatch.setattr(
        deployment.os.path, "exists", lambda p: p == "/.dockerenv" or real_exists(p)
    )
    assert ofs.startup_refusal("127.0.0.1") == ofs.REFUSED_HOSTED_LINE


def test_refused_when_listening_beyond_this_computer(monkeypatch):
    monkeypatch.setenv(ofs.SETTING, "1")
    monkeypatch.setattr(ofs, "is_hosted_deployment", lambda: False)
    assert ofs.startup_refusal("0.0.0.0") == ofs.REFUSED_NOT_LOOPBACK_LINE
    assert ofs.arm("0.0.0.0") is False
    assert ofs.armed() is False


def test_a_loopback_bind_starts_and_arms(monkeypatch):
    monkeypatch.setenv(ofs.SETTING, "1")
    monkeypatch.setattr(ofs, "is_hosted_deployment", lambda: False)
    assert ofs.startup_refusal("127.0.0.1") is None
    assert ofs.arm("127.0.0.1") is True
    assert ofs.armed() is True


def test_an_armed_process_goes_inert_when_a_hosted_signal_appears(monkeypatch, armed):
    monkeypatch.setattr(ofs, "is_hosted_deployment", lambda: True)
    assert ofs.armed() is False


def test_an_armed_process_goes_inert_when_the_setting_is_removed(monkeypatch, armed):
    monkeypatch.delenv(ofs.SETTING)
    assert ofs.armed() is False


def test_both_refusals_name_the_setting_and_each_line_is_cxos():
    assert ofs.SETTING in ofs.REFUSED_HOSTED_LINE
    assert ofs.SETTING in ofs.REFUSED_NOT_LOOPBACK_LINE
    assert ofs.REFUSED_HOSTED_LINE == (
        "Piper is not starting: PIPER_OWNER_FIRST_SIGNUP is set, and this looks like a "
        "hosted deployment. Hosted copies need an invite code for every account. Remove "
        "the setting and start again."
    )
    assert ofs.REFUSED_NOT_LOOPBACK_LINE == (
        "Piper is not starting: PIPER_OWNER_FIRST_SIGNUP is set, but Piper is set to "
        "listen beyond this computer. Owner setup only runs when Piper listens on this "
        "computer alone. Remove the setting, or set Piper to listen on this computer "
        "only, and start again."
    )
    assert ofs.STARTUP_OPEN_LINE == (
        "Owner setup is on: the first account created on this copy becomes its owner and "
        "admin, and needs no invite code. Anyone using this computer can create that "
        "account first, so create yours now, then remove PIPER_OWNER_FIRST_SIGNUP from "
        "your .env and restart."
    )
    assert ofs.STARTUP_ALREADY_SET_UP_LINE == (
        "PIPER_OWNER_FIRST_SIGNUP is set, but this copy has already been set up, so it "
        "does nothing. Remove it from your .env."
    )
    assert ofs.SET_BUT_NOT_ONE_LINE == (
        "PIPER_OWNER_FIRST_SIGNUP is set, but not to 1, so owner setup is off and sign-up "
        "will ask for an invite code. To turn owner setup on, set it to exactly 1 and "
        "restart. Otherwise remove it."
    )
    assert ofs.SIGNUP_PAGE_LINE == (
        "This is a new copy of Piper, so the first account needs no invite code. It "
        "becomes the owner and admin."
    )


_MAIN_CHILD = """
import sys
sys.argv = ["main.py", "--no-browser"]
import main
main.refuse_unsafe_owner_first_signup(main.PIPER_HOST)
from services.auth import owner_first_signup
print("STARTED armed=%s" % owner_first_signup.armed())
"""


def _run_main(extra_env: dict) -> subprocess.CompletedProcess:
    env = {
        k: v
        for k, v in os.environ.items()
        if k not in {"FLY_APP_NAME", "PIPER_ENVIRONMENT", "PIPER_HOST", "PIPER_OWNER_FIRST_SIGNUP"}
    }
    env.update(extra_env)
    return subprocess.run(
        [sys.executable, "-c", _MAIN_CHILD],
        cwd=str(REPO_ROOT),
        env=env,
        capture_output=True,
        text=True,
        timeout=120,
    )


@pytest.mark.skipif(os.path.exists("/.dockerenv"), reason="the child would read as hosted")
class TestMainPy:
    def test_main_refuses_a_hosted_signal_with_the_named_line(self):
        out = _run_main({ofs.SETTING: "1", "PIPER_ENVIRONMENT": "production"})
        assert out.returncode == 1
        assert ofs.REFUSED_HOSTED_LINE in out.stderr
        assert "STARTED" not in out.stdout

    def test_main_refuses_to_listen_beyond_this_computer(self):
        out = _run_main({ofs.SETTING: "1", "PIPER_HOST": "0.0.0.0"})
        assert out.returncode == 1
        assert ofs.REFUSED_NOT_LOOPBACK_LINE in out.stderr
        assert "STARTED" not in out.stdout

    def test_main_starts_on_its_default_bind_and_arms(self):
        out = _run_main({ofs.SETTING: "1"})
        assert out.returncode == 0, out.stderr
        assert "STARTED armed=True" in out.stdout

    def test_main_with_the_setting_off_is_unchanged_and_unarmed(self):
        out = _run_main({"PIPER_HOST": "0.0.0.0", "PIPER_ENVIRONMENT": "production"})
        assert out.returncode == 0, out.stderr
        assert "STARTED armed=False" in out.stdout

    @pytest.mark.parametrize("value", ["true", "yes", "0"])
    def test_main_says_so_when_the_setting_is_not_one_and_starts_unarmed(self, value):
        """Arch's condition A: never ignored silently."""
        out = _run_main({ofs.SETTING: value})
        assert out.returncode == 0, out.stderr
        assert ofs.SET_BUT_NOT_ONE_LINE in out.stdout
        assert "STARTED armed=False" in out.stdout
        assert value == "0" or value not in out.stdout.replace("STARTED", "")

    def test_main_with_the_setting_on_or_absent_does_not_print_that_line(self):
        assert ofs.SET_BUT_NOT_ONE_LINE not in _run_main({ofs.SETTING: "1"}).stdout
        assert ofs.SET_BUT_NOT_ONE_LINE not in _run_main({}).stdout

    def test_main_calls_the_refusal_before_any_service_starts(self):
        source = (REPO_ROOT / "main.py").read_text()
        body = source[source.index("async def main():") :]
        assert body.index("refuse_unsafe_owner_first_signup(PIPER_HOST)") < body.index(
            "ServiceContainer()"
        )
        assert "host=PIPER_HOST" in body  # the address checked is the address bound


# ------------------------------------------------- the first account, on a new copy


@pytest.mark.asyncio
async def test_first_account_needs_no_code_and_is_the_admin(new_copy, armed):
    resp = await create_user(_req())

    assert resp.success is True
    assert await _scalar(new_copy, "SELECT count(*) FROM users") == 1
    assert await _scalar(new_copy, "SELECT is_admin FROM users") is True
    assert str(await _scalar(new_copy, "SELECT first_user_id FROM owner_setup_marker")) == (
        resp.user_id
    )


@pytest.mark.asyncio
async def test_the_audit_row_names_the_account_and_no_secret(new_copy, armed):
    resp = await create_user(_req())

    async with new_copy() as session:
        row = (
            await session.execute(
                text(
                    "SELECT user_id::text, action, status, message, details::text "
                    "FROM audit_logs"
                )
            )
        ).one()
    assert row[0] == resp.user_id
    assert row[1] == ofs.AUDIT_ACTION == "owner_first_account_created"
    assert row[2] == "success"
    assert PASSWORD not in row[3]
    assert row[4] in (None, "null")


@pytest.mark.asyncio
async def test_the_second_account_without_a_code_is_refused_with_cxos_line(new_copy, armed):
    """CXO, mail 01M8KZJMQD: the form that sent no code had no invite field."""
    await create_user(_req())

    for empty in (None, "", "   "):
        with pytest.raises(HTTPException) as refused:
            await create_user(_req(empty))
        assert refused.value.status_code == 400
        assert (
            refused.value.detail
            == ofs.ALREADY_HAS_AN_ACCOUNT_LINE
            == (
                "This copy already has an account, so sign-up now needs an invite code. "
                "Reload this page to enter one."
            )
        )
    assert await _scalar(new_copy, "SELECT count(*) FROM users") == 1


@pytest.mark.asyncio
async def test_a_wrong_code_keeps_todays_line_even_in_owner_setup(new_copy, armed):
    await create_user(_req())

    with pytest.raises(HTTPException) as refused:
        await create_user(_req("NOTAREALTOKEN0000000000"))

    assert refused.value.detail == INVITE_CODE_NOT_VALID_LINE


@pytest.mark.asyncio
async def test_the_second_account_with_a_code_is_an_ordinary_account(new_copy, armed):
    await create_user(_req())
    token = await _mint(new_copy)

    resp = await create_user(_req(token))

    assert resp.success is True
    assert await _scalar(new_copy, "SELECT count(*) FROM users WHERE is_admin") == 1
    assert await _scalar(new_copy, "SELECT count(*) FROM users") == 2
    assert await _scalar(new_copy, "SELECT count(*) FROM owner_setup_marker") == 1


@pytest.mark.asyncio
async def test_two_concurrent_first_sign_ups_make_exactly_one_account(new_copy, armed):
    """HOST 1: real PostgreSQL, two connections at once. Repeated, so a lucky order
    cannot pass it."""
    for _ in range(5):
        results = await asyncio.gather(
            *(create_user(_req()) for _ in range(4)), return_exceptions=True
        )
        won = [r for r in results if not isinstance(r, Exception)]
        lost = [r for r in results if isinstance(r, Exception)]
        assert len(won) == 1, results
        assert len(lost) == 3
        assert all(
            isinstance(e, HTTPException) and e.detail == ofs.ALREADY_HAS_AN_ACCOUNT_LINE
            for e in lost
        )
        assert await _scalar(new_copy, "SELECT count(*) FROM users") == 1
        assert await _scalar(new_copy, "SELECT count(*) FROM users WHERE is_admin") == 1
        assert await _scalar(new_copy, "SELECT count(*) FROM owner_setup_marker") == 1
        # A new copy again for the next round (this test alone may clear the marker).
        async with new_copy() as session:
            await session.execute(text("DELETE FROM users"))
            await session.execute(text("DELETE FROM owner_setup_marker"))
            await session.commit()


@pytest.mark.asyncio
async def test_an_owner_sign_up_racing_a_coded_sign_up_never_makes_two_first_accounts(
    new_copy, armed
):
    """One account arrives with a valid code while another claims the owner route.
    Either order is allowed; what is not is an owner created beside an account it did
    not see. So: at most one admin, and if both exist the marker names the admin."""
    token = await _mint(new_copy)
    results = await asyncio.gather(
        create_user(_req(token)), create_user(_req()), return_exceptions=True
    )
    users = await _scalar(new_copy, "SELECT count(*) FROM users")
    admins = await _scalar(new_copy, "SELECT count(*) FROM users WHERE is_admin")
    assert admins <= 1
    assert users == len([r for r in results if not isinstance(r, Exception)])
    if admins == 1:
        marker = await _scalar(new_copy, "SELECT first_user_id::text FROM owner_setup_marker")
        assert marker == await _scalar(new_copy, "SELECT id::text FROM users WHERE is_admin")


@pytest.mark.asyncio
async def test_deleting_every_account_does_not_open_it_again(new_copy, armed):
    """Arch, no re-arm: the marker outlives the accounts."""
    await create_user(_req())
    async with new_copy() as session:
        await session.execute(text("DELETE FROM users"))
        await session.commit()
    assert await _scalar(new_copy, "SELECT count(*) FROM users") == 0
    assert await _scalar(new_copy, "SELECT count(*) FROM owner_setup_marker") == 1

    with pytest.raises(HTTPException) as refused:
        await create_user(_req())

    assert refused.value.detail == ofs.ALREADY_HAS_AN_ACCOUNT_LINE
    assert await _scalar(new_copy, "SELECT count(*) FROM users") == 0
    async with new_copy() as session:
        assert await ofs.is_open(session) is False
        assert await ofs.startup_line(session) == ofs.STARTUP_ALREADY_SET_UP_LINE


def test_erase_keeps_the_marker_row_and_only_unlinks_the_account():
    sys.path.insert(0, str(REPO_ROOT / "scripts"))
    import erase_user

    step = next(s for s in erase_user.PLAN if s.table == "owner_setup_marker")
    assert step.action == "detach"
    assert step.detach_column == "first_user_id"
    assert "owner_setup_marker" not in erase_user.ALLOW_LIST
    tables = erase_user.plan_tables()
    assert tables.index("owner_setup_marker") < tables.index("users")


# ------------------------------------------------------------ inert everywhere else


@pytest.mark.asyncio
async def test_a_new_copy_with_the_setting_off_still_needs_a_code(new_copy):
    with pytest.raises(HTTPException) as refused:
        await create_user(_req())

    assert refused.value.detail == INVITE_CODE_NOT_VALID_LINE
    assert await _scalar(new_copy, "SELECT count(*) FROM users") == 0
    assert await _scalar(new_copy, "SELECT count(*) FROM owner_setup_marker") == 0


@pytest.mark.asyncio
async def test_the_setting_alone_does_nothing_in_a_process_main_did_not_arm(new_copy, monkeypatch):
    """A server started any other way than ``main.py`` (which is where the hosted and
    loopback refusals live) never takes the owner route."""
    monkeypatch.setenv(ofs.SETTING, "1")
    monkeypatch.setattr(ofs, "is_hosted_deployment", lambda: False)

    with pytest.raises(HTTPException):
        await create_user(_req())

    assert await _scalar(new_copy, "SELECT count(*) FROM users") == 0


@pytest.mark.asyncio
async def test_a_hosted_signal_closes_it_even_in_an_armed_process(new_copy, armed, monkeypatch):
    monkeypatch.setattr(ofs, "is_hosted_deployment", lambda: True)

    with pytest.raises(HTTPException):
        await create_user(_req())

    assert await _scalar(new_copy, "SELECT count(*) FROM users") == 0


@pytest.mark.asyncio
async def test_with_the_setting_off_a_coded_sign_up_is_as_today(new_copy):
    token = await _mint(new_copy)

    resp = await create_user(_req(token))

    assert resp.success is True
    assert await _scalar(new_copy, "SELECT is_admin FROM users") is False
    assert await _scalar(new_copy, "SELECT count(*) FROM owner_setup_marker") == 0
    assert await _scalar(new_copy, "SELECT count(*) FROM audit_logs") == 0


@pytest.mark.asyncio
async def test_no_request_field_reaches_admin(new_copy, armed):
    """HOST 4: admin is written from the claim and nothing a request carries."""
    await create_user(_req())  # the owner
    token = await _mint(new_copy)

    resp = await create_user(
        _req(token, is_admin=True, role="admin", owner_first=True, is_owner=True)
    )

    assert resp.success is True
    assert await _scalar(new_copy, "SELECT count(*) FROM users WHERE is_admin") == 1
    assert (
        await _scalar(new_copy, f"SELECT is_admin FROM users WHERE id::text = '{resp.user_id}'")
        is False
    )
    assert "is_admin" not in CreateUserRequest.model_fields
    source = (REPO_ROOT / "web/api/routes/setup.py").read_text()
    assert source.count("is_admin = True") == 1  # the one branch, under ``if is_owner``


@pytest.mark.asyncio
async def test_only_the_invite_consume_is_skipped_for_the_owner(new_copy, armed):
    """HOST 5: the password rules still run for the first account."""
    weak = _req(password="short", password_confirm="short")
    with pytest.raises(HTTPException) as refused:
        await create_user(weak)
    assert refused.value.status_code == 400
    assert await _scalar(new_copy, "SELECT count(*) FROM users") == 0
    assert await _scalar(new_copy, "SELECT count(*) FROM owner_setup_marker") == 0

    mismatch = _req(password_confirm=PASSWORD + "x")
    with pytest.raises(HTTPException):
        await create_user(mismatch)
    assert await _scalar(new_copy, "SELECT count(*) FROM owner_setup_marker") == 0


# ---------------------------------------------------- the predicate and the two lines


@pytest.mark.asyncio
async def test_the_predicate_and_the_startup_line_follow_the_copy(new_copy, armed):
    async with new_copy() as session:
        assert await ofs.is_open(session) is True
        assert await ofs.startup_line(session) == ofs.STARTUP_OPEN_LINE
    assert await setup_routes.owner_first_signup_is_open() is True

    await create_user(_req())

    async with new_copy() as session:
        assert await ofs.is_open(session) is False
        assert await ofs.startup_line(session) == ofs.STARTUP_ALREADY_SET_UP_LINE
    assert await setup_routes.owner_first_signup_is_open() is False


@pytest.mark.asyncio
async def test_unarmed_there_is_no_line_and_the_page_read_touches_no_database(monkeypatch):
    def boom():
        raise AssertionError("an unarmed process must not open a session for this")

    monkeypatch.setattr(setup_routes.AsyncSessionFactory, "session_scope_fresh", boom)
    monkeypatch.setattr(setup_routes.AsyncSessionFactory, "session_scope_no_autocommit", boom)
    assert await setup_routes.owner_first_signup_is_open() is False
    assert await ofs.startup_line(None) is None  # type: ignore[arg-type]
    assert await ofs.claim(None, uuid.uuid4()) is False  # type: ignore[arg-type]


# ----------------------------------------------------------------------- the page


def _render(**context) -> str:
    env = Environment(loader=FileSystemLoader(str(REPO_ROOT / "templates")))
    return env.get_template("setup.html").render(
        asset_v="t", owner_first_line=ofs.SIGNUP_PAGE_LINE, **context
    )


def test_page_in_owner_setup_shows_the_line_and_no_invite_field():
    html = _render(hosted=False, owner_first_open=True)
    assert ofs.SIGNUP_PAGE_LINE in html
    assert '<label for="invite-token">' not in html
    assert 'placeholder="Your invite code"' not in html
    assert 'id="invite-token"' in html and 'data-owner-first="true"' in html


@pytest.mark.parametrize(
    "context", [{"hosted": False}, {"hosted": False, "owner_first_open": False}]
)
def test_page_otherwise_asks_for_a_code(context):
    """Issue 2879 moved the field: the code is asked on the first screen."""
    html = _render(**context)
    assert ofs.SIGNUP_PAGE_LINE not in html
    assert '<label for="invite-token-first">' in html
    assert "data-owner-first" not in html


def test_a_hosted_page_never_shows_the_line_whatever_it_is_told():
    html = _render(hosted=True, owner_first_open=True)
    assert ofs.SIGNUP_PAGE_LINE not in html
    assert 'id="invite-token-first"' in html


def test_the_page_script_skips_the_empty_code_check_only_for_the_owner_form():
    js = (REPO_ROOT / "web/static/js/setup.js").read_text()
    assert "inviteField.dataset.ownerFirst === 'true'" in js
    assert "if (!inviteToken && !ownerFirst)" in js
