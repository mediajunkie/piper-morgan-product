"""A dollar cap on live model calls for one script run (#2383, ADR-084 D2).

A served request never sets a cap: ``current_cap()`` is ``None`` there and the two
hooks below return at once. A seat's paid run binds one through
``scripts/dev_key_binding.developer_keys_bound(max_usd=...)``, and from then on the
provider legs in ``services/llm/clients.py`` ask before every call and report after it:

- ``reserve(model, input_chars, max_tokens)`` works out the most the call could cost
  and refuses (``SpendCapReached``) when the run's total plus that figure would pass
  the cap. Nothing is sent for a refused call.
- ``settle(reservation, usage)`` replaces the estimate with the cost from the
  provider's own token counts.

A refusal ends the run: every later call is refused too, the provider legs let the
refusal pass without trying another provider, and the binder exits non-zero.

A call that raises keeps its upper estimate on the total: a timed-out request may
still have been billed, and the cap is a bound, so the doubt counts against the run.

One kind of failed call counts nothing (issue 2730, HOST's ruling 01MA9ZWZGF1BHYA19VFWG6F8GS):
a call the provider ANSWERED with a 4xx error body did no work. It is marked rejected,
its estimate is released, and the run's total stays the sum of measured calls plus
the estimates of calls whose outcome is unknown (a timeout, a dropped connection, a
5xx, an error with no body). A quota or billing answer (HTTP 402, or HTTP 429 whose
body says ``insufficient_quota``) also STOPS the run: no further call is sent. A plain
rate-limit 429 is rejected but does not stop the run.

A model with no price row is refused. Add the row with its source; do not guess one.
The batch half of the same rule is ``scripts/router_batch.py submit --cap-usd``.
"""

from __future__ import annotations

import contextlib
import math
import re
import threading
from contextvars import ContextVar
from dataclasses import dataclass
from typing import Any, Dict, Iterator, Mapping, Optional, Tuple

