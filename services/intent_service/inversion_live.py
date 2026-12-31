"""#1595 Phase 2.2 flip-1 — the LIVE inversion routing consult (per-category flag).

This module is the reviewed act the Phase-1 no-execution boundary promised:
the ONE production module besides the shadow observer allowed to consume the
constrained router (``TestInversionShadowNoExecutionBoundary`` names exactly
this file in its allowlist — a named module, never a pattern). The dispatch
layer (``services/intent/intent_service.py``) stays structurally blind to
``RoutingDecision``: it calls :func:`consult_inversion_live` and receives a
fully-formed ``Intent`` or ``None``, nothing else.

Scope (the #1663 contract addendum, Arch 2026-08-19, binding):

- **Flip-1 only** — zero-armed-state READ categories. An ARMED turn (a
  pending offer popped at the seam this turn, a bare affirmative that just
  bound to a contextual offer, or a snapshot showing a pending offer /
  active guided process / draft-in-compose) NEVER takes the inversion path:
  the consult skips BEFORE any LLM call and the legacy chain runs unchanged.
  The seam-consumption amendment (armed emissions as validated hints) builds
  with the first armed-capable flip, not here.
- **DEFAULT-EMPTY flag set** — ``PIPER_INVERSION_LIVE_CATEGORIES`` unset or
  empty ⇒ :func:`consult_inversion_live` returns ``None`` with ZERO work
  (no snapshot assembly, no grammar derivation, no LLM call, no log line):
  routing is byte-identical to the pre-flip chain. Revert = unset. Nothing
  in code names a live category.
- **THREE NAMING SURFACES, one flag** (#1667, Lead decision 2026-08-20 —
  env var name KEPT, semantics widened). A token in the flag set may name:
  a **flip group** (``read_status`` / ``read_referent`` / ``read_synthesis``
  / ``read_temporal`` — wave 2, #1595 epic-0 scope doc, 2026-09-25: reads
  whose answer is a time window the user expressed or implied, held out of
  wave 1 because time faces were unowned, unblocked by #1887's timezone
  resolver — / ``read_strategic`` — wave 3, #1595 epic-0 scope doc,
  2026-09-25: reads that produce a plan, a priority ordering, a pattern, or
  generated content over the user's own material, deliberately not folded
  into wave 1's three classes (grouping them then would have redefined
  those names) — declared on the rail entry, ``WorkflowEntry.flip_group``; this
  is how a WAVE flips), an **individual operation** (``show_standup`` — a surgical
  one-op flip that needs no group), or an **ACTION_REGISTRY category**
  (``QUERY`` — flip-1's original unit, still valid wherever it exists).
  Matching is case-insensitive and the three vocabularies are disjoint in
  practice (categories are single uppercase words, operations and groups are
  snake_case; an operation named e.g. ``query`` would be the collision to
  watch, and none exists). Why the widening: registry categories addressed
  **23 of 93** rail READ operations — 70 had no category at all, so the
  wave-1 scope was not expressible in the flag that was supposed to express
  it. The flip unit now lives where the operation's identity lives.
  ⚠️ An operation with NO group is not thereby safe: if it carries a
  registry category, naming that CATEGORY still sweeps it in. ``--audit``
  states this per-op rather than implying "ungrouped ⇒ unreachable".
- **The rail does what it always did** — a dispatchable decision becomes an
  ``Intent`` that flows into the SAME #1124 action-dispatch rail the
  classifier feeds (``if intent.action in get_action_workflows()``). No new
  dispatch site (the #1124 ratchet is untouched); the router only chooses
  the key. Dispatch requires ALL of:
    1. the decision outcome is ``operation`` (REFUSED / error / NONE /
       CLARIFY all fall through to legacy, logged);
    2. the operation is NAMED LIVE by one of the three surfaces above — its
       own name (or its canonical alias), its rail entry's ``flip_group``,
       or its ACTION_REGISTRY category (alias-resolved via the registry-
       derived grammar — the Phase-1 scorer's ``_op_category_map`` idiom).
       The matching surface is logged as ``live_match`` so telemetry says
       WHICH one held, never just that something did;
    3. ``confidence >= PIPER_INVERSION_LIVE_MIN_CONFIDENCE`` (default 0.8);
    4. the operation is a rail key (``get_action_workflows``) whose declared
       effect is ``EffectClass.READ`` — **or** which is an individually
       verified NAMED WRITE on ``FLIP_WRITE_ALLOWLIST`` (#1677, Arch ruling
       2026-08-25, PM-chosen 2026-08-28). This guard is LOAD-BEARING, not
       belt: ACTION_REGISTRY files ``create_issue`` (WRITE) and
       ``close_issue`` (DESTRUCTIVE) under QUERY, so a category flag alone
       cannot be a READ guarantee. **An UNALLOWLISTED write can never flip
       via this module regardless of configuration** — the allowlist is a
       named list of reviewed operations, deliberately NOT a relaxation of
       the class check, because the class check is what catches an operation
       that lies about its own effect. (#1667 adds a SECOND, structural
       guarantee upstream: a non-READ entry cannot be constructed with a
       ``flip_group`` unless it declares an allowlisted key —
       ``WorkflowEntry.__post_init__`` raises. Both points consult the same
       constant and move together. This condition remains the belt, and
       remains the only guard for the category and operation-name surfaces.)
       ⚠️ Consequence worth stating rather than leaving to be discovered: an
       allowlisted write is reachable by ANY of the three naming surfaces
       that name it — ``create_todo`` carries registry category EXECUTION, so
       flipping the CATEGORY token ``EXECUTION`` sweeps it in too, not only
       the operation token. The allowlist bounds WHICH writes, never WHICH
       surface.
- **Honesty + telemetry** — every consult that reaches the router logs ONE
  structured ``inversion_live_decision`` line: route chosen, reason when
  legacy, operation/category/confidence/threshold, snapshot presence and
  field errors, and the flip's disagreement telemetry — for flip-1 the
  legacy comparison is the DETERMINISTIC pre-classifier only (surface 1,
  ``PreClassifier.pre_classify`` — no second LLM call; a turn the
  pre-classifier would not have claimed compares as ``None``/incomparable,
  and the standing post-turn shadow observer remains the deep comparison).
  Armed skips log the same event with an ``armed_*`` reason and no router
  fields. A transport-level router failure (outcome ``error``) logs at
  WARNING and falls through — an inversion error must never break the turn
  (#1423 discipline; the call site in intent_service.py adds its own
  belt-catch around this whole function).
- **Multi-intent siblings** (#1595 unit 4, 2026-09-26, Arch-ruled shape (ii))
  — a turn surface 1 SPLITS is no longer routed as one whole-message
  operation (that was #1896: the other half was silently dropped) and no
  longer merely stands down. The whole-message consult still stands down
  (``multi_intent_split_stand_down``); the dispatch layer then splits the turn
  with the SAME deterministic splitter, derives each sibling's own text
  segment from the claim spans surface 1 now retains
  (:func:`sibling_segments` — no second regex pass, no new pattern literal),
  and calls THIS function once per segment with ``multi_intent_sibling`` set.
  A sibling consult is not a relaxed consult: all four dispatch conditions
  hold per sibling, ``None`` leaves that sibling on its surface-1 Intent, and
  the resulting siblings run SEQUENTIALLY through the ONE existing #1124 rail
  — no second dispatch site, no orchestrator leg (the orchestrator dispatches
  by CATEGORY through ``CanonicalHandlers`` and never touches the rail, which
  is why option (a) was unbuildable: 0 of 127 rail keys clear its gate). The
  sequencing is Arch's three rules (2026-09-26): READ siblings first in
  message order, then the FIRST write/destructive sibling; a sibling that arms
  a pending action ENDS the turn and every sibling after it is NAMED in the
  reply rather than queued; no sibling's result feeds another's arguments.
- **The "plan" outcome** (#1595 unit 4b, 2026-09-27, #1897/#1606) — ADDITIVE
  to the sibling mechanism above, for the turns unit 4 cannot reach: surface
  1's splitter is read-lane-only (the #1527/#1756/#1794/#1881 guards make it
  decline a destructive ask outright), so a message like "what are my todos
  and delete my hydrate reminder" never SPLITS at all and unit 4 never
  engages. The router's grammar (``inversion_router.py``) may answer such a
  message with ``outcome="plan"`` — 2+ DISTINCT operations, in order — instead
  of one operation. When the whole-message consult decodes a plan
  (``multi_intent_sibling`` is ``None``), EVERY element is validated against
  the identical four dispatch conditions a single operation is
  (:func:`_resolve_plan_for_dispatch`) — all-or-nothing, no partial plan. A
  fully-validated plan is handed off exactly the way the split stand-down is:
  this consult still returns ``None`` (no single ``Intent`` can represent 2+
  operations), and publishes ``reason=PLAN_STAND_DOWN`` plus
  ``LiveRouteProvenance.plan_operations`` for the rail loop
  (``services/intent/intent_service.py``) to peek and dispatch — the SAME
  sequential rail loop unit 4 built, generalized to accept a plan's elements
  as ANOTHER source of ordered "sibling" decisions alongside
  ``sibling_segments``' surface-1-derived ones. A sibling consult asking for
  a NESTED plan is unsupported and declines (``plan_in_sibling_unsupported``)
  — no segment-within-a-segment mechanism exists, and none was built for
  this unit. Known gap, not hidden: a plan element carries no independent
  text SEGMENT of its own (unlike a real sibling, whose segment is a slice of
  the user's actual words) — the rail loop's deferred-sibling line and any
  future confirm copy that would want to quote "what the user said" for a
  plan element instead uses that element's own ``rationale`` (or, absent
  one, its operation name) as the label. This is honest, not broken — the
  turn still pauses/defers correctly — but it is a materially different kind
  of label than the split path's literal quoted words, and is called out
  here so nobody assumes parity that was not built.
- **Routing provenance for the post-turn observer** (#1668) — the consult
  publishes its own decision to a per-turn ``ContextVar``
  (:class:`LiveRouteProvenance`, read via
  :func:`consume_live_route_provenance`). The dispatch layer takes it and
  passes it EXPLICITLY to ``maybe_schedule_shadow_check``, which uses it to
  pick the observer's mode: an inversion-routed turn gets the LEGACY
  COUNTERFACTUAL (what the old chain would have done — the flip's signal),
  a legacy-routed turn gets the unchanged router shadow. Nothing downstream
  routes on this record; it is telemetry provenance only.

Config resolution mirrors ``inversion_shadow.shadow_enabled()``: plain env
reads at CALL time, never import time — flipping a category live or reverting
is an environment change with no restart-order sensitivity, and tests can
monkeypatch the environment directly.

EffectClass: n/a for this module itself — it dispatches nothing; it returns
an ``Intent`` whose only consumers are the existing rail + category chain,
and it structurally cannot select anything but a declared-READ rail entry.
"""

