"""Issue 2457, the fill: grants stored before the connect recorded GitHub's numeric
user id get it from the background refresh pass (PPM 2026-12-03, mail 01M8ZG9RSW).

Arch's conditions (mail 01M8ZGYJ3X): the token used is the one AFTER that pass's
refresh; the fill is its own ``try`` per owner and never fails or marks the refresh;
its counts are in the pass's record. HOST's conditions (mail 01M8ZGANNM): it only
fills and never acts on a double binding it finds; counts only, with no token, reply
body or id in any log; a failed fill writes nothing.

Layer: unit. An in-memory SQLite binding table, a fake grant store and a fake handler;
no network call. Not a run of the pass on a deployed app.
"""

from __future__ import annotations

import pytest
from structlog.testing import capture_logs

from services.connectors.binding_repository import ConnectorBindingRepository
from services.mcp.consumer import github_app_refresh as refresh_mod
from services.mcp.consumer.connector import ConnectorStatusState
from services.mcp.consumer.github_oauth_handler import RefreshOutcome
from tests.unit.services.mcp.consumer.test_github_app_grant_2342 import (  # noqa: F401
    _OWNER,
    _FakeRefresher,
    _FakeStore,
    _grant,
    _row,
    _seed,
    _use,
    app_on,
    no_pass_yet,
    world,
)

OTHER = "99999999-2457-4000-8000-000000000009"
GH_ID = "4242424"


class _Filler(_FakeRefresher):
    """The fake handler, with the identity read the fill makes. Records the token each
    read was made with."""

    def __init__(self, *outcomes, github_user_id=GH_ID, raises=False):
        super().__init__(*(outcomes or (RefreshOutcome(grant=_grant("new")),)))
        self.github_user_id, self.raises, self.id_reads = github_user_id, raises, []

    async def read_github_user_id(self, access_token):
        self.id_reads.append(access_token)
        if self.raises:
            raise RuntimeError("the read broke")
        return self.github_user_id


async def _seed_other(world, status=ConnectorStatusState.BOUND.value):
    """Another account already connected to the same GitHub id. A stale one gets
    there the way a real one does: connected first, then marked stale."""
    async with world() as s:
        repo = ConnectorBindingRepository(s)
        await repo.upsert(
            OTHER,
            "github",
            status=ConnectorStatusState.BOUND.value,
            mcp_server_ref="github",
            external_account_id=GH_ID,
        )
        if status != ConnectorStatusState.BOUND.value:
            await repo.set_status(OTHER, "github", status, reason="refresh_rejected")
        await s.commit()


async def _other(world):
    async with world() as s:
        return await ConnectorBindingRepository(s).get(OTHER, "github")