# USD per million tokens, (input, output), standard (not batch) rates.
# Anthropic rows: Anthropic's published model table as cached in the claude-api
# reference on 2026-11-03.
# OpenAI rows: OpenAI's pricing page, https://developers.openai.com/api/docs/pricing
# (platform.openai.com/docs/pricing redirects there), the Standard tab, read
# 2026-11-26. Its rows: "| gpt-4o | $2.50 | $10.00 | $1.25 |" and
# "| gpt-4o-mini | $0.15 | $0.60 | $0.075 |" (input, output, cached input). The OpenAI
# leg reports prompt and completion tokens only, so a cached prompt is counted here at
# the full input rate: the measured figure can overstate, never understate.
# Gemini rows are absent on purpose: nobody has recorded a sourced price for them, so a
# capped run on those models is refused. The same goes for any OpenAI model not listed.
_USD_PER_MTOK: Dict[str, Tuple[float, float]] = {
    "claude-opus-4-8": (5.00, 25.00),
    "claude-sonnet-4-6": (3.00, 15.00),
    "claude-haiku-4-5": (1.00, 5.00),
    # Issue 2568: claude-sonnet-5-5, $2 / $10 per MTok at every prompt length. Sources:
    # the packaged reference (cached 2026-11-03) and CIO's read of Anthropic's pricing
    # page on 2026-12-14 (mail 01M9VWWQZV): the model table, and its "Long context
    # pricing" section, which says a long request is billed at the same per-token rate
    # as a short one for this model. Its cache read is cheaper than the others': see
    # ``_CACHE_READ_FACTOR_BY_MODEL``. No dated snapshot is sourced, so none is priced.
    "claude-sonnet-5-5": (2.00, 10.00),
    "gpt-4o-mini": (0.15, 0.60),
    "gpt-4o": (2.50, 10.00),
    # Issue 2547: the embedding model the document index uses. OpenAI's pricing page
    # (https://developers.openai.com/api/docs/pricing), the Embedding table, read
    # 2026-12-07: text-embedding-ada-002, $0.10 per million input tokens; it has no
    # output. Counted against an account only; a capped script run still refuses an
    # embedding (``refuse_uncounted``).
    "text-embedding-ada-002": (0.10, 0.0),
}
# Issue 2548: a model billed on two rate cards, chosen by the prompt's length.
# model -> (prompt tokens at or below which the first card applies, first card, second).
# claude-haiku-5-5: $0.10 / $0.50 per MTok for a prompt of 100,000 tokens or fewer,
# $0.50 / $2.50 for a longer one (Anthropic's API reference as packaged with the seat
# tooling, cached 2026-11-03; CIO read the pricing page 2026-12-05 and agrees). Cache
# reads are 0.1 and 5-minute cache writes 1.25 times the input rate, as for the others.
# The prompt's length is every input token: fresh, cache write and cache read.
# The upper estimate ALWAYS uses the dearer card (HOST, mail 01M95YZKW3: the cap errs
# toward counting more until the real length is known); the settled amount uses the
# card the provider's own counts select.
_USD_PER_MTOK_BY_PROMPT_SIZE: Dict[str, Tuple[int, Tuple[float, float], Tuple[float, float]]] = {
    "claude-haiku-5-5": (100_000, (0.10, 0.50), (0.50, 2.50)),
}
# A dated snapshot shares its model's price only where that is sourced. Anthropic's
# table prices a model and its dated snapshot alike (``claude-haiku-4-5-20251001``).
# OpenAI's Standard table lists the bare ``gpt-4o`` and ``gpt-4o-mini`` only; dated
# ``gpt-4o-…`` ids appear on that page under Fine-tuning at other prices. So the OpenAI
# rows are exact match only, and a dated OpenAI id is refused as unpriced (Arch,
# mail 01M8D4SJZW, 2026-11-26).
_SNAPSHOT_SUFFIX = re.compile(r"\d{8}")
_DATED_SNAPSHOT_SHARES_PRICE = frozenset(
    {"claude-opus-4-8", "claude-sonnet-4-6", "claude-haiku-4-5"}
)
# Anthropic bills a cache write at 1.25 times the input rate and a cache read at 0.1.
_CACHE_WRITE_FACTOR = 1.25
_CACHE_READ_FACTOR = 0.10
# Issue 2568: a model whose cache read is billed at another fraction of its input rate.
# claude-sonnet-5-5: 0.05, which is $0.10 per MTok. Source: Anthropic's pricing page,
# read by CIO on 2026-12-14 (mail 01M9VWWQZV): footnote 2, "Cache hits and refreshes on
# Claude Opus 5.5 and Claude Sonnet 5.5 are priced at 0.05x the base input price", and
# the Prompt caching table's row "Claude Sonnet 5.5 | 0.05x | $0.10". Without this row
# the settled amount would count each cache-read token at twice its price. The upper
# estimate is unaffected: it prices every input token as a cache write.
_CACHE_READ_FACTOR_BY_MODEL: Dict[str, float] = {
    "claude-sonnet-5-5": 0.05,
}
# Characters per token for the upper estimate. Lower than prompts measure, so the
# estimate overstates the input side. Same figure as router_batch.py's ceiling.
_CEILING_CHARS_PER_TOKEN = 3
# A model whose prompts MEASURE below that figure gets its own, so the upper estimate
# still overstates (Arch, mail 01M962KS5M; HOST, mail 01M9638QHT: the lowest figure
# measured on text the app really sends, from calls made one at a time). A lower
# measurement later moves the row down, with its source.
# claude-haiku-5-5: 2.78, from 174 serial calls on the three light tasks' own prompts
# (113,322 prompt and system characters over 40,710 input tokens, 2026-12-06,
# dev/2026/12/06/2548-haiku55/). The router corpus measured 2.81 and book prose 3.10.
# claude-sonnet-5-5: 2.0, NOT yet measured (issue 2568). It is set well below every
# figure measured on any model here (the lowest is 2.78), so the upper estimate
# overstates until the measurement run reports this model's own figure on the default
# tier's prompts. That run's figure replaces this row, with its source.
_CEILING_CHARS_PER_TOKEN_BY_MODEL: Dict[str, float] = {
    "claude-haiku-5-5": 2.78,
    "claude-sonnet-5-5": 2.0,
}


