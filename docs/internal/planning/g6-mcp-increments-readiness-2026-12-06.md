# G6 readiness: the MCP-path increments (1701 to 1707), read 2026-12-06

**Owner:** PZ (MCP lane). **Why:** PPM `01M95XDNX5…` (12-06 06:51): "keep G6 prepared, so each increment is ready to build and has its served run planned." G6 is PDR-009's MCP-path completion row (ESSENCE commitment 6), which gates the public beta. The order is xian's (sprint 4 draft, open question); this file says what each increment still needs before a builder can start, and how its served run will go.

**Verified how:** `gh issue view` of 1701 to 1707 (bodies and latest comments), and of 1441, 1458, 1462, 1463, 1510, 2168, 2182, 2242, 2549 and 2551 (state); `services/mcp/server/app.py` (`_restrict_capabilities`) and `resources.py` (`READ_ONLY_TOOL_ALLOWLIST`) at `origin/main`; `docs/internal/planning/public-beta-gate-map-2026-11-12.md` (G6 rows); `docs/internal/testing/plugin-surface-acceptance-rubric-v0.1.md`; ADR-086 as relayed 12-05. Layer: issue text, repo source and planning docs. Nothing was built or run. The issue bodies date from 08-30, and none has been rewritten since the 12-05 rulings.

## Status (updated 2026-12-06 07:16, from PPM `01M95YV3VX…` and CXO `01M95YGE08…`)

- **Accepted** by PPM as the plan's G6 picture.
- **1705, 1703 and 1704 rewritten** by PPM: each has a "Rescoped 12-06" block. The yes is Arch's.
- **2168:** CXO added four proposed checks: A5 (a write is draft then confirm), B7 (grants read only, no proactivity claimed), B8 (documents named with the part read) and C6 (a reached spending limit). Ratification is on xian's card through PPM and Exec.
- **Still Arch's, with HOST for the write shape:** the write-tool shape for 1701, 1702 and 1705; UQ-13 under ADR-085; whether 1707 closes as answered by ADR-086 (PPM's product read agrees).
- **1702's reminder delivery:** PPM puts pull-only to xian when 1702 comes up.
- **xian's order question narrows to:** whether the writes (1701, 1702) go ahead of the documents pass in sprint 5.

## What holds every increment

1. **The server is read-only by construction.** `_restrict_capabilities` refuses to build unless the tool set equals `READ_ONLY_TOOL_ALLOWLIST` (one tool today, `what_piper_knows_about_me`) and every tool carries `readOnlyHint`. Its docstring: "A write tool needs Arch review first." 1701, 1702 and 1705 each add a write tool. So each needs Arch's review of the write, and it isn't routine under the 12-04 review rule: a new write path is a custody line, so HOST reads it too. **The first write tool is a ruling, not a build detail.** The ruling should set the write shape once, for all three: draft, then confirm through the existing consent gate; B4's outcome-from-code field; and the allowlist and capability test edited together.
2. **2168, the rubric, is unratified** (CXO v0.1, 10-24). Each increment closes only with a served rubric run attached (PDR-004 Amendment A). Ratifying it before the first increment builds costs nothing and keeps a run from being scored on a moving checklist.
3. **Who can connect (2242)** is xian's account only (11-01 comments; my count of 1 was on 12-01, not re-read). A served run needs a seat account on the list. Each run is a sitting of xian's: he adds the account by paste, with counts, and removes it after, under HOST's conditions as at Step G.
4. **The identity gate (1458) is CLOSED.** The probe it waited on (1463) is CLOSED too. Neither holds anything now.

## Per increment

