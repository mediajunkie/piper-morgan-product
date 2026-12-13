"""Issue 2572: the admin Usage overview, one read of counts and dates.

Concept: for each account, how many conversations and which days it came back,
counted from rows only. The SQL selects no text a person wrote: no message, response,
title, document name, address or preference. The owner of a conversation is
``conversations.user_id`` (a string, NOT NULL on every row); ``owner_id`` is nullable
and only backfilled, so it is not used. A turn's time is ``conversation_turns.created_at``.

What a row of ``conversation_turns`` is (Arch, mail 01M98TEYQX): one pair, the person's
message and Piper's reply, on the same row. So counting rows counts the messages the
account sent; Piper's replies add no rows. Traced 2026-12-07: the table has two
writers, ``ConversationManager.save_conversation_turn`` (called at the end of
``IntentService.process_intent``, whose three callers are the chat route and Slack's
two entries, each on a person's message) and the chat route's refusal persist (the
person's message with the refusal). Nothing writes a turn Piper started; a test pins
that list, so a new writer has to be looked at here.
Raises on a storage failure; the page decides what a failure means.
"""

from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from typing import List, Optional

from sqlalchemy import text

from services.database.session_factory import AsyncSessionFactory

# The one definition of "days used": the distinct UTC days with at least one turn.
# ``services/admin/people_store.py`` reuses it for the People page (issue 2573).
DAYS_USED_EXPR = "COUNT(DISTINCT (ct.created_at AT TIME ZONE 'UTC')::date)"

USAGE_SQL = f"""
WITH turns AS (
    SELECT c.user_id AS owner,
           COUNT(DISTINCT c.id) AS conversations,
           {DAYS_USED_EXPR} AS days_used,
           COUNT(ct.id) FILTER (WHERE ct.created_at >= :since_7d) AS messages_7d,
           COUNT(ct.id) FILTER (WHERE ct.created_at >= :since_30d) AS messages_30d
    FROM conversations c
    LEFT JOIN conversation_turns ct ON ct.conversation_id = c.id
    GROUP BY c.user_id
)
SELECT u.id, u.username, u.is_admin, u.created_at, u.last_login_at,
       EXISTS (SELECT 1 FROM invite_tokens i WHERE i.used_by_user_id = u.id) AS from_invite,
       COALESCE(t.conversations, 0) AS conversations,
       COALESCE(t.days_used, 0) AS days_used,
       COALESCE(t.messages_7d, 0) AS messages_7d,
       COALESCE(t.messages_30d, 0) AS messages_30d
FROM users u
LEFT JOIN turns t ON t.owner = CAST(u.id AS text)
ORDER BY u.created_at, u.username
"""


# xian, 2026-12-07 (relayed by Exec, mail 01M98TNEPW): "My beta test account's username
# is `mvp-tester`". His own test account, named by him; the page states it in words.
# The test accounts on beta that don't start with ``seat-``: xian's own list, read by
# him from the Invites page on 2026-12-07 (Exec, mail 01M98X6RTG), which includes the
# four HOST had on record (mail 01M98VZXWV). They are test sign-in names, not people.
# By xian's read 6 accounts on beta belong to real people, so with these marked the
# headline should count at most 6; more means a test account is missing here. The page
# says the list may be incomplete. The durable answer is issue 2573's second slice: the
# headline counts only accounts linked to a person on the people list, and this goes.
SEAT_PREFIX = "seat-"
TEST_ACCOUNT_NAMES = frozenset(
    {
        "betaxian",
        "drive_test_1812",
        "mvp-tester",
        # Piper Zero's served-run account, made 12-13; xian saw it counted as a person on
        # beta the same day (Comms, mail 01M9R8H3MP).
        "pz-q8-fresh",
        "sc-a3",
        "sc4",
        "scenario-a",
        "test-acct-2078",
        "web-agent",
        "web-fresh-test",
        "web-oauth-test",
        # Web's account for one served OpenAI turn (HOST's ruling 12-13, mail 01M9R9C80M),
        # named here before it is made (Web, mail 01M9R9VCEV).
        "web-openai-1213",
        "web-openai-run",
        "web-pat-test",
        "web-scn-a-1020",
        "web-seed-1386",
        "xian-dryrun",
        # xian's own two accounts, named by him after his first read of the page on beta
        # (Exec, mail 01M99142CG): with them marked the headline counts outside people.
        "hosted-xian",
        "xian",
    }
)

# The order the page shows its groups in (xian's ask, the same mail): the accounts the
# headline counts first, then the marked ones.
GROUP_ORDER = ("person", "seat", "test", "admin")


def account_kind(username: str, is_admin: bool) -> str:
    """The one rule for an account's kind: ``seat`` (the name starts with ``seat-``),
    ``test`` (xian's named test account), ``admin``, else ``person``."""
    name = username or ""
    if name.startswith(SEAT_PREFIX):
        return "seat"
    if name in TEST_ACCOUNT_NAMES:
        return "test"
    return "admin" if is_admin else "person"


def counts_in_headline(kind: str) -> bool:
    """The one predicate for the headline: a person; not a seat, a test or an admin."""
    return kind == "person"


DAYS_USED_BY_ACCOUNT_SQL = f"""
SELECT c.user_id AS owner, {DAYS_USED_EXPR} AS days_used
FROM conversations c
JOIN conversation_turns ct ON ct.conversation_id = c.id
WHERE c.user_id = ANY(:owners)
GROUP BY c.user_id
"""


async def days_used_by_account(account_ids: List[str]) -> dict:
    """Days used for each of the given account ids, as ``{id: days}``: the distinct UTC
    days with at least one row in ``conversation_turns``, the same expression the Usage
    read uses. An account with no turn is absent. Issue 2573: the People page reads its
    "Days used" here and writes no count of its own. Raises on a storage failure."""
    owners = sorted({str(a) for a in account_ids})
    if not owners:
        return {}
    async with AsyncSessionFactory.session_scope() as session:
        result = await session.execute(text(DAYS_USED_BY_ACCOUNT_SQL), {"owners": owners})
        return {r["owner"]: int(r["days_used"]) for r in result.mappings().all()}


@dataclass
class UsageRow:
    account_id: str
    label: str
    kind: str
    created: Optional[datetime]
    last_sign_in: Optional[datetime]
    from_invite: bool
    conversations: int
    days_used: int
    messages_7d: int
    messages_30d: int


@dataclass
class UsageOverview:
    rows: List[UsageRow] = field(default_factory=list)

    def groups(self) -> List[tuple]:
        """The rows by kind, in ``GROUP_ORDER``, leaving out a kind with no rows. Within
        a group the read's own order stands (by when the account was made)."""
        by_kind = [(kind, [r for r in self.rows if r.kind == kind]) for kind in GROUP_ORDER]
        return [(kind, rows) for kind, rows in by_kind if rows]

    accounts: int = 0
    more_than_one_day: int = 0
    sent_in_7_days: int = 0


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
            days_used=int(r["days_used"]),
            messages_7d=int(r["messages_7d"]),
            messages_30d=int(r["messages_30d"]),
        )
        for r in records
    ]
    # PPM (mail 01M98T6WTA): the headline counts people xian invited. Seat, test and
    # admin accounts are shown and marked, and left out of all three numbers.
    counted = [r for r in rows if counts_in_headline(r.kind)]
    return UsageOverview(
        rows=rows,
        accounts=len(counted),
        more_than_one_day=sum(1 for r in counted if r.days_used >= 2),
        sent_in_7_days=sum(1 for r in counted if r.messages_7d >= 1),
    )
