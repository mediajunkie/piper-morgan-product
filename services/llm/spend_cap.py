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
from typing import Dict, Iterator, Mapping, Optional, Tuple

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
    "gpt-4o-mini": (0.15, 0.60),
    "gpt-4o": (2.50, 10.00),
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
_CEILING_CHARS_PER_TOKEN_BY_MODEL: Dict[str, float] = {
    "claude-haiku-5-5": 2.78,
}


def chars_per_token_for(model: str) -> float:
    """Characters per input token assumed for ``model``'s upper estimate."""
    return _CEILING_CHARS_PER_TOKEN_BY_MODEL.get(model, _CEILING_CHARS_PER_TOKEN)


class SpendCapReached(Exception):
    """The next call was not sent: it could take the run past its cap."""


class SpendCapUncounted(Exception):
    """A spend the cap cannot count was reached under a cap, so it was not sent."""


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
        + read * usd_in * _CACHE_READ_FACTOR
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

    def settle(self, reservation: Reservation, usage: Optional[Mapping[str, int]]) -> None:
        """Swap the estimate for the measured cost. No usage keeps the estimate."""
        with self._lock:
            if reservation.settled:
                return
            reservation.settled = True
            self.reserved_usd = max(0.0, self.reserved_usd - reservation.upper)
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


def settle_call(reservation: Optional[Reservation], usage: Optional[Mapping[str, int]]) -> None:
    """Called by a provider leg after the call, measured or not."""
    if reservation is None:
        return
    cap = _cap.get()
    if cap is not None:
        cap.settle(reservation, usage)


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