@pytest.mark.asyncio
class TestTheFill:
    async def test_a_fresh_grant_with_no_id_is_filled_with_its_own_token(
        self, world, app_on, monkeypatch, no_pass_yet
    ):
        await _seed(world, stored=_grant("live", access_in=3 * 3600).encode(), github_user_id=None)
        filler = _use(monkeypatch, _Filler())
        counts = await refresh_mod.background_refresh_pass()
        assert (await _row(world)).external_account_id == GH_ID
        assert counts["already_fresh"] == 1 and counts["id_filled"] == 1
        assert counts["id_fill_failed"] == 0
        assert filler.calls == []  # not due: no refresh was made
        assert filler.id_reads == [_grant("live").access_token]
        # /health shows the fill's counts with the rest of the pass.
        assert refresh_mod.refresh_health()["last_pass"]["id_filled"] == 1

    async def test_after_a_refresh_the_fill_uses_the_new_token_never_the_old(
        self, world, app_on, monkeypatch
    ):
        await _seed(world, stored=_grant("old", access_in=3600).encode(), github_user_id=None)
        filler = _use(monkeypatch, _Filler(RefreshOutcome(grant=_grant("new"))))
        counts = await refresh_mod.background_refresh_pass()
        assert counts["refreshed"] == 1 and counts["id_filled"] == 1
        assert filler.id_reads == [_grant("new").access_token]
        assert _grant("old").access_token not in filler.id_reads

    async def test_a_binding_that_has_an_id_is_never_read_or_overwritten(
        self, world, app_on, monkeypatch
    ):
        await _seed(world, stored=_grant("live", access_in=3 * 3600).encode(), github_user_id="1")
        filler = _use(monkeypatch, _Filler())
        counts = await refresh_mod.background_refresh_pass()
        assert filler.id_reads == []
        assert (await _row(world)).external_account_id == "1"
        assert counts["id_filled"] == 0 and counts["id_fill_failed"] == 0

    @pytest.mark.parametrize("how", ["no-id-in-reply", "read-raises"])
    async def test_a_failed_fill_writes_nothing_and_leaves_the_refresh_alone(
        self, world, app_on, monkeypatch, how
    ):
        """HOST's test. The refresh that came first still counts as refreshed, the
        binding stays BOUND with no reason, and no id is written."""
        await _seed(world, stored=_grant("old", access_in=3600).encode(), github_user_id=None)
        filler = _Filler(
            RefreshOutcome(grant=_grant("new")),
            github_user_id=None,
            raises=(how == "read-raises"),
        )
        _use(monkeypatch, filler)
        counts = await refresh_mod.background_refresh_pass()
        row = await _row(world)
        assert row.external_account_id is None
        assert row.status == ConnectorStatusState.BOUND.value and row.status_reason is None
        assert counts["refreshed"] == 1 and counts["rejected"] == 0
        assert counts["could_not_complete"] == 0
        assert counts["id_fill_failed"] == 1 and counts["id_filled"] == 0

    async def test_a_rejected_refresh_is_not_filled(self, world, app_on, monkeypatch):
        await _seed(world, stored=_grant("old", access_in=3600).encode(), github_user_id=None)
        filler = _use(monkeypatch, _Filler(RefreshOutcome(rejected=True)))
        counts = await refresh_mod.background_refresh_pass()
        assert counts["rejected"] == 1 and filler.id_reads == []
        assert counts["id_filled"] == 0 and counts["id_fill_failed"] == 0

    async def test_a_stale_binding_is_never_filled(self, world, app_on, monkeypatch):
        """A STALE grant is not refreshed, so it is not filled; it gets its id at its
        next connect (Arch)."""
        await _seed(
            world,
            status=ConnectorStatusState.STALE.value,
            stored=_grant("live", access_in=3 * 3600).encode(),
            github_user_id=None,
        )
        filler = _use(monkeypatch, _Filler())
        counts = await refresh_mod.background_refresh_pass()
        assert filler.id_reads == [] and counts["seen"] == 0
        assert (await _row(world)).external_account_id is None


