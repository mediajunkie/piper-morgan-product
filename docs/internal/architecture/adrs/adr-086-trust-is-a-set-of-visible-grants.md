# ADR-086: Trust is a set of visible grants

**Status**: ACCEPTED, 2026-12-05 (Arch). V1 (issue 2135): per-account grants in a closed capability registry replace the trust stage as every gate; Piper proposes from code-kept evidence; the person grants and can revoke on a "What Piper may do" page. (Its partial replacement of ADR-053 is in the bullets below.)

- **Status:** ACCEPTED, 2026-12-05 (Arch). The mechanism for V1 (issue 2135), which xian ratified in shape on 12-05 ("Trust as visible grants": what Piper may do, readable and changeable by the person; Piper proposes a promotion from its track record; the person grants it).
- **Supersedes, in part:** ADR-053. Two things are superseded:
  - its Q2 resolution ("conversational signals only, no settings toggle");
  - its design constraint "no 'Trust Level: Established' display".

  Its unified-per-user rule (Q3) and the privacy-mode exclusion (Q4) stand.
- **Reads with:** `docs/internal/product/value-proposition-v2-2026-12-05.md` (line 46, the V1 definition); PDR-002 (earned trust); ADR-080 (the LLM decides meaning, code decides permission).

## Context

- **The stage machine never moves.** Trust is a stage (NEW, BUILDING, ESTABLISHED, TRUSTED) computed by counting interactions (`services/trust/trust_computation_service.py`, table `user_trust_profiles`). Nothing outside `services/trust/` records an interaction, so every account is at Stage 1 for life (issue 2135), and every stage-gated feature is unreachable for everyone:
  - the proactivity tiers (`proactivity_gate.py`);
  - push-mode insights (1032, `mux/push_mode.py`, a hard stage-3 gate);
  - premonitions;
  - insights with a `min_trust_stage`;
  - stage-gated navigation.
- **The stage was also invisible by design** (ADR-053). A person couldn't see what Piper was allowed to do, or change it.
- **xian's value proposition reverses that.** Piper shows what it's allowed to do, in a form the person can read and change. It proposes a promotion from its track record, and the person grants it. PDR-002's "earned trust, not user preference" still holds: the proposal is earned from the record, and the grant is the person's.

## Decision

1. **A grant is the unit of trust, per account.**
   - Shape: a capability, its state (granted, revoked), when and how it was granted (a proposal accepted, or a change on the page), and the evidence behind the proposal.
   - Storage: a new table `user_grants`. It joins the erase plan in the same change that creates it.
   - There is no score and no stage number in the person's view.
