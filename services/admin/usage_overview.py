"""Issue 2572: the admin Usage overview, one read of counts and dates.

Concept: for each account, how many conversations and which days it came back,
counted from rows only. The SQL selects no text a person wrote: no message, response,
title, document name, address or preference. The owner of a conversation is
``conversations.user_id`` (a string, NOT NULL on every row); ``owner_id`` is nullable
and only backfilled, so it is not used. A turn's time is ``conversation_turns.created_at``.
Raises on a storage failure; the page decides what a failure means.
"""

from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from typing import List, Optional

from sqlalchemy import text

from services.database.session_factory import AsyncSessionFactory

USAGE_SQL = """
WITH turns AS (
    SELECT c.user_id AS owner,
           COUNT(DISTINCT c.id) AS conversations,
           COUNT(DISTINCT (ct.created_at AT TIME ZONE 'UTC')::date) AS session_days,
           COUNT(ct.id) FILTER (WHERE ct.created_at >= :since_7d) AS turns_7d,
           COUNT(ct.id) FILTER (WHERE ct.created_at >= :since_30d) AS turns_30d,
           MAX(ct.created_at) AS last_turn
    FROM conversations c
    LEFT JOIN conversation_turns ct ON ct.conversation_id = c.id
    GROUP BY c.user_id
)
SELECT u.id, u.username, u.is_admin, u.created_at, u.last_login_at,
       EXISTS (SELECT 1 FROM invite_tokens i WHERE i.used_by_user_id = u.id) AS from_invite,
       COALESCE(t.conversations, 0) AS conversations,
       COALESCE(t.session_days, 0) AS session_days,
       COALESCE(t.turns_7d, 0) AS turns_7d,
       COALESCE(t.turns_30d, 0) AS turns_30d,
       t.last_turn
FROM users u
LEFT JOIN turns t ON t.owner = CAST(u.id AS text)
ORDER BY u.created_at, u.username
"""


def account_kind(username: str, is_admin: bool) -> str:
    """The one rule for an account's kind."""
    if (username or "").startswith("seat-"):
        return "seat"
    return "admin" if is_admin else "person"


@dataclass
class UsageRow:
    account_id: str
    label: str
    kind: str
    created: Optional[datetime]
    last_sign_in: Optional[datetime]
    from_invite: bool
    conversations: int
    session_days: int
    turns_7d: int
    turns_30d: int
    last_turn: Optional[datetime]


@dataclass
class UsageOverview:
    rows: List[UsageRow] = field(default_factory=list)
    accounts: int = 0
    more_than_one_session: int = 0
    active_7d: int = 0


async def read_usage_overview(now: Optional[datetime] = None) -> UsageOverview:
    now = now or datetime.now(timezone.utc)
    params = {"since_7d": now - timedelta(days=7), "since_30d": now - timedelta(days=30)}
    async with AsyncSessionFactory.session_scope() as session:
        result = await session.execute(text(USAGE_SQL), params)
        records = result.mappings().all()
    rows = [
        UsageRow(
            account_id=str(r["id"]),
            label=r["username"],
            kind=account_kind(r["username"], bool(r["is_admin"])),
            created=r["created_at"],
            last_sign_in=r["last_login_at"],
            from_invite=bool(r["from_invite"]),
            conversations=int(r["conversations"]),
            session_days=int(r["session_days"]),
            turns_7d=int(r["turns_7d"]),
            turns_30d=int(r["turns_30d"]),
            last_turn=r["last_turn"],
        )
        for r in records
    ]
    counted = [r for r in rows if r.kind != "seat"]
    return UsageOverview(
        rows=rows,
        accounts=len(counted),
        more_than_one_session=sum(1 for r in counted if r.session_days >= 2),
        active_7d=sum(1 for r in counted if r.turns_7d >= 1),
    )