| Increment | Placed (gate map) | Ready to build? | What's missing | Served run (on top of rubric A to C) |
|---|---|---|---|---|
| **1705** "same Piper" (preferences, working mode) | sprint 4 | **No: overtaken by ADR-086.** | The body (08-30) says to ride #1510's mechanism. Since 12-05, working mode *is* the `act_without_asking` grant, and grants have one store (`user_grants`) and one reader (`has_grant`). The MCP half should be a **read-only resource of the person's grants**, built after V1's table lands, with no second store and no write from the host. That makes it a read, which removes holder 1 for this increment. Needs: the body rewritten against ADR-086 (PPM), and Arch's yes that it's a read. | Grant `act_without_asking` on the web page, read it through the connector, revoke it on the page, and read it again: the next tool call shows the revoke (ADR-086's "from your next message"). Plus an account with no grants reads "none", not empty or failed (B1). |
| **1703** morning standup | sprint 4 | **No: should follow V3.** | 2182 (a failed read shown as a free day) is CLOSED, so the old edge is gone. But V3 (2551) now defines the standup itself: decisions first, says what it couldn't read. Building a second payload for MCP before V3 risks two standups. The MCP half should return **V3's payload**, read-only, after V3's build. Needs: the body pointed at 2551 (PPM). It's a read, so holder 1 doesn't apply. | The V3 payload through the connector on a seat account with GitHub connected and Calendar not connected: B2 (not connected named, with the plugin's connect step) and C3 (one source failing while the rest return). The 08-30 recomposition probe packet runs here too: does the host keep "couldn't read" in its own prose? |
| **1701** create a GitHub issue | sprint 5 | **No: holder 1.** | The first write tool. The body's open questions (UQ-13: catalog derived from the registry; UQ-14: tool naming) are older than ADR-085 (one flat catalog). Arch should say whether ADR-085 settles UQ-13 for MCP. | On a **disposable repo I create for the run** (seat-github-1's App installed on it only): a draft is shown, nothing is filed before the yes, then the issue is filed after it, with B4's outcome quoted. Also: a refusal (repo not installed) and an unknown outcome (C4, pinned if alpha can't produce it). Remove the repo after. |
| **1702** todos and reminders | sprint 5 | **No: holder 1, plus one product decision.** | A write tool with a delete. The body's open decision stands: **reminder delivery** (MCP has no push). Leg D's guess is pull-only for v1, and ADR-086 points the same way, since `unprompted_updates` is a grant and MCP can't push. That's xian's word, through PPM. | Add, list, complete and delete (the delete confirms) on a seat account, then the same todo read on the web app (one store). A reminder is due, and appears only when asked (pull). |
| **1704** documents | sprint 6 | **No: overtaken by the D epics.** | The body says "scope fresh against ChromaDB". Since 12-05, PDR-102 binds new document work, and D1 (one document record, 2553) and D5 (search covers every document, 2557) define it. The MCP half should be a read over D's record after D1, D3 and D5, not a second pipeline. An upload through MCP would be a write (holder 1); a read-only "ask my documents" is not. Needs: the body rewritten (PPM), and a split: read first, upload later. | Through the connector, on a seat account with two documents uploaded on the web: a cited answer from each; a question neither covers is answered "not in your documents"; and a document erased on the web is gone from MCP's next answer (D2). |
| **1706** calendar | sprint 6 | **No: blocked by 1441** (OPEN, the Calendar connector port). | After 1441. The read half is like 1703's calendar section; a write (create an event) would be holder 1. | After 1441: B2 and C2 for no calendar connected, and a read of the week with its window stated (B3). |
| **1707** trust-gated proactivity | placeholder | **Its question may now be answered.** | The placeholder waits on "whether the trust gradient translates to a surface with no push". ADR-086 replaced the gradient with grants, and MCP can't push, so the likely answer is **no proactivity on MCP; the grants are readable there (1705)**. Arch should say so, and then 1707 closes as answered by ADR-086 instead of sitting as a placeholder. | None, if it closes. |

## Suggested order, if xian keeps V1 first

1. **Now, with no build days:** ratify 2168 (CXO); Arch's write-tool ruling (holder 1) with HOST; PPM rewrites 1705, 1703 and 1704 against ADR-086, V3 and the D epics; Arch answers 1707 and UQ-13.
2. **After V1's table lands:** 1705 as a read (small; it proves the same grants on both surfaces).
3. **After V3:** 1703 as V3's payload.
4. **Then the writes**, under the ruling: 1701, then 1702.
5. **After D1, D3 and D5:** 1704's read. **After 1441:** 1706.

This moves 1705 and 1703 behind V1 and V3 rather than beside them. That costs little, since both become thin reads over what V1 and V3 build, and it avoids two stores and two standups.

## What I do next (PZ)

- Write each served-run script when its increment's build starts, in `dev/` with the rubric rows filled in. The seat account, the allowlist sitting and the disposable targets are planned in the script, not improvised.
- Re-read this file when ADR-086's first build lands, when V3's design is ratified, and when 2168 is ratified.
