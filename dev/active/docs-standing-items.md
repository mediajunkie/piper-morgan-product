# Docs Standing Items (Task List per v0.6 Duty Cycle)

**Purpose**: durable task list per v0.6 Duty Cycle architecture (reframed standing-items = task
list, per Architectural Decision 1). This is the slow-moving durable list — for fast-moving
session-to-session state, read `dev/active/docs-carry-forward.md` first; it's the higher-fidelity
source and is rewritten every substantive fire.

**Owner**: Documentation Management (Docs)
**Last touched**: 2026-09-19 ~09:57 PT — Watch surfaces reconciled against `docs-carry-forward.md`
(the fresher source), which had drifted 18 days ahead of this file without a corresponding refresh
here. No new action items found; this is a sync pass, not new work discovered.
**Last full rewrite**: 2026-08-19 13:0x PT. The prior version (unrefreshed since 2026-05-27, with
checkbox items dated through 06-15) had gone stale to the point of being misleading: 6 of its
cited GitHub issues (#1058, #974, #972, #1127, #1128, #1206) were all CLOSED (verified live via
`gh issue view` that fire). Kept only what's still genuinely open, verified live.

---

## B2 living-core-doc set — glossary tracked-state frontmatter — DONE 2026-10-01
**Added**: 2026-08-30. **Closed**: 2026-10-01 (31 days — flagged by `aging-standing-items.sh`; the "at first substantive touch" trigger never fired because nothing touched the glossary, which is exactly the no-named-trigger deferral the checker exists to catch. Done on the flag.)

Six documents now carry "current law" status per Arch's `living-core-docs.md` v0.1
(`docs/internal/architecture/reviews/2026-08-architectural-review/`): ESSENCE.md, SYSTEM.md (new),
intent-routing-stack.md, data-model.md, CONNECTORS.md (new), and **`knowledge/piper-morgan-glossary-v1.1.md`
— mine**. 60-day staleness contract; needs CXO's tracked-state frontmatter
(`last_updated`/`currency_claim`/`max_age_days`) added at first substantive touch, per the plan's
own sequencing — not urgent today, current header was prose-only (v1.4, dated 2026-06-27). **Landed 2026-10-01**: `type` / `role` /
`last_updated: 2026-06-27` (the true last content edit) / `last_verified: 2026-10-01` /
`currency_claim` (free text, per the 08-30 amendment) / `max_age_days: 60`. `check-staleness.py` reads
it (OK, carries last_verified); `check-acronyms.py` parses the identical 20 terms before and after
(verified against the HEAD copy, not assumed). Recurring half now lives in the duty triggers below:
re-verify the glossary at least every 60 days, or whenever the acronym lint trips on a missing term.

---

## Active items

### `main-old` branch + its classic protection rule — RESOLVED on my side 2026-09-24
**Added**: 2026-09-22. **Closed (my tracking)**: 2026-09-24.

Verified via `git ls-remote origin main-old` — branch exists, last commit `5275936ee7` (2025-10-26,
"Merge pull request #219 … copilot/create-new-sprint"), carries history never merged into `main`.
Surfaced while PM retired `main`'s classic protection rule for #1744 (a ruleset replaces it) —
`main-old`'s own classic rule blocks nothing relevant, so PM left both in place mid-fix. Janus
(DinP) content-verified it 09-24: 501 of 503 files match `main` by content, two obsolete sprint
scripts absent, nothing critical stranded — the "does history need preserving" question is
effectively answered no. **Now on PM's own decision page via Janus** as a low-urgency
leave-frozen-or-delete call, with Janus's report linked — no longer mine to track; the actual
delete is repo-admin-level regardless. Dropping from active tracking, not deleting the branch
per Pard's ask so it doesn't disappear.

### PreCompact hook, locality differentiation: CLOSED 2026-12-31, no longer needed
The hook is wired only in Amber's user-level settings (read today; project settings have `"PreCompact": []`, and `hooks-registry.md` section 2 says the same), so it only fires on Amber's persistent seats. There is no remote or ephemeral session for it to tell apart. A move to project level would be a hooks change, listed in the registry, not this row.