@pytest.mark.asyncio
class TestTheFillOnlyFills:
    @pytest.mark.parametrize(
        "other_status", [ConnectorStatusState.BOUND.value, ConnectorStatusState.STALE.value]
    )
    async def test_a_double_binding_it_finds_is_counted_and_nothing_else_is_done(
        self, world, app_on, monkeypatch, other_status
    ):
        """HOST's first condition. Another account already holds the same GitHub id.
        The fill stores this binding's id, counts the finding, and changes nothing
        about either binding: no refusal, no revoke, no disconnect, no status change."""
        await _seed(world, stored=_grant("live", access_in=3 * 3600).encode(), github_user_id=None)
        await _seed_other(world, status=other_status)
        _FakeStore.values[OTHER] = "the-other-accounts-stored-grant"
        writes_before = list(_FakeStore.writes)
        filler = _use(monkeypatch, _Filler())
        counts = await refresh_mod.background_refresh_pass()

        assert counts["id_filled"] == 1
        # Arch (mail 01M8ZJF0HA): the pair is reported as a number read from the table
        # at this pass, not as a running count of what the fill happened to find.
        assert "id_shared" not in counts
        assert refresh_mod.refresh_health()["id_shared_now"] == 1
        mine, theirs = await _row(world), await _other(world)
        assert mine.external_account_id == GH_ID
        assert mine.status == ConnectorStatusState.BOUND.value and mine.status_reason is None
        assert (theirs.status, theirs.external_account_id) == (other_status, GH_ID)
        # No stored grant was written or removed by the fill.
        assert _FakeStore.values[OTHER] == "the-other-accounts-stored-grant"
        assert _FakeStore.writes == writes_before
        # The fake handler has no revoke method at all: a call would have raised and
        # been counted as a failed fill.
        assert not hasattr(filler, "revoke_grant") and not hasattr(filler, "revoke_token")
        assert counts["id_fill_failed"] == 0

    async def test_no_token_reply_or_id_is_logged(self, world, app_on, monkeypatch):
        """HOST's second condition: counts only."""
        await _seed(world, stored=_grant("live", access_in=3 * 3600).encode(), github_user_id=None)
        await _seed_other(world)
        _use(monkeypatch, _Filler())
        with capture_logs() as events:
            await refresh_mod.background_refresh_pass()
        logged = repr(events)
        assert GH_ID not in logged
        assert _grant("live").access_token not in logged
        assert _grant("live").refresh_token not in logged

    def test_the_fill_has_no_call_that_acts(self):
        import inspect

        src = inspect.getsource(refresh_mod._fill_github_user_id)
        body = src[src.index('"""', src.index('"""') + 3) + 3 :]
        for forbidden in ("revoke", "set_status", "delete(", "_mark_", "upsert("):
            assert forbidden not in body, forbidden
        assert body.count("fill_external_account_id(") == 1
        # Its own try: nothing it raises reaches the pass.
        assert body.lstrip().startswith("try:")

    def test_the_two_fill_counts_are_in_the_pass_record_and_no_running_shared_count(self):
        for key in ("id_filled", "id_fill_failed"):
            assert key in refresh_mod.PASS_COUNT_KEYS
        # One number, not two (Arch, HOST): the running counter is gone, and the
        # per-pass number is not summed into ``totals``.
        assert "id_shared" not in refresh_mod.PASS_COUNT_KEYS
        assert "id_shared_now" not in refresh_mod.PASS_COUNT_KEYS


