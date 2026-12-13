"""Issue 2547: the stored half of the account spend cap (table ``account_spend``).

The only reader and writer of that table. ``services.llm.spend_cap`` calls ``read`` before
a send and ``add`` after it; the Settings page calls ``view`` and ``set_cap``. Nothing
else writes a total or a limit: no chat text, MCP call, agent or other account reaches
these functions (Arch, mail 01M95W583A, item 4).

Every function raises on a storage failure. The callers decide what a failure means:
before a send it refuses the call, after a send the amount is kept in memory.
"""

from __future__ import annotations

import uuid
from dataclasses import dataclass
from datetime import datetime, timezone
from decimal import Decimal
from typing import Any, Optional
from zoneinfo import ZoneInfo

from sqlalchemy import text

from services.llm.spend_cap import ACCOUNT_DEFAULT_CAP_USD, AccountCount

# The most a person may set. A bound on a typing mistake, not a product limit.
MAX_CAP_USD = 10_000.00


# Issue 2651: bounds on the two labels the split table stores. Both are set by Piper's
# code when a call is sent (the provider leg's name, the model it was sent with).
SPLIT_PROVIDER_MAX = 32
SPLIT_MODEL_MAX = 100


@dataclass
class SpendSplitRow:
    """One line of "where today's count went": a provider, a model, its dollars."""

    provider: str
    model: str
    usd: float


@dataclass
class AccountSpendView:
    """What the Settings page shows."""

    used_usd: float
    cap_usd: float
    is_default: bool
    period_key: str


def _now() -> datetime:
    return datetime.now(timezone.utc)


async def current_period_key(account_id: str, *, now: Optional[datetime] = None) -> str:
    """The account's current day, ``YYYY-MM-DD``, in the person's timezone (UTC when
    none is known)."""
    from services.utils.user_timezone import get_user_timezone, resolve_zone

    name = await get_user_timezone(account_id)
    zone = (resolve_zone(name) if name else None) or ZoneInfo("UTC")
    return (now or _now()).astimezone(zone).strftime("%Y-%m-%d")


async def _fetch(session: Any, account_id: str) -> Any:
    result = await session.execute(
        text(
            "SELECT period_key, measured_usd, estimated_usd, cap_usd FROM account_spend "
            "WHERE user_id = CAST(:u AS uuid)"
        ),
        {"u": str(account_id)},
    )
    return result.first()


async def read(account_id: str, period_key: str) -> AccountCount:
    """The account's counted dollars for ``period_key`` and its limit. A row from an
    OLDER period counts as zero: that comparison is the whole rollover. A row from a
    newer period (this turn began before the row moved on) counts in full."""
    from services.database.session_factory import AsyncSessionFactory

    async with AsyncSessionFactory.session_scope() as session:
        row = await _fetch(session, account_id)
    if row is None:
        return AccountCount(counted_usd=0.0, cap_usd=ACCOUNT_DEFAULT_CAP_USD)
    counted = float(row.measured_usd) + float(row.estimated_usd)
    return AccountCount(
        counted_usd=counted if row.period_key >= period_key else 0.0,
        cap_usd=float(row.cap_usd) if row.cap_usd is not None else ACCOUNT_DEFAULT_CAP_USD,
    )