from __future__ import annotations

import hashlib
import os
import time
from contextvars import ContextVar
from dataclasses import dataclass
from typing import Any, Dict, List, Optional, Tuple

import structlog

from services.domain.models import Intent
from services.shared_types import EffectClass, IntentCategory

logger = structlog.get_logger(__name__)

_TRUTHY = {"1", "true", "on", "yes"}

# Conservative default: the router's self-reported confidence must clear this
# before a live dispatch. Deliberately ABOVE the shadow lane's typical agree
# band so early flips prefer false-legacy (safe, telemetered) over
# false-dispatch. Operator-tunable per deploy via the env var below.
DEFAULT_MIN_CONFIDENCE = 0.8

LIVE_CATEGORIES_ENV = "PIPER_INVERSION_LIVE_CATEGORIES"
MIN_CONFIDENCE_ENV = "PIPER_INVERSION_LIVE_MIN_CONFIDENCE"

# #1970 (ADR-080 D1/D6 step 1): the live-flag TOKEN that turns on consumption
# of context["inversion_framing"] at the three threaded call sites
# (consent_gate.evaluate_consent via the rail's consent block, the
# collaboration-gate log line, drafted_issue.is_command_shaped). Read through
# live_categories() below — the SAME helper every other flip-group/category
# token in this module uses — never a second, ad hoc os.environ parse.
# Absent (the default): the hint is still parsed and carried on the Intent,
# but IGNORED everywhere — today's behavior, byte-for-byte.
FRAMING_HINT_TOKEN = "framing_hint"


# ── #1668: the turn's routing PROVENANCE, published by the consult itself ────
#
# The post-turn shadow observer needs to know HOW this turn was routed so it
# can pick its mode (re-route vs legacy counterfactual). That fact is known in
# exactly one place — the consult that decided it — and re-deriving it anywhere
# else would be a guess. So the consult records its own result here and the
# dispatch layer hands the record to the observer EXPLICITLY (a kwarg on
# ``maybe_schedule_shadow_check``); the observer never reaches back for it.
#
# ContextVar (not an attribute on the service) because a turn is a Task: each
# request runs in its own asyncio Task with its own copied Context, so two
# concurrent turns cannot see each other's provenance. Within one turn,
# ``process_intent`` and ``_process_intent_internal`` are the same Task, so the
# value set by the consult is visible to the shadow call site after the await.
@dataclass(frozen=True)
class LiveRouteProvenance:
    """How ONE turn was routed, as recorded by :func:`consult_inversion_live`.

    ``routed_live`` False (or a ``None`` record) means the legacy chain
    answered the turn — armed skip, fall-through, or the consult never ran.

    ``plan_operations`` (#1595 unit 4b, #1897): set ONLY when the
    whole-message consult decoded a ``"plan"`` decision whose EVERY element
    passed the same four dispatch conditions a single operation is checked
    against (:func:`_resolve_plan_for_dispatch`). Each tuple element is
    ``{"operation", "canonical", "args", "confidence", "rationale",
    "intent_category", "category", "flip_group", "live_match"}`` — everything
    ``services/intent/intent_service.py``'s unit-4 rail loop needs to build
    one ``Intent`` per plan element without re-deriving any of it. Mirrors the
    #1896 split stand-down's own hand-off shape: this consult never dispatches
    a plan directly (no single ``Intent`` can represent 2+ operations), it
    publishes ``reason=PLAN_STAND_DOWN`` plus this field, and the rail loop
    (peek, not take — same coupling as the split path) is the sole consumer.
    """

    routed_live: bool
    operation: Optional[str] = None
    canonical: Optional[str] = None
    category: Optional[str] = None
    live_match: Optional[str] = None
    confidence: Optional[float] = None
    reason: Optional[str] = None
    snapshot_present: bool = False
    plan_operations: Optional[Tuple[Dict[str, Any], ...]] = None
    #: Issue 2860 (Arch, mail 01MATJAGRNS6Q6T1J3NT700HAW): the router's arguments for
    #: a single route it answered under the floor (``reason="sub_threshold"``), and
    #: None on every other reason and on plans. Read only to choose between two
    #: replies that both store nothing (``below_floor_create``); never written from,
    #: never used to fill a title or a date. Per turn and in memory, as the record is.
    below_floor_args: Optional[Dict[str, Any]] = None


_LIVE_ROUTE: ContextVar[Optional[LiveRouteProvenance]] = ContextVar(
    "piper_inversion_live_route", default=None
)


def peek_live_route_provenance() -> Optional[LiveRouteProvenance]:
    """Read this turn's routing provenance WITHOUT taking it (#1595 unit 4).

    The multi-intent sibling path needs to know that the whole-message consult
    just stood down FOR THE SPLIT REASON — that is the single condition under
    which the #1896 stand-down is lifted, and reading it here is what couples
    the lift to the stand-down instead of re-deriving "is this a split turn?"
    with a second deterministic probe on every flagged turn. A peek, never a
    take: ``process_intent``'s shadow gate remains the one CONSUMER.
    """
    return _LIVE_ROUTE.get()


def publish_live_route_provenance(record: Optional[LiveRouteProvenance]) -> None:
    """Set this turn's routing provenance (#1595 unit 4).

    The multi-intent path runs N consults, each of which publishes its own
    record and each of which the caller takes; the LAST one would otherwise be
    what the post-turn observer reads, which is a lie about a turn several
    siblings routed. The caller republishes the record that actually describes
    the turn (the first sibling routed live, else the stand-down record it
    started from) before returning.
    """
    _LIVE_ROUTE.set(record)


def consume_live_route_provenance() -> Optional[LiveRouteProvenance]:
    """Take (and clear) this turn's routing provenance.

    One-shot by design: the record belongs to the turn that produced it, so a
    reader who takes it leaves nothing behind for the next turn to misread.
    ``consult_inversion_live`` also clears on entry, so a turn that never
    reaches a decision cannot inherit a stale record either.
    """
    record = _LIVE_ROUTE.get()
    if record is not None:
        _LIVE_ROUTE.set(None)
    return record


