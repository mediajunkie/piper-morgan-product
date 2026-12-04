---
type: adr
number: 85
title: "The router is one flat catalog; sub-choices resolve op-locally; router-hidden entries are a bounded tier under five conditions"
status: "ACCEPTED"
valid_from: "2026-12-04"
last_updated: "2026-12-04"
---

# ADR-085: The router is one flat catalog, with a bounded hidden tier

**Status**: **ACCEPTED, 2026-12-04 05:29 PT (Arch).** Decided under Arch's authority over routing shape. Lead's mechanism read: mail 01M90JX1FM. PPM's yes to the acceptance amendment on issue 2149: mails 01M90KB6EC and 01M90KCQ3G.

**Related**:
- https://github.com/mediajunkie/piper-morgan-product/issues/2149 (this decision);
- https://github.com/mediajunkie/piper-morgan-product/issues/2505 (condition 5's measurement);
- ADR-080 (the LLM decides meaning, code decides permission);
- the design record `docs/internal/architecture/design-records/2149-router-catalog-shape.md`;
- the hidden entries' issues: 2132, 2270, 955 and 2413.

## Context

Every action-triggered rail entry is an op in the router's catalog (`derive_routing_grammar`), and Haiku reads all of them at once. On 10-23, each single change to the catalog for the document family moved an unrelated router row (calendar rows, and get_top_priority going from 6/6 to 0/6).

Two shapes were tried:
- **Two-stage routing (category first, then op).** It held isolation but failed parity twice, 412 and 428 of 550 against the flat catalog's 489 and 490. It was rejected on 11-01, and its code was removed (b1a52ee2ae).
- **Router-hidden entries** (`router_visible=False`): reachable only through the legacy LLM classifier. Started for compare_documents (2132), they were held by a ratchet with an exit, this issue. The ceiling reached 4.

## Decision

1. **The flat catalog is the router.** It's the more accurate shape. Its sensitivity is the price of that accuracy, so a change to the router's render lands only under Rule 7 (a passed ×6 and the full run).
2. **A sub-choice is resolved op-locally, outside the router** (11-01).
   - After the router picks an op, that op's handler may make its own LLM call to choose among candidates code read on this turn.
   - Code binds only to a read candidate. No match, a tie or a failure renders the op's default.
   - The router request doesn't change, so Rule 7 doesn't apply. The handler call carries its own corpus rows, pins and a served check.
3. **Router-hidden entries are a permanent, bounded tier, not a stopgap.** An entry may be router-hidden only while all five conditions hold:
   1. **Effect:** it is READ, or a WRITE outside the router's live set.
   2. **Why hidden:** a visible wording failed a recorded rule-7 screen, or the visible form would add a new op to the catalog.
   3. **Landing pin:** a pin goes through `router_none_stands`, and every legacy-side override added later exempts hidden landings.
   4. **Ratchet:** `ROUTER_HIDDEN_CEILING` moves only by an Arch ruling that cites conditions 1 to 3. It need not come down.
   5. **Classifier measurement** (Lead's condition, required by PPM): a recorded measurement of the classifier's own output on the entry's served phrasings, with every sample landing on a registered name.
      - It covers each provider beta serves and both classifier bases (the neutral default and PIPER.md).
      - It is re-run before any change to the classifier's model or its frozen prompt (`CLASSIFIER_SYSTEM_PROMPT`, sha pinned since 2410) lands.
4. **ADR-080 holds.** The legacy classifier is an LLM, so the hidden tier adds no phrasing checks in code. The tier is not a second router: it adds no catalog text and never overrides a visible router decision. Its landing stands only where the router could not have chosen it.

## The four entries today (none retired; each serves a reply on beta)

| Entry | Effect | Why hidden (condition 2) | Fate |
|---|---|---|---|
| compare_documents (2132) | READ | three compare wordings moved neighbours, 10-23 | stays hidden; its fate is set at the document-model discussion (sprint 3 goal 3) |
| analyze_repository (2270) | READ | a visible form adds a new op | stays hidden |
| change_remembered_preference (955) | WRITE, outside the live set | its catalog line moved live delete_todo rows, 11-08 | stays hidden; turns visible only if the op joins the live set, behind a fresh rule-7 screen |
| list_project_todos (2413) | READ | two catalog wordings failed rule 7, 11-20 | stays hidden |

All four still owe condition 5, recorded under 2505. Lead found that only two of the four names appear in the classifier's examples (`prompts.py`: compare_documents at line 253, forget_clear_preference at line 259). That's why the measurement is required, not optional.

## Consequences

- A fifth hidden entry no longer waits on a shape decision. It needs an Arch ruling that shows conditions 1 to 5.
- A change to the classifier's model or prompt now has a cost: re-running the condition-5 measurement. That cost is deliberate. Without it, a hidden entry's served reply can fall to the floor while every pin stays green.
- **Follow-up (Lead, one comment-only commit):** the ratchet docstring in `test_router_hidden_entries_ratchet_2132.py` and the comment block in `workflow_entries.py` above the four entries. Three phrases go: "a bounded exception with a named exit", "The ceiling only goes DOWN" and "There is no fifth". They're replaced by a pointer to this ADR's conditions.
- **Not decided here:** whether a hidden op inside a multi-intent split is served (Lead: not traced; unchanged by this decision).