# The rollover never moves backwards (Arch, mail 01M98HY5Y2). A row is reset only when
# its period is OLDER than the call's. A call carrying an older key than the row (a turn
# that began before midnight and settles after another turn moved the row on, or a
# timezone moved west) adds to the row as it stands and leaves its period alone: a
# slight over-count, on the safe side. ``YYYY-MM-DD`` compares correctly as text.
_ADD = text(
    """
    INSERT INTO account_spend
        (id, user_id, period_key, measured_usd, estimated_usd, warned_at, created_at, updated_at)
    VALUES (
        CAST(:id AS uuid), CAST(:u AS uuid), :pk,
        CAST(:m AS numeric), CAST(:e AS numeric),
        CASE WHEN CAST(:m AS numeric) + CAST(:e AS numeric)
                  >= CAST(:frac AS numeric) * CAST(:default_cap AS numeric)
             THEN CAST(:now AS timestamptz) END,
        CAST(:now AS timestamptz), CAST(:now AS timestamptz)
    )
    ON CONFLICT (user_id) DO UPDATE SET
        measured_usd = CASE WHEN account_spend.period_key < :pk
                            THEN 0 ELSE account_spend.measured_usd END + CAST(:m AS numeric),
        estimated_usd = CASE WHEN account_spend.period_key < :pk
                             THEN 0 ELSE account_spend.estimated_usd END + CAST(:e AS numeric),
        warned_at = CASE
            WHEN account_spend.period_key >= :pk AND account_spend.warned_at IS NOT NULL
                THEN account_spend.warned_at
            WHEN CASE WHEN account_spend.period_key < :pk
                      THEN 0 ELSE account_spend.measured_usd + account_spend.estimated_usd END
                 + CAST(:m AS numeric) + CAST(:e AS numeric)
                 >= CAST(:frac AS numeric)
                    * COALESCE(account_spend.cap_usd, CAST(:default_cap AS numeric))
                THEN CAST(:now AS timestamptz)
            ELSE NULL END,
        period_key = CASE WHEN account_spend.period_key < :pk
                          THEN :pk ELSE account_spend.period_key END,
        updated_at = CAST(:now AS timestamptz)
    RETURNING (warned_at IS NOT NULL AND warned_at = CAST(:now AS timestamptz)) AS crossed,
              measured_usd + estimated_usd AS used,
              COALESCE(cap_usd, CAST(:default_cap AS numeric)) AS cap
    """
)


async def add(
    account_id: str,
    period_key: str,
    measured_usd: float,
    estimated_usd: float,
    *,
    default_cap_usd: float,
    warn_fraction: float,
    now: Optional[datetime] = None,
) -> Optional[int]:
    """Add one call's dollars to the account's row in ONE statement, starting a new
    period when the row's differs. Returns the percent of the limit now used when
    THIS add set the 80% mark, else None. The mark is set once a period, so two turns
    at once can't both get a number."""
    from services.database.session_factory import AsyncSessionFactory

    async with AsyncSessionFactory.session_scope() as session:
        result = await session.execute(
            _ADD,
            {
                "id": str(uuid.uuid4()),
                "u": str(account_id),
                "pk": period_key,
                "m": Decimal(f"{max(measured_usd, 0.0):.6f}"),
                "e": Decimal(f"{max(estimated_usd, 0.0):.6f}"),
                "frac": Decimal(f"{warn_fraction:.4f}"),
                "default_cap": Decimal(f"{default_cap_usd:.2f}"),
                "now": now or _now(),
            },
        )
        row = result.first()
        await session.commit()
    if row is None or not row.crossed:
        return None
    return int(float(row.used) / float(row.cap) * 100) if float(row.cap) > 0 else None


async def view(account_id: str) -> AccountSpendView:
    """The running total and the limit, for the person's own Settings page."""
    from services.database.session_factory import AsyncSessionFactory

    period_key = await current_period_key(account_id)
    async with AsyncSessionFactory.session_scope() as session:
        row = await _fetch(session, account_id)
    if row is None:
        return AccountSpendView(0.0, ACCOUNT_DEFAULT_CAP_USD, True, period_key)
    used = float(row.measured_usd) + float(row.estimated_usd)
    return AccountSpendView(
        used_usd=used if row.period_key >= period_key else 0.0,
        cap_usd=float(row.cap_usd) if row.cap_usd is not None else ACCOUNT_DEFAULT_CAP_USD,
        is_default=row.cap_usd is None,
        period_key=period_key,
    )


_SPLIT_DROP_EARLIER = text(
    "DELETE FROM account_spend_split WHERE user_id = CAST(:u AS uuid) AND period_key < :pk"
)

# One statement, safe under concurrent turns: two settles on one model add up.
_SPLIT_ADD = text(
    "INSERT INTO account_spend_split "
    "(user_id, period_key, provider, model, measured_usd, estimated_usd) "
    "VALUES (CAST(:u AS uuid), :pk, :provider, :model, :m, :e) "
    "ON CONFLICT (user_id, period_key, provider, model) DO UPDATE SET "
    "measured_usd = account_spend_split.measured_usd + EXCLUDED.measured_usd, "
    "estimated_usd = account_spend_split.estimated_usd + EXCLUDED.estimated_usd"
)