def live_categories() -> frozenset[str]:
    """The flip set — comma-separated names, case-insensitive, normalized to
    upper case.

    Each token may name a **flip group** (``read_status``), an **individual
    operation** (``show_standup``), or an **ACTION_REGISTRY category**
    (``QUERY``) — see the module docstring's three-surface note (#1667). The
    env var name and this function's name are KEPT from flip-1 (the semantics
    widened, not the switch), so every existing deploy string keeps working
    byte-for-byte.

    A fourth kind, **feature tokens**, rides the same variable so there is one
    secret to flip: ``FRAMING_HINT`` (#1970, consent framing hint) — NOT a
    routing surface. It names no group, operation or category, so anything
    that counts or mirrors the live set must list it as non-routing by name
    (Arch 2026-10-10), never as a 14th routing token.

    DEFAULT-EMPTY: unset/empty means the flip is fully off and the consult
    does zero work. Read at call time (the shadow-flag idiom)."""
    raw = os.environ.get(LIVE_CATEGORIES_ENV, "")
    return frozenset(t.strip().upper() for t in raw.split(",") if t.strip())


def framing_hint_enabled() -> bool:
    """#1970: is consumption of ``context["inversion_framing"]`` live? Reads
    the live flag through :func:`live_categories` — the module's one parse
    of ``PIPER_INVERSION_LIVE_CATEGORIES`` — rather than a second env read,
    so the flag has exactly one source of truth."""
    return FRAMING_HINT_TOKEN.upper() in live_categories()


def resolve_framing_hint(intent: Any) -> Optional[str]:
    """The #1970 hint carried on an Intent's context, gated on BOTH
    conditions at once — the live flag token AND the context key actually
    being present — so every consumer reads through one function instead of
    re-deriving the gate per call site. Returns the RAW value (possibly
    invalid); validating it against the gate's vocabulary is
    ``consent_gate``'s job (the decision layer), not this flag-and-context
    read."""
    if not framing_hint_enabled():
        return None
    context = getattr(intent, "context", None) or {}
    return context.get("inversion_framing")


def resolve_live_match(
    *,
    operation: Optional[str],
    canonical: Optional[str],
    flip_group: Optional[str],
    category: Optional[str],
    cats: frozenset[str],
) -> Optional[str]:
    """Which naming surface (if any) puts this operation in the live set.

    Returns ``"operation"`` / ``"group"`` / ``"category"`` / ``None``.

    The order is REPORTING precedence, not policy: any single match makes the
    operation live, so the checks cannot conflict — the order only decides
    which surface gets NAMED in telemetry when more than one matches, most
    specific first. (m-43: a flip that says "live" without saying by what is
    a flip nobody can revert precisely.)
    """
    for name in (operation, canonical):
        if name and name.upper() in cats:
            return "operation"
    if flip_group and flip_group.upper() in cats:
        return "group"
    if category and category.upper() in cats:
        return "category"
    return None


def _effect_guard_passes(entry: Any, op: Optional[str], canonical: Optional[str]) -> bool:
    """The dispatch-time half of the #1677 effect guard (the constructor guard
    in ``WorkflowEntry.__post_init__`` is the structural half — they consult
    the SAME ``FLIP_WRITE_ALLOWLIST`` and were changed in the same commit,
    per Arch's ruling: relaxing one and not the other leaves a gap between
    what is checked and what is enforced).

    READ passes, unchanged — flip-1's contract. A non-READ entry passes ONLY
    if BOTH hold:

    - the entry DECLARES an allowlisted ``flip_write_allowlist_key``
      (``flip_write_allowed``), i.e. someone ran Arch's three verification
      conditions on it and wrote the name down; and
    - the operation being routed on THIS turn IS that name (or resolves to it
      canonically). One entry object serves an alias family — create_todo /
      add_todo / new_todo share this object — so the declaration alone says
      "this entry was reviewed", not "this name was". The reviewed name is
      the one that flips.

    Everything the guard caught before, it still catches: ``create_issue``
    (WRITE, filed under QUERY in ACTION_REGISTRY) declares no key, so naming
    it — or its category — still cannot flip it.
    """
    from services.intent_service.workflow_dispatcher import flip_write_allowed

    if entry.effect == EffectClass.READ:
        return True
    if not flip_write_allowed(entry):
        return False
    return entry.flip_write_allowlist_key in {op, canonical}


def unrecognized_flag_tokens(cats: frozenset[str], grammar: Any) -> list[str]:
    """Flag tokens that name NOTHING — not a known group, not a rail key or
    grammar alias, not an ACTION_REGISTRY category.

    A typo'd token is otherwise perfectly silent: the wave simply doesn't
    flip, and the telemetry line looks like a normal fall-through. Computed
    only on a consult that is already logging (so the default-empty
    zero-work pin is untouched) and reported on the decision line.
    """
    from services.intent_service.action_registry import ACTION_REGISTRY
    from services.intent_service.workflow_dispatcher import (
        FLIP_GROUPS,
        get_action_workflows,
    )

    known = {g.upper() for g in FLIP_GROUPS}
    known |= {k.upper() for k in get_action_workflows()}
    aliases = getattr(grammar, "alias_to_canonical", {}) or {}
    known |= {a.upper() for a in aliases}
    known |= {c.upper() for c in aliases.values()}
    known |= {n.upper() for n in grammar.names()}
    known |= {c.upper() for (c, _a) in ACTION_REGISTRY}
    return sorted(t for t in cats if t not in known)


MULTI_INTENT_SPLIT_STAND_DOWN = "multi_intent_split_stand_down"

# #1595 unit 4b (#1897/#1606) — the reason published when a whole-message
# "plan" decision validates for hand-off. Deliberately its own constant
# rather than reusing MULTI_INTENT_SPLIT_STAND_DOWN: the two hand-offs have
# different origins (surface-1's splitter vs. the router's own plan
# decision) and the rail loop must be able to tell them apart to build its
# ordered pairs the right way (sibling_segments vs. plan_operations).
PLAN_STAND_DOWN = "plan_stand_down"


_FLOOR_READ_VERBS = frozenset({"get", "list", "explain", "analyze"})


def _is_floor_read_element(op: str, category: Optional[str]) -> bool:
    """#1606 / Arch's 2026-10-01 ruling, condition 1 — FLOOR is MECHANICAL, not
    judged: the registry's disposition for (category, op) is FLOOR **and** the
    op's verb is a read. Looked up through the same ``get_disposition`` /
    ``get_verb`` the Action Gate uses; an op the registry does not know gets
    NO floor credit here (the registry's own FLOOR default exists for the
    gate's safety, not for a plan to lean on). CANONICAL, unregistered or any
    write-verb op → False → the plan declines exactly as before."""
    from services.intent_service.action_registry import (
        ACTION_REGISTRY,
        ActionDisposition,
        get_disposition,
        get_verb,
    )

    if not category or (category.upper(), op) not in ACTION_REGISTRY:
        return False
    if get_disposition(category, op) is not ActionDisposition.FLOOR:
        return False
    verb = get_verb(op)
    return verb is not None and verb.value in _FLOOR_READ_VERBS