### Critical-docs YAML-frontmatter upgrade — DONE 2026-09-19 (except explicitly-deferred .serena/memories)
**Added**: 2026-05-28. **Closed**: 2026-09-19, same day PM confirmed it was still wanted, at the
next real PM engagement — exactly the deferral condition this item had been carrying since 08-31.

PM directive: upgrade critical docs to proper YAML frontmatter. Filed **#1826** with live counts
(81 ADRs / 80 patterns / 69 methodology docs, all previously frontmatter-less) once PM confirmed
priority; dispatched 3 background agents to execute the validated pilot pattern (prepend-only,
0 body deletions, git-log-derived `valid_from`/`last_updated`) per corpus. All three landed clean
and were independently re-verified against `origin/main` (not taken from either agent's
self-report) — `grep -L '^---$'` across all 230 files returns empty, numstat deletion sum is 0
across every batch. Issue closed with full evidence.

- [x] **Briefing (17)** — DONE, `b40876b87` (2026-05-28 pilot).
- [x] **ADRs (81)** — DONE, `bf77d8743`..`fd702c23d` (2026-09-19).
- [x] **Patterns (80)** — DONE, `f7a677a17`..`00e23dc88` (2026-09-19).
- [x] **Methodology (69)** — DONE, `9a2dbcbb8`..`5b2f9c138` (2026-09-19).
- [ ] **.serena/memories (~29)** — explicitly out of scope per #1826's own AC (lower priority,
  Serena tool memory, not the institutional-memory target the original directive was aimed at).
  Separate pass if ever wanted. **Note for whoever picks this up**: both #1826 agents found that a
  naive `git log --diff-filter=A` reports the wrong `valid_from` for any file re-added by the
  2026-08-29 repo-wide reorg (reports the reorg date, not true creation) — use `--follow`.

### Cycle / daily ops (recurring, still current)

- [ ] **Daily merge-keeper sweep** — Docs-owned; catches stranded session logs / unmerged
  feature-branch work within 24h. Per Sign-Off Discipline.
- [ ] **MANIFEST regen across mailboxes** — after mail-discipline operations;
  `scripts/regenerate-mailbox-manifests.py --role docs`.
- [ ] **Omnibus log cadence**: prior day at START, `create-omnibus` skill, then activity rows.

**User guide carry-over (Filed 2027-01-01)**: when the new guide replaces the Beta Feature Guide's Learning section, carry CXO's two "No ratings yet" sentences over.

## Watch surfaces (owned by others)

*Pruned 2026-12-31 after a live `gh issue view` on each cited number.* Dropped as closed: #1493 and its six slices, #1533, #1585, #1644, #1683, #1720, #1721, #1725, #1726. Dropped as not mine and without a number: the marker-provenance finding (CIO). Dropped as superseded: the Feature Guide click-through (that guide is being replaced by the new user guide).

- [ ] **#1499** (route-surface audit) and **#1522** (false-trails audit): both still open 12-31. Lead's, not mine to force.

## Blocked items

(none currently)

## Recently completed (rolling, ~7 days — see session logs / omnibus for full detail)

- 2026-10-01 — Glossary tracked-state frontmatter (B2 living-core, 31d aging flag). Also removed the B3 corpus-disposition section (closed 2026-09-01, had sat as a top-level 'COMPLETE' section for a month and kept tripping the aging checker).

- 2026-08-19 — **Weekly Ship #056 "Fundamentals First"** published, live-verified, 2 real defects
  caught+fixed, 5 load-bearing claims fact-checked against primary logs, Exec notified.
- 2026-08-19 — **Omnibus backfill, 08-17 + 08-18** (2-day gap found+closed same-day, 27 session
  logs synthesized, 27 activity-log rows appended, 2 genuine cross-role discrepancies preserved).
- 2026-08-17 — **Weekly Docs Audit #1643 CLOSED** — 7 real fixes, 2 systemic findings surfaced
  (not swept under the rug), #1644 filed for residuals.