@pytest.mark.asyncio
class TestSharedNow:
    """Arch's pins (mail 01M8ZJF0HA) and HOST's conditions (01M8ZJFNRP): one number per
    pass, read from the table; unknown on failure, never 0; a number only."""

    async def test_two_owners_sharing_an_id_is_one(self, world, app_on, monkeypatch, no_pass_yet):
        await _seed(world, stored=_grant("live", access_in=3 * 3600).encode(), github_user_id=GH_ID)
        await _seed_other(world)
        _use(monkeypatch, _Filler())
        await refresh_mod.background_refresh_pass()
        health = refresh_mod.refresh_health()
        assert health["id_shared_now"] == 1
        assert (
            "id_shared_now" not in health["totals"] and "id_shared_now" not in health["last_pass"]
        )

    async def test_a_stale_holder_still_counts(self, world, app_on, monkeypatch, no_pass_yet):
        await _seed(world, stored=_grant("live", access_in=3 * 3600).encode(), github_user_id=GH_ID)
        await _seed_other(world, status=ConnectorStatusState.STALE.value)
        _use(monkeypatch, _Filler())
        await refresh_mod.background_refresh_pass()
        assert refresh_mod.refresh_health()["id_shared_now"] == 1

    @pytest.mark.parametrize("how", ["other-unbound", "other-has-no-id", "different-ids", "alone"])
    async def test_what_does_not_count(self, world, app_on, monkeypatch, no_pass_yet, how):
        await _seed(world, stored=_grant("live", access_in=3 * 3600).encode(), github_user_id=GH_ID)
        if how != "alone":
            await _seed_other(world)
        async with world() as s:
            repo = ConnectorBindingRepository(s)
            if how == "other-unbound":
                await repo.set_status(OTHER, "github", ConnectorStatusState.UNBOUND.value)
            elif how == "other-has-no-id":
                await repo.upsert(OTHER, "github", status="bound", external_account_id=None)
            elif how == "different-ids":
                await repo.upsert(OTHER, "github", status="bound", external_account_id="777")
            await s.commit()
        _use(monkeypatch, _Filler())
        await refresh_mod.background_refresh_pass()
        assert refresh_mod.refresh_health()["id_shared_now"] == 0

    async def test_a_failed_query_is_unknown_never_zero(
        self, world, app_on, monkeypatch, no_pass_yet
    ):
        await _seed(world, stored=_grant("live", access_in=3 * 3600).encode(), github_user_id=GH_ID)
        await _seed_other(world)
        _use(monkeypatch, _Filler())

        async def broken(self, connector):
            raise RuntimeError("the query broke")

        monkeypatch.setattr(ConnectorBindingRepository, "shared_external_account_count", broken)
        counts = await refresh_mod.background_refresh_pass()
        assert refresh_mod.refresh_health()["id_shared_now"] is None
        # The pass's own counts are untouched by the failed reading.
        assert counts["seen"] == 1 and counts["already_fresh"] == 1

    async def test_a_later_pass_that_cannot_measure_does_not_keep_an_old_number(
        self, world, app_on, monkeypatch, no_pass_yet
    ):
        await _seed(world, stored=_grant("live", access_in=3 * 3600).encode(), github_user_id=GH_ID)
        await _seed_other(world)
        _use(monkeypatch, _Filler())
        await refresh_mod.background_refresh_pass()
        assert refresh_mod.refresh_health()["id_shared_now"] == 1

        async def unlistable():
            raise RuntimeError("the list broke")

        monkeypatch.setattr(refresh_mod, "_bound_github_owners", unlistable)
        await refresh_mod.background_refresh_pass()
        assert refresh_mod.refresh_health()["id_shared_now"] is None

    async def test_before_any_pass_and_outside_app_mode_it_is_unknown(
        self, world, no_pass_yet, monkeypatch
    ):
        assert refresh_mod.refresh_health()["id_shared_now"] is None
        monkeypatch.delenv("GITHUB_APP_CLIENT_ID", raising=False)
        monkeypatch.delenv("GITHUB_APP_CLIENT_SECRET", raising=False)
        await refresh_mod.background_refresh_pass()
        assert refresh_mod.refresh_health()["id_shared_now"] is None

    async def test_it_is_a_number_only(self, world, app_on, monkeypatch, no_pass_yet):
        await _seed(world, stored=_grant("live", access_in=3 * 3600).encode(), github_user_id=GH_ID)
        await _seed_other(world)
        _use(monkeypatch, _Filler())
        with capture_logs() as events:
            await refresh_mod.background_refresh_pass()
        assert type(refresh_mod.refresh_health()["id_shared_now"]) is int
        assert GH_ID not in repr(events) and OTHER not in repr(events)


@pytest.mark.asyncio
class TestTheRepositoryFill:
    async def test_it_fills_a_bound_binding_once_and_nothing_else(self, world):
        await _seed(world, github_user_id=None)
        async with world() as s:
            repo = ConnectorBindingRepository(s)
            assert await repo.fill_external_account_id(_OWNER, "github", GH_ID) is True
            assert await repo.fill_external_account_id(_OWNER, "github", "555") is False
            assert await repo.fill_external_account_id(_OWNER, "github", "") is False
            assert await repo.fill_external_account_id(OTHER, "github", GH_ID) is False
            await s.commit()
        assert (await _row(world)).external_account_id == GH_ID

    @pytest.mark.parametrize(
        "status", [ConnectorStatusState.STALE.value, ConnectorStatusState.UNBOUND.value]
    )
    async def test_it_never_fills_a_binding_that_is_not_bound(self, world, status):
        await _seed(world, status=status, github_user_id=None)
        async with world() as s:
            assert (
                await ConnectorBindingRepository(s).fill_external_account_id(
                    _OWNER, "github", GH_ID
                )
                is False
            )
        assert (await _row(world)).external_account_id is None
