---
type: briefing
title: BRIEFING-CURRENT-STATE.md - Where We Are Right Now
valid_from: "2025-09-30"
last_updated: 2026-12-02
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

- **Beta, current build** *(Lead, 2026-12-02 14:49 PST, `curl …/health`, `gh run view 46988282216`)*: healthy, git_sha `c9efa8c623` (sixth promotion of 12-02, 14:46, standing grant, no migration). New on it: all of #2501 (after a repository answer, a held close, reopen, create or comment shows where and what together and writes nothing before the yes; the comment's text is read once and posted exactly as shown). Web's served rows are owed (mail 01M8WF617J: comment and create, close if the sitting allows; each ends "no"), CXO judges. Also on it: #2492 (the "yes" fix passed served, CXO; PPM closes), #2500 (passed served), #2496 (closed), #2471's deploy-step limits (staging and the promotion have run under them; the MCP deploy needs xian's dispatch, asked by PZ through Exec). Known and filed: #2502 (close and reopen confirm before reading a named repository, so a close after a repository answer shows two confirms). Not read served: #2489 row (d)'s status ask in the zero-install state.
- **Promotions** *(Lead, 2026-11-30 10:25 PT, from `docs/internal/operations/alpha-promotion-standing-grant.md`)*: alpha 301s to beta.pipermorgan.ai (#2282). `origin/main` builds. Lead promotes under xian's standing grant (10-16): Step 0 READY, 07:00-21:00 PT, no daily count, beta's /health `chat_turns_last_30m.quiet` true and uptime ≥ 1800 s. A promotion carrying a migration needs xian's word. Exec pauses promotions while xian is in a live step (11-30). Served checks: `dev/active/pm-test-card.md`.
- **Version** *(Docs, 2026-11-30 10:14 PST, `git ls-remote --tags origin`, `gh release list`: v0.9.0.0 still Latest)*: latest tag **v0.9.0.0** at `c44dd081cb74`, the private beta, served on alpha and beta. Prior tag v0.8.14.0 ("On Your Clock", 09-23). Release page: https://github.com/mediajunkie/piper-morgan-product/releases/tag/v0.9.0.0 (xian ran `gh release create`, 2026-11-01 11:10 PST, Latest); notes are `docs/releases/RELEASE-NOTES-v0.9.0.0.md`. 1.0.0.0 is the production release, cut when the Production milestone closes.
- **MVP gate** *(PPM, 2026-10-30 17:11 PDT, `gh api …/milestones/5`)*: **PASSED; the MVP milestone closed on xian's Go.** The gate's ledger is `docs/internal/planning/beta-gate-standard.md`. History moved to `briefing-current-state-history.log` 11-05.
- **Invite hold** *(PPM, 2026-11-30 10:15 PST, `gh issue view` on #2261, #2342 and #2282, box counts read this fire; PDR-008)*: **no invitations of any kind** (waiting-list confirmations and re-invites included) until PDR-008's six conditions are met, then xian's word. Met: #1551, #2283, #2178, #2292; #2261 closed 11-27. Open: #2342 (14 done, 3 open: one N/A note, the browser card and chat install rows, the App revoke row) and #2282 (2 done, 2 open: the consent-page redirect read, and the old callbacks removed after a week unused). Both wait on xian's Step G: (a) Connect, seat-github-1 sign-in and Allow are still his (Exec, 11-30). Then PPM sends Exec the lift memo. **The public beta** has its own gate, PDR-009 (`docs/internal/planning/public-beta-gate-map-2026-11-12.md`).
- **Engineering focus** *(Lead, 2026-12-02 08:03 PST, from the 12-02 Lead log)*: opening beta invitations; the invite hold now waits only on #2282's two rows. Nothing of Lead's is in flight. #2489 stays open on row (d)'s served read; its no-install-link variant missed one bar (6 of 10 on an off-topic ask) and landed by Arch's recorded amendment. #2476 closed; its dependent-offer residual is #2499 (Fast Follow), with the `create_issue` limit clause held by Arch. Waiting on PPM's placement: #2496 (drafted-issue title ask), #2497 ("Let me pull up" with nothing fetched), #2498 (project list renders on STATUS and not GUIDANCE), #2492.

- **PM's open asks** *(Exec, 2026-11-30 10:18 PST, link re-read)*: on Exec's attention rollup at
  `claude.ai/artifact/719UZ4h1NELjEwWZbDCceT`; its header carries the live version. Don't copy the list here: it goes stale within hours.
- **Usage** *(CIO, 2026-12-01 16:08 PST, `dev/heartbeats/usage-per-account.tsv` 15:23 row)*: the pipermorgan.ai weekly meter is at **49%**, resetting **12-03 21:00 PST** (12-04 05:00Z). The stop line is **95%** of the weekly meter (PM, 10-06). Normal pacing.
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