def chars_per_token_for(model: str) -> float:
    """Characters per input token assumed for ``model``'s upper estimate."""
    return _CEILING_CHARS_PER_TOKEN_BY_MODEL.get(model, _CEILING_CHARS_PER_TOKEN)


def cache_read_factor_for(model: str) -> float:
    """The fraction of ``model``'s input rate that one cache-read token is billed at."""
    return _CACHE_READ_FACTOR_BY_MODEL.get(model, _CACHE_READ_FACTOR)


class SpendCapReached(Exception):
    """The next call was not sent: it could take the run past its cap."""


class SpendCapUncounted(Exception):
    """A spend the cap cannot count was reached under a cap, so it was not sent."""


class SpendRunStopped(SpendCapReached):
    """Issue 2730: the provider said the key has no quota or billing. The run is over."""


def _status_and_body(error: Optional[BaseException]) -> Tuple[Optional[int], Any]:
    """The HTTP status and parsed error body an SDK status error carries, read by
    attribute (both the OpenAI and the Anthropic SDK name them ``status_code`` and
    ``body``). ``(None, None)`` for anything else."""
    status = getattr(error, "status_code", None)
    if isinstance(status, bool) or not isinstance(status, int):
        return None, None
    return status, getattr(error, "body", None)


def provider_rejected(error: Optional[BaseException]) -> bool:
    """True only when the provider ANSWERED the call with a 4xx status and an error
    body (quota, billing, a bad key, a bad request, a rate limit). Such a call did no
    work. A timeout (408 included), a dropped connection, any 5xx and a 4xx with no
    body are False: those may have been charged."""
    status, body = _status_and_body(error)
    return status is not None and 400 <= status < 500 and status != 408 and bool(body)


def quota_or_billing_cause(error: Optional[BaseException]) -> Optional[str]:
    """The cause to print when the provider's answer means no later call can succeed:
    HTTP 402, or HTTP 429 whose body's ``type`` or ``code`` is ``insufficient_quota``.
    ``None`` otherwise, a plain rate-limit 429 included. Fields only, never the
    message's wording."""
    status, body = _status_and_body(error)
    if status == 402:
        return "the provider answered HTTP 402 (payment required)"
    if status == 429 and isinstance(body, Mapping):
        nested = body.get("error")
        inner: Mapping[Any, Any] = nested if isinstance(nested, Mapping) else body
        if "insufficient_quota" in (inner.get("type"), inner.get("code")):
            return "the provider answered HTTP 429 insufficient_quota (no credits or quota)"
    return None


def price_for(model: str, prompt_tokens: Optional[int] = None) -> Tuple[float, float]:
    """(input, output) USD per million tokens, or ``SpendCapReached`` if unrecorded.

    ``prompt_tokens`` chooses the card for a model billed by prompt length. For such a
    model with no length given the card can't be chosen, so the call is refused, as an
    unpriced model is.
    """
    cards = _USD_PER_MTOK_BY_PROMPT_SIZE.get(model)
    if cards is not None:
        if prompt_tokens is None:
            raise SpendCapReached(
                f"REFUSED: {model!r} is priced by prompt length and no length was given, "
                "so its rate can't be chosen. Nothing was sent."
            )
        threshold, at_or_below, above = cards
        return at_or_below if prompt_tokens <= threshold else above
    for name, price in _USD_PER_MTOK.items():
        if model == name:
            return price
        # Never priced by a prefix: ``gpt-4o-audio-preview`` is not ``gpt-4o``. The one
        # sourced exception is an Anthropic model's dated snapshot.
        if (
            name in _DATED_SNAPSHOT_SHARES_PRICE
            and model.startswith(name + "-")
            and _SNAPSHOT_SUFFIX.fullmatch(model[len(name) + 1 :])
        ):
            return price
    raise SpendCapReached(
        f"REFUSED: no price recorded for model {model!r}, so its cost can't be bounded. "
        "Nothing was sent. Add its row to services/llm/spend_cap.py with the source."
    )


