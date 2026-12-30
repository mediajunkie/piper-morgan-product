"""Issue 1735: three named readers of ``users.preferences["upm"]`` survive a restart.

This file also held the pins for ``PreferenceDetectionHandler.apply_auto_preferences``
(two classes, six tests). Issue 2909 removed that method: code no longer writes a
person's setting without their act, so there is nothing for those pins to hold.
What replaces them is in ``test_no_unasked_preference_write_2909.py``: a turn with
a detected preference leaves the store unchanged, accepting writes, dismissing
writes nothing.

What stays here is the class that never was about auto-apply: the three readers
1735 named as "silently reset on restart", pinned against the real local Postgres
through the real session factory, with a per-run account deleted by exact id.
"""

from __future__ import annotations

import uuid

import pytest
import pytest_asyncio
from sqlalchemy import delete

from services.database.models import User
from services.database.session_factory import AsyncSessionFactory
from services.domain.user_preference_manager import UserPreferenceManager

pytestmark = pytest.mark.asyncio


@pytest_asyncio.fixture
async def db_user():
    uid = uuid.uuid4()
    tag = uid.hex[:12]
    async with AsyncSessionFactory.session_scope_fresh() as s:
        s.add(
            User(
                id=uid,
                username=f"autoapply-1735-{tag}",
                email=f"autoapply-1735-{tag}@test.local",
                is_active=True,
                is_verified=True,
                preferences={"existing_key": "untouched"},
            )
        )
        await s.commit()
    try:
        yield uid
    finally:
        async with AsyncSessionFactory.session_scope_fresh() as s:
            await s.execute(delete(User).where(User.id == uid))
            await s.commit()


class TestNamedResidualReadersAreDbBacked:
    """#1735 named three readers that "silently reset on restart" because they
    treated a per-instance dict as persistent: ``calendar_setup_offered``
    (#790), ``slack_default_channel`` and ``notion_database`` (#693).

    #1574 fixed the MECHANISM under all three — every one is
    ``get_preference(key, user_id=...)``, which is read-through/write-through to
    ``users.preferences["upm"]``. But #1574's own pins exercise the generic
    ``set_preference``/``get_preference`` with the key ``"timezone"``; nothing
    pinned these three by name, so "already fixed" was a code-reading claim
    rather than a measured one. These pin it at the TYPED-ACCESSOR layer
    (m-43), across a fresh-manager boundary (= a restart), so the claim is
    checkable and a future refactor of any accessor cannot silently re-strand it.
    """

    async def test_calendar_setup_offer_state_survives_a_restart(self, db_user):
        await UserPreferenceManager().set_calendar_setup_offer_state(db_user, "declined")
        assert await UserPreferenceManager().get_calendar_setup_offer_state(db_user) == "declined"

    async def test_slack_default_channel_survives_a_restart(self, db_user):
        await UserPreferenceManager().set_slack_default_channel(db_user, "#standups")
        assert await UserPreferenceManager().get_slack_default_channel(db_user) == "#standups"

    async def test_notion_database_survives_a_restart(self, db_user):
        await UserPreferenceManager().set_notion_database(db_user, "db-1735")
        assert await UserPreferenceManager().get_notion_database(db_user) == "db-1735"
