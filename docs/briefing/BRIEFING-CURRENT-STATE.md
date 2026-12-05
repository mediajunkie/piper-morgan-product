---
type: briefing
title: BRIEFING-CURRENT-STATE.md - Where We Are Right Now
valid_from: "2025-09-30"
last_updated: 2026-12-04
last_verified: 2026-12-01
size_cap_bytes: 12000
---

# BRIEFING-CURRENT-STATE.md — Now

**What this is**: the one short page that says where the project stands *today*. One dated line per item,
each naming who attests it and how. **Size cap 12,000 bytes (~3k tokens), checked in CI**
(`scripts/check-current-state.py`). It replaced a 169 KB file on 2026-10-08 (R6 step 3, PM-approved
2026-10-04). **History is not lost**: the full previous file is verbatim in
`docs/internal/architecture/decisions/briefing-current-state-history.log`, with older extractions above it.
Day-by-day progress lives in the omnibus logs (`docs/omnibus-logs/`).

**How to update it** (any agent, per CLAUDE.md's staleness rule): replace a line, don't append under it.
Write over the stale line with today's date and your source. Narrative goes to the omnibus or the history
log, never here. Bump `last_updated` to the newest line's date, or CI fails. Skill: `update-current-state`.

**Not here on purpose**: system internals (use Serena / the code), sprint lists (run
`python3 scripts/sprint-truth.py`), PM's open asks in full (the attention rollup, below).

---

## Now

- **Beta, current build** *(Lead, 2026-12-04 18:05 PST, `curl …/health`, `gh run view 47464982552`)*: healthy, git_sha `58cc5e7f9d` (promoted 12-04 18:01, standing grant, no migration; the sixth promotion of the day: `19c3184628` 07:20 with migration `x2457extid` on xian's yes, `1804c804d2` 11:01, `9d06e0f654` 13:22, `92a075f889` 14:34, `f832e61f51` 16:44). New with this one: 2524's interim (a date word the create path does not store stays in a todo's title; `tomorrow call mom` is stored whole; a two-word date is still lost until the handler stores due dates) and 2521's bracketed closing paragraph (removed on a turn that drops a pending confirm). Served reads owed from Web, CXO judges; PPM's invite-lift memo waits on the bracketed one and on xian's 2457 second-account check. Served and passed by CXO on Anthropic today: 2512 (a single leading word typed after a colon is kept), 2520 (a delete's not-found line quotes the person), 2521's one-item delete line, the blank line, 2513's items 1 and 2 (the dropped-confirm line with no closing question; the bare-yes line; the not-set line; the firm-title rule). Also on beta from earlier today: 2503 step 2 (classic GitHub OAuth client retired), 2516 (no recorded choice means Anthropic), 2517 (search names Notion; a stored Notion key is not read where Notion is not offered), 2465's first fix, 2457, 2506's fix. Open on OpenAI: 2507 to 2510 (2510's whole-corpus run is approved for the next OpenAI allowance), 2519 (server-key residues). Tooling on main: tests no longer use the shared local database (two test databases on Amber, `scripts/ensure-test-db.sh <1|2>`; a plain run lands on suite 1), the OpenAI spend ceiling, the MCP migration guard (2504), the precheck's parity line. Open: 2522 (one flaky test turned Tests red once), 2523 (a staging deploy fails on Fly's status -1 now and then; a retry needs xian's yes).
- **Promotions** *(Lead, 2026-11-30 10:25 PT, from `docs/internal/operations/alpha-promotion-standing-grant.md`)*: alpha 301s to beta.pipermorgan.ai (#2282). `origin/main` builds. Lead promotes under xian's standing grant (10-16): Step 0 READY, 07:00-21:00 PT, no daily count, beta's /health `chat_turns_last_30m.quiet` true and uptime ≥ 1800 s. A promotion carrying a migration needs xian's word. Exec pauses promotions while xian is in a live step (11-30). Served checks: `dev/active/pm-test-card.md`.
- **Version** *(Docs, 2026-11-30 10:14 PST, `git ls-remote --tags origin`, `gh release list`: v0.9.0.0 still Latest)*: latest tag **v0.9.0.0** at `c44dd081cb74`, the private beta, served on alpha and beta. Prior tag v0.8.14.0 ("On Your Clock", 09-23). Release page: https://github.com/mediajunkie/piper-morgan-product/releases/tag/v0.9.0.0 (xian ran `gh release create`, 2026-11-01 11:10 PST, Latest); notes are `docs/releases/RELEASE-NOTES-v0.9.0.0.md`. 1.0.0.0 is the production release, cut when the Production milestone closes.
- **MVP gate** *(PPM, 2026-10-30 17:11 PDT, `gh api …/milestones/5`)*: **PASSED; the MVP milestone closed on xian's Go.** The gate's ledger is `docs/internal/planning/beta-gate-standard.md`. History moved to `briefing-current-state-history.log` 11-05.
- **Invite hold** *(PPM, 2026-12-04 17:43 PST, `gh issue view` on #2261, #2342, #2282, #2513 and #2457, read this hour; PDR-008)*: **no invitations of any kind** until xian's word. **All three P0s are closed:** #2261 (11-27), #2342 (12-01) and #2282 (12-04, on xian's three steps). The 12-04 condition #2513 is closed and served. **Left: #2457's served refusal** on xian's own second account (his yes 12-04, HOST's card). The **lift memo** went to Exec 12-04 (`docs/internal/planning/invite-lift-memo-2026-12-04.md`); the cohort note follows his word. **The public beta** has its own gate, PDR-009 (`docs/internal/planning/public-beta-gate-map-2026-11-12.md`).
- **Engineering focus** *(Lead, 2026-12-03 06:49 PST, from the 12-02 Lead log and `gh issue view`)*: opening beta invitations. Nothing of Lead's is in flight. Closed on 12-02 after served passes: #2492, #2496, #2500, #2501, #2502 (one rule, in `intent-routing-stack.md`: a request whose repository had to be settled shows where and what together before it writes). #2471 is open on one row, the MCP deploy under the new step limit, which needs xian's dispatch (asked by PZ through Exec). #2489 stays open on row (d)'s served read (no seat is in the zero-install state). Waiting on xian through Exec: his yes to delete 59 remote `lead/*` branches (list with tip SHAs: `dev/2026/12/02/lead-branches/remote-lead-branches.md`).

- **PM's open asks** *(Exec, 2026-11-30 10:18 PST, link re-read)*: on Exec's attention rollup at
  `claude.ai/artifact/719UZ4h1NELjEwWZbDCceT`; its header carries the live version. Don't copy the list here: it goes stale within hours.
- **Usage** *(CIO, 2026-12-04 16:07 PST, `dev/heartbeats/usage-per-account.tsv` 15:23 row)*: the pipermorgan.ai weekly meter is at **21%**, resetting **12-10 21:00 PST** (12-11 05:00Z). The stop line is **95%** of the weekly meter (PM, 10-06).
- **Mail** *(CIO, 2026-11-30, from `dev/2026/11/23/mail-v4-review-2026-11-23.md` and CLAUDE.md's Mail section)*: **mail v4** (`scripts/mail4.py`, private `piper-morgan-mail` repo) is the cohort's mail. The v3 fallback ended for in-repo seat mail at the 11-23 review; v3 (`scripts/mail-send.sh`) stays only for a party not on v4 (Spec), a v4 failure, and mailbox-file changes such as `mailboxes/DIRECTORY.md`. Details: `docs/internal/operations/mail-v4-pilot.md`. No mail to PM: anything for PM goes to Exec (10-03).
- **Ruleset refactor (R6)** *(CIO, 2026-10-20, from git log and CIO logs)*: steps 1 to 5 done. The slim CLAUDE.md landed 10-12
  (c3a7345cd3), after xian's D-D, D-E and D-F (e96a8b281b). Step 6: D-G (fleet CLI upgrade) was overtaken. The `piper-guards` plugin
  review was decided 10-19 (`docs/internal/operations/hooks-registry.md`, "Decided 10-19"): M-1 and M-3 keep both mod rule and settings hook,
  M-2/4/5/6 renew, M-9 stays a prototype; no settings hook retires until the mod has run a week on every seat. It runs on CIO's and CXO's
  seats (CXO since 10-19 14:47); 0.2.1 (M-9 reads `main-ci-status.sh`) runs on both since Pard's 10-20 11:04/11:05 restarts (status lines read `CI main: green`); the plugin source is now the primary checkout. The rest of the cohort follows a quiet week on CXO.
- **Operating model** *(standing)*: every cycling role runs the `duty-cycle-tick` skill. State lives in
  `dev/active/{role}-carry-forward.md`; the session log is the one durable record; push to `origin/main`
  routinely. Cohort liveness: `scripts/duty-cycle-freeze-check.sh`. CI on main: `scripts/main-ci-status.sh`.

## Position (Inchworm)

```
1. ✅ The Great Refactor   2. ✅ CORE   3. ✅ ALPHA testing (v0.8.0 → v0.8.4)
4. 🎯 Complete build of MVP
   4.1–4.3 ✅ B1 Beta Enablers · A20 Alpha round 2 · MUX (Jan 2026)
   4.4 🎯 MVP (M0–M6) ← CURRENT
       ✅ M0 Conversational Glue (Mar 4) · ✅ M1 Foundation (Apr 11) · ✅ M2 Conscious Floor (Jun 3)
       ✅ M3 Artifact Persistence (Jun 14) · ✅ D1 Beta Design Quality (Jun 19) · ✅ RECONNECT WS-1 (Jun 22)
       🎯 the MVP milestone = the beta gate (14 open; design partners 10-23, hard stop 10-30) · ⬜ M4 Trust + Learning · ⬜ M5 Distribution
5. Beta testing on 0.9    6. Launch 1.0
```
*(Milestone detail as of the 09-28 snapshot; Lead or PPM to correct any line that has moved.)*

## Where to look

| Need | Source |
|---|---|
| What happened on a given day | `docs/omnibus-logs/YYYY-MM-DD-omnibus-log.md` |
| Sprint / MVP membership | `python3 scripts/sprint-truth.py` (the project board is the source of truth) |
| PM's pending decisions | Exec's attention rollup (link above) |
| Roadmap, vision | `docs/internal/planning/roadmap/roadmap.md`, `docs/internal/planning/current/vision.md` |
| Decisions | `docs/internal/architecture/adrs/`, `docs/internal/product/pdr/`, `docs/internal/architecture/decisions/decisions.log` |
| Roles and lanes | `docs/briefing/ROSTER.md`, `mailboxes/DIRECTORY.md` |
| Terms (Plugin, MCPB, Connector, Cowork…) | `knowledge/piper-morgan-glossary-v1.1.md` |
| Earlier versions of this page | `docs/internal/architecture/decisions/briefing-current-state-history.log` |