def _dearest_card_tokens(model: str) -> Optional[int]:
    """A prompt length that selects the model's dearer card, or None for a flat price."""
    cards = _USD_PER_MTOK_BY_PROMPT_SIZE.get(model)
    return None if cards is None else cards[0] + 1


def upper_usd(model: str, input_chars: int, max_tokens: int) -> float:
    """The most one call could cost: every input token as a cache write, full output.
    A model billed by prompt length is always estimated on its dearer card."""
    usd_in, usd_out = price_for(model, _dearest_card_tokens(model))
    tokens_in = math.ceil(max(input_chars, 0) / chars_per_token_for(model))
    return (tokens_in * usd_in * _CACHE_WRITE_FACTOR + max(max_tokens, 0) * usd_out) / 1_000_000


def usage_usd(model: str, usage: Mapping[str, int]) -> float:
    """What one call cost, from the provider's own counts. The prompt's length (every
    input token the provider counted) chooses the card where the model has two."""
    fresh = usage.get("input_tokens") or 0
    written = usage.get("cache_creation_input_tokens") or 0
    read = usage.get("cache_read_input_tokens") or 0
    usd_in, usd_out = price_for(model, fresh + written + read)
    return (
        fresh * usd_in
        + written * usd_in * _CACHE_WRITE_FACTOR
        + read * usd_in * cache_read_factor_for(model)
        + (usage.get("output_tokens") or 0) * usd_out
    ) / 1_000_000


@dataclass
class Reservation:
    model: str
    upper: float
    settled: bool = False


