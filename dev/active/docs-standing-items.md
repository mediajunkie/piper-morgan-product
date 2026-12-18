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

### PreCompact hook — locality differentiation (owed since May, CIO re-flagged 2026-08-23)
**Added**: 2026-08-23 (row); underlying obligation dates to a May second-incident memo — older
than this row, per CIO's audit anchor-date question, see the reply on that.

`.claude/hooks/precompact-signoff-warning.sh` — I'm the named owner (per the May 10 second-incident
memo). Of the 3 proposed refinement options, 2 are addressed (severity tiering, shipped May 10;
"safe to compact" self-serve path, was already substantively present via SOFT tier's option (c),
reworded 2026-08-23 to match the proposal's exact language — `298fd4f89`). **Option 1 (locality
differentiation) is the genuine remaining gap** — described as highest-leverage, lowest-effort at
the time, but requires real design: reliably detecting "local persistent Model-A worktree" vs.
"remote/sandbox/ephemeral session" isn't obviously solvable with an available signal (no confirmed
env var or session metadata to key off yet). Touches a hook that wedged 4 agents (PPM, Lead Dev,
CXO, CIO) in the May 10-17 incidents — needs proper behavioral testing before shipping any
control-flow change, not a same-fire patch. Scope the detection mechanism first, then implement +
watch it fire before trusting it, per CLAUDE.md's hook-verification discipline.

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
- [ ] **Omnibus log cadence** — daily synthesis for prior day, `create-omnibus` skill. **Note**:
  the cadence slipped twice this week (3-day gap 08-14/15/16, then a 2-day gap 08-17/18 — both
  found and closed same-week, not by external flag). Verify 08-19 gets its omnibus on 08-20
  without a third gap; if it slips again that's a pattern worth naming, not just re-fixing.

## Watch surfaces (things owned by others, checked periodically — don't re-derive, don't re-chase)

*Reconciled 2026-09-19 against `docs-carry-forward.md`'s "Watch surfaces" section (the fresher,
continuously-updated source). Items below carry the carry-forward's own dates where they've moved
since this file's last full rewrite; anything not re-confirmed there in the last few weeks is
marked accordingly rather than silently dropped.*

