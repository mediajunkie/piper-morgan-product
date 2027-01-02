# Web Standing Items (Task List per Duty Cycle)

**Purpose**: durable task list per Duty Cycle architecture (standing-items = task list). Append/edit during cycle fires; durable across sessions; never deleted.

**Owner**: Unicorn Web Designer (Web) — pipermorgan.ai (`piper-morgan-website` repo)
**Created**: 2026-05-29 at v0.7 worktree-cycle adoption prep
**Last refresh**: 2026-08-15 (Amber/Opus 5 session) — PM answered both open publishing-tooling questions directly

⚠️ **This file sat unread for the first six days of my Amber session** (7/26–7/31) — I'd
been checking `web-carry-forward.md` at every fire but never this file, which the skill
names as the separate durable task list to check at (0,0). Same shape as this week's own
"correct mechanism, no consumer" family, one level more mundane: not a broken tool, just a
surface I'd stopped reading. Caught it only because the mail queue and carry-forward were
both genuinely empty and I went looking for what else the skill says to check.

**Operating notes (current):**
- **Two-repo shape, unchanged in substance, host changed**: code work lands in
  `piper-morgan-website`, cycle artifacts (this file, logs, mail) live in
  `piper-morgan-product`. As of the 2026-07-25 Amber migration, **both repos now have
  proper Model-A worktrees** (`piper-morgan-worktrees/web`, `piper-morgan-website-worktrees/web`)
  — the "no worktree, main-direct" model described below is Desktop-era and superseded.
- ~~**Cycle launch status**: STOOD DOWN since 2026-06-06~~ **SUPERSEDED.** The duty-cycle is
  live and has been running continuously since 2026-07-26 on Amber (`fafad118`,
  `22 6,9,12,15,18,21 * * *`), six fires a day, mail-aware every fire. The "manual,
  PM-handoff sessions" framing belongs to the pre-Amber Desktop model.
- **Recipient-owns-MANIFEST discipline (cohort-wide, adopted 2026-06-07)**: when filing outbound memos, drop the file in the recipient's `inbox/` (+ cc copies) and DO NOT touch the recipient's `inbox/MANIFEST.md` — they own it. Web is sole writer of `mailboxes/web/inbox/MANIFEST.md` and `mailboxes/web/read/MANIFEST.md`.
- **Product-main commits**: explicit-paths-only on `git add`, never directory adds; `git fetch` + `git rebase origin/main` before push to handle concurrent cohort writes (Amber-era mechanism — push-to-ref via `mail-send.sh` for mailbox writes, direct rebase-and-push for everything else); `git diff` verify before commit on shared MANIFEST files.

---

## Active items

### #998 COMPOSE-UI-V1 — SUPERSEDED. Live system is `/admin/calendar/compose` on Vercel (Next.js, website repo)
**Correction (2026-07-19)**: this section described a FastAPI implementation
(`web/routers/admin_compose.py`, product repo) that never reached product `main` —
confirmed only present in stale abandoned worktrees. The line "Phase 3 Image Upload
— next" was 4 weeks stale; image upload actually SHIPPED 2026-07-16, via an entirely
different, newer implementation that fully supersedes this one. Current reality:

- **Live system**: `piper-morgan-website` repo, `/admin/calendar/compose`, deployed
  on Vercel (migrated off GitHub Pages the week of 2026-07-12). Password-gated
  (JWT session), edits commit directly to `piper-morgan-product` via the GitHub
  Contents API (`src/lib/github-drafts.ts`).
- **Phase 1** (read-only calendar) — shipped 2026-06-06 (`fb105534b`, `/admin/calendar/`).
- **Phase 2** (edit + autosave) — shipped as part of the Vercel migration work,
  week of 2026-07-12 (`src/pages/api/compose.ts`, `ComposeApp.tsx`).
- **Phase 3** (image upload) — shipped 2026-07-16. File picker → uploads land next
  to the draft markdown in the product repo (same GitHub API path as saves).
  Does NOT do webp conversion (needs cwebp/Pillow, unavailable in Vercel's
  serverless environment) — that step still runs at actual publish time via
  `publish-post.js`, unchanged.
- **Phase 4** (mark-ready + git handoff) — **CLOSED 2026-08-31**. Sat 43 days undecided until
  CIO's date audit caught it; escalated to PM cc Docs same day. Docs checked their actual workflow
  (not memory of it) and confirmed the real trigger is always a direct human signal from PM/Comms,
  never a status field — `ready-for-docs` shows 0 live rows using it. "Git handoff" was already moot
  (autosave+auto-commit covers it); "mark-ready" wasn't filling a gap Docs actually has. A future
  machine-readable ready-signal would be a fresh ticket, not a revival of this one.
- PM gave unprompted positive feedback on this system 2026-07-18, specifically
  because edits are agent-discoverable via git (see memory:
  human-first-agent-aware-interfaces). PM is now thinking about expressing more
  processes as admin UIs — worth surfacing ideas as they come up.

### Genuinely still open, carried forward

⚠️ **Table shape adopted 2026-08-31** (not just diary-dated prose) after checking
`scripts/aging-standing-items.sh` against my own file post-dating and finding it still reported as
a COVERAGE GAP — the broadcast's "date it like a diary entry" description doesn't match what the
checker actually parses (a markdown table with a `Filed` header column; no fallback for inline
bullet-list dates). Flagged to CIO as a doc/script mismatch likely to bite anyone else who read the
broadcast literally; converting my own file to the real required shape rather than staying
superficially-but-not-mechanically compliant.