class SpendCap:
    """The running total for one run. Shared by every task the run starts."""

    def __init__(self, max_usd: float):
        if not isinstance(max_usd, (int, float)) or isinstance(max_usd, bool) or max_usd <= 0:
            raise ValueError("max_usd must be a number above zero")
        self.max_usd = float(max_usd)
        self.measured_usd = 0.0  # from provider token counts
        self.estimated_usd = 0.0  # calls with no usage, at their upper estimate
        self.reserved_usd = 0.0  # calls in flight
        self.calls = 0
        self.unmeasured_calls = 0
        self.rejected_calls = 0  # issue 2730: answered with a 4xx error body; count nothing
        self.stopped_cause: Optional[str] = None  # issue 2730: a quota or billing answer
        self.refused = 0
        self.input_tokens = 0
        self.output_tokens = 0
        self._lock = threading.Lock()

    @property
    def counted_usd(self) -> float:
        return self.measured_usd + self.estimated_usd

    def reserve(self, model: str, input_chars: int, max_tokens: int) -> Reservation:
        try:
            upper = upper_usd(model, input_chars, max_tokens)
        except SpendCapReached:
            with self._lock:
                self.refused += 1
            raise
        with self._lock:
            committed = self.counted_usd + self.reserved_usd
            if self.stopped_cause:
                # Issue 2730: one quota or billing answer is enough; nothing more is sent.
                self.refused += 1
                raise SpendRunStopped(
                    f"STOPPED: {self.stopped_cause}, so the run is over. Nothing was sent."
                )
            if self.refused:
                # A refused call ends the run (Arch 2026-11-16): its rows are not
                # counted, so nothing more is sent on its behalf.
                self.refused += 1
                raise SpendCapReached(
                    "REFUSED: an earlier call in this run was refused at the cap, so the "
                    "run is over. Nothing was sent."
                )
            if committed + upper > self.max_usd:
                self.refused += 1
                raise SpendCapReached(
                    f"REFUSED: this call could cost up to ${upper:.4f}; ${committed:.4f} is "
                    f"already counted against the ${self.max_usd:.2f} cap. Nothing was sent."
                )
            self.reserved_usd += upper
            self.calls += 1
        return Reservation(model=model, upper=upper)

    def settle(
        self,
        reservation: Reservation,
        usage: Optional[Mapping[str, int]],
        error: Optional[BaseException] = None,
    ) -> None:
        """Swap the estimate for the measured cost. No usage keeps the estimate, unless
        ``error`` shows the provider answered with a 4xx error body (issue 2730): that
        call counts nothing. A quota or billing answer also stops the run."""
        with self._lock:
            if reservation.settled:
                return
            reservation.settled = True
            self.reserved_usd = max(0.0, self.reserved_usd - reservation.upper)
            if not usage and provider_rejected(error):
                self.rejected_calls += 1
                cause = quota_or_billing_cause(error)
                if cause and not self.stopped_cause:
                    self.stopped_cause = cause
                return
            if usage:
                self.measured_usd += usage_usd(reservation.model, usage)
                self.input_tokens += (
                    (usage.get("input_tokens") or 0)
                    + (usage.get("cache_creation_input_tokens") or 0)
                    + (usage.get("cache_read_input_tokens") or 0)
                )
                self.output_tokens += usage.get("output_tokens") or 0
            else:
                self.estimated_usd += reservation.upper
                self.unmeasured_calls += 1

    def marks(self) -> Tuple[int, int]:
        """Read before a call; hand to :meth:`outcome_since` after it failed."""
        return self.rejected_calls, self.unmeasured_calls

    def outcome_since(self, marks: Tuple[int, int]) -> str:
        """Issue 2730: how the one call made since ``marks`` was counted, for a sender
        that sends one call at a time. ``rejected_no_charge``: the provider answered
        with a 4xx error body, nothing counted. ``unknown_outcome``: it failed some
        other way and its upper estimate is counted. ``not_sent``: neither moved (the
        cap refused it, or it never reached a provider leg)."""
        if self.rejected_calls > marks[0]:
            return "rejected_no_charge"
        if self.unmeasured_calls > marks[1]:
            return "unknown_outcome"
        return "not_sent"

    def cost_line(self) -> str:
        """The line a run prints at its end. Same shape as router_batch.py's."""
        line = (
            f"COST: ${self.measured_usd:.4f} from the provider's token counts "
            f"({self.calls - self.unmeasured_calls} calls, {self.input_tokens} input and "
            f"{self.output_tokens} output tokens), against the ${self.max_usd:.2f} cap."
        )
        if self.unmeasured_calls:
            line += (
                f" {self.unmeasured_calls} more calls returned no token counts and are "
                f"counted at their upper estimate, ${self.estimated_usd:.4f}."
            )
        if self.rejected_calls:
            line += (
                f" {self.rejected_calls} more calls were answered with a 4xx error by the "
                "provider and count nothing."
            )
        if self.stopped_cause:
            line += f" STOPPED: {self.stopped_cause}."
        if self.refused:
            line += f" {self.refused} calls were refused and not sent."
        return line


_cap: ContextVar[Optional[SpendCap]] = ContextVar("llm_spend_cap", default=None)


def current_cap() -> Optional[SpendCap]:
    return _cap.get()


@contextlib.contextmanager
def spend_cap(max_usd: float) -> Iterator[SpendCap]:
    """Bind a cap for this block. Tasks started inside it share the same total."""
    cap = SpendCap(max_usd)
    token = _cap.set(cap)
    try:
        yield cap
    finally:
        _cap.reset(token)


def reserve_call(model: str, input_chars: int, max_tokens: int) -> Optional[Reservation]:
    """Called by a provider leg before it sends. ``None`` when no cap is bound."""
    cap = _cap.get()
    if cap is None:
        return None
    return cap.reserve(model, input_chars, max_tokens)


