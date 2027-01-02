---
type: briefing
title: BRIEFING-CURRENT-STATE.md - Where We Are Right Now
valid_from: "2025-09-30"
last_updated: 2027-01-01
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

- **Beta, current build** *(Exec, 2027-01-01 20:48 PST, `curl https://beta.pipermorgan.ai/health` this wake)*: healthy, git_sha `8e1cd337eb` (2951's delete guard, fixed at the handler and not seen on a served turn: older paths already ask safely; run 53249682878 per Lead, no migration). Also in it, with nothing a person sees: the to-do date module, the title-and-date reader switched off, and 2925's removal. Version string 0.9.0.1, environment production, alembic `d2891dropprofiles`. Source for what rode each promotion: the day's session logs and omnibus.
- **Promotions** *(Lead, 2026-11-30 10:25 PT, from `docs/internal/operations/alpha-promotion-standing-grant.md`)*: alpha 301s to beta.pipermorgan.ai (#2282). `origin/main` builds. Lead promotes under xian's standing grant (10-16): Step 0 READY, 07:00-21:00 PT, no daily count, beta's /health `chat_turns_last_30m.quiet` true and uptime ≥ 1800 s. A promotion carrying a migration needs xian's word. Exec pauses promotions while xian is in a live step (11-30). Served checks: `dev/active/pm-test-card.md`.
- **Version** *(PA and Docs, independently, both 2026-12-25 ~11:11-11:12 PST, `git ls-remote --tags origin`/`git tag --list`, `gh release list`: v0.9.0.1 is Latest)*: latest tag **v0.9.0.1** at `b569c9a78af483dc078b54af160127f4a180cbd7` (xian pushed the tag and published the release 12-25). First release on the self-host channel (#2532): numbered-tag updates via `scripts/self_host_update.sh` replace pulling `main`; the update path was tested once, end to end, and passed (issue #2532, `issuecomment-8072215329`). Beta serves a newer commit on purpose (the documents-update promotion rode in after the tag was cut) — the tag stays where it was cut, not at beta's current head. Release page: https://github.com/mediajunkie/piper-morgan-product/releases/tag/v0.9.0.1; notes `docs/releases/RELEASE-NOTES-v0.9.0.1.md`. Prior tag v0.9.0.0 at `c44dd081cb74`, the private beta (11-01). 1.0.0.0 is the production release, cut when the Production milestone closes. **Meanings** (xian 12-19, decisions.log): 0.8.x alpha, 0.9.x beta (MVP), 0.9.0.x private beta iteration, 0.9.1 public beta (before 1.0), 1.0 first production release. Canonical: `docs/VERSION_NUMBERING.md`.
- **MVP gate** *(PPM, 2026-10-30 17:11 PDT, `gh api …/milestones/5`)*: **PASSED; the MVP milestone closed on xian's Go.** The gate's ledger is `docs/internal/planning/beta-gate-standard.md`. History moved to `briefing-current-state-history.log` 11-05.
- **Invite hold: LIFTED 12-05** *(PPM, 2026-12-05 12:34 PST, updated 2026-12-07; xian "Yes, lift!", Exec 01M93EG9FW, decisions.log)*: every lift-memo condition was met: the three P0s closed, #2513 served, and #2457's second-account check passed 07:41. **The cohort note** (HOST's `docs/internal/planning/comms/cohort-note-send-ready-2026-12-05.md`, CXO passed) goes from xian's pipermorgan.ai address in Bcc; it carries his own "What Piper is for" (written 12-05, CXO's edits applied), and the send is his. **Self-hosted beta** (sprint 4 goal 1): the two candidates' notes are final (HOST, CXO passed) and on xian's card. Group access is #2533 (Tailscale Serve run pending, on xian's hand); releases are #2532. **Value and planning:** `docs/internal/product/value-proposition-v2-2026-12-05.md`; xian's document answers are in `docs/internal/product/document-model-decisions-xian-2026-12-05.md`; xian ratified the epics 12-05 16:48 (`docs/internal/planning/production-epics-proposal-2026-12-05.md`; epics #2549 to #2561; sprint 4 = V1 first). *Updated 2026-12-07 06:34 (PPM, from Exec 01M973J7EE, CXO 01M9799X85, `gh issue view`):* V1's first build is served on beta and CXO passed it; its reader move rides the next promotion. xian 12-06: the spend cap (#2547) defaults to $10 a day, sprint 5 puts documents ahead of the connector writes, and CXO's plugin rubric (#2168) is ratified. #2548 (model choice) closed 12-06, with Anthropic's light tier on Claude Haiku 5.5. The roadmap is re-folded to that spine (v19.4, 12-06). **The public beta** has its own gate, PDR-009 (`docs/internal/planning/public-beta-gate-map-2026-11-12.md`).
- **Sprint order and goal 1** *(Exec, 2027-01-01 18:02 PST, from Janus's rulings file and Lead's landing mails; where it differs from the line below, this one is newer)*: xian set the next three sprints, "Yes to all three; refactors first" (R-2027-01-01-i). Sprint 6 (01-08 to 01-21) runs in the order on `docs/internal/planning/production-sprint-6-draft-2027-01-01.md`; sprint 7 is the refactors and promises "which to-do" only; sprint 8 builds mobile's three screens. Goal 1, the to-do dates work, has xian's yes (R-2027-01-01-e). On main and on beta: the one date module (e938e832b9) and the title-and-date reader, switched off (892b3713ae). The switch waits for the answer turn to meet its bar too. Larger changes go the new way: Arch's note, then failing tests from a separate agent, then the build.
- **Engineering focus** *(Docs, 2027-01-01 04:18 PST, from the 12-31 omnibus)*: sprint 5 (12-25 to 01-07). On 12-31 beta moved four times and ended on c9d5df719b, with no migration. The AI date reader (2810) missed its bar three times and was stopped after xian withdrew a yes to serve it, so the reminder-answer goal is carried to sprint 6 (serving it needs a new yes). Simpler date fixes are served (by replay, dated to-dos that keep their date went from about 9 of 28 to 17 of 28). The "which project?" question works with one stored project and with two. Open from the day: 2929, 2933, 2939 (the real fix), 2940. xian's mobile design proposal is due 01-08 and the user guide first edition 01-13. Source: `docs/omnibus-logs/2026-12-31-omnibus-log.md`.

- **PM's open asks** *(Exec, 2026-11-30 10:18 PST, link re-read)*: on Exec's attention rollup at
  `claude.ai/artifact/719UZ4h1NELjEwWZbDCceT`; its header carries the live version. Don't copy the list here: it goes stale within hours.
- **Usage** *(Docs, 2026-12-15 07:13 PST)*: the 12-07 meter reading that stood here was stale and is removed. Read the live meter from `dev/heartbeats/usage-per-account.tsv`. CIO owns this line and may restore a dated reading.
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
4. ✅ Complete build of MVP (MVP milestone closed 10-30; v0.9.0.0 tagged 10-31)
5. 🎯 Beta testing on 0.9 ← CURRENT
   ✅ private beta open (hold lifted 12-05) · ✅ v0.9.0.1 self-host channel (12-25)
   🎯 Production milestone = 1.0 (431 open 12-28) · sprint 5 runs 12-25 to 01-07
   ⬜ 0.9.1 public beta (PDR-009 gate)
6. Launch 1.0 (cut when the Production milestone closes)
```
*(PPM, 2026-12-28 `19:26` PST, from the roadmap v19.5 Current Position, `gh` and beta `/health`; replaces the 09-28 snapshot, issue 2897.)*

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