2. **Capabilities are a closed registry in code. A capability exists only if a live gate in code reads it** (amended 12-05 on Lead's trace, 01M94F4Z6A). Three capabilities:
   - **`act_without_asking`:** live today as the conversational "execute" working mode (`users.preferences.working_mode`). It's visible and revocable here. See condition 8: nothing is converted by migration.
   - **`unprompted_updates`:** one capability for what a person sees as Piper speaking first without being asked. It covers push insights (1032), the first-person premonition framing of a saved insight (the same behaviour seen from the other side), and the morning standup (V3 and V4). Its first grantable form is the standup, proposed from evidence.
   - **`hints`:** the one-line offer after certain replies (`ProactivityGate`'s soft offers).

   ADR-053's separate "suggestions" flag has no live reader, so it gets no capability. A new capability is added only by an Arch ruling. **The page shows a row only for a capability with behaviour the person can actually meet** (CXO and PPM, 12-05). No row is ever shown "Off" for something that can't happen, and there are no "coming soon" rows.

3. **Every gate reads one service:** `has_grant(user, capability)`. Each reader of `get_trust_stage` moves to the capability it actually gates. That's the home page, the radar feed, push mode, the floor's soft offers through `ProactivityGate`, the insight rows' minimum, and navigation.
   - A failed read means not granted (fail closed), as push mode already does.
   - The stage machine stops gating anything. Its tables and code stay dormant until a later deletion, ruled separately.
4. **Code decides permission. A grant only narrows what the server already allows.**
   - A grant never enables an operation outside the write allowlist or the live set, and never weakens a destructive confirm.
   - Associations confer no permission (xian, 12-05).
   - No model output sets or reads a grant's state.
5. **Piper proposes from a record that code keeps.**
   - A proposal names one capability and its evidence. The evidence is counts code recorded from real outcomes, for example "drafted your last 10 standups; you used 8 unchanged".
   - The model writes no evidence. CXO's words are rendered by code from the counts (C4's rule).
   - The proposal is an armed offer on the existing pending-offer store, acted on only by its own principal (2223). A yes writes the grant. A no records the decline, and the same capability isn't proposed again for a cooling period CXO and PPM set.
   - Nothing is ever granted without the person's yes.
6. **The person can see and change every grant, at any time.**
   - A "What Piper may do" page lists each capability: its state, when and how it was granted, and the evidence. Each has a grant or revoke control.
   - Revoking takes effect on the next turn.
   - Connected apps (1918) is linked from it or shown in it (CXO's call). It's a different kind of grant (an outside app's token), so it isn't folded into `user_grants`.
7. **Explainability of the record (PZ's correction log) is not part of V1.** It's a later epic, built on the same recorded outcomes.
8. **Custody conditions (HOST, 12-05, mail 01M94DWYA9), part of this decision:**
   - **No grant is made by migration.** Folding `working_mode` in doesn't convert anyone's existing value into a grant: that would be consent by migration. Where a person's current working mode is more permissive than "no grants", the page says so the first time they see it and asks them. Until they answer, the existing behaviour holds.
   - **Only the signed-in person writes their own grants:** through their own page, or by their own "yes" to an armed offer they were shown. Never chat text alone, an MCP or connector call, an agent, or another account. These are pinned as tests: another account, an MCP caller, and a model output all fail to write.
   - **Every surface reads `has_grant`,** MCP and the plugin's tools included. A revoke is then true everywhere from the next call, not only the next chat turn.
   - **Person data:** the grant record and the evidence behind a proposal join the erase plan, and the export path where one exists, in the change that creates them. The evidence holds counts and references, never content.
   - **The migration** adds one table, changes no existing row, and rolls back by dropping it. xian's word is needed for the promotion that carries it.
   - **The destructive-confirm promise is pinned** (HOST, 01M94EJHJ5): with every capability granted, a delete, an erase and an unlink still ask. The page doesn't say "Piper will always ask before deleting anything" until this pin exists.
   - **Declines cool down for 14 days,** stored on the decline record, checked before any proposal of the same capability, and pinned (CXO's length, 01M94EGJBG).
   - **First-build scope (PPM, 01M94EPVXZ):** hints, suggestions, push insights and premonitions are grantable. "Acting without asking" is shown and not grantable. An account whose `working_mode` is "execute" today sees it as on, with a way to turn it off.

## Consequences

- The first build is:
  - the table and service;
  - the page (read and revoke);
  - moving the readers;
  - one proposal flow, for the capability with a real record source (the standup example).

  The table is a migration, so it needs xian's word for the promotion that carries it.
- **Today's behaviour is the default:** no grants, so every account behaves as NEW does now. The exception is accounts that once said the standing "just do things directly" phrase: their `working_mode` is shown as on, with a way off (condition 8). Nothing becomes more proactive until a person says yes.
- ADR-053's counting thresholds are retired as gates. Whether any of its outcome classification is reused as the record source is ruled when the record source is built.
- The value proposition's "the principal grants trust and responsibility" becomes literal.

## Verified how

A read-only fact sweep (Sonnet subagent, cited file and line), re-read in part:
- the stage enum and thresholds;
- the callers of `record_interaction` (trust-internal only);
- every reader of `get_trust_stage`;
- ADR-053 Q2 and its design constraint;
- PDR-002 lines 199 to 235;
- the value proposition, line 46;
- the `working_mode` store;
- the pending-offer and offer-principal machinery;
- Connected apps' routes.

Not built and not run. Unverified: whether ADR-053's 90-day inactivity regression job exists.
