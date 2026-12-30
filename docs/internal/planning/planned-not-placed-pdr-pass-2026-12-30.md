# Planned but not placed: the PDR pass (draft)

**Asked by:** xian, 12-30, via Exec (01MB3VHPHY): "Ask PPM to do so for anything else that might be planned but not in the roadmap."
**Status:** draft, PPM, 12-30 `08:20` PT. Due to Exec by Mon 01-04 (mail 01MB3VN9P0). The other sources (epics proposal, decisions.log since October, the 12-05 document decisions, Fast Follow, Dot Releases) come in sprint 6's first week.

**Method:** a Sonnet search helper listed each PDR's forward commitments and matched them to issue titles (all 2,889 issues) and to the roadmap, epics and plan. I re-checked twelve of its NONE items by title search this turn. One was wrong: the repository entity is 866, closed 02-26 in MVP. Matching by title can miss an issue whose body carries the item, so every "no place" below is "no place found", not "none exists". Bodies weren't read.

**What counts as a place** (Exec): a line with a milestone, or "later". Not a date. Drops are xian's call and go to Exec as one list.

## 1. Stale PDR text (PPM fixes, no ruling needed)

- **PDR-009, G6** still names increments 2 to 7 (1701 to 1706) as the public-beta gate. xian narrowed G6 to 1701 on 12-19 (decisions.log 12-19 17:01), and 1702 to 1706 moved to Fast Follow. The PDR needs an amendment note.
- **PDR-008, section 2:** its table shows 2261, 2282 and 2292 open. All three are closed.

## 2. Proposed places: one roadmap section, "Planned, after 1.0 (no date)"

Grouped so the roadmap gains one section, not forty issues. Each group names its PDR lines, and an issue gets filed when the group opens for scoping.

| Group | What the PDRs promise (PDR and line) | Nearest carrier today | Proposed place |
|---|---|---|---|
| **Conversation quality, second tier** | confidence-tiered replies, a repair order, an anti-parrot pass, varied acknowledgments, context-aware tool surfacing (002: 426–437) | none by title; 2236 for the capability answer | later, under PROD-CONVO, as one scoping issue |
| **Being told less, on my terms** | "don't show me this again" per capability (002: 115); integration nudges limited to one per session, stopping after three declines (004: 54, *binding*); throttled capability hints (001: 194) | 1174 (when Piper nudges, Production) | **into 1174's scope now**. 004's line is binding, so it shouldn't wait for a later group |
| **First meeting and return** | several entry points (001: 64); greeting by recency (001: 262); noticing abandonment or frustration, then a fresh start (001: 276); on return, saying what changed (004: 71) | 2551 (V3), 1538 | the return half into V3 (2551); abandonment later, PROD-CONVO |
| **Personalising Piper** | the person can rename Piper (001: 103) | none | Dot Releases, one issue |
| **Practice space** | a sandbox with sample data (001: 288, "lower priority") | none | later, or drop: **asked of xian** |
| **Radar, its later phases** | filters, drill-down, lifecycle actions from Radar, decisions surfaced, locked features explained and unlock moments, a lifecycle-event type (appendix 41–95; spec 158–160) | 1326, 2556 (D4), 2629 | later, one Radar epic in Dot Releases |
| **Products over projects** | a product settings page and selector, Piper suggesting groupings, the onboarding question (003: 208–231) | 2628 (FF), 2629 (FF) | add to 2628's scope note, FF |
| **Repository config migration** | move integration repo configs to the repository entity and deprecate the old fields (003: 323) | 866 closed (the entity) | Lead traces once whether it's done; if not, Production, one issue |
| **Any client, one Piper (BYOC)** | a persona registry with adapters per client, `host_id` in the audit envelope, a portable context package, "welcome back" on a new client, capability claims by host, a packaging-layer abstraction, the same ethics line everywhere, an identity score (005: 126–388) | 1462 (Production), 958 | later, one "cross-client" epic, Dot Releases. PDR-005 calls several of these *obligations*: **Arch says which are already true in code** |
| **MCP and plugin follow-ons** | situation-named tools and a selection test, plugin hooks, ChatGPT skill files, a Notion tool, a one-time-setup check with testers (006: 76–347) | 1462, 1701 to 1706 | lines on 1462's body, FF |
| **Documents beyond D1 to D9** | keep the connector address and version, a seven-part post-back confirmation, ingest from connectors, synthesis across documents, replies naming the document (102: 26–54) | D9 (2916) for create and edit | **into D9's body now** (roundtrip and post-back are D9's), and connector ingest goes as a line on D3 (2555) |
| **Public beta lines** | a public known-issues line, re-read each wave (009: 41); a named person alerted when the service fails (009: 43) | 2162 (staging); partner known-issues lines live in `beta-formalities-checklist.md` row 11; 2161 is the notice *to people*, not the alert | **Placed 12-30: 2918** (alert; HOST corrected 01MB3ZXFRW: alpha and beta are the same app, so it was already watched; the change moves the probe to beta's name and names who is told) **and 2919** (known-issues line), PUB section. They are G-rows of an accepted PDR, so they belong in Production, not later |
| **Several people, one Piper** | host mode, participant mode, offering to move a thread into structured capture, approval by several people, private per-person agents, federation between Pipers (PDR-101, *dormant draft*) | 688 (FF), 2247 | **asked of xian:** keep as a dormant later line, or drop with the PDR |
| **Memory boundaries** | continuity across devices (002: 485); retention bounds (002: 479) | 1634 (Enterprise), 1164 | later, under PROD-TRUST |

## 3. Asked of xian (to Exec, one list)

1. The sandbox (001: 288): later, or drop?
2. PDR-101 (several people, one Piper; dormant since it was drafted): keep it as a dormant "later" line, or drop it?
3. Nothing else is proposed for dropping. Every other item above gets a place.

## 4. Found in passing

- PDR-001 near line 102 names a person. Exec (01MB3W72X3): it's xian's Piper Morgan advisor, the one person rule 8 allows. It stays. Renaming Piper stays in this pass (the Personalising Piper row).

## Next (PPM)

- Before sending to Exec: read the bodies of the carriers named "into scope now" (1174, 2916, 2555), and file the two Production issues (known-issues line, failure alerting) after checking that HOST or Web holds neither already.
- After xian answers: write the roadmap section, amend PDR-008 and PDR-009, and add the scope lines.