def _resolve_plan_for_dispatch(
    operations: List[Dict[str, Any]],
    grammar: Any,
    cats: frozenset[str],
    threshold: float,
) -> Tuple[Optional[Tuple[Dict[str, Any], ...]], Optional[str]]:
    """Validate EVERY element of a "plan" decision against the SAME four
    dispatch conditions the single-op path enforces (#1595 unit 4b): live
    match (one of the three #1667 naming surfaces), confidence threshold,
    rail-dispatchable, and the #1677 effect guard (READ, or an individually
    allowlisted WRITE). ALL-OR-NOTHING: one non-dispatchable element declines
    the WHOLE plan — mirrors the sibling path's own "a sibling the rail can't
    serve declines the whole turn" rule (#1896-in-a-new-coat), applied here
    because a plan element has no independent surface-1 Intent of its own to
    fall back to the way a real sibling does.

    **The one exception (#1606, Arch's ruling 2026-10-01, by KIND not
    position)**: an element that is a FLOOR-disposition READ
    (``_is_floor_read_element``) is the one element that DOES have a fallback
    — the floor can always engage — so it does not decline the plan. It is
    resolved with ``"floor": True`` and no rail entry, skips the confidence
    threshold (the floor answers regardless of how sure the router was which
    floor op it is), and runs in the reads phase like any read sibling. Two
    guards keep this from becoming a floor multiplier: a plan made ONLY of
    floor elements declines (``plan_all_floor``) so the ordinary single
    whole-message floor turn serves it, and every other non-live element still
    declines the plan with today's reasons.

    Returns ``(resolved, reason)`` — ``resolved`` is a tuple of per-element
    dispatch info (never partial: either every element resolved, or
    ``None``); ``reason`` is set iff ``resolved`` is ``None``, one of
    ``plan_not_live`` / ``plan_sub_threshold`` / ``plan_not_rail_dispatchable``
    / ``plan_not_read_effect`` / ``plan_unknown_category_enum`` /
    ``plan_allowlisted_write_uncategorized`` — the same fact-set the
    single-op reasons carry, ``plan_``-prefixed so a decision line can never
    be misread as the single-op check that produced it.
    """
    from services.intent_service.workflow_dispatcher import get_action_workflows

    rail = get_action_workflows()
    resolved: List[Dict[str, Any]] = []
    for element in operations:
        op = element["operation"]
        confidence = element.get("confidence")
        canonical = grammar.alias_to_canonical.get(op, op)
        category = _category_by_operation(grammar).get(op)
        entry = rail.get(op)
        flip_group = entry.flip_group if entry is not None else None
        live_match = resolve_live_match(
            operation=op,
            canonical=canonical,
            flip_group=flip_group,
            category=category,
            cats=cats,
        )

        if live_match is None:
            # category is None only for an op the grammar doesn't know, which
            # _is_floor_read_element already rejects; the explicit check lets
            # the type narrow for the IntentCategory lookup below (1947).
            if category is not None and _is_floor_read_element(op, category):
                resolved.append(
                    {
                        "operation": op,
                        "canonical": canonical,
                        "args": dict(element.get("args") or {}),
                        "confidence": confidence,
                        "rationale": element.get("rationale") or "",
                        "text": element.get("text") or "",
                        "text": element.get("text") or "",
                        "intent_category": IntentCategory[category.upper()],
                        "category": category,
                        "flip_group": None,
                        "live_match": None,
                        "floor": True,
                    }
                )
                continue
            return None, "plan_not_live"
        if confidence is None or confidence < threshold:
            return None, "plan_sub_threshold"
        if entry is None:
            return None, "plan_not_rail_dispatchable"
        if not _effect_guard_passes(entry, op, canonical):
            return None, "plan_not_read_effect"
        if category:
            try:
                intent_category = IntentCategory[category.upper()]
            except KeyError:
                return None, "plan_unknown_category_enum"
        elif entry.effect != EffectClass.READ:
            return None, "plan_allowlisted_write_uncategorized"
        else:
            intent_category = IntentCategory.QUERY

        resolved.append(
            {
                "operation": op,
                "canonical": canonical,
                "args": dict(element.get("args") or {}),
                "confidence": confidence,
                "rationale": element.get("rationale") or "",
                "text": element.get("text") or "",
                "intent_category": intent_category,
                "category": category,
                "flip_group": flip_group,
                "live_match": live_match,
                "floor": False,
            }
        )
    if resolved and all(e["floor"] for e in resolved):
        return None, "plan_all_floor"
    return tuple(resolved), None


def sibling_segments(message: str, multi_result: Any) -> Optional[list]:
    """Each surface-1 sibling paired with ITS OWN slice of the user's message.

    #1595 unit 4. ``MultiIntentResult.spans`` carries, per detected intent, the
    span of the regex match that CLAIMED it — over the lower-cased,
    punctuation-stripped string the splitter matched against. Segment
    boundaries are the claim ANCHORS in message order: sibling *i* owns the
    text from its own anchor up to the next anchor, and the first anchor's
    segment is extended back to index 0 so no leading words are lost. Every
    anchor participates (a greeting anchor included), so a greeting's words
    stay with the greeting instead of being glued to the first substantive
    half; only SUBSTANTIVE siblings are returned.

    Returns ``[(intent, segment_text), ...]`` in MESSAGE order, or ``None``
    when the mapping cannot be made honestly — any missing span, a
    case-folding that changes length (so the lower-cased offsets would not
    line up with the original text), fewer than two substantive siblings, or
    any blank segment. ``None`` means "this path declines"; the caller then
    leaves the turn to the legacy chain rather than guessing a split.
    """
    intents = list(getattr(multi_result, "intents", []) or [])
    spans = list(getattr(multi_result, "spans", []) or [])
    if len(spans) != len(intents) or len(intents) < 2:
        return None
    if any(s is None for s in spans):
        return None

    stripped = message.strip()
    if not stripped or len(stripped.lower()) != len(stripped):
        # A case-folding that changes length (e.g. 'İ') would shift every
        # offset. Declining is the honest answer; guessing is not.
        return None
    lead = len(message) - len(message.lstrip())

    order = sorted(range(len(intents)), key=lambda i: spans[i][0])
    starts = [0] + [lead + spans[i][0] for i in order[1:]] + [len(message)]

    out = []
    for position, idx in enumerate(order):
        intent = intents[idx]
        if intent.category == IntentCategory.CONVERSATION:
            continue
        segment = message[starts[position] : starts[position + 1]].strip()
        if not segment:
            return None
        out.append((intent, segment))
    if len(out) < 2:
        return None
    return out


def router_none_stands(category: Optional[str], action: Optional[str]) -> Optional[str]:
    """#2112 (Arch's ruling, 2026-10-20): on a live category the router's NONE stands.

    The live consult declined this turn with ``router_none`` at or above the
    dispatch threshold, and the legacy chain then landed on something the
    router owns. The owner declined; the second opinion does not override it,
    so the turn goes to the floor. Returns the surface that makes the landing
    live — ``"operation"`` / ``"group"`` / ``"category"`` (the same names
    :func:`resolve_live_match` reports) or ``"category_ops"`` (every rail
    operation the ACTION_REGISTRY files under the landing's category is live,
    TEMPORAL's shape: ``get_current_time`` in ``read_temporal``) — or None
    when the guard does not apply: the consult never ran or routed live, the
    decline was not NONE, it was sub-threshold, the live set is empty, or the
    landing is not live (other categories keep today's path, unchanged).

    Read from the turn's own provenance (peek, never take — the shadow
    observer still consumes it) and the flag, exactly as the consult does.
    """
    record = peek_live_route_provenance()
    if record is None or record.routed_live or record.reason != "router_none":
        return None
    if record.confidence is None or record.confidence < live_min_confidence():
        return None
    cats = live_categories()
    if not cats:
        return None
    from services.intent_service.action_registry import ACTION_REGISTRY
    from services.intent_service.inversion_router import derive_routing_grammar
    from services.intent_service.workflow_dispatcher import get_action_workflows

    grammar = derive_routing_grammar()
    workflows = get_action_workflows()
    # #2132 option (b) (Lead, 10-23; served FAIL on a54540c0a8): a router-HIDDEN entry
    # is one the router can never choose, so its NONE is no judgment about that
    # landing; the owner never saw it. The legacy chain's landing on a hidden entry
    # stands. (Web: "Compare launch-notes-tmp.txt with rollout-plan-tmp.txt" scored
    # router NONE, the classifier said compare_documents, and this guard sent it to
    # the floor, which then denied the files existed.)
    landing = workflows.get(action) if action else None
    if landing is not None and not getattr(landing, "router_visible", True):
        return None
    # Issue 2547 (Arch, mail 01MA8Q1RRZ31K21C30K5870EZE; the same reasoning as #2132
    # option (b)): a curated decline key in ``UNWIRED_WRITE_DECLINES`` is a name the
    # router can never choose (it has no operation), so its NONE is no judgment about
    # that landing. The decline stands; without this, a live EXECUTION category would
    # send "raise my cap" to the floor and the fixed line would never be said.
    from services.intent_service.unwired_writes import UNWIRED_WRITE_DECLINES

    if action and action in UNWIRED_WRITE_DECLINES:
        return None
    by_op = _category_by_operation(grammar)
    cat_upper = category.upper() if category else None

    def _match(op: str) -> Optional[str]:
        entry = workflows.get(op)
        return resolve_live_match(
            operation=op,
            canonical=grammar.alias_to_canonical.get(op, op),
            flip_group=entry.flip_group if entry is not None else None,
            category=by_op.get(op),
            cats=cats,
        )

    if action:
        matched = _match(action)
        if matched:
            return matched
    if cat_upper and cat_upper in cats:
        return "category"
    if cat_upper:
        ops = [a for (c, a) in ACTION_REGISTRY if str(c).upper() == cat_upper]
        if ops and all(_match(a) for a in ops):
            return "category_ops"
    return None


def live_min_confidence() -> float:
    """Dispatch threshold, clamped to [0, 1]; unparseable → the default."""
    raw = os.environ.get(MIN_CONFIDENCE_ENV, "")
    try:
        value = float(raw)
    except ValueError:
        return DEFAULT_MIN_CONFIDENCE
    return max(0.0, min(1.0, value))


def _log_full_utterance() -> bool:
    # The SAME operator knob every text-logging site reads
    # (PIPER_INVERSION_LOG_UTTERANCE — DEFAULT OFF since 2026-10-13, PM:
    # "keep only fingerprints of logs"); one privacy switch, owned by
    # services.utils.utterance_log. The sha256 is always logged.
    from services.utils.utterance_log import log_full_utterance

    return log_full_utterance()