async def add_split(
    account_id: str,
    period_key: str,
    provider: str,
    model: str,
    measured_usd: float,
    estimated_usd: float,
) -> None:
    """Issue 2651: add ONE call's own dollars to its provider-and-model row for the day.

    Display only, and its own session: it runs after ``add`` has written the total and
    can never undo it (Arch, mail 01M9PDCF24). Only today's rows are kept: the account's
    rows from earlier days are deleted first, in the same session (HOST, mail
    01M9PDX04D). ``provider`` and ``model`` are Piper's own labels, cut to their bounds;
    an empty one is refused, because a row with no label says nothing true.
    """
    from services.database.session_factory import AsyncSessionFactory

    provider = (provider or "").strip()[:SPLIT_PROVIDER_MAX]
    model = (model or "").strip()[:SPLIT_MODEL_MAX]
    if not provider or not model:
        raise ValueError("a split row needs a provider and a model")
    async with AsyncSessionFactory.session_scope() as session:
        await session.execute(_SPLIT_DROP_EARLIER, {"u": str(account_id), "pk": period_key})
        await session.execute(
            _SPLIT_ADD,
            {
                "u": str(account_id),
                "pk": period_key,
                "provider": provider,
                "model": model,
                "m": Decimal(f"{max(measured_usd, 0.0):.6f}"),
                "e": Decimal(f"{max(estimated_usd, 0.0):.6f}"),
            },
        )
        await session.commit()


async def split_view(account_id: str, period_key: str) -> list[SpendSplitRow]:
    """Today's split rows for the person's own Settings page, largest first. Rows from
    another day are never returned. Raises on a storage failure; the page then says it
    could not read the split, and the total above it is unaffected."""
    from services.database.session_factory import AsyncSessionFactory

    async with AsyncSessionFactory.session_scope() as session:
        result = await session.execute(
            text(
                "SELECT provider, model, measured_usd + estimated_usd AS usd "
                "FROM account_spend_split "
                "WHERE user_id = CAST(:u AS uuid) AND period_key = :pk "
                "ORDER BY usd DESC, provider, model"
            ),
            {"u": str(account_id), "pk": period_key},
        )
        rows = result.all()
    return [SpendSplitRow(row.provider, row.model, float(row.usd)) for row in rows]


def checked_cap(value: Any) -> float:
    """A limit a person may save: a number above zero, at most ``MAX_CAP_USD``, to the
    cent. Raises ``ValueError`` otherwise."""
    if isinstance(value, bool) or not isinstance(value, (int, float, str)):
        raise ValueError("the limit must be a number")
    try:
        cap = round(float(value), 2)
    except ValueError as error:
        raise ValueError("the limit must be a number") from error
    if not (cap == cap) or cap <= 0 or cap > MAX_CAP_USD:  # NaN fails the first test
        raise ValueError("the limit must be above zero and at most 10,000")
    return cap


async def set_cap(account_id: str, cap_usd: Any) -> float:
    """Save the person's own limit. The caller is the Settings save route, which passes
    the signed-in person's own id and nothing from the request body but the number."""
    from services.database.session_factory import AsyncSessionFactory

    cap = checked_cap(cap_usd)
    period_key = await current_period_key(account_id)
    async with AsyncSessionFactory.session_scope() as session:
        await session.execute(
            text(
                """
                INSERT INTO account_spend
                    (id, user_id, period_key, measured_usd, estimated_usd, cap_usd,
                     created_at, updated_at)
                VALUES (CAST(:id AS uuid), CAST(:u AS uuid), :pk, 0, 0,
                        CAST(:cap AS numeric), CAST(:now AS timestamptz),
                        CAST(:now AS timestamptz))
                ON CONFLICT (user_id) DO UPDATE SET
                    cap_usd = CAST(:cap AS numeric), updated_at = CAST(:now AS timestamptz)
                """
            ),
            {
                "id": str(uuid.uuid4()),
                "u": str(account_id),
                "pk": period_key,
                "cap": Decimal(f"{cap:.2f}"),
                "now": _now(),
            },
        )
        await session.commit()
    return cap