def settle_call(
    reservation: Optional[Reservation],
    usage: Optional[Mapping[str, int]],
    error: Optional[BaseException] = None,
) -> None:
    """Called by a provider leg after the call, measured or not. ``error`` is what the
    call raised, when it raised (issue 2730)."""
    if reservation is None:
        return
    cap = _cap.get()
    if cap is not None:
        cap.settle(reservation, usage, error)


def refuse_uncounted(what: str) -> None:
    """For a spend site that reports no cost (embeddings): refuse it under a cap."""
    cap = _cap.get()
    if cap is not None:
        with cap._lock:
            cap.refused += 1
        raise SpendCapUncounted(
            f"REFUSED: {what} has no cost count, so a capped run can't include it. "
            "Nothing was sent."
        )


# ---------------------------------------------------------------------------
# Issue 2547: the ACCOUNT cap. A person's own key, counted per account per period.
#
# Same price table, same two hooks in the provider legs (Arch, mails 01M95W583A and
# 01M95YAPBQ). What differs from the run cap above:
# - the total is stored (``services.llm.account_spend_store``), one row per account,
#   and rolls over when the row's period differs from the current one;
# - a refusal is per call: a raised limit or a new period lets the next call through;
# - reservations for calls in flight are held in memory only, so a crash can't leave
#   one stuck; two turns at once can run over by at most their own calls;
# - a count that can't be read refuses the call (``AccountSpendUnreadable``);
# - a call that was sent and can't be recorded keeps its amount in memory, is added at
#   the next successful write, and is logged by account id (HOST, mail 01M95WZ432);
# - a call the provider refused as "model not available to this key" settles at zero,
#   because it is known not to be billed (Arch 01M965YEKY, HOST 01M965Z5V3).
# An unbound account (an anonymous header key, a seat's run, a shadow task) is outside
# this cap by design.
# ---------------------------------------------------------------------------

# xian, 2026-12-06 (relayed by Exec): the default limit is $10 a day.
ACCOUNT_DEFAULT_CAP_USD = 10.00
ACCOUNT_PERIOD = "day"
ACCOUNT_WARN_FRACTION = 0.80


class AccountSpendCapReached(SpendCapReached):
    """The call was not sent: it could take the account past its limit for the period.
    ``part_way`` is True when an earlier call in the same turn was already sent."""

    def __init__(self, message: str, *, part_way: bool):
        super().__init__(message)
        self.part_way = part_way


class AccountSpendUnreadable(SpendCapUncounted):
    """The call was not sent: the account's count could not be read."""

    def __init__(self, message: str, *, part_way: bool):
        super().__init__(message)
        self.part_way = part_way


@dataclass
class AccountCount:
    counted_usd: float  # measured plus estimated, for the CURRENT period
    cap_usd: float  # the person's own limit, or the default


@dataclass
class AccountReservation:
    account_id: str
    period_key: str
    model: str
    upper: float
    settled: bool = False
    # Issue 2651: which provider leg sent the call, set by the leg itself and never
    # guessed from the model's name. None (an embedding, an older caller) writes no
    # split row, and the amount shows as "not split by model".
    provider: Optional[str] = None


@dataclass
class CallReservation:
    """What a provider leg holds between asking and reporting: either half may be None."""

    run: Optional[Reservation] = None
    account: Optional[AccountReservation] = None


_account_lock = threading.Lock()
_account_reserved: Dict[str, float] = {}  # calls in flight, by account
_account_unrecorded: Dict[str, Tuple[float, float]] = {}  # (measured, estimated) owed to the row


def _account_store():  # type: ignore[no-untyped-def]
    from services.llm import account_spend_store

    return account_spend_store


def account_committed_in_memory(account_id: str) -> float:
    """Dollars this process holds for the account that the stored row doesn't show yet."""
    with _account_lock:
        owed = _account_unrecorded.get(account_id, (0.0, 0.0))
        return _account_reserved.get(account_id, 0.0) + owed[0] + owed[1]