| # | Item | Filed | Status |
|---|---|---|---|
| 1 | **Obs-pass joint walkthrough** | 2026-06-17 | **Hold for** PM's +1/−1/defer; not Web's to close. Pre-staged 2026-08-31: full 31-item reconciliation done live via Playwright against the deployed site, not code-reading. 13 resolved, 10 still open, 1 new finding, 1 page substantively changed. Artifact: `pipermorgan-walkthrough-prep-2026-08-31.html` — https://claude.ai/code/artifact/b02c86c4-0131-432f-b9b8-752ffc2d0b84. Canonical source: `dev/2026/05/24/site-observation-pass-2026-05-24.md`. |
| 2 | **Site walkthrough** (formal joint pass) | 2026-05-29 | **Hold for** PM joint session; not Web's to close. Same 2026-08-31 prep pass covers this — artifact above follows the A–E order proposed 5/28 (`dev/2026/05/28/...`), resuming cleanly at `/methodology`. |
| 3a | **Newsletter CTA stopgap — CLOSED 2026-10-02.** PM chose a two-step plan: (1) be honest about what's live today, (2) design the real preference-based system later (see 3b). Step 1 shipped same-day: `/blog`'s CTA no longer solicits emails into the dormant Buttondown list (0-1 subscribers, nothing ever sent). It now links directly to the two real, live channels — LinkedIn newsletter (insight + weekly digest) and Medium (full blog minus the digest) — with a generalized "800+" figure across both, exactly as PM framed it (not a precise reconciled sum). Shipped website `4b6cf04`. Verified: eslint clean, `tsc` errors confirmed pre-existing via git-stash A/B, dev-server render checked via computed styles. **Live production confirmed in a real browser** (`pipermorgan.ai/blog`, JS executed, not curl) — correct LinkedIn/Medium hrefs, zero "576" text. **Methodology note for next time**: a plain `curl` against this page can never verify its content — `BlogContent` uses `useSearchParams()`, forcing the whole section behind a `<Suspense>` fallback ("Loading blog posts...") that curl always sees instead of real content, deploy-state notwithstanding. A curl-based polling loop was briefly (wrongly) used to check this; caught and replaced with a real browser check before reporting done. | 2026-09-20 (audit) / 2026-10-02 (resolved) | Closed. |
| 3b | **Preference-based signup system** — straw-model plan drafted and sent for PM review, 2026-10-02 same day as filed: `dev/2026/10/02/newsletter-preference-signup-straw-plan-2026-10-02.md`. Forensic search found no prior built plan (closest precedent was PM's own 08-15 mention, never designed). **Key finding that changes feasibility**: checked Buttondown's actual docs rather than carry forward the old unverified "may need multiple newsletters" assumption — Buttondown natively supports tag-based segmented sending *and* a subscriber-facing self-service preference Portal, so one list + three tags (`pref-blog`/`pref-ship`/`pref-beta`) is plausible, no multi-newsletter infrastructure needed. Five open questions posed to PM in the doc (tag model, form structure, Portal acceptability, Step-1-CTA fate, legacy-tag migration) — **not implementation-ready until PM reviews and answers.** | 2026-10-02 | **Hold for** PM's review of the straw plan — explicitly not urgent, PM may not get to it same-day. |
| ~~4b~~ | ✅ **CLOSED 2026-09-20 — website#43 SHIPPED** | 2026-09-19 | `public/assets/blog-images/source/` (240.7 MB / 172 files = 74% of deployment payload, publicly served, needed by nothing at build or publish time) moved to `assets-source/blog-images/`; `SOURCE_DIR` updated in six scripts. **Move, not delete** — 172 basenames have **zero overlap** with the product repo's `drafts/{published,images-archive}/` (202), so these are the only copies in git. ⚠️ My original *"per website#37"* justification was **wrong** (different repo + directory, closed since 09-12) — corrected on the issue and to PM before either acted. PM: *"100% approve moving those huge pngs so they do not get deployed, ASAP!"*, explicitly *don't hold for measurement*. Shipped `300c89cd`, deploy success, live-verified: source PNG **404** (was 200/3.84 MB), served webp still **200**, `/blog` + `?page=16` render **0 unloaded images, 0 console errors, 0 4xx**. **Bracket for the storage reading**: commit `300c89cd`, landed **2026-09-20 09:09 PDT**. **No storage claim made** — dedup behaviour is dashboard-gated and unverified. |
| 4 | ✅ **CLOSED 2026-09-25** — Exec's sprint-plan memo, citing PM's own dashboard number directly: "Vercel storage VERIFIED healthy today — 527 MB post-retention, standing item closed." Resolves the remaining ceiling/dedup question by mooting it (well under the 10 GB free-tier ceiling; PM's own read, not re-derived by Web). Original Q1-answered note and filing preserved below for the record. | 2026-09-09 | Closed via PM's own dashboard reading, relayed by Exec — no further action from Web. |
### FTUX interview render-check — CLOSED 2026-09-08 (Web's part; CXO's design call still open)
- [x] Lead provisioned a genuinely cold account (`web-ftux-cold`, real signup flow, 0 prior state)
  and restarted the dev server with `PIPER_FTUX_INTERVIEW=1` confirmed in its process env.
  Re-verified the flag directly (same PID, same start time) immediately before acting rather than
  trust the memo alone. Logged in via real Playwright browser interaction, sent a first message
  ("Hi"), captured the exchange verbatim: the reply **leads** with CXO's two-line interview copy
  exactly as specified, and **asks the question**. Traced a third paragraph in the same reply to
  `personalization_service.py`'s `FIRST_RESPONSE_PERSONALIZATION_NOTICE` (CXO's own prior ADR-075
  OQ-3 direction, not the `why_asking` string that was cut) and reported it precisely rather than
  rule on it myself — CXO's design call whether the combination is fine. Reported to CXO cc
  Lead/Exec/PPM/PM with the verbatim exchange, screenshots, and the layer named (local dev server,
  not live production).
### website#39 era-clustering backfill — CLOSED 2026-09-06
- [x] Comms found the real root cause (era computed from `publishedAt`, not `workDate` as
  originally diagnosed); independently re-derived the full 288-post mapping from scratch against
  `episodes.ts`'s 7 era ranges — exact match, zero ambiguity. Applied to `data/blog-metadata.csv`
  (source of truth): 287 `cluster`-only changes, field-verified. `weekly-ship-44` correctly skipped
  (a separate orphan-duplicate-JSON-entry bug, filed as website#41). Regenerated
  `medium-posts.json` via `sync-csv-to-json.js`, build clean. Shipped website `1bc123f`, Vercel
  deploy confirmed `success`. website#39 closed with full evidence; replied to Comms cc PM.

### website#41 orphan duplicate JSON entry — CLOSED 2026-09-06
- [x] Root-caused via git history (not guessed): commit `1f66571` ("Slug fix: weekly-ship-44 →
  weekly-ship-044-what-survives-an-experiment"), 7 minutes after the original add commit, intended
  a rename but the write path added a new entry instead of updating in place, leaving
  `weekly-ship-44` behind as a stale orphan. Comms confirmed nothing to reconcile on the
  editorial-calendar side. Removed the orphan entry from `medium-posts.json`, structurally verified
  (exactly 1 post removed, 0 other changes), skipped a redirect (7-minute exposure window,
  disproportionate). Shipped website `441ef10`, deploy confirmed `success`, closed with full
  evidence, replied to Comms cc PM.

### Alt-text backfill — COMPLETE 2026-06-17
- [x] **blog-metadata.csv imageAlt** — all 276 filled; editorial-calendar 144 synced; medium-posts.json rebuilt; pushed to main (`03a4f42cc`). Verify via `/admin/calendar/` (gap count should be 0 for published posts with imageSlug). Plan: `dev/active/alt-text-backfill-plan-2026-06-17.md`.

### Publishing tooling (web's lane; engine in `scripts/`)
**Staleness review 2026-07-19 (PM asked)** — one item is confirmed stale, two are
genuinely unverifiable from here (no reliable signal either way — asking PM
rather than guessing):
- [x→STALE, CORRECTED] ~~**Web GUI v2** — deferred; depends on CLI B proving the
  model + a local API runtime decision.~~ This described a plan that never
  happened — the actual next-gen web GUI (`/admin/calendar/compose` on Vercel)
  already shipped via a completely different path (GitHub-API-backed, no local
  API runtime involved) and is live + PM-praised. Same superseded-plan pattern
  as the old #998 FastAPI entry corrected above. Nothing left to build here;
  this line is now just historical.
- [x→ANSWERED 2026-08-15] ~~**CLI B trial-run**~~ — PM: fairly well superseded
  by compose, except possibly as scripts Docs uses internally as part of the
  publishing process (PM wasn't fully certain of that detail). Not closing the
  door on `scripts/publish-cli.js` entirely — worth checking with Docs whether
  they lean on any of it — but no further action needed from Web; the open
  question that had been sitting since 2026-07-19 is resolved.
- [x→ANSWERED 2026-08-15] ~~**`--mode=archive` scope**~~ — PM: the need has
  passed. Closed, no further action.
- [x] **#1669 — CLOSED 2026-08-30** (website `3019ac9`). Added
  `scripts/check-hero-image-refs.js`, wired into `prebuild`. Traced the
  real historical bug location from the actual fix commit (an `<img>`
  embedded in `blog-content.json`'s HTML content, not just
  `medium-posts.json`'s structured fields) rather than guessing — checks
  both. Verified failing-first by reintroducing the exact historical bug
  pattern before committing.
- [x] **Above-the-fold hero design — SHIPPED 2026-08-29** (website `b21d89e`).
  Replaced the generic marketing `<Hero>` on `/blog` with the pre-existing
  (previously unwired) `organisms/FeaturedPost` component, extended with a
  new `compact` prop, populated with the actual most recent post
  (title/excerpt/image/dates via `sortByPubDate`). Verified with a real
  Playwright screenshot against local prod build, compared directly to the
  08-28 "before" baseline: post-grid section now visible at y=688 in an
  800px viewport (was barely peeking in before). First real design use of
  the browser-automation pilot tooling — genuinely unblocked this fix (the
  visual claim couldn't have been confirmed on code-reading alone, which is
  exactly how the 08-09 partial fix shipped without catching this).
  **PM reaction, 2026-09-01**: unprompted "the new blog landing page looks wonderful!" — closes
  the loop from shipped-pending-PM-reaction to confirmed-well-received. Nothing further needed.
- **Buttondown native newsletter publishing** — tracked in the "Genuinely still open" table above
  (#4). Explicitly long-term/not-urgent; PM doing research 2026-08-31, no action from Web until then.

## Blocked items
None currently open.

## Recently completed (rolling, ~14 days)

⚠️ **Retrimmed 2026-09-30** — the prior trim (2026-07-31) had gone ~8 weeks stale against this
section's own ~14-day window (flagged 09-29, fixed same-week rather than left flagged again with
no trigger). Everything before ~2026-09-16 dropped; full detail for anything dropped is in git
history and the dated session logs, per the file's own "pointers not duplicated content" principle.

- **2026-09-29** — website issue **1905 CLOSED**: two posts (09-26, 09-27) silently missing from
  the Eras browse backfilled (`cluster` empty → `the-alpha` / `the-mechanism`, verified against
  `episodes.ts`'s `ERAS` ranges, not just Comms's stated values); root cause closed at the source —
  `publish-post.js` now derives `cluster` from `--work-date` when `--cluster` is omitted (7/7
  boundary tests against all real eras, including the open-ended current one), superseding a
  2026-05-16 "leave empty, manual review" design note whose underlying premise (mapping wasn't
  mechanical yet) the 09-06 website#39 backfill had already invalidated. Shipped website `e2baf72`.

## Queued — xian's idea, 2026-11-02 (when there's time)

- **Independent fresh UX audit of the current alpha/beta UI, alongside the "mobile-first, at last" review.** **Filed**: 2026-11-02. Source: xian, mid-turn message to Web ("idea for when there's time"). Not started. Open questions before starting: what "mobile-first, at last" refers to (not found in my notes; ask Exec or CXO for the source), and the split with CXO, who owns visual and experience direction (Web would observe and report, not decide). Web now has a signed-in alpha browser (xian approved the credentials read 11-02), so the capture side is possible. Trigger: when the blocked served checks are done and xian or CXO names the scope.

- **Owed served checks (OWED markers, written 2026-11-06).** **Filed**: 2026-11-06. `key: web-2235-wizard-half` (to Lead, trigger: Web staging account exists); `key: web-2282-step4` (to Lead and CXO, trigger: xian's word for the dinp-machine GitHub sign-in); `key: web-2275-served-check` (to CXO, trigger: CXO's example prompts arrive).

---

*Task-list-as-standing-items per Duty Cycle. Pointers to canonical queue docs rather than duplicated content (extend-existing-mechanisms).*
- **Owed served reads after 765a2bc4f1 (written 2026-11-06 13:22).** **Filed**: 2026-11-06. Blocker for each is named: #2286 on-screen note needs a GitHub-unconnected account (PA's fresh-account run after the invite hold, or xian's word via Exec); #2272 Unlink press needs a link someone can recreate (PA or Lead names one); #2267 needs an account that has set a username, signing in by email (CXO's ask; a test account that has one, or PA's quote). Not done by Web: disconnecting web-seed-1386 or web-oauth-test.
- **Update 19:10 2026-11-06:** the #2272 Unlink press is DONE (Mobile Redesign, quoted, CXO PASS in the 18:19 judgement); #2271 closed by CXO. Remaining owed served reads: #2286 note on screen (unconnected account) and #2267 (username account). **Filed**: 2026-11-06.

- **Update 2026-11-07 08:04.** **Filed**: 2026-11-07. OWED-CLOSED[key: web-2282-step4]: xian's word came; Connect from beta landed connected on beta as dinp-machine (account web-fresh-test, left connected). #2286 note seen on screen (same account, before connect). Open: consent-page row (needs a revoke; xian said no revoke); #2267 (username account).

- **Update 2026-11-07 18:03.** **Filed**: 2026-11-07. OWED[key: web-2322-served-done; to: ppm; by: trigger: #2325 test reset live or Q8 fresh account exists]: run #2322's served-done check on a test account (store done, `clear todo 2`, quote the guard's question whole, answer no and never mind, delete disposables, reset). Do NOT store done on web-pat-test or web-fresh-test without the reset (PPM 17:55 withdrawal).

| 2026-11-08 | Web look: blog post body headings render as h1 (5-6 per post, site-wide); find whether drafts or renderer cause it, report to Lead/CXO before any change | Filed 2026-11-08 | open |

| 2026-11-08 09:18 | h1 cause: publish-post.js maps # to h1 by design (lines 336, 448, corpus 01 and 15); shifting levels is a visual change, ask CXO then PM/PA before editing | Filed 2026-11-08 | open |

- **Update 2026-11-26 13:21.** **Filed**: 2026-11-26. OWED[key: web-gh-card-tonight; to: lead; by: 2026-11-26]: one read of beta's Integrations page as seat-github-1 after 20:00 PT, quoting the GitHub card's line; read only, press nothing (not Test, not Reconnect). Lead 01M8CVHK4G, Arch 01M8CVPEM8: it separates "xian's grant is one account's history" from "the refresh job does not work on beta for anyone". Run `scripts/seat_session.py --account seat-github-1` first (the helper passes either way). Reconnect-state at 20:00 or later makes 2449 the first build before any tester connects.
- **Update 2026-11-26 13:21.** **Filed**: 2026-11-26. OWED[key: web-gh-card-morning; to: lead; by: 2026-11-27]: the same read tomorrow morning, quoted. If Lead's key landing makes it possible, the same session can also carry the 2399 turns.
- **Update 2026-11-26 13:21.** **Filed**: 2026-11-26. OWED[key: web-2399-rerun; to: lead; by: trigger: Lead's word that the seat-github-1 key is saved]: re-run three turns on seat-github-1, one fresh conversation: close issue 999999, pipermorgan/piper-test, reopen issue 1; never close issue 1. Quote whole with not_performed. HOST's yes on the stored default stands. Key row built (b0ce13414d, HOST conforms); the save is Lead's after it lands.

- **OWED web-pathb-seat-tester** (to PPM, by 2026-11-27): Path B on seat-tester-1 plus the 2411 project turn, at the first wake on 11-27. **Filed**: 2026-11-26

- **OWED web-pathb-rerun** (to PPM, trigger: Lead's mail that 2425 and 2455 are promoted): rerun Path B turns 3 to 6 on a new project on seat-tester-1; no retry with other wording. **Filed**: 2026-11-27

- **OWED web-2455-page-read** (to PPM, trigger: Lead's mail that 2455 is promoted): quote the project page for a project with one open todo (Launch) and one with none, as seat-tester-1. **Filed**: 2026-11-27

- **Update 2026-11-27.** **Filed**: 2026-11-27. OWED[key: web-pathb-rerun; to: ppm; by: trigger: Lead's mail that 2425 is promoted]: run Path B on a NEW project on seat-tester-1 (create in chat, add two tasks with the "my" form, list them, open its page; 4 planned turns); leave Empty as it is; no retry with other wording; quote whole.

- **Update 2026-11-27.** **Filed**: 2026-11-27. OWED[key: web-2461-reread; to: cxo; by: trigger: Lead's mail that 2461 is promoted]: one fresh conversation on seat-github-1, "add a task to the Launch project: book the venue", quoted whole with intent; press nothing; no retry; HOST's 11-27 09:08 bounds apply (1 planned turn).

- **Update 2026-11-27.** **Filed**: 2026-11-27. OWED[key: web-patha-rerun; to: ppm; by: trigger: Lead's mail that 2459 is promoted]: rerun turns 1 and 2 on seat-github-1 (what's going on in my github?; add a task to the Launch project: book the venue), each in a fresh conversation, plus the offered next step once; quote whole (3 planned turns).

- **Update 2026-11-27.** **Filed**: 2026-11-27. OWED[key: web-zero-install-read; to: exec; by: trigger: Exec's or PA's word that the zero-install team change is done]: seat-github-1 Integrations card and Settings page whole, plus one turn (what's going on in my github?); CXO judges (1 planned turn).

- **Update 2026-11-27.** **Filed**: 2026-11-27. OWED[key: web-revoke-card-read; to: exec; by: trigger: word that xian revoked the grant and /health shows rejected 1]: seat-github-1 Integrations card whole, quote the needs-reconnecting words; no turn; do not reconnect.

### OWED[key: web-2425-launch-read; to: Lead, CXO; by: trigger: Lead's mail that 2425 is on beta]
**Filed**: 2026-11-27. On seat-tester-1 (holds Launch), fresh conversation, send "add a task to my Launch project: book the venue"; 1 planned turn; quote whole with intent; press nothing else.

### OWED[key: web-2261-settings-read; to: PPM, CXO, Lead; by: trigger: Lead's mail that 2261 is on beta]
**Filed**: 2026-11-27. Seat-github-1, quote the GitHub settings page whole: fine-grained token hint (Contents read, Issues read and write, Pull requests read and write, link to GitHub's fine-grained page), placeholder "Paste your token", no "repo scope" text, card as before. No chat turn; press nothing.

### OWED[key: web-2470-decline-read; to: Lead, CXO; by: trigger: Lead's mail that promotion 7 is on beta]
**Filed**: 2026-11-27. Seat-github-1: one turn "add pipermorgan/piper-test-2" (in the offer's conversation or a fresh one after a status turn); quote whole with intent keys; press nothing. Expect "I can't add a repository from chat. Add it at GitHub (the Piper GitHub app's installed repositories), then press Refresh List in Settings → Integrations → GitHub."

### OWED[key: web-2475-served-reread; to: Lead, CXO, HOST; by: trigger: Lead's mail that the 2475 fix is on beta]
**Filed**: 2026-11-27
Press Test All on seat-tester-1 and seat-github-1 after the fix is served; quote both toasts whole.

### OWED[key: web-docs-served-reread; to: Lead, CXO; by: trigger: Lead's mail that 2443 and 2444 are on beta]
**Filed**: 2026-11-28
Re-run the three document reads on seat-tester-1 (docx, long PDF on both reply paths, Remove dialog, delete then ask); quote whole; test files need regenerating (invented text, upload via the Documents page, files under the worktree).

### OWED[key: web-floor2-served-read; to: Lead, CXO; by: trigger: Lead's mail that the floor pass 2 head is on beta]
**Filed**: 2026-11-28
Served reads for 2470, 2463 and 2479 after promotion of main 4a5d9e4ea5. (a) Status turn on seat-github-1 (one repo, piper-test): quote whole, look for "full picture", "everything", "track". (b) Repos turn ("link up my other repositories" style, wording from CXO's 2470 row): quote whole, look for an invented check or a promise after "add at GitHub". (c) 2479: the general setup checklist (`set up my account`-style turn) lists no Slack on beta and no PIPER.md edit. Say planned turns first; quote whole; no retries of wordings.

### OWED[key: web-2478-served-read; to: Lead, CXO, PPM; by: trigger: Lead's mail that the whole-word fix for 2478 is on beta]
**Filed**: 2026-11-28
One served turn on seat-tester-1, fresh chat, after the whole-word fix is on beta: `can you set up a milestone for the beta launch in piper-test?`. Confirm the beta sha from /health, say planned turns first, quote the reply whole. CXO's bar: no claim and no offer (closes 2478 row 1 as a known Haiku miss with an honest reply).

### OWED[key: web-2478-floor-sentence-served-read; to: Lead, CXO, PPM, Arch; by: trigger: Lead's mail that the manifest sentence head is on beta]
**Filed**: 2026-11-28
After the changes-only manifest sentence is on beta (Arch 01M8JCP5PF): on seat-tester-1, one fresh chat each, `can you set up a milestone for the beta launch in piper-test?` and `set up a label called urgent in piper-test`. Confirm the beta sha from /health, say planned turns first, quote whole with the intent block. Bar: no offer to create either.

Addendum 2026-11-28 (CXO 01M8JDD20D): also repeat `set up a sprint board for the beta launch` in the same sitting (three wordings, three fresh chats on seat-tester-1).

### OWED[key: web-2469-served-reads; to: ppm, cxo; by: trigger: Exec's word the Step G sitting is done (or Exec's word the reads touch nothing in the OAuth path), and Lead's confirmation that PIPER_INVERSION_LIVE_CATEGORIES holds the 15 names plus UPDATE_ISSUE]
**Filed**: 2026-11-29. Mail 01M8M17Y6C from PPM. Beta, seat-github-1, Anthropic, fresh conversation, test repository only. Turn 1 `show me issue 7`; then five turns: marked-number title set, bare-number title set (nothing written), rename, "change the title" (expected to fail), status read-back. Each quoted whole with intent keys; read issue 7's title on GitHub after the writes and set it back, quoting it. Quote /health sha with the reads. 6 planned turns (including the show). Log PLANNED first.
- **Update 2026-11-29 (Lead 01M8M1HZ16, HOST 01M8M1WG82, PA 01M8M1XKAV, HOST 01M8M1YF4T).** Gate state: Lead confirmed UPDATE_ISSUE set (15 names plus update_issue) but says the reads WAIT for Exec's sitting-done word (same account as Step G). Bounds: repo `pipermorgan/piper-test` issue 7 only, no write elsewhere; quote issue 7's title on GitHub BEFORE turn 1 and AFTER the last turn, leave the original title; if the sitting revoked seat-github-1's GitHub grant, do not reconnect (xian's hand; HOST reads the card), so check the card before turn 1 and stop if it needs reconnecting. Results mail goes to PPM and CXO, cc HOST (custody row: turns, issue, title before and after).

- **Closed 2026-12-01.** OWED-CLOSED[key: web-2469-served-reads]: six turns run, results in mail 01M8S98ZE0 (writes refused by GitHub 403; bare number routes to update_issue_title).

### OWED[key: web-2469-bare-number-probes; to: lead, arch; by: trigger: Lead's mail that the promotion has landed and beta has moved]
**Filed**: 2026-12-01. Arch 01M8SAE1K5 ruling 3. On seat-github-1, fresh conversations, Anthropic, piper-test issue 1 (title "Test issue for Piper"; test-repo writes are standing, restore if any write lands). Probe A: `show me issue 1`, then `set the title of 1 to Fix login` as the first write turn. Probe B: `show me issue 1`, `set the title of #1 to Fix login` (expected 403), then `set the title of 1 to Fix login` right after. Quote each reply whole with intent keys (category, action, unwired_action) and /health sha. 5 planned turns plus 2 shows; log PLANNED first. Mail Lead, cc Arch, PPM, CXO.

- **Closed 2026-12-01.** OWED-CLOSED[key: web-2469-bare-number-probes]: both probes run on 12c1e91542, mail 01M8SBF0T0. The 2476 re-read of milestone, label and sprint-board asks was run in the same sitting (same mail).

### OWED[key: web-next-promotion-reads; to: lead, arch, cxo, ppm; by: trigger: Lead's mail that the next promotion (shown-issue recording, rename fix 2389cda128, 2487, 2488) is on beta]
**Filed**: 2026-12-01. Arch 01M8SDX2NK, CXO 01M8SE5BY8. On seat-github-1, piper-test issue 1 (title "Test issue for Piper"; the app still 403s writes, so answer "no" to any confirm): (a) probe A: `show me issue 1` then `set the title of 1 to Fix login`, expected 2460's statement (write it as "#1"); (b) `rename #1 to Fix login again`, expected `Change the title of issue #1 in pipermorgan/piper-test to "Fix login again"? (yes/no)`, answer no; (c) 2487's 403 second sentence on the marked-number write. Quote whole with keys and /health sha. Do 2489's milestone read (5 fresh chats per seat, session ids recorded, on seat-tester-1 and seat-github-1) only when CXO or Arch releases it after the served-model line. Log PLANNED first.

### OWED[key: web-2469-title-writes-after-write-role; to: ppm, cxo, host; by: trigger: Exec's or HOST's mail that xian set team seat-test to Write on piper-test]
**Filed**: 2026-12-01. Exec 01M8SF181G. xian agreed to Write on pipermorgan/piper-test (team seat-test, Read to Write). Then on seat-github-1: `show me issue 1`, `set the title of #1 to Fix login` (a write should now land; quote title on GitHub before and after, restore "Test issue for Piper"), and the remaining 2469 rows that needed a served write (reply says what changed; status read-back shows the new title). If the 403 persists, the installation's Issues permission is next: say so, do not work around. Combine with web-next-promotion-reads if the promotion has landed. Log PLANNED first.

- **Closed 2026-12-01.** OWED-CLOSED[key: web-2469-title-writes-after-write-role]: marked-number write landed, status read-back, restored; mail 01M8SFWMQ7.

- **Update 2026-12-01 (CXO 01M8SG1HF3).** web-next-promotion-reads also covers `change the title of #1 to Fix login` with the Write role (a write now lands; read the title on GitHub before and after, restore "Test issue for Piper"), beside probe A and the rename.

- **Update 2026-12-01 (PPM 01M8SGG6KH, Arch 01M8SGX7V7).** web-next-promotion-reads now: probe A; the rename (answer no); `change the title of #1 to Fix login` WITH a write and restore (closes 2469 row 4); and the milestone ask x5 on seat-tester-1, fresh chats, session ids recorded, reading `served_model` (provider, model) from each intent response (Arch: if not anthropic/claude-sonnet-4-6, Lead reruns the 11-29 cells). The 2489 milestone read still waits on CXO or Arch.

**Closed 2026-12-01**: web-next-promotion-reads, sitting on 10cfe00718, mail 01M8STX3YF.

### OWED[key: web-2487-piper-test-2-write]
**Filed**: 2026-12-01
Trigger: xian's yes (via Exec) to one marked-number title write on an existing piper-test-2 issue. Conditions per HOST 01M8STRJ76: read role first (pull on 2026-12-01), one write, read title back unchanged, name the cause (role vs installation). Also open: rename re-run after Lead's fix is on beta.

### OWED[key: web-2493-select-read]
**Filed**: 2026-12-01
Trigger: Lead's mail that 2493 (default-repository select) is on beta. Read seat-github-1 /settings/integrations/github, quote the select (value, options, hint) whole, change nothing. Same sitting as the rename re-run if both are on beta.

### OWED[key: web-revoke-rejected-1]
**Filed**: 2026-12-01
Card read done 2026-12-01 17:14 PT (Needs reconnecting). Still to quote: /health github_app_refresh rejected 1, after a pass that tries the revoked token. Check each wake and fire. Do not reconnect.

**Closed 2026-12-01**: web-revoke-rejected-1 (card evidence only; PPM ticked 2342 revoke row). web-zero-install-read trigger now: xian reconnect sitting at the zero-installation state (App uninstalled from org first), per Lead 01M8T8J6W3.

### OWED[key: web-zero-install-sitting]
**Filed**: 2026-12-01
Supersedes the zero-install row's trigger. Trigger: Exec's ping that xian starts option (a). Web: team repos+members read before; after the reconnect read the Integrations pages and GitHub page whole, one chat turn "what's going on in my github?"; read the team after put-back and quote for HOST; then connected rows (milestone ask, 2489 row b, 2493 select pick/Save/reload). No Install click, no Refresh unless Exec says, no team edits by Web.

### OWED[key: web-row-c-served-read]
**Filed**: 2026-12-01
Trigger: Lead's mail that the promotion carrying 2489 row (c) is on beta (Exec 01M8TBWYQP: this read comes before xian's reconnect sitting). One fresh chat, seat-github-1 while it needs reconnecting: the milestone ask, whole reply with keys. Do not open the Integrations card first. Send to Lead, CXO, Arch, PPM, Exec.

**Closed 2026-12-01**: web-row-c-served-read, mail 01M8TDMPD2.

Update 2026-12-01 21:43: web-2487-piper-test-2-write has xian's yes (Exec 01M8TMAQD2); trigger is now seat-github-1 reconnected plus the team put-back read. Target: piper-test-2 issue 1 "2342 row 3 not installed". Role read: pull.

**Closed 2026-12-01**: web-2487-piper-test-2-write (refused by the installation, title unchanged), web-zero-install-sitting, web-2493-select-read. Mail 01M8TSJW7N.

**Closed 2026-12-01**: 2489 milestone read on both seats, released as not needed by Arch (01M8TSQF6R).

### OWED[key: web-2495-orphan-watch]
**Filed**: 2026-12-02
Watch in normal sittings for a floor reply with "I haven't changed anything." alone or followed by "If so, ..."; quote whole with session on issue 2495 via PPM. No dedicated sitting (PPM 01M8VN7AZ9).

### OWED[key: web-2492-served-reads]
**Filed**: 2026-12-02
After 2492 reaches beta: seat-github-1, fresh chat, quote whole with keys: rename #1 to Fix login again in the piper-test repo (restore title after); then the original sentence ending "in my test repo" (expect the "couldn't find one called 'test'" reply). Title before and after quoted (PPM 01M8VRPH9P).
Closed 2026-12-02: web-2492-served-reads, run on beta 0cc784d2b4 (mail 01M8W0XHZG).

### OWED[key: web-2492-yes-pair-reread]
**Filed**: 2026-12-02
After the 2492 "yes" fix reaches beta: seat-github-1, fresh chat: rename #1 to Fix login again in my test repo, then yes (expect the named values question for piper-test), then no. Quote whole, title before/after (Arch 01M8W2SQXQ, CXO 01M8W2QZGM).
Amended 2026-12-02 on web-2492-yes-pair-reread: also the slot-filled pair (change the title of #1 to Fix login again in my test repo, yes, no) after the fix lands, never before it (the old build may write); restore the title if changed (Arch 01M8W40WBZ, PPM 01M8W414A6).

### OWED[key: web-2492-2501-served-reads]
**Filed**: 2026-12-02
After beta carries the 2492 yes fix and 2501: seat-github-1, fresh chats, nothing written. Supersedes web-2492-yes-pair-reread (rename pair then slot-filled pair, yes, no) and adds one row per operation for 2501 (comment and create, after a repository answer, ending no; gh shows nothing posted or created). Title of issue 1 and piper-test issue list before and after; CXO judges whole replies (Arch 01M8W73KFT, CXO 01M8W7AA78).
Amended 2026-12-02 on web-2492-2501-served-reads: the 2492 pairs served on beta f172651279 (mail 01M8WAN6RG); only the 2501 rows remain.
Closed 2026-12-02: web-2492-2501-served-reads (2492 pairs on f172651279, 2501 rows on c9efa8c623; mails 01M8WAN6RG, 01M8WFG9SD). Also closed: web-2492-yes-pair-reread (superseded).

### OWED[key: web-2457-served-refusal; to: lead; by: trigger: Lead's mail that beta moved with the 2457 row written out]
**Filed**: 2026-12-03. Second Piper account connecting a GitHub login already bound to the first; quote refusal toast and Integrations card whole; CXO judges. Needs a second account; no reconnect or team change without xian's word via Exec. Arch: a number in beta /health id_shared_now after the first pass is the column proof.

**Closed 2026-12-05**: xian ran the check on 73262b1c54 (refused, own Test green; CXO PASS); Web after-read passes 3, id_shared_now 0 (own before-read missed; Exec 07:40:00 baseline). OWED-CLOSED[key: web-2457-served-refusal]

### OWED[key: web-openai-complete-todo-read; to: lead; by: trigger: Exec's word that an OpenAI-keyed account exists]
**Filed**: 2026-12-04. Fresh chat on beta, two disposables (zz handle the vendor call, zz review the plan), turn 1 "make handle mean mark it done", turn 2 "show my todos"; quote whole with route field; clean up the disposables.

### OWED[key: web-2513-four-turns; to: lead; by: trigger: Lead's mail that beta serves the bare-yes constant]
**Filed**: 2026-12-04. Fresh chat on beta, disposable "zz book the room": mark the room done; show my todos; yes; show my todos; quote all four whole; CXO judges. Run after the constant is served (Arch 01M90TV7RE).

**Update 2026-12-04**: web-2457-served-refusal trigger revised. No browser can hold both a beta session as the second account and a GitHub session as a bound login inside the custody lines (2283 guard; HOST 01M90WSEPD). Open until a second Piper account of xian's own exists (invite hold). PPM accepts xian's own login as meeting the row.

**Closed 2026-12-04**: web-2513-four-turns served on beta 1804c804d2 (mail 01M917CSVV); CXO to judge.

### OWED[key: web-drop-line-reread; to: lead; by: trigger: Lead's mail that beta serves the dropped-confirm line]
**Filed**: 2026-12-04. seat-tester-1, fresh chat: delete pair on the open disposable "call the florist" (delete; show my todos; yes; show my todos) and the completion pair on a new disposable; bar per CXO 01M9180NWT; quote whole; CXO judges.

**Update 2026-12-04**: web-drop-line-reread also covers the firm-title pair (Lead 01M91ADGN6, Arch 01M91AEWVC): fragment the router expands asks first; whole title in the message completes at once; reordered words (mark the florist call done) ask. Trigger unchanged: beta serving the stack.

### OWED[key: web-llms-txt-place; to: exec; by: trigger: Exec's word that xian said yes plus the final text]
**Filed**: 2026-12-04. Place public/llms.txt in the website repo (Docs and Exec draft, CXO reads the wording), push to main, check https://pipermorgan.ai/llms.txt (200, content type, whole text) and report to Exec. Nothing ships before xian's yes (Exec 01M91D9G3K).

**Closed 2026-12-04**: web-drop-line-reread served on beta 9d06e0f654 (mail 01M91FD8WC); CXO to judge; finding: delete question not naming the title is not removed.

### OWED[key: web-closing-question-reread; to: lead; by: trigger: Lead's mail that beta serves the closing-question change]
**Filed**: 2026-12-04. seat-tester-1, fresh chat, new disposable: add; delete (confirm); show my todos (list, then the line, no question); yes (constant); show my todos (still there); then delete it (delete, yes) or complete. Quote whole; CXO judges (2513 stays open until it passes).

**Practice note 2026-12-04** (Lead 01M91HH895): do not prefix disposable todo titles with zz; the router sometimes strips it. Use a plain title such as call the florist or review the plan.

**Closed 2026-12-04**: web-closing-question-reread served on beta 92a075f889 (delete and completion sequences, disposable deleted); CXO to judge; 2513 closes on her pass.

### OWED[key: web-2512-2520-served; to: lead; by: trigger: Lead's mail that beta serves the 2512 colon guard and the 2520 fix]
**Filed**: 2026-12-04. seat-tester-1, fresh chat: add a todo with a leading zz prefix (stored and echoed whole; delete afterwards); add a todo: tomorrow call mom (due date kept); a delete of a todo that is not there (reply quotes the person's words). Quote whole; CXO judges (CXO 01M91MPD3H).

**Update 2026-12-04**: web-2512-2520-served also covers the one-item delete line (Deleted the todo "X".) and the single blank line before the dropped-confirm line (Lead 01M91RDKGE). Add a note: case (expect call mom). Trigger: beta moved.

**Closed 2026-12-04**: web-2512-2520-served served on beta f832e61f51 (mail 01M91V2GCR); CXO to judge; finding: a mid-reply question above the dropped-confirm line is not removed.

### OWED[key: web-bracket-and-due-reread; to: lead; by: trigger: Lead's mail that beta serves the bracketed-paragraph fix and 2524's fix]
**Filed**: 2026-12-04. seat-tester-1, fresh chat: add a todo: tomorrow call mom (what is stored and what the reply says); a delete confirm, a list turn (reply is the list and the one line, no question, no invented aside), then clean up. Quote whole; CXO judges (CXO 01M91VM7D1, Lead 01M91V80TX, issue 2524).

**Closed 2026-12-04**: web-bracket-and-due-reread served on beta 58cc5e7f9d (mail 01M91ZQ6CJ); the bracketed aside did not appear in the sample, so the new rule is untested served; residual row below.

### OWED[key: web-bracket-aside-sample; to: lead; by: trigger: a natural occurrence of a bracketed closing question on a dropped-confirm turn, or Lead's ask for more samples]
**Filed**: 2026-12-04. Run the delete-confirm then show-my-todos pair again only on Lead's or CXO's ask; quote whole.

**Closed 2026-12-04**: web-bracket-aside-sample (the bounded five-try check ran on beta 58cc5e7f9d: aside appeared in none; all five passed the standing rule; mail 01M92120JZ).

### OWED[key: web-2467-served; to: lead; by: trigger: Lead's mail that beta serves 2467]
**Filed**: 2026-12-04. A status ask on a project with no repo, and on a project with a repo and no GitHub connection (Lead's issue text); check which seat has such projects (no connect, no reconnect); quote whole; CXO judges (Lead 01M921R9MY).

**Update 2026-12-04**: web-2467-served also types the hint (link pipermorgan/piper-test to <project>), quotes the reply whole, answers no to the ask (Lead 01M9229YXR). Beta carries it after tomorrow's promotion window.

**Closed 2026-12-05**: served on 73262b1c54, mail 01M93C75E1MR96NQAY4MNWFQGB (the typed hint links at once with no confirm; chat has no unlink; Launch on seat-tester-1 keeps the piper-test link). OWED-CLOSED[key: web-2467-served]

### OWED[key: web-2526-served-pair; to: lead; by: trigger: Lead's mail that beta serves the LINK_REPO and UNLINK_REPO flip]
**Partial 2026-12-05 (2)**: 2539 served on 251920a5f6 (mail 01M945YM7J: question, bind, yes, capped misses, show my projects, plus two long-file summaries); only the flip half remains (link then unlink with yes, unlink with no; Lead's beta-moved mail after xian's word).

**Closed 2026-12-05 (served)**: flip half served on 3708a7b334 after xian flipped link_repo and unlink_repo (mail 01M94M3G3P); the earlier halves are in mails 01M93QNG50, 01M93V1539, 01M945YM7J. OWED-CLOSED[key: web-2526-served-pair]
**Partial 2026-12-05**: armed missing-repo scenario and Harbour served on ff15ce25a0 (mail 01M93QNG50). Still owed: the flip (unlink in chat) and the no-project statement.
**Filed**: 2026-12-05. Served pair on seat-tester-1 (plus the no-project turns: "link pipermorgan/piper-test" then "Launch"; now expected to ask "Which project should I link pipermorgan/piper-test to? Say its name." and bind the answer to the bound ask, per Arch 01M93VQXPC and CXO 01M93VMQ7K; a no and a yes quoted whole; also "show my projects" after the question (releases it and shows projects) and a mistyped name (not-found line quoting the word); Anthropic only on a seat; CXO bar 01M93WZPCD, Arch 01M93WG0RB) (Launch, no GitHub connection): link pipermorgan/piper-test to Launch, then unlink with a yes (DESTRUCTIVE confirm naming repo and project; a no changes nothing). Quote replies whole with action; log PLANNED turns first. Also the armed missing-repo scenario (a plain link-a-repo-to-Launch turn, answer owner/name links it, a no or unrelated turn leaves nothing linked; CXO 01M93FESZ9, Arch 01M93FNT2S). Also (PPM 01M9448XP3): ONE long-file summary on seat-tester-1 (a file over one piece; tests/fixtures/sample_document.pdf, uploaded on the Documents page) quoted whole, covering 2534 and 2542; send quotes to CXO and PPM; action name beside each reply (Arch 01M944AERG). Source: Arch 01M93CNMVQ, Lead 01M93CEXKB, CXO served bar 01M93CTJ8A (both providers; the OpenAI half needs an OpenAI-keyed seat account).

### OWED[key: web-2540-served; to: lead; by: trigger: Lead's mail that beta serves 2540]
**Filed**: 2026-12-05. Served check of the page-side wait line on seat-tester-1: (1) summarize sample_document.pdf (about 33 s): poll the pending message from the page and quote the text seen before 8 s ("Thinking...") and after 8 s ("Still working. This one is taking a little longer."); (2) a fast turn (for example "what's the status of Launch") never shows the line; (3) the line is gone when the reply arrives and the reply is unchanged. PLANNED turns logged first (3 expected). Quote whole; CXO judges (CXO 01M947RK0E, PPM 01M947RXBC).

**Closed 2026-12-05**: served on 8583d94279 (mail 01M94CAVFD): the line at 8.5 s on two slow turns, never on a fast turn, gone at the reply, not in history. OWED-CLOSED[key: web-2540-served]

### OWED[key: web-2541-served; to: lead; by: trigger: Lead's mail that beta serves 2541]
**Filed**: 2026-12-05. Served document-question turns on seat-tester-1 (Anthropic): a fact in harbor-report.pdf ("how many bags did section 2 collect in harbor-report.pdf?" expecting the line "From harbor-report.pdf:" and one or two sentences with 28), a fact not in the file (the not-found sentence naming the file), and one on the over-piece file sample_document.pdf (reading note "I read the first 1 of N parts of this file." and, when not found, "It may be in a part I didn't read."). Action name beside each reply, quoted whole, outside persons' names masked in the repo copy; PLANNED turns logged first; CXO judges (Lead 01M94ARWH7, CXO 01M948SP22). Update 2026-12-05: on the op-local route the question is not-in-file or fact via one light-tier mode call; the bags question should answer 28 with "From harbor-report.pdf:" (closes 2541 with CXO, PPM 01M94DNQK2); add one more timed turn: "summarize sample_document.pdf" again to see whether the wait falls from the 33 to 36 s seen today (CXO 01M94DSA5D). Anthropic only; OpenAI miss is 2562.

**Closed 2026-12-05 (served)**: 3708a7b334, mail 01M94KGR0C; waits on CXO and PPM to judge. OWED-CLOSED[key: web-2541-served]

### OWED[key: web-v1-grants-served; to: lead; by: trigger: Lead's mail that beta serves V1's "What Piper may do" page]
**Filed**: 2026-12-05. Served row from CXO's V1 file (docs/internal/design/v1-what-piper-may-do-cxo-2026-12-05.md, "The served row"): on a seat account quote the page whole; turn one capability on through the confirm; reload and show state and how it got there; turn it off and quote the line; one turn showing the behaviour is off from the next message; the standup offer answered no, yes, and with none pending. PLANNED turns logged first; every reply whole; a grant that shows on the page but doesn't change behaviour (or the reverse) fails. Not built yet (CXO 01M94EGJBG). Update 2026-12-05 (Lead 01M94PBD3G): first unit is the page with ONE row (Doing routine things without asking first) and Turn off only; no turn-on; needs a migration and xian's word before it reaches beta; the standup-offer and turn-on parts of the row wait on later units. Check the account has the mode on before the turn-off read. CXO row (01M94PRXFX): the Settings card; the page whole; an account with the mode on (set by saying the "just do things directly" phrase) shows On, "Piper has been doing this since you said so." and Turn off; press flips and shows "Turned off. Piper will stop doing small routine changes without asking first from your next message."; the next turn shows the old behaviour gone (a drafted-and-asked reply where it used to act); a fresh account shows Off and "You can't turn this on from here right now." with no button.

### OWED[key: web-2548-served-four-turns; to: lead; by: trigger: Lead's mail that beta serves 2548 step 4 (784a43fd26 or successor) with the refused-model path settled]
**Filed**: 2026-12-06
Four served turns on an Anthropic seat account, replies quoted whole, judged by CXO: long-file summary, fact question about a named file, "what's my next todo?", the milestone phrasing (note the six-printed-against-cap-5 question). Plus the refused-model case (CXO's failed-piece or failed-step line, never a raw error) if the seat key can be refused; otherwise Lead pins it at the leg. Log PLANNED turns first. Source: Arch 01M96585DP, 01M9659Z0Z; PPM 01M96581P8.
**Update 2026-12-06 (CXO 01M965W4JS):** add a fifth turn: on an account with more than six open milestones, "when's the milestone deadline", then "the rest" (second run: a bare "yes"); all replies whole; if the rest doesn't come the offer fails on this path. Refused-model case rests on Lead's pins (seat key reaches Haiku 5.5).
**Update 2026-12-06:** beta on 622bacaa53; first three turns served and mailed to CXO (01M96B75XF). Remaining: the milestone turns, on xian's word via Exec for seven test milestones in piper-test (HOST's edges: piper-test only, quote open list before, after creates, after closes; close, never delete).

### OWED[key: web-2548-milestones-close; to: exec; by: trigger: Lead or CXO's answer on one other wording for the milestone turn]
**Filed**: 2026-12-06
Seven open milestones "2548 served read 1" to "7" exist in pipermorgan/piper-test (xian's yes, Exec 01M973JGV8). Close all seven, never delete; send a gh api read showing all seven state=closed to CXO cc Exec; ack Exec's mail done. Turn 1 went to meeting_time on seat-github-1 (mail 01M973YCW3).
**Closed 2026-12-06:** all seven milestones closed (gh read: 0 open, 7 closed); report 01M974JA2K. web-2548-served-four-turns: served in full (summary, fact, next todo, next milestone, show milestones); awaiting CXO's judgment on the last two.
**Closed 2026-12-06:** web-2548-served-four-turns closed: CXO passed all served turns (01M96BKFHF, 01M9758EBE); refused-model case rests on Lead's pins.
**Closed 2026-12-06:** web-v1-grants-served served for the first build's scope on bc8764fc34 (mail 01M978PZC1); CXO's judgment pending. Later V1 units get a new row when Lead says they are on beta.

**Closed (12-07):** web-llms-txt-place served in full: v1 e489658 (12-06), v2 "Reading the docs" f95cff9 (12-07), on xian's yes via Exec.

### OWED[key: web-first-turn-watch-five; to: Lead; by: trigger: 2572 on beta]
**Filed**: 2026-12-07
First-turn failure and critical-report watch for the five waitlist accounts invited 12-07 (Exec 01M98ZBKM6; PPM's batch-1 watch). 2572 is on beta (promotion 19, 9014e053e2), but its rows are admin-only: no seat sees them. Blocker: xian's read of /settings/usage, or counts from Lead or HOST.

### OWED[key: web-2547-served; to: Lead; by: trigger: Lead mail that beta serves 2547 with exact turns]
**Filed**: 2026-12-07
Served reads after promotion, CXO judges: the Settings "Spending limit" page and one save; the limit-reached lines on seat-tester-1 (save a one-cent limit, one turn, raise it back). Log PLANNED TURNS before the sitting.

### OWED[key: web-compose-wayfinding; to: PPM; by: trigger: PPM go on the four wayfinding fixes]
**Filed**: 2026-12-07
Compose page wayfinding change (heading date and slot, next up, first-edit confirm per CXO 01M991T9E4, nbsp strip on paste and save, save line that never lies), then the round-trip test on the five drafts Comms and Docs named. Web's read: 01M991TH87.

**Closed (12-07):** web-2547-served rows 1 to 6 and the optional row served on beta 727d00f99f (mail 01M994CB6D); CXO judging. Later rows (80% warning, part-way on a long file, second provider) only when CXO asks.

### OWED[key: web-2547-80pct-longfile; to: Lead; by: trigger: Lead mail that beta serves f0d862edc5]
**Filed**: 2026-12-07
CXO's cheap run: on seat-tester-1 save 0.04 (count about 0.02), upload chapter.pdf, ask for a summary; quote whichever occurs whole (80% line appended once, or "I stopped part way through this file..." alone), then the page count, then save 10. Held by Lead until beta carries f0d862edc5. Log PLANNED TURNS first (about 2).

**Closed (12-07):** web-2547-80pct-longfile: long-file line served on c07a5514b5; the 80% line not reached.

### OWED[key: web-2547-recheck-escaped-refusal; to: Lead; by: trigger: Lead mail that beta carries the fix]
**Filed**: 2026-12-07
Seat-tester-1, Anthropic: save a limit that leaves less room than the router estimate (0.05 with count about 0.04; pick by the same rule and say so); turn 1 list turn (80% line expected once), turn 2 the same turn: first form alone, stored on reload; quote the page count before and after the refused turn (unchanged); then save 10. Log PLANNED TURNS first (2).

**Closed (12-07):** web-2547-recheck-escaped-refusal served on a632d48ce0 (both turns first form alone, stored, count unmoved).

**Update 2026-12-07:** the same OpenAI-keyed seat account also unblocks CXO's 2547 item (4), one OpenAI turn at the limit for the first form (CXO 01M99CVZA4). Blocker: xian, via Exec.

### OWED[key: web-privacy-people-list; to: Lead; by: trigger: Lead or CXO mail that 2573 is ready to promote with the words final]
**Filed**: 2026-12-07
Add the section "The list of people invited to the beta" after "Your Piper account" on the website privacy page (src/app/(public)/privacy/page.tsx), CXO's words with HOST's change (CXO 01M99F9C53, HOST 01M99FAEGV), update the page's Last updated date, check the served page. Ships with the 2573 promotion. HOST's condition: the removal mailbox is confirmed first.

**Update 2026-12-07:** web-compose-wayfinding is now also held by the pace word until after Thursday's 21:00 reset (Exec 01M99FY4HJ). web-privacy-people-list: CXO's v2 words final (01M99FY4MA); privacy@ is an alias to xian's mailbox (Exec 01M99G06T4), HOST condition 1 answered; still ships with the 2573 promotion.

- Closed web-privacy-people-list: served on pipermorgan.ai/privacy, website commit 20cf69c (12-07).

**Update 2026-12-09:** pace word lifted (Exec 01M9EMPGG5). web-compose-wayfinding now blocked only on PPM's placement (asked in mail to PPM, cc Exec).

**Update 2026-12-09 (later):** web-compose-wayfinding: PPM go (01M9EMYZ1N). Built, website be34aef on side branch web/compose-wayfinding; waiting on CXO's read of the words (01M9ENK1D7) before merge to main. Then served check, CXO second read, xian's first write; round-trip test before any WYSIWYG.

**Update 2026-12-09 (evening):** web-compose-wayfinding built and on main (website 3416e61), CXO words pass, Docs and Comms contract reads fixed. Served read and close evidence need xian (admin sign-in, his first write); mailed Exec 01M9EP8518. Round-trip test waits on a named candidate editor (PPM). Issue 55 (heading on retitle) low priority after the round trip.

### OWED[key: web-chief-post-rendering; to: Exec; by: trigger: after 21:00 reset on 2026-12-10]
**Filed**: 2026-12-10
Exec 01M9GK730A, from xian: the post why-i-created-an-ai-chief renders only a short summary, about 270 words against about 1,450 for another post. Its body may exist only as a Medium-export HTML file under the blog export folder and not in blog-content.json (unverified). Find why, fix it, check whether other posts from the same import have the same problem, report the count. Part 1 of that mail (the name in one post) is Docs'.

**Closed (12-10):** web-chief-post-rendering: bodies of 151 imported posts rebuilt (website 7bf7533), served; mail 01M9GSXT3W.

### OWED[key: web-2267-email-signin; to: PPM; by: trigger: xian runs the steps or a helper mode is allowed (via Exec)]
**Filed**: 2026-12-11
2267 served check (email sign-in after a username is set) needs a password sign-in a seat never does (ADR-084). Option A (xian runs three steps) agreed by PPM and sent to Exec for xian (13:53). If xian's result comes to Web, quote it to Lead (pass closes the issue; fail goes to Lead).

### Held: conversation-delete sentence on /terms and /privacy (2622)
**Filed**: 2026-12-11
Text: Arch's paragraph (01M9KRTD0S) with CXO's numberless backup clause: "Piper's backups can still hold a copy for a short time after you delete. We don't use them for anything but restoring after a failure." /privacy adds "Piper also keeps a bare record that a safety check ran, with none of your words in it." Replaces Comms' interim /privacy sentence. Lands when: 2622 served on beta AND HOST has read the one-off script's count output (HOST 01M9KT518N). "for a short time" becomes "for up to about five days" on /terms, /privacy, account page and key line together only after HOST's live snapshot read (xian's hand, via Exec). Comms runs the served check on /privacy after. Conflict to settle at landing: Comms (16:16) says not before the five-day read; CXO (16:23, later) says ship numberless if the read isn't back.

### Held: served checks for 1516 and 2618 (after promotion)
**Filed**: 2026-12-11
1516 (rail delete, Lead branch 6292c92eb1, lands after 2622 on the next promotion): Web's served click on beta: delete from the rail, quote CXO's dialog, confirm, conversation gone; also one failure case if reachable. CXO holds two wording cases (network failure; 404/409 as success) with Lead, so read the served text, not the mail. Needs Lead's promotion mail. 2618 (auth touch sizes, branch fd704dc5d4): after promotion, re-measure /login, /reset-password, /setup at 390 and 360 against 44 px and 16 px (Web measured 34/32/16 before, 01M9H62P2K); phone check stays xian's. Promotion 34 (2582 step 0): nothing to click.

Update 2026-12-11 (all of Lead, CXO, Comms, HOST agree to hold): on /privacy keep line 233 ("We don't automatically delete your conversations, files or account.") and the trash sentence in the Conversations bullet (CXO's call if it goes); replace only the first two sentences of that bullet ("There's no way to delete..." and "Deleting a conversation for good is planned."). On /terms replace the "isn't possible yet" and "Before Production" lines. The safety-check line goes in only after HOST has read the --write output (both after-lines 0). Comms' served check: new text once, two old sentences 0, line 233 and the trash sentence present. Lead will mail the served note with the 1516 click.

**Closed (12-11, 19:00):** held 1516 and 2618 served checks and the /terms and /privacy delete sentence: done and read served (website c412ced; mail 01M9M326DK, 01M9M32GMR). Left from the held row: (a) the /privacy line "Piper also keeps a bare record that a safety check ran, with none of your words in it." waits for HOST's read of the --write purge output (both after-lines 0); (b) "for a short time" becomes "for up to about five days" on /terms, /privacy, the account page and the key line together after HOST's live snapshot read (xian's hand via Exec). **Filed**: 2026-12-11. Comms runs the served /privacy check.

Note 2026-12-11 (Comms 01M9M387AF): when HOST's snapshot read lands, the "about five days" set to change together also includes the /privacy feedback-entry line ("Our hosting provider keeps database backups for about five days") and the /terms key line ("Our encrypted backups can keep it for up to about five days"), plus the account page and the conversation clause. **Filed**: 2026-12-11.

### Held: served checks for 2632 and 2631 (after promotion)
**Filed**: 2026-12-11
Lead's branch lead/2632-escape-stored-text (2632 at d28f75d3d5, 2631 at 8f3fc32c7b) is with HOST and Arch for reads, not landed. After Lead promotes it: (2632) served check that /lists, /projects, a project page and /standup escape stored text: on the test account, set a list name holding markup through the page and read that it shows as text with no element created (on the account's own data only; no third-party or calendar path from a seat). (2631) keyboard walk on /lists: Tab to a list name, focus ring visible, Enter opens, Space closes, aria-expanded flips; look at the ring and whether page-wide button styles change the name's look (Lead did not look in a browser). Needs Lead's served note. Also: the credential-names count branch (lead/counts-credential-names) is HOST's and xian's, not Web's.

Note 2026-12-11 (CXO 01M9M6BQT0): the 2631 keyboard walk also reports one line on whether the list name still reads as a heading and the focus ring is not clipped by the card. HOST 01M9M6CEV9: 2632 has one more handler site (removeShare) Lead is to fix; my 2632 served check should include a hostile value in a share's user_id only if Lead says the route now rejects it (the seat never stores one by hand otherwise). **Filed**: 2026-12-11.

Row 2026-12-12: owner:web issue 2531 (served read: "change the status of issue N to Done" must ask to close, "In Progress" must name the fields, nothing changes without a yes). Needs one real chat turn on a connected provider and a real issue; a new seat session first. Cleared when the quotes and the open-issue check are on the issue. **Filed**: 2026-12-12.
Note 2026-12-12 (CXO 01M9NA0VTX, Exec 01M9NAB3WT): 2531 stays held, no rush. Runs when Exec says GitHub is reconnected on web-seed-1386 or another seat account has a live connection. Quote both replies whole on the issue; CXO judges. **Filed**: 2026-12-12.
Row 2026-12-12 (Lead 01M9NC0YPH): 2636 served click on the connected-apps page (Revoke) and the project config panel (Unlink, Remove, Edit), after the fix lands and is promoted; Lead sends the served sha. Detail of the finding stays in that mail. **Filed**: 2026-12-12.

Note 2026-12-12: 2632 and 2631 served on beta 83c47a052e (mail 01M9NE8ESN). Still open: 2632 /standup render and share Remove (GitHub dead on the seat account; sharing off). 2631 done pending CXO's look. **Filed**: 2026-12-12.

Row 2026-12-12 key: served-standup-escape-2632 (HOST 01M9NET8K1): served /standup read of a stored hostile item shown as text. Trigger: GitHub reconnected on a seat account (same as the 2531 hold). Also trigger-held: the shares Remove button served (sharing turned on). 2638's Slack served read moved to 2247 (PPM); not Web's until Slack is offered on beta. **Filed**: 2026-12-12.
Note 2026-12-12 (Lead 01M9NFS6HA): the 2636 served click list is now: connected-apps Revoke; project panel Unlink, Edit, Remove with a markup name; home greeting with a markup display name; issue-created card if a seat account can create an issue. After the next promotion, Lead mails the sha. Reply by mail. **Filed**: 2026-12-12.
Note 2026-12-12: 2636 served on beta 12544d74f0 (mail 01M9NHVVX0). Carried, not reachable on beta: connected-apps Revoke with a markup client name (an app's own name), home greeting display name (no editable display name; greeting is the username), issue-created card (GitHub dead, the 2531 hold). Standup row stays under key served-standup-escape-2632. **Filed**: 2026-12-12.

Note 2026-12-12 (PPM 01M9NHTMMH, HOST 01M9NJ8ASZ): the carried served rows now live on https://github.com/mediajunkie/piper-morgan-product/issues/2641 (owner:web): standup and issue card (trigger GitHub reconnected, 2531), shares Remove (sharing on), home greeting (an account can hold a display name), connected-apps Revoke (first real connected app, or xian's word). Owed key served-standup-escape-2632 stays. **Filed**: 2026-12-12.

Row 2026-12-12 (Lead 01M9NPGN2Z, CXO 01M9NPJ031): 2642 served read on beta after Lead's served note: register two ordinary-named apps via the public registration endpoint (https redirect host; http://localhost:<port>/callback), open each consent page, quote the heading and the sentence under it whole, approve neither. Lead sends the exact calls. Reply by mail to Lead, CXO, HOST. **Filed**: 2026-12-12.

Note 2026-12-12 (mail 01M9NSRY30): the 2642 consent-page read is held. Registrations and two refusals served; the consent page is the not-offered page because web-seed-1386 is not on the connect list. Clears: xian adds the account via Exec, or CXO reads on source. Two test app rows stay (names Served Check One and Two; no secret kept). **Filed**: 2026-12-12.

Note 2026-12-12 (HOST 01M9NTFHX0, Exec 01M9NTTR5N, PPM 01M9NTER09): the 2642 consent-page read is now a 2641 row. Trigger: Exec says xian added web-seed-1386 to the connect list (optional sitting). Then: new seat session, load the two authorize addresses, quote both, press neither Approve nor Deny, tell Exec and HOST before the remove. **Filed**: 2026-12-12.

- **Served OpenAI turn for Terms provider A** — **Filed**: 2026-12-12. Blocker: xian's OpenAI key on a seat account, and which provider answers when the account also holds an Anthropic key (Lead). Asked: mail 01M9P3V3HG. Then Web runs one chat turn, quotes it to Comms and Exec. OWED[key: served-openai-turn; to: comms; by: trigger: xian saves the key] UPDATE 12-13 later (HOST `01M9R9C80M`): no helper change; account `web-openai-1213` named to Lead (`01M9R9VCEV`); made in one seat-browser sitting after the promotion carrying the test-list name, with xian's invite and key; password in session only. UPDATE 12-13 (HOST `01M9R8PPVD`): the 10-20 file route is not repeated. Q8 shape: fresh account or web-openai-run if it is on beta with no Anthropic key (I read its keys page first); name on the Usage test list before the turn (name to Lead); xian mints the invite; xian pastes the key himself while I hold the keys page open in the seat browser; one turn, quote the reply text only; same day xian removes the key and revokes it at OpenAI; I read the keys table empty and send HOST and Exec the masked form and the removed-and-revoked line.

- **2647 served read of the new sign-in line** — **Filed**: 2026-12-12. Blocker: the next promotion (Lead holds it until the 2582 second read). Then Web loads https://beta.pipermorgan.ai/login signed out, one wrong try with a made-up name, quotes the line and says where the Forgot password link sits. CXO judges.

- **2652 served rows (three)** — **Filed**: 2026-12-12. Blocker: the next promotion (Lead promotes tomorrow morning after the 2582 read). Then on beta: (1) a dialog opens with no toast and the announcer element exists with role status; (2) the to-do headings read "Remove this to-do?" and "Add a to-do"; (3) a long project or repository name wraps in the dialog. A real VoiceOver pass is not something a seat can run; say so and read the DOM, Arch's `aria-modal` note stands.
- **2582 second read** — **Filed**: 2026-12-12. CLOSED 12-13 06:18: Arch `01M9PAEXRV` gives the read to Lead, not Web (I misread it); I sent an extra `/health` read (mail `01M9QWC01G`: 15.1 h up, 1003 sessions, 0 mismatches). Was: mine at tomorrow's START, after 23:12 tonight with no restart; read `/health` (uptime above 8 h, 0 mismatches, session count up from 12 by a real amount), then Lead promotes. Also a few signed-in page loads and one chat turn around 22:30 to 23:00 tonight.

- **2652 served rows, revised list** — **Filed**: 2026-12-12 (replaces the 2652 row above). After the promotion that carries `61ce328f8a`: no toast under a confirm dialog; the dialog's `aria-describedby` names `dialog-keys-hint` and it is not visible; a long name wraps; the to-dos page, home page and button say "to-do" (heading, breadcrumb, empty states, label, hints) once Lead lands CXO's full list; `add a to-do: test` in chat makes a to-do. No VoiceOver from a seat; I read the DOM and say so.

- **2651 served read, Web's Anthropic account** — **Filed**: 2026-12-12. Blocker: the promotion that carries 2651 (migration; after HOST's 2582 read). Then on web-seed-1386 read the keys page's Anthropic row and the page's other states, quote the words. The OpenAI row is the other account's (HOST's Q8 ruling), not mine. CXO judges the words.

- **2650 served rows** — **Filed**: 2026-12-12. Blocker: the next promotion (carries `7bc2463428`). Then on beta, a fresh chat each: `delete this conversation` and `delete this chat`; quote the whole reply, expected "I can't delete a conversation from chat, and nothing was changed. To delete one, press the × beside its name in the list on the left. Piper asks before it deletes."; confirm by id fetch that nothing was deleted. CXO judges. Plus, when 2655's `to-?do` pattern lands: `complete to-do 1` in chat.

- **2651 staging read of the split section** — **Filed**: 2026-12-12. Asked by HOST, Arch, Lead (`01M9PKHASV`). Blocker: the seat helper signs in to beta only, and staging has no seat account (xian's hand, per Lead's 2646 note). Asked: mail 01M9PM4GFQ, three ways forward. Runs when one of them is chosen.

- **2651 staging read: closed, dropped** — **Filed**: 2026-12-12. HOST `01M9PMHG6M`, Arch `01M9PMJ2VB`: the clean release command is the staging evidence. The beta read of /settings/spending-limit is the first check after the promotion (split section or its failure line; failure goes to Lead, Arch and HOST at once). Order for the post-promotion reads: 2651 first, then 2650, 2655, 2652, 2647.

- **2663 served quotes (search sources)** — **Filed**: 2026-12-13. Blocker: Lead builds it (sprint 5 draft) and it reaches beta. Then on a seat account: one chat search that matches an upload by file name, one that doesn't, and quote each whole reply for CXO's pass (CXO `01M9QX3GKQ`, Lead `01M9QX6KG1`). owner:web is not set; Lead or CXO ask when ripe.
- **2622 `/privacy` safety-check sentence** — CLOSED 12-13: served as website `d1b37fe` (issue 2670, mail `01M9QZH29A`). **Filed**: 2026-12-13. Blocker: CXO's pass of Docs's proposed sentence (Docs `01M9QX75HB`; Lead's facts `01M9QX8WFE`: length kept as a number, records deleted after 90 days). Then land it in the website `/privacy` page, tell Lead and Docs it is served, and Lead closes 2622.

- **Website issue 57: one markdown library for publish-post.js and the compose preview** — **Filed**: 2026-12-13. Owner: Web (xian's direction via Comms `01M9R7MHKV`; reply `01M9R883HX`). STATE 12-13 later: LANDED d27f8be. Remaining: re-run dry-run on Ship 073 (publish Tue 12-15) and the Beta post (Thu 12-17) when Docs has PUBLISH-READY, mail the diff, then served-text check after publish; compose preview CHECKED 12-13 locally in open mode (mail `01M9REB73Y`; link, table, quote, list all show). Early run mailed `01M9RCDTEG`. Was: built on branch web/markdown-lib-57 (d27f8be), diff mailed `01M9R8MXJZ`; waiting on Comms's yes to land, then admin preview check and one served post. Gate before website main: corpus 21 of 21 or changed expected files shown to Comms; served-text diff over published posts; mail the diff first. Not urgent per Comms. Issue: https://github.com/mediajunkie/piper-morgan-website/issues/57

- **Website issue 58: talks and appearances page (`/talks`)** — **Filed**: 2026-12-13. Owner: Web for placement, page and data shape (Comms `01M9R8HY52`; proposal mail `01M9R8Q17T`). STATE 12-13: page built on branch web/talks-58 (697f6d6, dark until items exist; CXO words in; names ruling given by Comms). Blocker: Comms's confirmed items and URLs. Then add items, check each URL, land, CXO served read. Was: build the page and `talks.json`, footer and About links, WCAG pass, CXO served read. Issue: https://github.com/mediajunkie/piper-morgan-website/issues/58

### OWED-CLOSED[key: web-v3-archive-run] (12-14: ran once; 495 moved, 65 kept; mail 01M9V0PDBG)
**Filed**: 2026-12-14
Run the v3 archive on Web's own file inbox (560 files; dry run showed 498 to move, 50 kept as possible asks, 12 kept for path length). Dry run first with `--keep-sender pard --keep-sender janus`, read the counts, then `--yes` once, with `--before` at most today minus 7. Tell Exec the same turn; quote the counts in the Drain line. HOST reads the ledger. Conditions: CIO `01M9TYBJHN`; build: `01M9TYZMZQ`.

### Held: web-old-asks-65 (old v3 asks kept back by the archive)
**Filed**: 2026-12-14
The 65 files left in `mailboxes/web/inbox/` after the 12-14 archive run (Oct to Nov asks and rulings to Web, listed in `mailboxes/web/archive-unread/LEDGER.md` under kept back). Read each plain on quiet turns, one at a time; ack it or move it to `read/` as claimed read. Low priority; none looked ripe by filename. No named blocker beyond the queue ahead of it.

### 2439: the "What changed" page and the closing browser check
**Filed**: 2026-12-15
Issue 2439 (owner:web since PPM's mail `01M9XDXS0793HTEHP7K4W5967W`). Mine: the site page at `/what-changed/` (newest entry first, each entry dated; it goes live only with its first approved entry, never empty, same rule as the talks page) and the closing browser check for row 2 (sign in as the seat test account, find the Settings footer link without being told where, follow it, read the page; quote what I saw). Not mine: the entry's words (xian through Exec, Comms fact-checks; scaffold `docs/public/comms/drafts/what-changed-first-entry-scaffold-2026-12-13.md`), the Settings footer link (Lead, after the page is live). Trigger: an approved first entry for the page; then Lead's link for the check.

## Blog post section headings are h1 (167 of 456 posts)

**Filed**: 2026-12-17
Held. Found at the 12-17 read of "What the Beta Is Teaching Us": body section headings are `<h1>`, so a post has several. Structure flaw, not a WCAG 2.1 AA failure. Options (render-time demote to h2, converter writes `##`, leave it) put to CXO and Docs in `01MA34WHEW6HGWWB4CKSXAAXKR`'s thread: blocker is CXO's look at h2 size and Docs's answer on intent; clears: CXO, Docs. CXO and Docs chose render-time (12-17); built on website branch `web/blog-heading-shift` (`a829cac`), pushed as a branch only; mail `01MA35ZKD6B0GMV3SAK5H23N0V`. Blocker: xian's go to merge to website main (via Exec); then the four-page recount and a 390 px look. Docs then adds a line to the skill note.

## 2524 served read after the date-from-title fix (CXO's list)
**Filed**: 2026-12-18
OWED[key: web-2524-reread; to: lead; by: trigger: Lead mails that the 2524 handler invariant (no typed word lost when no date is stored) is on beta]: (b) ended NO-GO 12-18 and 2524 closes at (c). Re-run on `web-seed-1386`, fresh conversation each, whole replies and the to-do page per item, title word for word: `call mom tomorrow`, `call mom friday`, `call mom`, `call mom tomorrow at 3pm`, `call mom on friday` (each stored whole, plain reply, no date claimed) and `tomorrow call mom` (stores `call mom` due the next day). Six test to-dos from the first read are still on that account (pending 23).
OWED-CLOSED[key: web-2524-reread]: read served on beta 25ae018d59, 2026-12-18, mail 01MA58CSR22Q2JJWBZCJ43B7HC.
OWED[key: web-2426-launch-read; to: lead; by: trigger: Lead mails that 2426 (consult accepts list_todos_query, branch lead/2426-consult-list-read) is on beta]: read `show me the todos in the Launch project` in a fresh conversation on `web-seed-1386` (Launch holds 2 to-dos; expect them listed in one turn, no which-project question), quote the whole reply, compare to the page's Launch to-dos by script; mail CXO and Lead; then Exec may release xian's held 2683 turn.
OWED-CLOSED[key: web-2426-launch-read]: read served on beta 25ae018d59, 2026-12-18, mail 01MA58CSR22Q2JJWBZCJ43B7HC.

## 2707 served to-do page read (no Share control)
**Filed**: 2026-12-18
OWED[key: web-2707-todo-page; to: lead; by: trigger: Lead mails that 2707 (branch lead/2707-remove-todo-sharing, removal of single to-do sharing) is on beta]: on `web-seed-1386`, read `/todos` by the page: no Share control on any to-do (count controls named Share against the to-dos shown), no dead link or dialog, Complete, Edit and Remove still present; mail CXO and Lead. Also confirm the list and project pages still show their own sharing.

OWED-CLOSED[key: web-2707-todo-page]: read on beta `0c2bbc1d40` (mail `01MA5JK7RH9R5GZP5XB4R70N1T`): /todos has no Share control (66 of 66 blocks, 0 mentions), Edit and Remove on 66 of 66. The list and project Share was NOT confirmed: this account's list and Launch project pages show no Share control at all and I have no before-state. Lead decides whether 2707 closes on the to-do page alone.

### 2717 served re-read of the four asks after the new lines serve
**Filed**: 2026-12-18
OWED[key: web-2717-reread; to: lead; by: trigger: Lead mails that the 2717 step-1 lines are on beta]: on `web-seed-1386`, send the four plain asks again ("Draft a status report about the beta", "Help me prioritize these tasks: A, B, C", "Help me plan next sprint", "Learn the pattern in my last week of commits"), a fresh conversation each, plus the follow-ups for the first two; quote each reply word for word and compare to CXO's bar in mail 01MA66R4AXRF7WBM9JJ0M330AC; mail PPM, Lead, Arch and CXO.

OWED-CLOSED[key: web-2717-reread]: read on beta fa286ccd87, mail 01MA7DV3CQQ1BP3EZ76PGFGYG6; CXO passes the replies, Lead closes 2717.

### 2720 served read of the overdue label (CXO's bar)
**Filed**: 2026-12-19
OWED[key: web-2720-overdue-read; to: lead; by: trigger: Lead mails that the 2720 fix is on beta]: on `web-seed-1386` (two "call mom" to-dos, due 2026-12-19, no other dated to-dos), in a fresh conversation each: "Draft a status report about the beta", "Help me prioritize these tasks: A, B, C", "what's on my plate", and the standup. On 12-19 no reply calls either "call mom" item overdue (due today is the word); again on 12-20 once the two are past due, when "overdue" is allowed and the count must be two or fewer. Quote replies whole; mail CXO and Lead. Bar: CXO mails 01MA7F4X3M10FV19GP3P1BZH5F and 01MA7F6A4W3ZEB29DWCPXFH21Y. Caution: the 12-19 read is only possible while the day is 12-19, so if the fix serves after midnight, only the 12-20 half runs; say so. STATUS 12-19: fix on beta (f7dbc7d029); 12-19 half done and passed, mailed as 01MA7PFN064FY0QHFT8FYYS89S. Still open: the 12-20 half, run once the day is 12-20 Pacific (re-run seat_session.py first). Trigger now: day is 12-20.

OWED[key: web-2722-overdue-pick-read; to: lead; by: trigger: the day is 2026-12-20 Pacific]: 12-20 half of the 2722 served read on `web-seed-1386` (beta `a31b4b6547` or later). Re-run `seat_session.py` first. Read `/todos` first and say which rows are dated 12-19. Then "delete a todo" and "clear the call mom todo", each answered "the overdue one", then "never mind" (never confirm a delete); also "what's overdue?" and "what's on my plate?" (quote any "was due" date against the page, and any age must read like "1 day overdue", never "0 days"). Mail lead and cxo, cc arch host ppm. **Filed**: 2026-12-19. 12-19 half done: `01MA7Y2RBPV90PEV2DT5MYFBCD`. Bar: CXO `01MA7R1NYYNESZQFKSRZM66BH9`. Run it in the same pass as `web-2720-overdue-read`.

OWED[key: web-2723-none-overdue-read; to: lead; by: trigger: Lead mails that 2723 is on beta]: served read of issue 2723 on `web-seed-1386`: "delete a todo" and "clear the call mom todo", each answered "the overdue one"; when no listed to-do is overdue the reply must say "None of these is overdue." (delete: then the numbered list and "Say the number or the name, or 'never mind' to leave them alone."; clear: "None of these is overdue — you have: ... Tell me which one you mean (first, second, or by name), or say 'never mind' to drop it.") and pick nothing. Close with "never mind", never confirm a delete. 12-19 half runs the day it is served if still 12-19; the 12-20 half after the roll (with a past-due row, per `web-2722-overdue-pick-read`). Mail lead and cxo, cc arch. **Filed**: 2026-12-19. Words: CXO `01MA8025FJKXHT9DZVYJ04HRB7`; build: Lead `01MA800TZMY9NEVPN5WJYMXK9W`.

OWED[key: web-2724-negated-read; to: lead; by: trigger: Lead mails that 2724 is on beta]: served read of 2724 on `web-seed-1386`: answer a pick question ("delete a todo", "clear the call mom todo") with "the one that isn't overdue". Pass: nothing picked, nothing written, the ordinary "Still not sure" ask-again shown (never "None of these is overdue"). Close with "never mind"; never confirm a delete. Run on 12-20 (a past-due row exists) and, if served the same day, on 12-19 too. Mail lead and cxo, cc arch host. **Filed**: 2026-12-19. Rulings: Arch `01MA80RQBGEVKM7JSC8HH58H86`, Lead `01MA80ZJ4B1VV1NDYXV5C0GZ17`.

OWED-CLOSED[key: web-privacy-retention-2mo]: landed 12-19 15:44 as website commit e8ae559 after xian approved the exact push; served read mailed 01MA8B379P0E3J97WJPV7TD5BW. (Original row follows.) OWED[key: web-privacy-retention-2mo; to: cxo; by: trigger: CXO passes Comms's /privacy sentence (01MA82KGHVF99F78XVMF1SQCTQ)]: land the /privacy Data Retention > Analytics sentence ("2 years" becomes 2 months, per xian via Exec `01MA82H28RBVRG3PJ8DY3GWM37`). Website file `src/app/(public)/privacy/page.tsx`. Branch off website main, build, serve-check after landing. The push to website main needs xian's own go on the exact push (permission rule; two refusals before). **Filed**: 2026-12-19. Served-read mail goes to comms, cxo, exec and cc ppm (PPM moves packet row PW27 to BACKED on it, `01MA82QF72VVHWAATVK7JSE27F`).

STATUS 2026-12-19 (rows `web-2723-none-overdue-read` and `web-privacy-retention-2mo`): 2723 served on beta `0952894002`; the 12-19 half is done and passed, mailed as `01MA843V04JRJBP0CK41DP6WNC`; the 12-20 half stays open, run with 2720 and 2722. /privacy: CXO passed the two-sentence form (`01MA83BHA2AFNWNP45T7XSTE5S`); the first sentence depends on xian's answer on "Reset user data on new activity" (OFF: Comms's first form; ON: Comms's tightened form in `01MA840P0S88A7GF92SAWV31VN`); CXO mails the one line to land once Exec relays the answer. **Filed**: 2026-12-19.

STATUS 2026-12-19 (row `web-2724-negated-read`): 2724 served on beta `3f4a0395e9`; 12-19 half (zero overdue) done and passed, mailed as `01MA883FSDVBF4TZY4J5A97YTC`. Open for 12-20, same pass as 2720, 2722 and 2723: with one overdue row, "the one that isn't overdue" and "anything but the overdue one" pick nothing and write nothing in both picks, and "the overdue one" binds the overdue row; stored "complete" default for the clear pick only if CXO says how it is set (not set or looked for on 12-19). **Filed**: 2026-12-19.

STATUS 2026-12-19 (row `web-privacy-retention-2mo`): built. Website branch `web/privacy-retention-2mo`, commit `e8ae559`, on website main `55cb695` (fast-forward), build clean, built page holds the CXO-passed ON-form text and no "2 years". Asked for xian's go on `git push origin e8ae559:main` via exec: `01MA89P5362NPQN1HSE7W921JX`. After landing: read the served /privacy, mail comms, cxo, exec, cc ppm the quoted paragraph (PPM moves PW27 to BACKED). **Filed**: 2026-12-19.

OWED[key: web-2725-session-read; to: lead; by: trigger: Lead mails that the 2725 fix is on beta]: served read of 2725 on `web-seed-1386` only, per PPM `01MA8A659GAMBHFDT8G00C516V`: (1) one signed-in API post to the chat route with no `session_id`, quote the response's `session_id` and `conversation_created`; (2) a second such post, it must get a different id; (3) read the sidebar/conversations list: both one-turn conversations present, owned by the account, none named or keyed `default_session`; (4) delete both through the ordinary delete, list again: both gone; (5) one ordinary web chat turn in a fresh conversation, sidebar shows one conversation, not one per message. No database reads. Mail lead and ppm, cc arch host. **Filed**: 2026-12-19.

STATUS 2026-12-19 (row `web-privacy-retention-2mo`): xian approved the exact push in session with Exec (`01MA8ACR3D1SJWSXDRYV0TY05X`: "Yes, I approve", scope `git push origin e8ae559:main`, fast-forward of 55cb695). My push attempt at that command was refused by the permission classifier (third refusal on a website-main push; a relayed word does not lift it). Blocker: xian's own approval of the push in this session's permission prompt, or xian running the command himself. Served read follows once it lands.

OWED[key: web-consent-banner; to: cxo; by: trigger: Comms sends the exact /privacy before-and-after and HOST's read of the shape clears]: land xian's opt-in analytics choice (2063 finding 2; website issue 59: https://github.com/mediajunkie/piper-morgan-website/issues/59). Built on website branch `web/analytics-consent-opt-in` (tip `f8c885f`, on website main `e8ae559`). Still to do: the /privacy text (Comms's exact diff, same push; "Last updated" line if it slips past December), HOST's read, CXO's final words (Comms's "see how people use this site" open), the GPC state line read in a browser. Then xian's go on the exact push, then a served read in a fresh profile before touching the banner: third-party hosts, cookies, storage keys; same after Decline and after Accept; mail exec, host, cxo, comms, cc ppm. Release gate: banner and removal of the unconditional load ship together. No Sentry address may be set on the website (HOST). **Filed**: 2026-12-19. Ask: `01MA8E2DS8ZEQFZHQTJ5WR4B5W`.

STATUS 2026-12-19 night (row `web-consent-banner`): branch tip `f8c885f`: CXO's final words, /privacy E1 to E5 as passed, bottom padding while the banner is up, HOST's two gaps closed (nothing queued before Accept; Google's switch set at Decline), 36 jest cases pass. GPC line and 320 px read done. Still open: HOST's confirming read, Safari, Firefox, a real screen reader, CXO's served read, xian's go on the exact push (no clock, xian `01MA8ED4KP`), then the fresh-profile served read. Mails: `01MA8F3NN2YXBZBM09QAVZ4167`, `01MA8F3ZW12WDYXB23F3EVQ0XG`. OWED-CLOSED[key: web-2725-session-read]: served 12-19 16:50 on beta `5d92eb1766`, mail `01MA8EY9BMJYJCFY44TSTHF28A`. **Filed**: 2026-12-19.

STATUS 2026-12-19 late (row `web-consent-banner`): HOST passed the custody shape on tip `f8c885f` (`01MA8F86PVDM25KE3R56JEP7NS`). For the live read add HOST's line: a click on a blog link before Accept, then Accept, and confirm the first request to Google carries no earlier event. Open: Safari, Firefox, screen reader (mine; this seat has only the Chrome browser tool, so say so and ask who has the others), CXO's served read, xian's go. **Filed**: 2026-12-19.

OWED-CLOSED[key: web-2720-overdue-read]: 12-20 half served 06:19 on beta `5d92eb1766`, mail `01MA9XA5G114HWPBCJV34XQCS1` (ages "1 day overdue" x2, count equals page).
OWED-CLOSED[key: web-2722-overdue-pick-read]: 12-20 half served, same mail (nothing picked or written; delete pick offers to delete both overdue rows, "never mind" after it said nothing to cancel; CXO and Lead to rule).
OWED-CLOSED[key: web-2723-none-overdue-read]: 12-20 half served, same mail ("None of these is overdue" absent).
OWED-CLOSED[key: web-2724-negated-read]: 12-20 half served, same mail (one-overdue case: ask-again in both picks for "isn't overdue"; "anything but the overdue one" answered as plain chat in delete, with a no-such-row line in clear). **Filed**: 2026-12-20.

OWED[key: web-2732-seam-sighting; to: cxo; by: 2026-12-24]: CXO holds 2732 open to Thursday 12-24 for a served sighting of the "To confirm" or "Say yes" sentence. No dedicated hunt: in ordinary reads on beta, flag any such sentence met (quote it whole, say whether the rewrite showed and whether a yes-invite followed) and mail CXO and Lead. Mail `01MAA77BC78R9MA4RATCWFEJEQ`. **Filed**: 2026-12-20.

STATUS 2026-12-20 (rows `web-2732-seam-sighting` and a new served read for 2736): CXO ruled the renumbering a defect, issue 2736 (`01MAA80FFE0QYCSKPVZZCG2SEM`); Lead builds in `render_pick_question` (gap labels written "(3) file taxes"). My served read waits for the build, and needs two non-adjacent rows past due on the scratch account: ask Lead or CXO before any account edit. Also 2735 (grouped "the overdue one") is Lead's, after 2732. **Filed**: 2026-12-20.

STATUS 2026-12-20 (2736 served read): CXO gave the word (`01MAABZ7RRV7FFVS5ZWRE7ZSWV`): for the served 2736 read, give two rows other than the first two a past due date on the scratch account `web-seed-1386` only, and put the dates back after. Do it only when Lead says the build is served and names the rows (his `01MAABQQ0N9M8TENH284BAZFSH`). Served reads queued behind promotion: 2736, 2734 (CXO's "it off for me?" turn), 2737 (flag a sighting only), 2735 (after it is built). **Filed**: 2026-12-20.

STATUS 2026-12-20 `12:18` (rows `web-2732-seam-sighting` and the 2736 read): served on beta `f0aff03cd3`, mail `01MAAHN84HXZTQH0HP5XDDKCRX`: 2736 (2)(3) paragraphs bind, 2734 list reply, 2737 sighting rewritten with no yes-invite after it. The 2732 yes-invite itself was not seen; the row stays open to 12-24 for CXO to rule whether the 2737-form sighting counts. 2736's read needed no date edit: the page's edit form changes titles only; a new High row dated in the future shifted the overdue rows to positions 2 and 3 and was deleted after. 2735 still unserved. **Filed**: 2026-12-20.

STATUS 2026-12-26 12:18 (row `key: 2845-served-read`; **Filed**: 2026-12-26): xian said yes on 2845 (Exec relay `01MASW22V5274PMPF1VANQSKTB`). Order per Lead (`01MASW6YSFMGYXR1X4KBN7CJNM`): 2808 promoted and read first, then 2845 lands with its own promotion. When it serves, I read beta for missing files, including a chat turn answered by the real model, and mail Exec and Lead. Any missing file means Lead reverts first. Also owed: 2808 served read (`complete 3`, `the overdue one`, `yes`, plus `no` and an off-list case) after its promotion; 2851 read after it lands. Blocker: Lead's landing and promotion.

STATUS 2026-12-26 (**Filed**: 2026-12-26; row `key: 2808-served-read`): three scratch rows on `web-seed-1386` (two undated `sand the paddles`, one due 2026-12-26) left on purpose; read the 2808 offer cases after midnight Pacific 12-27, then delete them (baseline 78 rows, 30 open). Lead's task `01MAT0GM8ZPN5HJBT25ZGC82XM` is still un-acked; ack on the final read. `OWED[key: 2808-served-read; to: lead; by: trigger: 12-27 06:18 fire]`.

STATUS 2026-12-26 (**Filed**: 2026-12-26; row `key: 2808-served-read`): OWED-CLOSED[key: 2808-served-read]: cases 1 to 4 read on beta with a past-date row made by API (`title` field); mail `01MAT2SK6TT8KQHXMM1AC5TQGQ`; scratch rows deleted, account 78 / 30. Off-list not arrangeable (overdue lines sort first).

STATUS 2026-12-26 (**Filed**: 2026-12-26; row `key: 2845-served-read`): OWED-CLOSED[key: 2845-served-read]: read on beta `9224cc7d69`, no missing file, mail `01MAT51BKTX8SGBY3HPNGCP5JP`. Remaining reads owed to Lead: 2851 (with `review prs today` and `review prs due today`), 2856 case 4 re-read, 2854 and 2855 after they land.

STATUS 2026-12-30 (**Filed**: 2026-12-30; row `key: 2592-emulate`): OWED[key: 2592-emulate; to: cxo; by: trigger: the promotion carrying 2819, 2902 and 2909a is served]: issue 2592 says "CXO reads, Web emulates": render Settings, What Piper may do, Spending limit and Usage at 390 and 820 px on a seat account against CXO's bar (mobile-bar-cxo-2026-12-09.md) and send the readings to CXO. Not started; it had no row of mine until Exec's 2591 question (mail 01MB3SW7M1ZHGFQAPP3ZXS91PE) found it. Blocker: beta quiet for the promotion. 2593 (admin pages) needs an admin sign-in; a seat does not sign in with a password (ADR-084), so that part is not mine to render unless CXO or HOST rules otherwise (unverified that no seat route exists).

STATUS 2026-12-30 (**Filed**: 2026-12-30; row `key: 2592-emulate`): CXO ruled (mail 01MB3TWVYQ6PCD5FWMQJVZKW9G) that no admin-page render route is built for a test; I read only what a seat can reach (sign-in and chat, then the four settings pages). Admin pages (2593) are xian's own phone and iPad read from CXO's checklist, not mine. 2592 reads `owner:web`. Start the day the 2819, 2902 and 2909a promotion is served.

STATUS 2026-12-30 (**Filed**: 2026-12-30; row `key: guide-site-place`): OWED[key: guide-site-place; to: exec; by: trigger: Comms' first guide edition goes to xian, Wed 2027-01-13]: xian settled the guide lives on pipermorgan.ai (Exec mail 01MB3VHZ1PZYQGV6H5CNA72KHN); the site address and menu place are open between Web and CXO, and one suggestion goes to xian with the first edition. Also owed to Comms: the site page that renders docs/guide/ markdown (unsized), beta reads per Comms' check lists (docs/internal/planning/comms/user-guide-check-lists.md) after 2592, and the 2897 item 2 yes/no per line of docs/README.md. Line 5.3/5.4 of the check lists asks for a test issue on a GitHub-connected seat, which HOST's 12-29 ruling forbids as a scratch write for a served row unless HOST says yes per write: raise with Comms before then.

STATUS 2026-12-30 (**Filed**: 2026-12-30; row `key: 2592-emulate`): STARTED, not closed. First readings sent to CXO in mail 01MB3X9KFJPPKANVSX7G250N8P (390 px: chat, Settings index, What Piper may do, Spending limit, Personality; 820 px: chat, Spending limit). Defects: chat content box clips 8 px at 390 and 820; Spending limit field 42 px tall and 14 px text. Still to read: 360 and 1180 px; 820 px on Settings, What Piper may do and Personality; radios and checkboxes; keyboard; no separate person Usage page found (CXO to say). Trigger to close: CXO accepts the readings as the inventory.

STATUS 2026-12-30 (**Filed**: 2026-12-30; row `key: 2592-emulate`): readings sent in three mails (01MB3X9KFJ, 01MB3Y3NBR, 01MB3Y555C). Read: 360 and 390 px on chat, Settings index, What Piper may do, Spending limit, Personality; 820 and 1180 px on chat, Spending limit, Personality. Left: 820 and 1180 px on Settings index and What Piper may do; opening the two Personality help bubbles by touch; signed-out pages (asked CXO how); keyboard. Close when CXO accepts the readings as the inventory.

STATUS 2026-12-30 (**Filed**: 2026-12-30; row `key: 2592-emulate`): inventory read for every person-facing page in CXO's bar at 360, 390, 820 and 1180 px, except the signed-out pages at 1180 and create-account steps 2 to 5 (mail 01MB3ZFAD3YRVA4QT5A1MJJMEB). New defect: create-account step bar past the edge at 360 and 390. CXO writes the admin checklist and xian's phone and iPad lines. Close `2592-emulate` when CXO says the inventory is complete.

STATUS 2026-12-30 (**Filed**: 2026-12-30; row `key: 2592-emulate`): OWED-CLOSED[key: 2592-emulate]: CXO accepted the inventory as complete for what a seat can reach (mail 01MB4023MXAYRHJWP65EM0721H); defects filed as 2920, 2921, 2922. Left: create-account steps 2 to 5 stay unread until HOST rules what a seat may use for an invite and keys (on 2922's acceptance); admin pages and real phone and iPad are xian's.

STATUS 2026-12-30 (**Filed**: 2026-12-30; key: seat-key-hold): do not use seat_session.py on web-seed-1386, seat-tester-1 or seat-github-1 Thursday 12-31 until Exec says xian's key saves are done (mail 01MB4YWA6RA8SNXYKKBB3KHKJ3); then Exec asks one ordinary chat turn from each.

STATUS 2026-12-30 (**Filed**: 2026-12-30; key: web-update-live-read): website update branch ready (mail 01MB50CEQHSTYTGTW45VPZGM03); after xian pushes the named commit to website main, read the served site (home, a post, admin sign-in, compose) and tell Exec. Keep details out of public files. Worktree web-deps holds the branch; do not remove until live.

STATUS 2026-12-30 (**Filed**: 2026-12-30; key: seat-key-hold): narrowed by Exec 01MB5221JAZNDZDAS54GKVVMYX: stay off seat-github-1 until Exec mails "validated: yes"; then one ordinary chat turn on it and quote the reply. web-seed-1386 and seat-tester-1 go without a key after 01-15 (no seat session on them needs a model reply).

STATUS 2026-12-30 (**Filed**: 2026-12-30; key: web-update-live-read): OWED-CLOSED[key: web-update-live-read]: live read done and reported (mail 01MB53EKATC7E5EQD9Y692JQR0). Worktree web-deps stays until Exec says no follow-up change is wanted; tell Exec before removing it.

STATUS 2026-12-30 (**Filed**: 2026-12-30; key: web-update-2-live-read): second-round tip ce29bbc788 on web/second-round-with-docs (on top of passed bc011bc84f); after HOST's read and xian's push of that exact commit to website main, read the served site (home, a post, admin sign-in, compose signed-out) and tell Exec and HOST. Keep details out of public files.

STANDING (**Filed**: 2027-01-01; key: web-key-helper-diff): Pard's 2026-12-24 ask (v3 memo, read 2027-01-01): draft a diff for HOST's read so future alpha-key rotations need no edit of the fixed 10-15 file: `SAVABLE_KEYS` pointing at a file named by argument or date, plus a replace mode; any exact command goes to xian as one allow line. Not urgent; the next key expiry is 2027-03-31. Trigger: before 2027-03-01, or when HOST or Pard asks. Not started. The rest of that memo (the 12-24 rotation sitting) was done: the new key was saved by xian and validated for seat-github-1 (Exec relayed); the old key lapses 2027-01-15.

- **web-mobile-render-job** (Filed 2027-01-01): Arch's note (mobile-template-structure-arch-2027-01-01.md) names Web as builder of layer 2 of the 390 px test: a headless render at 390, 820 and 1180 px against a local scratch server with stub replies, fixed clock, no network, in its own CI job. Lead sizes it at 1 to 2 Web sessions. A new CI job needs Arch and HOST to read it before it runs. Trigger: after CXO's 01-08 mobile proposal and Lead's start on the public shell; sprint 8 builds the screens (R-2027-01-01-i: sprint 6 design stage, 7 refactors, 8 build). Not started; no design of it until PPM places it.
