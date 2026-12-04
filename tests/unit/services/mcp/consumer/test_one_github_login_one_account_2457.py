"""Issue 2457: two Piper accounts could bind one GitHub login, and a Disconnect on
either revoked the whole grant at GitHub, silently ending the other's.

Arch's mechanism (2026-11-27; rulings 2026-12-03, mail 01M8ZGYJ3X): GitHub's numeric
user id is stored on the binding at connect (``connector_bindings.external_account_id``);
a second binding of the same id is refused in code at the one write
(``persist_github_connection``); the refusal revokes only the token just issued, with
the token-level call, and stores nothing. HOST's custody conditions (mails 01M8ERPTPW,
01M8ZGY8Z6): never the grant-level revoke; the first account's stored grant unchanged;
neither token stored, logged or put in the redirect. CXO's words on the page.

Layer: unit. The database is an in-memory SQLite table; GitHub is a fake session; no
network call is made. Not a served connect.
"""

from __future__ import annotations

import inspect
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
import pytest_asyncio

aiosqlite = pytest.importorskip("aiosqlite")

from sqlalchemy.ext.asyncio import (  # noqa: E402
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

from services.connectors.binding_repository import ConnectorBindingRepository  # noqa: E402
from services.database.models import ConnectorBinding  # noqa: E402
from services.mcp.consumer import github_oauth_handler as goh  # noqa: E402
from services.mcp.consumer.github_oauth_handler import (  # noqa: E402
    GITHUB_LOGIN_HELD_ERROR_CODE,
    GITHUB_LOGIN_HELD_LINE,
    GitHubLoginHeldByAnotherAccount,
    GitHubOAuthHandler,
    github_user_id_from,
    persist_github_connection,
)

ROOT = Path(__file__).resolve().parents[5]
FIRST = "11111111-2457-4000-8000-000000000001"
SECOND = "22222222-2457-4000-8000-000000000002"
GH_ID = "4242424"


@pytest_asyncio.fixture
async def maker():
    engine = create_async_engine("sqlite+aiosqlite:///:memory:")
    async with engine.begin() as conn:
        await conn.run_sync(lambda c: ConnectorBinding.__table__.create(c, checkfirst=True))
    yield async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
    await engine.dispose()


class _Grants:
    """A grant store that keeps bytes per owner, so a test can show a stored grant is
    byte-for-byte unchanged. ``unreadable`` owners raise on read, as a damaged row does."""

    def __init__(self):
        self.rows: dict = {}
        self.unreadable: set = set()
        self.writes: list = []

    async def store(self, session, user_id, connector, token):
        self.rows[str(user_id)] = token
        self.writes.append(str(user_id))

    async def store_app_grant(self, session, user_id, connector, grant):
        self.rows[str(user_id)] = grant.encode()
        self.writes.append(str(user_id))

    async def get_encrypted_strict(self, session, user_id, connector):
        if str(user_id) in self.unreadable:
            raise RuntimeError("row cannot be read")
        return self.rows.get(str(user_id))


async def _connect(maker, grants, owner, github_user_id, token="tok"):
    async with maker() as s:
        await persist_github_connection(
            s, owner, token, grant_store=grants, github_user_id=github_user_id
        )
        await s.commit()


async def _binding(maker, owner):
    async with maker() as s:
        return await ConnectorBindingRepository(s).get(owner, "github")


# ── the id itself ────────────────────────────────────────────────────────────


@pytest.mark.parametrize(
    "value,expected",
    [
        (4242424, "4242424"),
        ("4242424", "4242424"),
        ("0004242424", "4242424"),
        (0, None),
        (-5, None),
        (True, None),
        (1.5, None),
        ("abc", None),
        ("", None),
        (None, None),
        ({"id": 1}, None),
    ],
)
def test_only_a_positive_whole_number_is_a_github_user_id(value, expected):
    assert github_user_id_from(value) == expected


# ── the binding column and its lifecycle ─────────────────────────────────────


@pytest.mark.asyncio
class TestTheBindingCarriesTheOutsideAccount:
    async def test_a_connect_stores_the_id_and_a_reconnect_replaces_it(self, maker):
        grants = _Grants()
        await _connect(maker, grants, FIRST, GH_ID)
        assert (await _binding(maker, FIRST)).external_account_id == GH_ID
        await _connect(maker, grants, FIRST, "777")
        assert (await _binding(maker, FIRST)).external_account_id == "777"

    async def test_a_reconnect_whose_id_could_not_be_read_keeps_no_old_id(self, maker):
        grants = _Grants()
        await _connect(maker, grants, FIRST, GH_ID)
        await _connect(maker, grants, FIRST, None)
        assert (await _binding(maker, FIRST)).external_account_id is None

    @pytest.mark.parametrize("via", ["set_status", "upsert"])
    async def test_going_unbound_clears_it_in_the_same_write(self, maker, via):
        grants = _Grants()
        await _connect(maker, grants, FIRST, GH_ID)
        async with maker() as s:
            repo = ConnectorBindingRepository(s)
            if via == "set_status":
                await repo.set_status(FIRST, "github", "unbound")
            else:
                await repo.upsert(FIRST, "github", status="unbound")
            await s.commit()
        row = await _binding(maker, FIRST)
        assert row.status == "unbound" and row.external_account_id is None

    async def test_going_stale_keeps_it(self, maker):
        grants = _Grants()
        await _connect(maker, grants, FIRST, GH_ID)
        async with maker() as s:
            await ConnectorBindingRepository(s).set_status(
                FIRST, "github", "stale", reason="refresh_rejected"
            )
            await s.commit()
        row = await _binding(maker, FIRST)
        assert row.status == "stale" and row.external_account_id == GH_ID

    async def test_who_else_holds_an_id(self, maker):
        grants = _Grants()
        await _connect(maker, grants, FIRST, GH_ID)
        async with maker() as s:
            repo = ConnectorBindingRepository(s)
            held = await repo.other_owners_holding("github", GH_ID, excluding_owner=SECOND)
            assert [str(o) for o in held] == [FIRST]
            # The same owner is never a holder against themselves.
            assert await repo.other_owners_holding("github", GH_ID, excluding_owner=FIRST) == []
            # Unknown never matches.
            for unknown in (None, "", "   "):
                assert (
                    await repo.other_owners_holding("github", unknown, excluding_owner=SECOND) == []
                )
            # Another connector's binding is not a GitHub holder.
            assert await repo.other_owners_holding("slack", GH_ID, excluding_owner=SECOND) == []
            await repo.set_status(FIRST, "github", "stale", reason="refresh_rejected")
            held = await repo.other_owners_holding("github", GH_ID, excluding_owner=SECOND)
            assert [str(o) for o in held] == [FIRST]  # STALE still holds
            await repo.set_status(FIRST, "github", "unbound")
            assert await repo.other_owners_holding("github", GH_ID, excluding_owner=SECOND) == []

    def test_the_column_is_indexed_and_not_unique(self):
        column = ConnectorBinding.__table__.c.external_account_id
        assert column.nullable is True and column.index is True and not column.unique
        for constraint in ConnectorBinding.__table__.constraints:
            assert "external_account_id" not in [c.name for c in getattr(constraint, "columns", [])]


# ── the one write: refuse a second binding of the same login ─────────────────


@pytest.mark.asyncio
class TestTheOneWriteRefusesASecondBinding:
    @pytest.mark.parametrize("first_status", ["bound", "stale"])
    async def test_a_second_account_on_the_same_login_is_refused_and_nothing_is_stored(
        self, maker, first_status
    ):
        grants = _Grants()
        await _connect(maker, grants, FIRST, GH_ID, token="first-token")
        if first_status == "stale":
            async with maker() as s:
                await ConnectorBindingRepository(s).set_status(
                    FIRST, "github", "stale", reason="refresh_rejected"
                )
                await s.commit()
        before = (dict(grants.rows), list(grants.writes))
        first_before = await _binding(maker, FIRST)

        with pytest.raises(GitHubLoginHeldByAnotherAccount):
            await _connect(maker, grants, SECOND, GH_ID, token="second-token")

        # HOST's test: the first account's stored grant is byte-for-byte unchanged,
        # and nothing at all was written for the second.
        assert (grants.rows, grants.writes) == before
        assert SECOND not in grants.rows
        assert await _binding(maker, SECOND) is None
        first_after = await _binding(maker, FIRST)
        assert (first_after.status, first_after.external_account_id) == (
            first_before.status,
            first_before.external_account_id,
        )

    async def test_the_refusal_carries_no_account_login_or_id(self, maker):
        grants = _Grants()
        await _connect(maker, grants, FIRST, GH_ID)
        with pytest.raises(GitHubLoginHeldByAnotherAccount) as caught:
            await _connect(maker, grants, SECOND, GH_ID)
        assert caught.value.args == ()
        assert GH_ID not in repr(caught.value) and FIRST not in repr(caught.value)

    async def test_the_same_owner_reconnecting_their_own_login_is_never_refused(self, maker):
        grants = _Grants()
        await _connect(maker, grants, FIRST, GH_ID, token="a")
        await _connect(maker, grants, FIRST, GH_ID, token="b")
        assert grants.rows[FIRST] == "b"

    async def test_a_different_login_connects(self, maker):
        grants = _Grants()
        await _connect(maker, grants, FIRST, GH_ID)
        await _connect(maker, grants, SECOND, "9999")
        assert (await _binding(maker, SECOND)).external_account_id == "9999"

    @pytest.mark.parametrize("unknown", [None, "abc", 0, True, ""])
    async def test_an_unknown_id_never_blocks_and_is_never_stored(self, maker, unknown):
        grants = _Grants()
        await _connect(maker, grants, FIRST, GH_ID)
        await _connect(maker, grants, SECOND, unknown)
        row = await _binding(maker, SECOND)
        assert row.status == "bound" and row.external_account_id is None

    async def test_a_holder_with_no_stored_id_never_blocks(self, maker):
        """Every grant stored before this change has no id: unknown, never a blocker."""
        grants = _Grants()
        await _connect(maker, grants, FIRST, None)
        await _connect(maker, grants, SECOND, GH_ID)
        assert (await _binding(maker, SECOND)).status == "bound"

    async def test_after_the_first_disconnects_the_login_is_free(self, maker):
        """CXO's first way out: "Disconnect it there first"."""
        grants = _Grants()
        await _connect(maker, grants, FIRST, GH_ID)
        async with maker() as s:
            await ConnectorBindingRepository(s).set_status(FIRST, "github", "unbound")
            await s.commit()
        grants.rows.pop(FIRST)
        await _connect(maker, grants, SECOND, GH_ID)
        assert (await _binding(maker, SECOND)).external_account_id == GH_ID

    async def test_a_holder_whose_grant_is_gone_does_not_block(self, maker):
        """ "With a grant still stored" (Arch): a binding whose token was deleted (the
        cutover does that) cannot be broken by, or break, anything at GitHub."""
        grants = _Grants()
        await _connect(maker, grants, FIRST, GH_ID)
        grants.rows.pop(FIRST)
        await _connect(maker, grants, SECOND, GH_ID)
        assert (await _binding(maker, SECOND)).status == "bound"

    async def test_a_holder_whose_grant_cannot_be_read_still_blocks(self, maker):
        grants = _Grants()
        await _connect(maker, grants, FIRST, GH_ID)
        grants.unreadable.add(FIRST)
        with pytest.raises(GitHubLoginHeldByAnotherAccount):
            await _connect(maker, grants, SECOND, GH_ID)
        assert await _binding(maker, SECOND) is None

    def test_the_check_runs_before_anything_is_stored(self):
        src = inspect.getsource(persist_github_connection)
        check = src.index("other_owners_holding(")
        assert check < src.index("store.store_app_grant(")
        assert check < src.index("await store.store(")
        assert check < src.index("await bindings.upsert(")
        # Decided from stored facts in code: no model client anywhere in the write.
        for forbidden in ("llm", "classify_intent", "route("):
            assert forbidden not in src


# ── the two GitHub calls: the identity read and the token-level revoke ──────


class _Resp:
    def __init__(self, status, body=None):
        self.status, self._body = status, body

    async def __aenter__(self):
        return self

    async def __aexit__(self, *a):
        return False

    async def json(self):
        return self._body


class _Session:
    def __init__(self, seen, *, delete_status=204, user=(200, None)):
        self._seen, self._delete_status, self._user = seen, delete_status, user

    async def __aenter__(self):
        return self

    async def __aexit__(self, *a):
        return False

    def delete(self, url, auth=None, headers=None, json=None):
        self._seen.setdefault("deletes", []).append({"url": url, "auth": auth, "json": json})
        return _Resp(self._delete_status)

    def get(self, url, headers=None):
        self._seen.setdefault("gets", []).append(url)
        return _Resp(*self._user)


def _handler(with_credentials=True):
    h = GitHubOAuthHandler.__new__(GitHubOAuthHandler)
    h.client_id, h.client_secret = ("Iv1.client", "app-secret") if with_credentials else ("", "")
    return h


@pytest.mark.asyncio
class TestTheTokenLevelRevoke:
    @pytest.mark.parametrize("status,ok", [(204, True), (422, False), (404, False), (500, False)])
    async def test_it_deletes_one_token_with_the_apps_basic_auth(self, status, ok):
        seen: dict = {}
        with patch("aiohttp.ClientSession", lambda: _Session(seen, delete_status=status)):
            assert await _handler().revoke_token("just-issued") is ok
        (call,) = seen["deletes"]
        assert call["url"] == "https://api.github.com/applications/Iv1.client/token"
        assert call["auth"].login == "Iv1.client" and call["auth"].password == "app-secret"
        assert call["json"] == {"access_token": "just-issued"}
        # One call. No confirming read, and never the grant-level delete.
        assert "gets" not in seen
        assert not call["url"].endswith("/grant")

    async def test_with_no_app_credentials_it_makes_no_call(self):
        with patch("aiohttp.ClientSession", side_effect=AssertionError("no call")):
            assert await _handler(with_credentials=False).revoke_token("t") is False
            assert await _handler().revoke_token("") is False

    async def test_a_network_failure_is_false_and_never_raises(self):
        def boom():
            raise OSError("network down")

        with patch("aiohttp.ClientSession", boom):
            assert await _handler().revoke_token("t") is False

    def test_the_two_revokes_are_different_urls(self):
        assert GitHubOAuthHandler.REVOKE_TOKEN_URL_TEMPLATE.endswith(
            "/applications/{client_id}/token"
        )
        assert GitHubOAuthHandler.REVOKE_URL_TEMPLATE.endswith("/applications/{client_id}/grant")
        src = inspect.getsource(GitHubOAuthHandler.revoke_token)
        assert "REVOKE_URL_TEMPLATE" not in src.replace("REVOKE_TOKEN_URL_TEMPLATE", "")


@pytest.mark.asyncio
class TestTheIdentityRead:
    async def test_one_read_gives_the_login_and_the_numeric_id(self):
        seen: dict = {}
        user = (200, {"login": "octo", "id": 4242424})
        with patch("aiohttp.ClientSession", lambda: _Session(seen, user=user)):
            assert await _handler()._get_identity("t") == ("octo", "4242424")
        assert seen["gets"] == ["https://api.github.com/user"]

    @pytest.mark.parametrize(
        "user",
        [(401, None), (200, {"login": "octo"}), (200, {"login": "octo", "id": "x"}), (200, [])],
    )
    async def test_an_unreadable_id_is_none(self, user):
        with patch("aiohttp.ClientSession", lambda: _Session({}, user=user)):
            assert (await _handler()._get_identity("t"))[1] is None

    async def test_a_failed_read_is_unknown_and_never_raises(self):
        def boom():
            raise OSError("network down")

        with patch("aiohttp.ClientSession", boom):
            assert await _handler()._get_identity("t") == ("unknown", None)


# ── the callback: what a refused connect does and says ───────────────────────

ACCESS = "ghu_ACCESS_just_issued_SECRET"
REFRESH = "ghr_REFRESH_just_issued_SECRET"


@pytest.mark.asyncio
class TestTheCallbackRefuses:
    async def _refused(self, monkeypatch, revoke_result=True):
        from structlog.testing import capture_logs

        from web.api.routes import settings_integrations as si

        monkeypatch.setenv("GITHUB_APP_CLIENT_ID", "Iv1.client")
        monkeypatch.setenv("GITHUB_APP_CLIENT_SECRET", "app-secret")
        tokens = SimpleNamespace(
            access_token=ACCESS, refresh_token=REFRESH, as_app_grant=lambda: MagicMock()
        )
        callback = AsyncMock(
            return_value={
                "tokens": tokens,
                "user_id": SECOND,
                "login": "octo",
                "github_user_id": GH_ID,
            }
        )
        persist = AsyncMock(side_effect=GitHubLoginHeldByAnotherAccount())
        revoke_token = AsyncMock(return_value=revoke_result)
        revoke_grant = AsyncMock(side_effect=AssertionError("the grant-level revoke"))
        scope = MagicMock()
        scope.__aenter__ = AsyncMock(return_value=MagicMock(commit=AsyncMock()))
        scope.__aexit__ = AsyncMock(return_value=False)
        factory = MagicMock()
        factory.session_scope.return_value = scope

        def init(self, **kw):
            self.app_mode = True

        with (
            capture_logs() as events,
            patch.object(GitHubOAuthHandler, "__init__", init),
            patch.object(GitHubOAuthHandler, "handle_oauth_callback", callback),
            patch.object(GitHubOAuthHandler, "revoke_token", revoke_token),
            patch.object(GitHubOAuthHandler, "revoke_grant", revoke_grant),
            patch.object(goh, "persist_github_connection", persist),
            patch("services.database.session_factory.AsyncSessionFactory", factory),
        ):
            response = await si.handle_github_callback(
                code="c", state="s", error=None, browser_session=None
            )
        return response, events, persist, revoke_token, revoke_grant

    async def test_it_redirects_with_the_code_and_revokes_only_the_token(self, monkeypatch):
        response, events, persist, revoke_token, revoke_grant = await self._refused(monkeypatch)
        assert response.status_code == 302
        assert response.headers["location"] == (
            f"/settings/integrations?github_error={GITHUB_LOGIN_HELD_ERROR_CODE}"
        )
        # The id reached the one write; the just-issued token, and only it, is revoked.
        assert persist.await_args.kwargs["github_user_id"] == GH_ID
        revoke_token.assert_awaited_once_with(ACCESS)
        revoke_grant.assert_not_awaited()

    @pytest.mark.parametrize("revoke_result", [True, False])
    async def test_neither_token_nor_the_id_is_in_the_redirect_or_the_logs(
        self, monkeypatch, revoke_result
    ):
        """HOST's condition. Whether the revoke worked is logged as a yes or no and
        never shown: the redirect is the same either way."""
        response, events, *_ = await self._refused(monkeypatch, revoke_result=revoke_result)
        location = response.headers["location"]
        logged = repr(events)
        for secret in (ACCESS, REFRESH, GH_ID):
            assert secret not in location
            assert secret not in logged
        assert location == f"/settings/integrations?github_error={GITHUB_LOGIN_HELD_ERROR_CODE}"
        (line,) = [e for e in events if e["event"] == "github_settings_oauth_refused_login_held"]
        assert line["token_revoked"] is revoke_result

    def test_the_refusal_branch_makes_one_github_call_and_stores_nothing(self):
        from web.api.routes import settings_integrations as si

        src = inspect.getsource(si.handle_github_callback)
        start = src.index("except GitHubLoginHeldByAnotherAccount:")
        branch = src[start : src.index("# #2187", start)]
        assert branch.count("handler.revoke_token(access_token)") == 1
        for forbidden in ("revoke_grant", "persist_github_connection", "refresh_token", ".store("):
            assert forbidden not in branch, forbidden


# ── the words, and where the person reads them ───────────────────────────────


class TestTheWords:
    def test_the_line_is_cxos_by_its_bytes(self):
        assert GITHUB_LOGIN_HELD_LINE == (
            "That GitHub account is already connected to another Piper account, so I didn't "
            "connect it here. Disconnect it there first, or connect a different GitHub account."
        )
        assert GITHUB_LOGIN_HELD_ERROR_CODE == "already_connected"

    def test_the_page_carries_the_same_bytes_in_the_failed_connect_toast(self):
        page = (ROOT / "templates/integrations.html").read_text(encoding="utf-8")
        assert f'const GITHUB_ALREADY_CONNECTED_LINE = "{GITHUB_LOGIN_HELD_LINE}";' in page
        assert f"params.get('github_error') === '{GITHUB_LOGIN_HELD_ERROR_CODE}'" in page
        # CXO: the wrong_account toast's shape, with this title and this line.
        assert "Toast.show('error', 'GitHub not connected', GITHUB_ALREADY_CONNECTED_LINE);" in page
        # The case is handled before the generic "didn't connect" line can claim it.
        assert page.index("=== 'already_connected'") < page.index(
            "connectFailedLine('GitHub', params.get('github_error'))"
        )


# ── the migration ────────────────────────────────────────────────────────────


class TestTheMigration:
    PATH = ROOT / "alembic/versions/x2457extid_connector_binding_external_account_id.py"

    def test_it_follows_the_current_head_and_is_additive(self):
        src = self.PATH.read_text(encoding="utf-8")
        assert 'revision = "x2457extid"' in src and 'down_revision = "w2474owner"' in src
        upgrade = src[src.index("def upgrade()") : src.index("def downgrade()")]
        assert 'sa.Column("external_account_id", sa.String(length=64), nullable=True)' in upgrade
        assert "op.create_index(INDEX" in upgrade and "unique=False" in upgrade
        for forbidden in ("drop_", "alter_column", "execute(", "UniqueConstraint", "unique=True"):
            assert forbidden not in upgrade, forbidden
        downgrade = src[src.index("def downgrade()") :]
        assert "op.drop_index(INDEX" in downgrade and "op.drop_column(" in downgrade