async def reserve_account_call(
    model: str, input_chars: int, max_tokens: int, *, provider: Optional[str] = None
) -> Optional[AccountReservation]:
    """Ask before a send on a person's key. ``None`` when no account is bound."""
    from services.llm.request_key import request_account_id, request_turn_spend

    account_id = request_account_id()
    turn = request_turn_spend()
    if not account_id or turn is None:
        return None
    part_way = turn.paid_calls > 0
    if turn.refused is not None:
        # One refusal ends the turn's model calls (the next turn starts fresh), so a
        # smaller call can't slip through after a larger one was refused.
        raise _refusal(turn.refused, part_way=turn.refused_part_way)
    upper = upper_usd(model, input_chars, max_tokens)  # an unpriced model is refused
    store = _account_store()
    try:
        if turn.period_key is None:
            turn.period_key = await store.current_period_key(account_id)
        count = await store.read(account_id, turn.period_key)
    except Exception as error:  # fail closed: a count that can't be read sends nothing
        _log_account("account_spend_read_failed", account_id, error)
        turn.refused, turn.refused_part_way = "unreadable", part_way
        raise _refusal("unreadable", part_way=part_way) from error
    with _account_lock:
        owed = _account_unrecorded.get(account_id, (0.0, 0.0))
        committed = count.counted_usd + _account_reserved.get(account_id, 0.0) + owed[0] + owed[1]
        if committed + upper > count.cap_usd:
            turn.refused, turn.refused_part_way = "cap", part_way
            raise _refusal("cap", part_way=part_way)
        _account_reserved[account_id] = _account_reserved.get(account_id, 0.0) + upper
    turn.paid_calls += 1
    return AccountReservation(
        account_id=account_id,
        period_key=turn.period_key,
        model=model,
        upper=upper,
        provider=provider,
    )


def _refusal(kind: str, *, part_way: bool) -> Exception:
    if kind == "cap":
        return AccountSpendCapReached(
            "REFUSED: this call could take the account past its spending limit for the "
            "period. Nothing was sent.",
            part_way=part_way,
        )
    return AccountSpendUnreadable(
        "REFUSED: the account's spend count could not be read. Nothing was sent.",
        part_way=part_way,
    )


async def precheck_account_turn() -> Optional[str]:
    """Asked once by a route before a turn runs, inside the key binding. Returns
    ``"cap"`` when the account is already at or past its limit, ``"unreadable"`` when
    its count can't be read, and None to let the turn run (also when no account is
    bound). It fixes the turn's period key, so the check, every reserve and every
    settle in the turn count in the same day."""
    from services.llm.request_key import request_account_id, request_turn_spend

    account_id = request_account_id()
    turn = request_turn_spend()
    if not account_id or turn is None:
        return None
    store = _account_store()
    try:
        if turn.period_key is None:
            turn.period_key = await store.current_period_key(account_id)
        count = await store.read(account_id, turn.period_key)
    except Exception as error:  # silent-ok: not silent, the caller gets "unreadable" and refuses the turn; logged by account id
        _log_account("account_spend_read_failed", account_id, error)
        return "unreadable"
    if count.counted_usd + account_committed_in_memory(account_id) >= count.cap_usd:
        return "cap"
    return None


def _release_account(reservation: AccountReservation) -> bool:
    """Drop the in-flight hold. False when it was already settled."""
    with _account_lock:
        if reservation.settled:
            return False
        reservation.settled = True
        left = _account_reserved.get(reservation.account_id, 0.0) - reservation.upper
        if left > 1e-12:
            _account_reserved[reservation.account_id] = left
        else:
            _account_reserved.pop(reservation.account_id, None)
        return True


