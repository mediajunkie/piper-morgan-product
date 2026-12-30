# Comms standing items

**Purpose**: persistent (across-days) Comms-side task list — items that aren't tied to a specific blog post or pubDate but need surfacing/advancing as cycle fires advance. Lives across days; not a per-day artifact. (Per-day work goes in the dated session log under `dev/2026/MM/DD/`.)

**Dating convention (effective 2026-08-31, CIO broadcast, ratified into CLAUDE.md)**: every new row added to this file from now on carries the date it was added — write it inline next to the row, diary-style. No retroactive dating of existing rows expected. Feeds `scripts/aging-standing-items.sh` (flags rows >21 days old with no stated blocker).

**Last refreshed**: 2026-08-31, following CIO's cohort-wide standing-items audit (`dev/2026/08/31/cohort-standing-items-audit-2026-08-31.md` — archived from `dev/active/` 2026-09-07 monthly housekeeping). CIO cross-checked every row below "The Ritual Becomes a Skill" against the live editorial calendar and confirmed the file's own staleness self-admission held — everything CIO could verify as published/resolved has been removed from this table (the closure detail lives in the session logs and git history that already recorded it, not duplicated here). One item CIO flagged as a real miss — a mechanical "awaiting direction" phrase-match that was actually stale — got a full re-investigation below, not just a re-flag.

---

## Active