def _category_by_operation(grammar: Any) -> Dict[str, str]:
    """operation → ACTION_REGISTRY category, alias-resolved both directions —
    the Phase-1 scorer's ``_op_category_map`` idiom, derived at call time
    (never hand-written; a registry mutation changes the next derivation)."""
    from services.intent_service.action_registry import ACTION_REGISTRY

    canon = dict(grammar.alias_to_canonical)
    by_action: Dict[str, str] = {}
    for (category, action), _ in ACTION_REGISTRY.items():
        by_action.setdefault(action, category)
        c = canon.get(action)
        if c:
            by_action.setdefault(c, category)
    return by_action


def _legacy_preclassifier_comparison(
    message: str, decision: Any, grammar: Any
) -> Tuple[Optional[str], Optional[bool]]:
    """Flip-1's cheap legacy counterfactual: what the DETERMINISTIC
    pre-classifier (surface 1) would have claimed. Returns
    ``(legacy_label, divergence)``:

    - label ``"category:action"`` when the pre-classifier claims the turn,
      else ``None`` (legacy would have consulted the LLM classifier — no
      deterministic counterfactual exists; the shadow observer covers it);
    - divergence True/False alias-aware against the router's operation;
      ``True`` when the pre-classifier claimed but the router chose a
      non-operation outcome; ``None`` when incomparable.
    """
    try:
        from services.intent_service.pre_classifier import PreClassifier

        pre = PreClassifier.pre_classify(message)
    except Exception as e:  # silent-ok: comparison telemetry only — a broken comparator degrades to "incomparable", logged, and never touches routing
        logger.warning("inversion_live_preclassifier_compare_failed", error=str(e))
        return None, None
    if pre is None:
        return None, None
    label = f"{pre.category.value}:{pre.action}"
    if decision.outcome == "operation" and decision.operation:
        canon = grammar.alias_to_canonical
        diverged = canon.get(pre.action, pre.action) != canon.get(
            decision.operation, decision.operation
        )
        return label, diverged
    # Pre-classifier had a concrete claim; the router chose none/clarify/
    # refused/error — a real disagreement with the deterministic legacy chain.
    return label, True


def registry_category_for(action: str) -> Optional[str]:
    """The ACTION_REGISTRY category (upper-cased) an action is registered
    under, alias-aware via the routing grammar, or None when the registry
    does not know it. Used by the armed carriers to name their OWN pending
    op's family for the #1920 cross-family rule — read from the registry,
    never hard-coded at the call site."""
    from services.intent_service.inversion_router import derive_routing_grammar

    category = _category_by_operation(derive_routing_grammar()).get(action)
    return category.upper() if category else None


async def read_op_claims_turn(
    message: str,
    *,
    session_id: Optional[str],
    user_id: Optional[str],
    intent_service: Any,
    carrier_category: Optional[str] = None,
) -> Optional[str]:
    """#1899 — the reads-only release for an ARMED carrier's off-intent
    discriminator (``todo_handlers.handle_reminder_task_turn`` / #1654,
    ``first_contact.handle_ftux_interview_turn`` / #1688).

    Both carriers ask, turn by turn, "is this the answer to my question, or
    an unrelated product command?" via ``PreClassifier.pre_classify``
    (surface 1) FIRST — that deterministic, free check stays the carrier's
    first line (a surviving pattern still releases with zero router calls
    spent). Every #1595 Phase 3 deletion shrinks what surface 1 can still
    recognise, and the Inversion cannot backfill the gap on its own:
    :func:`consult_inversion_live` stands down on ANY turn that popped a
    pending offer (``turn_had_pending_offer``, #1190's by-design guard) —
    exactly the condition every carrier turn meets, since the carrier only
    runs because an offer WAS popped this turn. So this helper consults the
    router DIRECTLY, never through ``consult_inversion_live``, and is
    reached only when surface 1 declined.

    CXO's ruling (#1899, 2026-09-27): gate on a READ verdict ONLY. A READ
    operation can never sensibly complete "remind me to ___" or stand in
    for an FTUX interview answer — that is a STRUCTURAL property of what a
    read does (it retrieves, never commits new user content), not a
    confidence heuristic, which is why releasing on it is safe in a way
    releasing on "any non-trivial router confidence" would not be. Write /
    none / clarify / refused / error all keep binding, unchanged —
    deliberately asymmetric: "buy milk" must never release just because the
    router has some opinion about ``create_todo``; the carrier's existing
    safer default holds exactly where the ambiguity is real.

    Returns the operation name the router chose (its own name, not
    necessarily the canonical alias) when ALL of the following hold, else
    ``None`` (bind as today — including on a flag-off deployment, since gate
    4 can never pass with an empty live set):

    1. ``decision.outcome == "operation"`` (a concrete operation, not
       none/clarify/refused/error).
    2. ``decision.confidence >= live_min_confidence()`` — the SAME operator
       threshold :func:`consult_inversion_live` dispatches on.
    3. The operation's rail entry declares READ effect — checked the same
       way :func:`_effect_guard_passes` reads it (``entry.effect ==
       EffectClass.READ``), deliberately NOT by calling that function
       wholesale: it also passes an individually allowlisted WRITE
       (``FLIP_WRITE_ALLOWLIST``), which is correct for live dispatch but
       wrong here — CXO ruled READ-verdict-only, no write, allowlisted or
       not, may ever release a carrier turn.
    4. The operation is inversion-routable under the live flag
       (:func:`resolve_live_match` non-``None`` against the CURRENT
       ``PIPER_INVERSION_LIVE_CATEGORIES``) — so this release only ever
       fires for an operation someone has already reviewed and flipped live
       by one of the three naming surfaces; an unflipped READ, or any
       deployment with the flag empty, behaves exactly as today.

    **#1920 (Arch's shape, CXO's ruling, 2026-10-02) — the cross-family
    WRITE release.** The fifth Phase 3 deletion removed the surface-1
    literals that used to release GitHub write commands ("close issue #108")
    from a reminder carrier, so a stuck pick re-asked instead. When the
    caller passes ``carrier_category`` — the ACTION_REGISTRY category of the
    carrier's OWN pending op (EXECUTION for the reminder carriers, via
    :func:`registry_category_for`) — a router-named WRITE ≥ threshold whose
    registry category DIFFERS from it also releases. Not any write: a
    same-family write ("delete it", "clear them all") is exactly the
    vocabulary of an answer to the carrier, and releasing it would run a
    write against a referent the carrier never resolved — worse than the
    re-ask. A released write executes nothing by itself: the turn goes back
    to normal routing, where the write still meets its own #1190 confirm
    gate. Writes are NOT gated on the live flag (gate 4) — the flag governs
    what the consult may DISPATCH; a release dispatches nothing. An op whose
    registry category is unknown never releases this way (never guess a
    family). ``carrier_category=None`` keeps the reads-only behaviour
    byte-for-byte (the FTUX interview carrier stays reads-only).

    A router exception (transport failure, anything) is caught, logged, and
    treated as ``None`` — a carrier turn must never fail because the oracle
    hiccupped (#1423 discipline, the same belt :func:`consult_inversion_live`
    keeps around its own router call).

    One structured ``armed_carrier_read_release`` (fired) or
    ``armed_carrier_read_release_declined`` (any gate held) log line either
    way, naming the operation/confidence/reason so a transcript shows WHY a
    turn bound or released without re-deriving it.
    """
    from services.intent_service.inversion_router import derive_routing_grammar, route
    from services.intent_service.workflow_dispatcher import get_action_workflows

    cats = live_categories()
    if not cats or not message:
        # DEFAULT-EMPTY pin, same as consult_inversion_live: an unflipped
        # deployment spends nothing and behaves byte-identically to today.
        return None

    from services.intent_service.released_question import note_router_read_asked

    note_router_read_asked()  # issue 2771: the read at the drop does not ask again
    grammar = derive_routing_grammar()
    try:
        decision = await route(
            message,
            None,
            llm_service=getattr(getattr(intent_service, "intent_classifier", None), "_llm", None),
            grammar=grammar,
            user_id=user_id,
        )
    except Exception as e:  # silent-ok: #1423 discipline — an oracle failure must never break the carrier turn; bind as today, logged
        logger.warning(
            "armed_carrier_read_release_declined",
            session_id=session_id,
            reason="router_exception",
            error=str(e),
        )
        return None

    return read_op_named_by(
        decision,
        session_id=session_id,
        carrier_category=carrier_category,
        grammar=grammar,
        cats=cats,
    )


