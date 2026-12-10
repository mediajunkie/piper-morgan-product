# Learning: history, what runs today, and one canonical store

**For:** xian's ask of 12-10 ("not production ready until some form of end-to-end learning is in place"; "a deep dive through the full history ... so that we don't have to rediscover or reinvent", Exec 01M9GJZ49C).
**Authors:** Arch (the design record and the code: this half, 2026-12-10) and Docs (the chronology: section 3, to come).
**Status:** findings plus a *proposed* ruling. The ruling is final only after Docs' chronology is in, so that it doesn't reinvent anything said earlier.

## 1. What the design record says

| Record | Status | What it holds for learning |
|---|---|---|
| ADR-024, persistent context | Superseded by ADR-075 | Hierarchical preferences in JSON fields of existing models; no migration |
| ADR-054, cross-session memory | Approved | Three layers: conversational memory (24 hours), user history (all time), and "composted learning", which it leaves to "the Learning System architecture". That architecture was never written as an ADR. |
| ADR-075, personalization ownership | v0.2 accepted (07-06) | Per-user personalization is owner-scoped and server-owned. Lead's build chose a dedicated table, `personalization_contexts` (07-06). It holds *what Piper knows about you* (name, role, focus, standing priorities). The personality profile holds *how Piper talks*. |
| ADR-086, trust as visible grants | Accepted (12-05) | Nothing changes behaviour without the person's yes; Piper proposes from a code-kept record. |
| PDR-002 | | Earned trust: the proposal is earned from the record; the grant is the person's. |
| Epic V2 (2550) | Production, sprint 6 | A correction log the person can read; a repeated correction becomes a proposed, visible, undoable preference. |

**decisions.log** has 35 lines on learning or personalization. The ones that change the picture:
- 08-31: the pooled cross-user preference write was severed, and its data purged on xian's ruling (1613).
- 09-08: the learning loop was traced as disconnected at four joints (1735).
- 10-30: the first beta reply promised learning it couldn't do (2236).
- 11-04: a not-performed turn records no outcome (2188).

## 2. What runs today (code read 2026-12-10, origin/main)

There are four stores, and the joints between them are partly fixed since 1735 was written.

| Store | Written by | Read by | Changes behaviour? |
|---|---|---|---|
| `learned_patterns` (table) | every classified action of a signed-in account (`learning_handler.capture_action`), and Slack's attention model | the same chat turn (`get_suggestions`, `get_automation_patterns`), attached to the result as `suggestions`; the Learning page | **No.** Suggestions ride on the turn's result. Whether any page shows them is untraced. Success counts rise only from the Learning page's feedback routes, so the page shows "Success Rate 0%" (2602). |
| `users.preferences` (JSONB), the preference manager's namespaced key | the preference manager, write-through since 1574. Auto-apply now passes its gate (1735's no-op fixed) and writes `personality_<dimension>` | the preference manager (timezone, learning switches, approval settings) | **Not for learned personality.** `PersonalityProfile.load_with_preferences` reads the questionnaire's top-level keys (`communication_style`, `work_style`, `decision_making`, `learning_style`) from the same column, not the namespaced `personality_*` keys. A learned preference is stored and never read. |
| `personalization_contexts` (table, ADR-075) | its seeded default only (`upsert(..., is_seeded_default=True)`); no learning writer | the reply and classifier prompts, as the person's context | Yes, it shapes every reply, but nothing learned ever reaches it. |
| `personality_profiles` (table) | | | It is a profile store. The live profile path builds from `users.preferences` instead. |

**In one line:** Piper records what you do, and can now store a preference it detects. But the stores that shape its replies (`personalization_contexts`, and the questionnaire keys the profile reads) have no learning writer. So nothing it learns changes how it behaves. That is the end-to-end gap, and it is a wiring gap, not a missing subsystem.

## 3. Chronology (Docs)

*To come: what xian said learning was for, with dates; what was promised to people; what was tried and dropped.*

## 4. Proposed ruling: one canonical store (final after section 3)

1. **What Piper has learned about a person lives in one place:** the person's `personalization_contexts` row (ADR-075's server-owned, owner-scoped store), in a `learned` section kept apart from what the person typed. A learned item says what it is, where it came from (the evidence counts, never content), when, and whether the person accepted it.
2. **Every prompt-shaping reader reads learned items only from there,** and only the accepted ones. The profile's questionnaire keys stay the person's declared answers. A learned item never overwrites a declared one; it is proposed as a change to it.
3. **Nothing learned takes effect without the person's yes.** Auto-apply becomes a proposal through ADR-086's grants: a pending offer, acted on only by its owner, with a 14-day cool-down on a decline. The `personality_*` keys stop being written as live preferences. They become proposal evidence or are retired.
4. **`learned_patterns` stays the raw record of actions,** the evidence. It is never read directly into a prompt. Its success counts come from real outcomes, not only the Learning page (2602's fix).
5. **The correction log (V2) is the first writer into the `learned` section.** That makes V2 the first end-to-end path: a correction, then a log entry, then a proposal, then the person's yes, then an accepted learned item, then the prompt.
6. **The erase plan and export cover the `learned` section** in the same change that creates it (ADR-086 condition 8).

## Verified how

- Read the four ADRs' status and decision sections, and grepped decisions.log for learning and personalization (35 lines; the four above read).
- Code read on origin/main this turn:
  - `learning_handler.py` and its callers in the chat path (intent_service lines 4400 to 4480);
  - `user_preference_manager.py` (1574's persistence block);
  - `preference_handler.apply_auto_preferences` and the `personality_*` write;
  - `PersonalityProfile.load_with_preferences` and `_create_from_preferences` (the keys read);
  - `personalization_repository.upsert` and its only caller.
- Not traced: whether `suggestions` reach any page; `personality_profiles`' writers.