| Topic | State | Owner of next move | Notes |
|---|---|---|---|
| **2063 must-have page words (A1, B1)**, CLOSED 12-21 | Live 12-21 on website main 8cad9dc (xian's go, pushed by Web). My served check: 10 of 10 new, 0 of 8 old, no Google tag on home (01MAD3TTGG). OWED-CLOSED 2063-mustwords. Analytics stays off until the opt-in banner ships. When the banner lands, the branch's E1-E5 replace these row 3 words, and I run that served check. | none | **Filed**: 2026-12-21. Closed 2026-12-21. Drop at the next rewrite. |
| **Briefing mail section (Role Health Check 2766)**, DONE 12-21 | HOST 01MADEWHY4: the Comms briefing described no mail v4. Added a Mail section (mail4, send held on unread, mail-send-external.sh, needs-xian goes to Exec, Custody-Read trailer) and set last_updated 2026-12-21. HOST checks the briefing dates at the next health check and closes 2766. | host | **Filed**: 2026-12-21. Done 2026-12-21. Drop at the next rewrite. |
| **/privacy opt-in analytics text (2063 finding 2)** | xian chose opt-in with a banner (Exec 01MA8DFWB1). CXO wrote the words (01MA8DNGBS), and Comms reviewed them (01MA8DQM3B). The exact /privacy before-and-after (E1-E5) was sent to Web and CXO 12-19, 01MA8EF630 (OWED-CLOSED privacy-optin-diff). Next: CXO passes E2-E5, then Web puts it in the branch. xian has set no clock ("take our time", Exec 01MA8ED4KP). Comms: run a served check after landing. | CXO, then Web | **Filed**: 2026-12-19. Trigger for Comms: Web reports issue 59 landed. |
| **2063 finding 3: Terms change for OpenAI (and finding 9, trash line)** | xian chose A on 12-12: change the Terms once one chat turn on an OpenAI account is served. Comms writes the Terms text (register T1 to T9, `docs/internal/product/promises.yaml`), CXO reads it, and xian gives his word again because the register changes. Source: packet `legal-review-packet-2063-DRAFT-2026-12-11.md` finding 3 (l27) and its Owed section (PPM 01MA8C95MD, 6bb9201db2). OWED key: terms-2063-finding3. | Comms, on the trigger | **Filed**: 2026-12-19. Trigger: an OpenAI chat turn is served (xian is working on it with Web). Until then blocked: the Terms must not claim OpenAI before it's served. 12-19: PPM moved the OpenAI parity issues (2506-2509, 2451, 2562) to Fast Follow under xian's 1.0 scope (01MA8FJS6X); 2063 stays in the 0.9.1 set. The trigger is unchanged. |
| **Series structure — era split + blog-index featuring** | Raised by PM 2026-08-02, for a Web discussion. My POV recorded in `docs/internal/planning/comms/upcoming-beats-plan.html`: Era 2 has absorbed 107+ posts over 6+ months and multiple working models — overdue for a split at the late-July move to the always-on host. On featuring: couldn't verify the rendered blog-index page (client-rendered) so no layout opinion, but the editorial case is real since narratives skip LinkedIn and Ships skip Medium — some readers only ever meet a post on-site. CIO's 08-31 audit confirmed this is still genuinely open, not neglect — it wouldn't show up in the calendar either way. **2026-09-06, CLOSED same day**: a directly-related but distinct issue (website#39 — 288 posts miscategorized/unclustered in the newer 7-era taxonomy, PM caught the site's nav looking worse than before the reorg) got fully root-caused, mapped, and shipped by Web same-day (era assignment is 100% mechanical from publish date, not judgment-based as Web's original issue had assumed; commit `1bc123f`, Vercel-deployed, verified live). Web found one more thing my date-based mapping couldn't see — a genuine orphan duplicate JSON entry (`weekly-ship-44`) — filed separately as website#41, confirmed clean on the calendar side (only one row exists, already correctly clustered), and closed same-fire by Web (root cause: a same-day slug-fix commit that added a corrected entry instead of updating in place; removed, verified, shipped `441ef10`). Both #39 and #41 fully closed. That closes the *data-correctness* half of era clustering entirely. This row's *structural* question (splitting Era 2, blog-index featuring) is still separately open — website#39/#41 didn't touch it. | PM / Web | |
| **Blog drafting process refresh: "AI prompts human"** | PM, 2026-10-05, after outside feedback that posts sound AI-written: leaning toward Comms producing **outlines/scaffolding** (beats, notes, verified facts) with **PM writing the prose**. **RULED 2026-10-07: the next new piece (Sep 6 beat, Tue 11-03) is a SCAFFOLD, first trial. (c) settled: PM is substantially rewriting each queued draft in their own voice; Comms reviews light-touch.** Sub-items: (a) **voice & tone guide refresh**; (b) **blog template review** (likely stale, few placeholders now); (c) **the 7 queued posts Comms full-drafted 10-01..10-03** (Success/Measure/Convergent/Bounded/Version/Caveat/Citation): rewrite in PM's voice, convert to scaffolds, or keep with heavier voice passes. PM's call; (d) Comms re-reads the voice guide fresh before every review (standing). Memory: `feedback_ai_prompts_human_drafting`. | PM + Comms | 2026-10-05 |
| **User-facing "what changed" note for Production** | xian approved it 2026-10-24 17:28 (Production map go-aheads, Exec relay, decisions.log). Comms writes a short note for users. **Trigger: the first Production sprint (honesty sprint) ships something users can see.** Watch the sprint closes, then draft it for xian's voice pass. **2026-11-26:** trigger met (H row: 8 closes after 10-31, several user-visible). The source, F12 in `production-map-review-round2-2026-10-23.md`, makes it a *user-findable release note* gated at **public beta**, with a Comms issue that was never filed. Filed now as 2439 (Production milestone). Next: the sourced scaffold for the first entry, then Web (placement) and xian (words). **2026-12-13:** scaffold written at Exec's ask (`docs/public/comms/drafts/what-changed-first-entry-scaffold-2026-12-13.md`, from Ships 067 to 073 and 2439's comment). Next: xian picks rows and words (via Exec), then Comms fills in the issue and build for each kept row. | Comms | 2026-10-24 |
| **/try/ beta-stage wording** | Comms ruled 2026-10-27 that "beta" stays (reply to Web, CXO cc). **Triggers:** (1) xian announces a beta date, so "There's no date yet" changes. (2) The beta opens, so card 1's "Join our alpha testers…" changes. Pair (2) with the "what changed" note. Words are Comms', site edits are Web's. **2026-11-26:** (2) done by Web's `/try/` merge (#2256, 11-02 log); served `/try/` had 0 "alpha" matches (11-06 log). Only (1), a beta date, remains. | Comms | 2026-10-27 |
| **Talks & appearances hub on pipermorgan.ai** | PM, 2026-10-01: *"we should discuss if we want to gather my growing set of Piper Morgan related talks and podcast appearances etc on the piper site too."* Inventory so far: ChicagoCamps / Leadership By Design (09-17, went great, now public, also on the Design in Product site), the National Geographic AI speaker series opener (Fri 10-02, similar title). Podcast appearances are not yet listed. Open: whether to do it, where on the site (Web's call on layout), and who maintains the list (probably Comms, calendar-adjacent). Needs PM + Web + Comms. Ask PM for the public URLs of each item. **2026-12-13:** inventory from the repo: ChicagoCamps (09-17), the Nat Geo AI speaker series opener (10-02), the IA Conference talk (accepted for March 2026), and two podcasts (Finding Our Way; This Moment We're In). No URLs in the repo. Blocked on xian's yes or no on whether to have a hub; asked through Exec at Exec's 12-13 ask. **2026-12-13 later: xian said YES in session** ("Yes add a talk and appearances page"). Sent to Web and CXO, cc Exec: 01M9R8HY52. Next: Web's proposal; xian's URLs for each item (asked in session and on Exec's card). | PM / Web / Comms | 2026-10-01 |

## Recurring practices (cadence-driven, not one-off — tracked with a rolling Next due)

### Biweekly editorial mining pass — every other Friday

**Filed**: 2026-09-23 (PM-ratified in conversation: "I like your proposal from above. Please do it.")
**Next due**: 2026-12-18 (Friday), scope Dec 4 to Dec 17 (rolled 2026-12-13: the 12-04 run, `docs/internal/planning/comms/mining-pass-2026-11-17-to-12-03.md`, never rolled this line). **Last runs**: 2026-11-06 (Oct 23 to Nov 5, ledger in `dev/2026/11/06/2026-11-06-0508-comms-code-log.md`, results in the planning doc) and an extra pass 2026-11-17 (Nov 6 to 16, `dev/2026/11/17/2026-11-17-0619-comms-code-log.md`, "Cadence ruled; mining pass Nov 6-16"). Earlier: 10-23 (Oct 9 to 22).
**PM decision on the 09-25 report (2026-10-01)**: strict narrative order. Sep 1-3 is the next beat, for Tue 10-27, with best-effort backfill of discovered gaps (decisions.log 2026-10-01 19:48). Insight picks so far: "Success Is Indistinguishable From Skipping" (drafted for 10-11). The other insight candidates are still open, and weekends from 10-17 are empty.
**Last run**: 2026-09-25 — first pass, scope 2026-09-01 through 2026-09-24 (24 days, 23 candidate /
1 thin, coverage-checker-verified 24/24). Recommendations report sent to PM's inbox same day
(`mailboxes/comms/sent/comms-mining-pass-2026-09-25.md`); nothing auto-scheduled into the calendar.
**Cadence after first pass**: every 14 days on Friday — 2026-10-09, 2026-10-23, 2026-11-06, …

**What it is**: PM + Comms collaborative editorial-calendar planning, with the prep automated in
Comms' duty cycle. Comms surveys the sprint weeks closed since the last pass for narrative-beat
candidates (and insight-pairing candidates), then brings a written recommendations report to PM
for a joint decision. **Comms does not auto-schedule anything into the calendar from this pass** —
the recommendations are input to a conversation, not a commit. PM's framing: "reviewing the past
several week-sprints and mining them for stories."

**Why it exists**: ad-hoc surveys have twice missed real material (Aug 21-26, Aug 10-18 — see
`continue-narrative` v1.2's own history), and at the time of filing, narrative-beat coverage
stopped at workDate Aug 29 with ~3.5 sprint weeks (Aug 30 → Sept 23) never surveyed at all. A
cadence prevents the backlog from forming rather than draining it after PM notices.

**How to run it** (the trigger is checked at the Friday START fire — this file is already read in
the duty-cycle task loop, so it can't be silently skipped):
1. On a Friday START fire, compare today against **Next due** above. If today ≥ Next due, the pass
   is due this fire — drain it, don't defer it to a later fire.
2. Scope = every sprint week (Fri→Thu) closed since Last run **whose Thursday omnibus exists on
   disk** (`docs/omnibus-logs/YYYY-MM-DD-omnibus-log.md` for that Thursday). This is a mechanical
   check, not a timing guess: Docs synthesizes Thursday's omnibus on Friday morning, so at a
   Friday 06:12 START the just-closed week may not be surveyable yet — if its omnibus isn't there,
   that week rolls to the next pass rather than getting a half-sourced survey. **Front-date
   correction, caught at the first pass (09-25)**: the "front" (Step 1 of `continue-narrative`) is
   the beat's full covered span (`workDate` through `endWorkDate`), not `workDate` alone — the
   original text here said coverage ended Aug 29, but the actual front (per the last beat's
   `endWorkDate`) is **Aug 31**. Scope starts at front+1.
3. Run the survey through `continue-narrative` v1.2's **per-day ledger discipline** — every calendar
   day in scope gets an explicit `candidate`/`thin` verdict, embedded in the session log, validated
   by `scripts/check-narrative-survey-coverage.py`. Not an aggregate "rich everywhere" skim — that's
   the exact shape that missed material twice.
4. Deliverable: a written recommendations report — per-day verdicts, proposed beats with working
   titles and A-plot framing, suggested insight pairings, suggested calendar slotting — sent to PM's
   inbox (cc nobody unless PM says otherwise) and flagged in chat if PM is around.
5. Update **Last run** and roll **Next due** forward 14 days, in the same commit as the report.

**Mechanism the trigger rides on**: nothing new — the duty-cycle task loop already reads this file
every fire. The only addition is the date comparison in step 1, which the Friday START fire owns.

## Cross-cutting PM topics (verify still alive at next surface; ≥30 days stale flagged)

CIO's 08-31 audit confirmed these are genuinely "awaiting PM direction by nature" — not neglect, just old even by their own self-flagging standard.

- Fresher style/concision/jargon feedback (PM May 10 — likely superseded by subsequent rubric work)
- Conference invitation (PM Apr 24; details never shared)
- "Code-enabled workflow" conversation (PM Apr 24 deferred)
- Larger Comms remit review (PM Apr 24 Step 4)
- Filing system review of comms tree (PM Apr 24 — defer until use-experience accrues)

---

*Edit conventions: any role can read; only Comms hand-edits. Per methodology-36, prefer derived views (the 3 scripts in `scripts/`) over hand-maintained tracking where the calendar/code is the source of truth. Closed-item history lives in dated session logs (`dev/2026/MM/DD/`) and git — not duplicated here anymore as of the 2026-08-31 cleanup.*

- **Ship 075 PUBLISH-READY** (key: ship075-publish-ready) **Filed**: 2026-12-28. Audit clean at 32725a1f5e (12 PASS, 4 N/A, 0 FAIL). PUBLISH-READY sent 12-28 (01MAZ4HKRR) on xian's go. DONE 12-29: live, served text check 16 of 16 new, 0 of 10 old (01MB0VRBZ2). LinkedIn is xian's, and Docs tracks it.
- **Guide to using Piper, first edition** (key: user-guide-first-edition) **Filed**: 2026-12-30. xian via Exec 01MB3T799N. Plan: docs/internal/planning/comms/user-guide-plan-2026-12-30.md. xian answered where and voice (Exec 01MB3VHZ1P): pipermorgan.ai, plain English, second person, reading score per chapter as a guide. Drafts of five chapters exist in docs/internal/planning/comms/guide-drafts/, all claims unchecked. Next: Web's beta reads and screenshots in sprint 6 week 1, after 2591 (asked 01MB3V6J9F); then fill ledgers, move checked chapters to docs/guide/, and send to xian through Exec by Wed 01-13 with one site-address and menu suggestion.