async def settle_account_call(
    reservation: Optional[AccountReservation],
    usage: Optional[Mapping[str, int]],
    *,
    not_billed: bool = False,
) -> None:
    """Report after the call. Usage gives the measured cost; none keeps the estimate;
    ``not_billed`` (the provider refused the model to this key) counts nothing."""
    if reservation is None or not _release_account(reservation):
        return
    if not_billed:
        return
    measured = usage_usd(reservation.model, usage) if usage else 0.0
    estimated = 0.0 if usage else reservation.upper
    account_id = reservation.account_id
    # Issue 2651: this call's OWN amount, taken before the owed amounts are added, so an
    # earlier call's dollars never land on whichever model settles next.
    own_measured, own_estimated = measured, estimated
    with _account_lock:
        owed = _account_unrecorded.pop(account_id, (0.0, 0.0))
    measured += owed[0]
    estimated += owed[1]
    try:
        crossed = await _account_store().add(
            account_id,
            reservation.period_key,
            measured,
            estimated,
            default_cap_usd=ACCOUNT_DEFAULT_CAP_USD,
            warn_fraction=ACCOUNT_WARN_FRACTION,
        )
    except Exception as error:  # silent-ok: the call was already sent; its amount is kept in memory, added at the next write and logged (HOST, mail 01M95WZ432), so the reply is not lost to a count failure
        # The call was sent and cost money. Keep its amount here and add it at the next
        # write that works; say so in the log by account id only.
        with _account_lock:
            again = _account_unrecorded.get(account_id, (0.0, 0.0))
            _account_unrecorded[account_id] = (again[0] + measured, again[1] + estimated)
        _log_account("account_spend_write_failed", account_id, error)
        return
    await _add_split(reservation, own_measured, own_estimated)
    if crossed is not None:
        from services.llm.request_key import request_account_id, request_turn_spend

        turn = request_turn_spend()
        if turn is not None and request_account_id() == account_id:
            turn.warning_percent = crossed


async def _add_split(
    reservation: AccountReservation, own_measured: float, own_estimated: float
) -> None:
    """Issue 2651: after the total is written, add this call's own dollars to its
    provider-and-model row. Display only; nothing here can change the total."""
    if not reservation.provider or (own_measured <= 0.0 and own_estimated <= 0.0):
        return
    try:
        await _account_store().add_split(
            reservation.account_id,
            reservation.period_key,
            reservation.provider,
            reservation.model,
            own_measured,
            own_estimated,
        )
    except Exception as error:  # silent-ok: the split is display only and the total is already written (Arch, mail 01M9PDCF24); the amount then shows as "not split by model", and the failure is logged by account id
        _log_account("account_spend_split_write_failed", reservation.account_id, error)


def _log_account(event: str, account_id: str, error: BaseException) -> None:
    import structlog

    structlog.get_logger(__name__).warning(
        event, account_id=account_id, error_type=type(error).__name__
    )


async def areserve_call(
    model: str, input_chars: int, max_tokens: int, *, provider: Optional[str] = None
) -> CallReservation:
    """The provider legs' one question before a send: the account cap, then the run cap.
    ``provider`` is the leg's own name (issue 2651), kept for the day's split."""
    account = await reserve_account_call(model, input_chars, max_tokens, provider=provider)
    try:
        run = reserve_call(model, input_chars, max_tokens)
    except BaseException:
        if account is not None:
            _release_account(account)  # not sent, so nothing to count
        raise
    return CallReservation(run=run, account=account)


async def asettle_call(
    reservation: CallReservation,
    usage: Optional[Mapping[str, int]],
    *,
    not_billed: bool = False,
    error: Optional[BaseException] = None,
) -> None:
    """The legs' one report after a call. The run cap keeps its estimate for a failed
    call unless ``error`` shows the provider answered it with a 4xx error body (issue
    2730); the account cap counts nothing for ``not_billed`` and is otherwise unchanged."""
    settle_call(reservation.run, usage, error)
    await settle_account_call(reservation.account, usage, not_billed=not_billed)