- 2026-08-17 — **Omnibus backfill, 08-14/15/16** (3-day gap found+closed, chain verified
  continuous 07-27→08-16).
- 2026-08-18 — **9-day duty-cycle-heartbeat gap found+fixed** (Exec found, HOST verified, Docs
  fixed same-fire, now a standing per-fire practice).
- 2026-08-13 through 08-16 — 4 blog posts published end-to-end (Alpha Launches, Confabulating a
  Peer's Unfinished Work, The Fabricating Standup, The Architect's Own Trap), zero rendering
  defects; website#31 publish-post.js rendering bug found, fixed, back-applied to 15 historical
  Ships.

## Open owner:docs issues (added 2026-12-12 by owner-label-check)

| Item | Trigger | Filed |
|---|---|---|
| Issue 2528 (CLOSED 2026-12-12, 3a9ad88034) | Carry only: send CXO the privacy draft line 89 (says a server-side model key is set) when the 2063 packet reaches that file | **Filed**: 2026-12-12 |
| Issue 2474 self-hosted first account is admin | CLOSED 2027-01-01 (11 of 11, run of 12-27) | **Filed**: 2026-12-04 |
| Issue 2533 self-host team use | CLOSED 2027-01-01 (4 of 4, guide section 198b7b6d27) | **Filed**: 2026-12-14 |
| key: announce-2609-rule. Issue 2609 trial: rule on the issue. OWED[key: announce-2609-rule; to: cio; by: 2027-01-07]: announce the rule to the seats at the 01-07 STOP fire, count baseline 01-01 to 01-07, read 01-15 with CIO | 2027-01-07 22:12 fire | **Filed**: 2026-12-10 |
| Issue 2532 self-host release channel: tested run v0.9.0.0 to v0.9.0.1 | DONE 2026-12-25 (issue comment 8072215329, mail 01MAQ3QQJF6E5W782SHNMYPVCH). Row was stale until 12-29. Nothing owed by Docs | **Filed** 2026-12-12 |
| key: h1-skill-note | DONE 2026-12-25 (publish-to-blog v0.28). OWED-CLOSED[key: h1-skill-note]: note landed | **Filed**: 2026-12-17 |
| key: erase-plan-line-refs. Lead's change 2159 step 1 moves the erase plan from the erase script into a new module under services (mail 01MA4R4H2N5MK5PYZ5FVVTSZPV, review with Arch and HOST). Docs files that cite plan line numbers will point at moved lines. Left: when Lead sends the new locations after it lands, update the cites in docs I own (the privacy packet draft line refs go with the 2063 packet). Do not edit before it lands. | Lead's landing note | **Filed**: 2026-12-18 |

---

*This file is task-list-as-standing-items per v0.6 architectural decision 1. Append/edit during
cycle fires; durable across sessions; never deleted — refresh instead of letting it drift, per
the 2026-08-19 rewrite that prompted this note.*
- When the user guide first edition is live: move BETA_FEATURE_GUIDE body to docs/public/user-guides/legacy-user-guides/, leave a one-line pointer, repoint docs/user-guide.md and the release runbook (ruled 12-30, Comms plan). **Filed**: 2026-12-30
- Beta Feature Guide, Learning section: add "A percentage appears only once a rating has been counted, and 0% means every rating so far went the wrong way." once Web has seen it on beta (R-2027-01-01-c covers it; asked Web via Exec 01MB9905DACX88X15NHFG7XTVZ). Web 10:53 (01MB99JTMN474HAMYJ4VSMYMV5): no rating found that can be made through the app, 11 of 11 patterns at 0/0 on one seat account, so the read may not happen without Lead. CXO approves the words when Web sends a quote. Any new guide sentence sent to CXO names the beta read behind it. **Filed**: 2027-01-01
- Beta Feature Guide, Learning section: add "There is no rating button on this page." (CXO words, 01MB99VRADQ1XJM80ACW90WS25) once Web confirms it on the served page (asked today). The percentage sentence now waits on issue 2944 (Lead: no handled turn records an outcome). If the cards leave the page or change words, revise the guide. **Filed**: 2027-01-01