def read_op_named_by(
    decision: Any,
    *,
    session_id: Optional[str] = None,
    carrier_category: Optional[str] = None,
    grammar: Any = None,
    cats: Any = None,
) -> Optional[str]:
    """The gates of :func:`read_op_claims_turn`, applied to a routing decision that
    has already been made. No router call. ``read_op_claims_turn`` ends by calling
    this; issue 2771's read at the drop calls it with the reading the armed-turn
    consult already took this turn, so one message is read by the router once (Arch,
    mail 01MAFB47NRY622203PC22RJ40Z). The contract is the one in that docstring:
    a concrete operation at or above the threshold that is a registered, live READ
    (or, only when ``carrier_category`` is given, a cross-family write). An empty live
    set returns ``None``, as there."""
    from services.intent_service.inversion_router import derive_routing_grammar
    from services.intent_service.workflow_dispatcher import get_action_workflows

    if cats is None:
        cats = live_categories()
    if not cats or decision is None:
        return None
    if grammar is None:
        grammar = derive_routing_grammar()
    op = decision.operation
    if decision.outcome != "operation" or not op:
        logger.info(
            "armed_carrier_read_release_declined",
            session_id=session_id,
            reason=f"router_{decision.outcome}",
        )
        return None

    threshold = live_min_confidence()
    if decision.confidence is None or decision.confidence < threshold:
        logger.info(
            "armed_carrier_read_release_declined",
            session_id=session_id,
            operation=op,
            confidence=decision.confidence,
            threshold=threshold,
            reason="sub_threshold",
        )
        return None

    canonical = grammar.alias_to_canonical.get(op, op)
    entry = get_action_workflows().get(op)
    if entry is None:
        logger.info(
            "armed_carrier_read_release_declined",
            session_id=session_id,
            operation=op,
            confidence=decision.confidence,
            reason="not_rail_dispatchable",
        )
        return None
    category = _category_by_operation(grammar).get(op)
    if entry.effect != EffectClass.READ:
        # #1920: cross-family WRITE release (see the docstring).
        op_family = category.upper() if category else None
        carrier_family = carrier_category.upper() if carrier_category else None
        if carrier_family and op_family and op_family != carrier_family:
            logger.info(
                "armed_carrier_cross_family_release",
                session_id=session_id,
                operation=op,
                canonical=canonical,
                confidence=decision.confidence,
                op_category=op_family,
                carrier_category=carrier_family,
            )
            return op
        logger.info(
            "armed_carrier_read_release_declined",
            session_id=session_id,
            operation=op,
            confidence=decision.confidence,
            reason=(
                "same_family_write"
                if carrier_family and op_family == carrier_family
                else "not_read_effect"
                if not carrier_family
                else "write_family_unknown"
            ),
            op_category=op_family,
            carrier_category=carrier_family,
        )
        return None

    live_match = resolve_live_match(
        operation=op,
        canonical=canonical,
        flip_group=entry.flip_group,
        category=category,
        cats=cats,
    )
    if live_match is None:
        logger.info(
            "armed_carrier_read_release_declined",
            session_id=session_id,
            operation=op,
            confidence=decision.confidence,
            reason="not_live",
        )
        return None

    logger.info(
        "armed_carrier_read_release",
        session_id=session_id,
        operation=op,
        canonical=canonical,
        confidence=decision.confidence,
        live_match=live_match,
    )
    return op


def _routing_decision_from_release(release: Any) -> Any:
    """Issue 2543: a carrier's RELEASE verdict (``ArmedReplyDecision``: operation,
    confidence, rationale, args) as the routing decision the router returned for that
    message. Built here because this module is the one sanctioned holder of the router's
    decision type. A decision already in that type is passed through."""
    from services.intent_service.inversion_router import RoutingDecision

    if isinstance(release, RoutingDecision):
        return release
    operation = getattr(release, "operation", None)
    confidence = getattr(release, "confidence", None)
    return RoutingDecision(
        outcome="operation" if operation else "none",
        operation=operation,
        confidence=confidence if isinstance(confidence, (int, float)) else None,
        rationale=str(getattr(release, "rationale", None) or ""),
        args=dict(getattr(release, "args", None) or {}),
    )


def main_call_block(snapshot: Any) -> str:
    """The main router call's session block for this snapshot, or "" when it cannot be
    serialized. One function so a later consult on the same turn (issue 2683's hidden
    landing) builds its block the way the main call did."""
    from services.intent_service.list_consult import without_list_fact
    from services.intent_service.session_snapshot import serialize_for_prompt

    try:
        # ADR-083 D5: the main call never carries the list fact (its block is main's).
        return serialize_for_prompt(without_list_fact(snapshot))
    except Exception as e:  # silent-ok: a cap breach degrades THIS consult to no-session-state, error-logged — never fails the turn
        logger.error("inversion_live_snapshot_serialize_failed", error=str(e))
        return ""


async def consult_hidden_project_landing(
    message: str,
    *,
    session_id: Optional[str],
    user_id: Optional[str],
    intent_service: Any,
    stored_projects: Any,
) -> Optional[str]:
    """Issue 2683 (Arch's ruling, 2026-12-30): the one extra router call for a turn the
    router answered NONE and the legacy chain landed on a hidden project-to-do entry.
    Returns the STORED name of the one project the call named for a to-do list read, or
    ``None`` (the entry then asks its question unchanged). The rule, the scope and the
    acceptance are ``project_consult.consult_projects_on_hidden_landing``'s; this function
    only hands it what the main call was built from (the block, the grammar, the model
    service), so the router is still called from this module alone. It dispatches
    nothing and builds no Intent: the answer is a name, and the entry's own read shows
    the to-dos. ``stored_projects`` is the entry's own read, so the projects are read
    once. Never writes."""
    from services.intent_service import project_consult

    if not message or not stored_projects or not project_consult.hidden_landing_in_scope():
        return None
    from services.intent_service.inversion_router import (
        SessionSnapshot as RouterSnapshot,
    )
    from services.intent_service.inversion_router import (
        derive_routing_grammar,
        route,
    )
    from services.intent_service.snapshot_assembly import assemble_session_snapshot

    snapshot = await assemble_session_snapshot(session_id, user_id, intent_service)

    async def _already_read(_user_id: str) -> Any:
        return stored_projects

    return await project_consult.consult_projects_on_hidden_landing(
        message,
        main_call_block(snapshot),
        route=route,
        router_snapshot=RouterSnapshot,
        llm_service=getattr(getattr(intent_service, "intent_classifier", None), "_llm", None),
        grammar=derive_routing_grammar(),
        user_id=user_id,
        session_id=session_id,
        read_projects=_already_read,
    )