- [x] **BRIEFING-CURRENT-STATE engineering/CI/backlog staleness** — flagged 2026-08-17 (#1643),
  escalated directly to Lead Dev 2026-08-24, fixed same-day. Resolved, dropping from watch.
- [ ] **Time-handling audit cluster (#1493, closed) → 6 F-slice children** —
  #1556/1574/1575/1576/1577/1588, filed 08-09/08-10, root cause "no per-user timezone exists
  anywhere in the system." **New to this file 2026-09-19** (was tracked only in carry-forward since
  09-13). Proposed to PM 09-13 as one project routed to Lead Dev; offer to draft the routing memo
  still not confirmed by PM as of 09-19 — watching, not chasing. (09-19: Lead asked where this offer
  went, since it was never mailed to them — clarified it was a PM-facing offer, not a Lead-facing
  one; see `mailboxes/docs/sent/reply-docs-to-lead-cc-exec-the-0913-offer-...-2026-09-19.md`.)
- [ ] **Three PM-directed audits, early August, zero follow-through** — #1499 (route-surface),
  #1522 (false-trails), #1533 (principal-dropping). **New to this file 2026-09-19**, same
  PM-answer-pending status as the cluster above.
- [ ] **`last_verified` bulk-stamp cluster** — **superseded numbers**: this file's 09-01 figure
  (20/38) is stale; carry-forward's 09-07 audit (#1725) read 24/38, unchanged from 09-03. Structural
  fix now filed as **#1726**, CIO's lane — no longer a re-escalate-each-audit item. Check again at
  the 09-21 Weekly Docs Audit.
- [ ] **`universal-list-architecture-guide.md` duplicate** — GH #1585, two paths, diverged content,
  Sept 2025 reorg artifact. Confirmed 2026-08-30 as a genuine judgment call, not mechanical. Still
  unowned/unclaimed as of last check (2026-08-30) — not re-verified this pass, due for a live check.
- [ ] **#1644** — full v19 historical fold of roadmap.md still owed (PPM's lane). Header-date
  symptom fixed 2026-08-24; narrative content still frozen at July 16 state as of last check
  (2026-08-30). Not mine to force.
- [ ] **#1683** — 145 editorial-calendar rows genuinely syndicated but `status`/`canonicalSite`
  never bumped (2026-07-19 migration root cause). Independently corroborated 2026-08-30 by
  Dispatch-PM. Needs a scripted per-row day-of-week-routing reconstruction before any bulk fix.
- [ ] **#1720/#1721** — filed by Docs (missing onboarding screenshots), already triaged by PPM into
  FLYWHEEL — watch for progress. **New to this file 2026-09-19** (carried in carry-forward only).
- [ ] **CXO's marker-provenance-field finding** — no observed/derived flag on the heartbeat marker,
  found 2026-09-05. CIO's lane, not mine. Watch for the fix landing. **New to this file 2026-09-19.**
- [ ] **Feature-guide 4-item PM click-through** — PM commitment cited 2026-08-16, PA's code-level
  verification done 2026-08-19. **Status unknown — dropped out of carry-forward's watch list at
  some point without an explicit resolution note.** Not re-verified this pass; flagging the gap
  rather than assuming either "done" or "still open." Worth a direct PM check next engagement.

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
| Issue 2474 self-hosted first account is admin. Lead ticked 10 of 11 rows 12-14. Last row left open: at the 2533 run, quote on the issue that the first account is shown as admin and that the Invites page opens for it | The 2533 run happens (xian's hand via Exec; no time named) | **Filed**: 2026-12-04 |
| Issue 2533 clean-machine run with a second device. Owner label moved from Lead to Docs 12-14 (Lead mail 01M9VSXS53). Left: the guide section and the run itself, with xian. VM piper-clean held for it (9.4 GB). Quote the admin and Invites reads on issue 2474 in the same run | xian sets a time through Exec; Lead asked Exec 12-14 whether the run is on his card or parked | **Filed**: 2026-12-14 |
| Issue 2609 ONE-RECORD-PER-CHANGE trial (Docs with CIO) | Sprint 5 opens, CIO and Docs agree the trial's record | **Filed**: 2026-12-10 |
| Issue 2532 self-host release channel. Script on main (6346af22ce). Guide section LANDED 12-12 with CXO's words and the not-yet-tested note. Left: the tested run from v0.9.0.0 to v0.9.0.1 with migrations (first step runs the script from the tag), then remove the note and tell CXO and Lead. Keep the SELF_HOST_UPDATE_REMOTE hook out | The first tag v0.9.0.1 exists (PZ prepares the line, xian pushes it after HOST reads the ruleset, after tomorrow's promotion at the earliest). Run it the same fire | **Filed** 2026-12-12 |
| key: h1-skill-note. Heading convention: drafts use one hash for sections on purpose (LinkedIn paste). Web and CXO agreed option 1, a render-time one-level shift of every body heading (CXO 01MA3542667M2F4MT2C3WTT04M, my reply 01MA3555HDAHD6667664Z9CKXS). Left: when Web says the shift is live, add one line to the publish-to-blog skill's H1-in-body note saying the page demotes at render. No converter change unless xian drops the LinkedIn reason. | Web says the render shift is live | **Filed**: 2026-12-17 |
| key: erase-plan-line-refs. Lead's change 2159 step 1 moves the erase plan from the erase script into a new module under services (mail 01MA4R4H2N5MK5PYZ5FVVTSZPV, review with Arch and HOST). Docs files that cite plan line numbers will point at moved lines. Left: when Lead sends the new locations after it lands, update the cites in docs I own (the privacy packet draft line refs go with the 2063 packet). Do not edit before it lands. | Lead's landing note | **Filed**: 2026-12-18 |

---

*This file is task-list-as-standing-items per v0.6 architectural decision 1. Append/edit during
cycle fires; durable across sessions; never deleted — refresh instead of letting it drift, per
the 2026-08-19 rewrite that prompted this note.*