async def consult_inversion_live(
    message: str,
    *,
    session_id: Optional[str],
    user_id: Optional[str],
    intent_service: Any,
    turn_had_pending_offer: bool = False,
    turn_bound_contextual_offer: bool = False,
    multi_intent_sibling: Optional[Tuple[int, int]] = None,
    forwarded_decision: Any = None,
) -> Optional[Intent]:
    """One live routing consult. Returns a dispatch-ready ``Intent`` when the
    flip applies, else ``None`` (⇒ the legacy chain runs UNCHANGED).

    ``forwarded_decision`` (issue 2543, Arch's ruling 2026-12-05): the verdict an armed
    carrier's own router consult already produced for THIS message (its
    ``ArmedReplyDecision``, or a ``RoutingDecision``), when that consult RELEASED the turn (``armed_turn_consult``'s header: a
    caller may pass the decision forward as data). The turn's armed question was popped,
    so without this the popped-offer guard below sends the turn to the legacy chain,
    where the same sentence was measured taking three different routes and, on OpenAI,
    being answered by the floor with a false line. With it, the router is not called a
    second time and the popped-offer guard is not applied; EVERY other guard and every
    dispatch condition below runs exactly as for a fresh decision (the split guard, the
    snapshot guard, the live set, the threshold, the rail and effect checks, and the
    consent and confirm gates downstream). It saves one classification and grants no
    permission.

    ``turn_had_pending_offer`` — the #846 pop seam found (and popped) an
    offer this turn; even when the kind-specific handlers fell through
    (off-intent abandon), the turn was ARMED and is out of flip-1 scope.
    ``turn_bound_contextual_offer`` — the #1529/#852 soft-offer binding
    claimed this turn's affirmative; the continuation hint belongs to the
    classifier path.
    ``multi_intent_sibling`` — ``(index, count)`` when this consult is being
    run on ONE SIBLING'S SEGMENT by the #1595 unit-4 multi-intent path rather
    than on a whole user message. It does two things and nothing else: the
    #1896 split stand-down is SKIPPED (the caller has already split the turn
    and is consulting the halves one at a time — standing down here would
    stand down from the very thing that closes #1896's dropped half), and
    every decision line for this consult carries ``sibling_index`` /
    ``sibling_count`` so a live transcript shows which half produced which
    verdict. The four dispatch conditions are UNCHANGED — a sibling consult
    is not a relaxed consult.
    """
    # #1668: clear this turn's provenance slot FIRST, on every path including
    # the default-empty one. A ContextVar assignment is not "work" in the
    # pinned sense (no snapshot assembly, no grammar derivation, no LLM call,
    # no log line — the DEFAULT-EMPTY test asserts exactly those four), and
    # clearing here is what makes a stale record structurally impossible when
    # two turns share one Task (tests, scripts, batch callers).
    _LIVE_ROUTE.set(None)

    cats = live_categories()
    if not cats or not message:
        # DEFAULT-EMPTY pin: zero work, zero logs — byte-identical routing.
        return None

    # #1595 unit 4: sibling identity rides EVERY decision line this consult
    # emits (not just the dispatch one) — a fall-through on half 2 of a
    # two-part turn is unreadable without it.
    _sib: Dict[str, Any] = {}
    if multi_intent_sibling is not None:
        _sib = {
            "sibling_index": multi_intent_sibling[0],
            "sibling_count": multi_intent_sibling[1],
        }

    # ── Armed guard, part 1: what the seams already told us (no LLM spent).
    if (turn_had_pending_offer and forwarded_decision is None) or turn_bound_contextual_offer:
        _log_decision(
            message,
            session_id=session_id,
            user_id=user_id,
            route="legacy",
            reason=(
                "armed_pending_offer_popped"
                if turn_had_pending_offer
                else "armed_contextual_offer_bound"
            ),
            **_sib,
        )
        return None

    # ── Split guard (#1896, 2026-09-25): a turn surface 1 would SPLIT stands down.
    # The consult returns one Intent for the whole message, and a live route
    # replaces the entire classify_multiple block downstream — so on "what are
    # my todos and what time is it" the router's one operation would answer the
    # todos half and the time half would be silently DROPPED. Latent while
    # every wave was dark; armed the moment read_status went live. The
    # deterministic splitter is the same regex pass classify_multiple runs
    # anyway (no LLM, no new pattern), so asking it first costs one cheap call
    # and only when the flag is non-empty.
    #
    # #1595 unit 4 (2026-09-26) LIFTS this stand-down for exactly the turns the
    # sibling path then handles, and for nothing else. Mechanism: the
    # stand-down still fires here and still publishes its reason; the unit-4
    # seam in ``_process_intent_internal`` reads that reason (peek, not take),
    # splits the turn, and consults each sibling's OWN segment with
    # ``multi_intent_sibling`` set — which is why this guard is skipped on a
    # sibling consult (standing down there would stand down from the fix). If
    # that path declines for any reason, this stand-down is what the turn
    # keeps, unchanged.
    if multi_intent_sibling is None:
        try:
            from services.intent_service.pre_classifier import PreClassifier

            _multi = PreClassifier.detect_multiple_intents(message)
            _n = len(getattr(_multi, "intents", []) or [])
        except Exception as e:  # silent-ok: LOGGED — a splitter fault must not decide the turn; treat as split so the legacy chain (which runs the splitter itself) answers
            logger.warning("inversion_live_split_probe_failed", error=str(e))
            _n = 2
        if _n > 1:
            _log_decision(
                message,
                session_id=session_id,
                user_id=user_id,
                route="legacy",
                reason=MULTI_INTENT_SPLIT_STAND_DOWN,
                sibling_count=_n,
            )
            # #1595 unit 4: this early return PUBLISHES its provenance (the
            # other guards' returns still don't), because the record is what
            # the sibling path reads to know the stand-down fired for THIS
            # reason. ``routed_live`` False, so the #1668 observer picks the
            # same branch it picked when there was no record at all — the
            # mode choice is unchanged, only the reason is now on the record,
            # which is what this function's own provenance comment says the
            # record is for ("legacy, and here is the gate that held").
            _LIVE_ROUTE.set(
                LiveRouteProvenance(routed_live=False, reason=MULTI_INTENT_SPLIT_STAND_DOWN)
            )
            return None

    # ── Armed guard, part 2: the Phase-2.0 snapshot, assembled PRE-classification
    # (never raises, read-only by contract — peek, not pop).
    from services.intent_service.snapshot_assembly import assemble_session_snapshot

    snapshot = await assemble_session_snapshot(session_id, user_id, intent_service)
    if snapshot.pending_offer_kind or snapshot.active_process_type or snapshot.draft_in_compose:
        _log_decision(
            message,
            session_id=session_id,
            user_id=user_id,
            route="legacy",
            reason="armed_snapshot",
            snapshot_field_errors=list(snapshot.field_errors) or None,
            **_sib,
        )
        return None

    from services.intent_service.inversion_router import (
        SessionSnapshot as RouterSnapshot,
    )
    from services.intent_service.inversion_router import (
        derive_routing_grammar,
        route,
    )
    from services.intent_service.list_consult import consult_on_clarify

    block = main_call_block(snapshot)

    grammar = derive_routing_grammar()
    _llm = getattr(getattr(intent_service, "intent_classifier", None), "_llm", None)
    if forwarded_decision is not None:
        # Issue 2543: the carrier's consult already asked the router about this message.
        decision = _routing_decision_from_release(forwarded_decision)
        first_call_elapsed_ms = 0
        first_call_llm_ms = None
        logger.info(
            "inversion_live_forwarded_release",
            session_id=session_id,
            operation=getattr(decision, "operation", None),
            confidence=getattr(decision, "confidence", None),
        )
    else:
        _first_started = time.monotonic()
        decision = await route(
            message,
            RouterSnapshot(state_block=block) if block else None,
            llm_service=_llm,
            grammar=grammar,
            user_id=user_id,
        )
        first_call_elapsed_ms = int((time.monotonic() - _first_started) * 1000)
        first_call_llm_ms = getattr(decision, "llm_latency_ms", None)
        # ADR-083 D5: one more call only on CLARIFY with a list in scope; accepted only as
        # the list family's op with positions, otherwise the CLARIFY stands.
        decision = await consult_on_clarify(
            message,
            decision,
            snapshot,
            route=route,
            router_snapshot=RouterSnapshot,
            llm_service=_llm,
            grammar=grammar,
            user_id=user_id,
            session_id=session_id,
        )
        # Issue 2425 (built on a branch, NOT landed: waits on xian's word): only when D5 is
        # NOT in scope (Arch, 2425 part 2: one consult per turn), a CLARIFY gets one more
        # call whose block is main's plus the person's stored project names; accepted only
        # as create_todo into one of them, otherwise the CLARIFY stands.
        from services.intent_service.list_consult import in_scope as d5_in_scope

        if not d5_in_scope(snapshot):
            from services.intent_service.project_consult import consult_projects_on_clarify

            decision = await consult_projects_on_clarify(
                message,
                decision,
                block,
                route=route,
                router_snapshot=RouterSnapshot,
                llm_service=_llm,
                grammar=grammar,
                user_id=user_id,
                session_id=session_id,
            )

    legacy_label, divergence = _legacy_preclassifier_comparison(message, decision, grammar)

    # ── The dispatch decision, one condition at a time (each reason is a
    # distinct telemetry bucket — the corpus needs to see WHICH gate held).
    threshold = live_min_confidence()
    op = decision.operation
    reason: Optional[str] = None
    category: Optional[str] = None
    canonical: Optional[str] = None
    flip_group: Optional[str] = None
    live_match: Optional[str] = None
    intent_category: Optional[IntentCategory] = None
    plan_operations: Optional[Tuple[Dict[str, Any], ...]] = None

    if decision.outcome == "plan":
        # #1595 unit 4b (#1897/#1606) — ADDITIVE. Handled only at the
        # WHOLE-MESSAGE level: a sibling consult (multi_intent_sibling set)
        # asking for a NESTED plan is unsupported (no segment-within-a-
        # segment mechanism exists) and declines like any other
        # non-dispatchable outcome — the sibling keeps its surface-1 Intent,
        # exactly unit 4's own rule for "consult returned None".
        if multi_intent_sibling is not None:
            reason = "plan_in_sibling_unsupported"
        else:
            plan_operations, reason = _resolve_plan_for_dispatch(
                decision.operations, grammar, cats, threshold
            )
            if plan_operations is not None:
                # Validated for hand-off, not for direct dispatch: no single
                # Intent can represent 2+ operations, so this consult still
                # returns None below — `reason` is deliberately left non-None
                # (PLAN_STAND_DOWN) so `dispatch` stays False and the
                # provenance record (which DOES carry plan_operations) is
                # what the unit-4 rail loop reads, peek-not-take, exactly the
                # #1896 split stand-down's own coupling.
                reason = PLAN_STAND_DOWN
    elif decision.outcome != "operation" or not op:
        reason = f"router_{decision.outcome}"  # router_none/clarify/refused/error
    else:
        from services.intent_service.workflow_dispatcher import get_action_workflows

        canonical = grammar.alias_to_canonical.get(op, op)
        category = _category_by_operation(grammar).get(op)
        # The rail entry is fetched HERE (before the threshold check, where
        # flip-1 fetched it) because the group lives on it. Reason ORDER is
        # unchanged — not-live still precedes sub_threshold, which still
        # precedes not_rail_dispatchable — so every flip-1 telemetry bucket
        # keeps its exact meaning; only the lookup moved.
        entry = get_action_workflows().get(op)
        flip_group = entry.flip_group if entry is not None else None
        live_match = resolve_live_match(
            operation=op,
            canonical=canonical,
            flip_group=flip_group,
            category=category,
            cats=cats,
        )

        if live_match is None:
            # No naming surface put this op in the live set. The shared
            # not_live_ prefix asserts exactly that and enumerates no surfaces
            # (a fourth surface leaves both names true); the suffix states the
            # one fact that differs between the buckets — whether a registry
            # category existed at all. Both buckets were renamed by #1670
            # (2026-08-21; the #1667 widening made flip-1's names describe
            # half the check). Old→new mapping note:
            # docs/internal/architecture/current/inversion-phase2-gate-2026-08-19.md.
            # The precise account is on the line itself: live_match=None
            # plus flip_group, category, and live_categories.
            reason = "not_live_categorized" if category else "not_live_uncategorized"
        elif decision.confidence is None or decision.confidence < threshold:
            reason = "sub_threshold"
        elif entry is None:
            reason = "not_rail_dispatchable"
        elif not _effect_guard_passes(entry, op, canonical):
            reason = "not_read_effect"
        elif category:
            try:
                intent_category = IntentCategory[category.upper()]
            except KeyError:
                reason = "unknown_category_enum"
        elif entry.effect != EffectClass.READ:
            # An ALLOWLISTED WRITE that carries no ACTION_REGISTRY category
            # (#1677). The QUERY fall-through below is only honest for a
            # declared-READ operation — emitting IntentCategory.QUERY for a
            # write would be a lie in the Intent itself, and the rail's
            # category routing is the fall-through target if the action
            # dispatch ever returns None. No allowlisted op is in this state
            # today (create_todo is EXECUTION in the registry); this branch
            # exists so that the day one is, it takes LEGACY rather than a
            # fabricated category.
            reason = "allowlisted_write_uncategorized"
        else:
            # Flipped by GROUP or by OPERATION NAME, with no ACTION_REGISTRY
            # category to carry (70 of 93 rail READ ops are in this state —
            # the #1667 measurement). The rail dispatches on intent.action
            # BEFORE category routing (#1124), so this value chooses no
            # handler; it is the Intent's shape-required field and the
            # fall-through target if the rail ever returns None. QUERY is the
            # honest value rather than a guess: the branch DIRECTLY ABOVE has
            # already established this operation is declared READ (#1677 put
            # that fact one branch closer — an allowlisted WRITE with no
            # registry category takes legacy there and never reaches here), and
            # QUERY is IntentCategory's read-only-retrieval member
            # ("CQRS-lite", shared_types.py). It asserts nothing about the
            # registry, which is exactly the point — there is no registry row.
            intent_category = IntentCategory.QUERY

    dispatch = reason is None
    _log_decision(
        message,
        session_id=session_id,
        user_id=user_id,
        route="inversion" if dispatch else "legacy",
        reason=reason,
        operation=op,
        canonical=canonical,
        category=category,
        # #1667: WHICH naming surface made this live (or None), and the group
        # the rail declares for it. Without these, "route=inversion" can't be
        # traced back to the flag token that caused it — and an operator
        # reverting a bad wave would be guessing which token to remove.
        flip_group=flip_group,
        live_match=live_match,
        unrecognized_flag_tokens=unrecognized_flag_tokens(cats, grammar) or None,
        confidence=decision.confidence,
        threshold=threshold,
        outcome=decision.outcome,
        llm_calls=decision.llm_calls,
        error=decision.error,
        snapshot_present=bool(block),
        snapshot_field_errors=list(snapshot.field_errors) or None,
        legacy_preclassifier=legacy_label,
        legacy_divergence=divergence,
        # #1595 unit 4b: which operations a validated plan carries, so a
        # PLAN_STAND_DOWN line is self-describing without re-reading the
        # provenance record. None when this decision was not a plan at all.
        plan_operation_names=(
            [o["operation"] for o in plan_operations] if plan_operations else None
        ),
        # #1606: how many of a validated plan's elements the FLOOR serves
        # (Arch condition 1 — telemetry for how often the exception fires).
        plan_floor_elements=(
            sum(1 for o in plan_operations if o.get("floor")) if plan_operations else None
        ),
        # A turn right after a numbered list (ADR-083 D5 in scope) logs at warning too,
        # so its served decision is readable on alpha (#2318). No message text is logged.
        loud=(decision.outcome == "error" or bool(getattr(snapshot, "last_list_kind", None))),
        # Arch 11-07 09:24: on those turns the first call's time too (the D5 ceiling
        # ruling reads served numbers).
        **(
            {"first_call_elapsed_ms": first_call_elapsed_ms, "first_call_llm_ms": first_call_llm_ms}
            if getattr(snapshot, "last_list_kind", None)
            else {}
        ),
        **_sib,
    )

    # #1668: publish the decision as this turn's routing provenance, from the
    # consult's OWN result — the post-turn shadow observer branches on it to
    # choose re-route vs legacy-counterfactual mode. Recorded for BOTH outcomes
    # so "legacy, and here is the gate that held" is on the record too.
    _LIVE_ROUTE.set(
        LiveRouteProvenance(
            routed_live=dispatch,
            operation=op,
            canonical=canonical,
            category=category,
            live_match=live_match,
            confidence=decision.confidence,
            reason=reason,
            snapshot_present=bool(block),
            plan_operations=plan_operations,
            below_floor_args=(dict(decision.args or {}) if reason == "sub_threshold" else None),
        )
    )
    if not dispatch:
        return None
    if op is None or intent_category is None or decision.confidence is None:
        # Structurally unreachable: each of these Nones sets a reason above,
        # and dispatch is exactly reason-is-None. Narrowed explicitly (mypy)
        # so the impossible state falls through to legacy rather than
        # constructing a malformed Intent.
        return None

    _context: Dict[str, Any] = {
        # PM live, alpha v169 (2026-10-05): "get issue 101" → "I couldn't
        # find an issue number in your request." The legacy classifier
        # path carries the message in BOTH places (Issue #744), and a
        # dozen handlers (e.g. _handle_review_issue_query) read ONLY
        # intent.context["original_message"] — so a router-served
        # intent reached them with an empty message. 1898 patched one
        # handler; this carries it at the source so the two paths hand
        # handlers the same Intent shape.
        "original_message": message,
        # Transcript/telemetry marker — downstream code may LOG on this
        # but must never branch on it (the rail's behavior is identical
        # for classifier-chosen and router-chosen intents, by design).
        "inversion_live": True,
        # Router-extracted args, deliberately NAMESPACED: no handler
        # reads classifier slots from here in flip-1, so an LLM-guessed
        # arg cannot change handler behavior vs the legacy path. A later
        # flip that consumes them is its own reviewed change.
        "inversion_args": dict(decision.args or {}),
    }
    if decision.framing is not None:
        # #1970 step 1: carried the SAME way as inversion_args — namespaced,
        # LLM-written, unverified. Absent whenever the router doesn't emit a
        # framing claim (today, always — the prompt change is a later step),
        # so this key is simply missing in that case, not None-valued.
        _context["inversion_framing"] = decision.framing
    return Intent(
        category=intent_category,
        action=op,
        original_message=message,
        confidence=float(decision.confidence),
        context=_context,
    )


def _log_decision(
    message: str,
    *,
    session_id: Optional[str],
    user_id: Optional[str],
    route: str,
    reason: Optional[str],
    loud: bool = False,
    **fields: Any,
) -> None:
    """One structured ``inversion_live_decision`` line per consult decision."""
    payload = dict(
        route=route,
        reason=reason,
        utterance_sha256=hashlib.sha256(message.encode()).hexdigest(),
        session_id=session_id,
        user_id=user_id,
        live_categories=sorted(live_categories()),
        **fields,
    )
    if _log_full_utterance():
        payload["utterance"] = message
    if loud:
        logger.warning("inversion_live_decision", **payload)
    else:
        logger.info("inversion_live_decision", **payload)
