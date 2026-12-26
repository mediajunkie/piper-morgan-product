# Exec carry-forward

**Rewritten 12-24 at the 22:01 STOP.** Model: Opus 5.6. Last log: `dev/2026/12/24/2026-12-24-0602-exec-code-log.md` (closed). Rollup: v1727 = 1798205015-9d9c. Card page: see the 12-25 log. Cards: 17. History: `git log -p -- dev/active/exec-carry-forward.md`. Settled answers from 12-07 to 12-12 are in decisions.log and in this file's 12-23 version.

**STATE: LIVE on LaunchAgent** `com.xian.pm-exec-cycle`, firing at :01 on hours 6, 10, 14, 18 and 22. Empty CronList is normal.

**Mail v4:** `python3 scripts/mail4.py inbox --role exec` every wake. Read, then ack, one id at a time: never a loop, never through a pipe. Send with `--require-read`; roles as separate args. A fetch race or timeout reads NOT MEASURED or NOT SENT: re-run. v3 memos (Janus, Pard) still land in `mailboxes/exec/inbox/`: read, `mv` to `read/`, then `scripts/mail-send.sh`.

**Every fire and wake:** `db_list` on the card page's `answers` and `notes` (slug `a355c89b-edab-4f15-b7ec-4ce07fabdece`). Handled so far: 3 answers, 2 notes. Act or relay, tell Janus the same hour. Build and update: `scripts/exec-cards-page/README.md`. The feed `dev/active/exec-attention-cards.json` changes with every rollup change; Janus reads it too. An answered id is never reused.

**Clock rule:** no estimated minutes anywhere. Quoted heredocs only.


**Arch's sends: cleared by xian in Arch's session, logged by Arch at `20:31` Fri 12-25.** All 18 replies sent, 0 refused; ids in 01MAR9VCECRW. Card dropped. All nine are landed and validated. **Eight are not served:** Lead promotes first thing Sat 12-26, then Web reads beta.
**Next question for xian: 2845** (`docs/` out of the server image; fewer staging deploys, shorter promotion waits; nothing a user sees; Web reads beta after, and a missing file means revert). Branch `lead/2845-docs-out-of-image`, tip dc4814149a. Arch PASS. Ask the moment HOST's read passes, then tell Lead.


## Today, Fri 12-25, as of the 14:01 fire (supersedes anything below that disagrees)
- **xian worked lightly from about 09:00**, then went to check in with Janus around noon. One thing at a time in chat.
- **Done today:** documents update served on beta and closed (2813, 2814; HOST full pass on the counts); a second, ordinary promotion served at `12:40`, beta b08a72ade0; v0.9.0.1 tagged and released; blog heading fix and privacy line live; bare `python3` fixed (2833 closed); Haiku re-recording done ($0.0059); January scaffolds built by Comms (01-07, 01-09); CITATIONS.md keeps its names.
- **Asked 13:08, waiting on xian (no rush):** PPM placed 2831, 2835, 2836, 2837, 2839, 2840, 2841, 2842 in sprint 5 as "no goal" (01MAQGE9J8): fine as long as they never push a goal back, or should new follow-ups wait in the backlog? Then tell PPM.
- **To ask next, one at a time:** (1) Docs' 17 unchecked audit boxes (01MAQ4X8TT): drop the boxes on six note-only lines, move the pattern review and the multi-agent templates to CIO, drop one obsolete folder, Docs runs five README checks on 12-28; "credit only unique additions" is xian's and CIO's. Then tell Docs, who adds hunk two for HOST's and Arch's reads. (2) HOST (01MAQ5XH7M): the weekly audit workflow file already names an outside person in an old rationale line; remove it going forward or not.
- **Ship #075:** theme "Set the Bar First", pattern "A test can pass and still miss", Tue 12-29. Outline: `docs/public/comms/drafts/weekly-ship-075-draft-2026-12-25.md`, current. xian writes; Comms fact-checks on xian's go. "Tested on the Boss" is due Wed 12-30.
- **To-dos on beta:** 2842 (clearing one named to-do asks about the whole list) is Lead's most serious; xian warned in chat to answer "never mind". 2841 blocks 2821's close. 2843 is not in the sprint.
- **2827: closed as not planned;** the smaller-image question is 2845 (Lead, Arch).
- **Pushes:** only `dev/` or `mailboxes/` start no staging deploy; `docs/` pushes do. Hold pushes only when Lead asks.
- **Export (2159):** out of sprint 5; goes into a sprint after the documents work. **Piper Local:** 27B with a tuned prompt matches Haiku 5.5 on 32 of 33 light rows, stage 1 only; xian finds it "intriguing".
- **Boards:** read the live versions with `get_artifact` first; 15 cards from 12-25 15:26.

## Resume here (Fri 12-25 START)
- **xian is off for the holiday weekend.** Nothing is due from xian before Mon 12-28. "let's continue to be realistic about the coming sprint" (12-24). Don't add cards unless something breaks.
- **Ship #075:** kickoff sent 12-25 (01MAPKF03V), context sent after it. **All 9 reviews read 12-25 (plus Docs'). Synthesis done:** `docs/internal/planning/comms/ship-reviews/ship-075-week-review.html`, page slug 7fa265b9-7e1a-4057-af7d-a3f0d9799921. Next: xian discusses it (Mon 12-28 or later), then the `discussed` marker and an outline for xian to write from. Re-check facts against decisions.log first.
  - **Questions held for xian at the review (the page carries eight; CIO's Haiku lines are in, 01MAPN4WN7):** (1) CIO: may Pard upgrade Amber's Ollama in a quiet hour (it restarts the beta chat that shares it; Pard has asked once)? (2) CIO: the Haiku 5.5 re-baseline, a keyed spend, yes or no: a few cents, capped at $1; useful, not needed. (3) Comms: skip the Thu 01-07 post, and is Sat 01-09 "A Bar Set Before the Run Keeps a NO-GO Clean" (01MAPM2EZV)? (4) Docs: OK to carry six weekly-audit depth items to 12-28? (5) Web: banner re-checks, website issue 60, and a go or not on `web/what-changed-2439` and `web/blog-heading-shift`. (6) 2764: a Slack workspace a seat may use. (7) the client-name term, to HOST only. (8) export 2159's place. Not for xian (HOST 01MAPMY43C): the second support@ reader (xian ruled no, 12-21 11:41), the 2750 word (after its screen passes), the OpenAI $40 (done).
  - **Snapshot timing:** Lead says D2 needs the migration landed by about 12-29. Told xian in chat 12-25. Sprint 4's score for it: `docs/internal/planning/sprint-4-close-read-2026-12-24.md`, final, 28 of 38 closed. Portfolio refreshed 12-25 (row 181). Ask xian there whether export (2159) belongs in any sprint before the documents pass. Re-read the calendar before asking for any publishing step.
- **Sprint 5 opens today** (approved 12-24 12:40; the draft's first section governs; to Thu 01-07). Goal 1: 2798 and 2794 closed; 2773 waits on 2810. Goal 2: below. Goal 3: 2611's second row (HOST, CIO) and 2591. Beta b569c9a78a, version 0.9.0.1, healthy 22:01. On main for the next promotion: 2818, 2822, 2823, 2828.

### Waiting on xian (all on cards, none dated before 01-15)
- **`pm-tag-push-0901`: v0.9.0.1,** label on b569c9a78a, passed by HOST and Arch. When xian says pushed: `git ls-remote --tags origin v0.9.0.1`; mail HOST (reads the target), Docs (real update from v0.9.0.0 on `piper-clean`, built and waiting; then resets it for 2533) and PZ (corrects `docs/releases/RELEASE-NOTES-v0.9.0.1.md`, then posts it; tell xian before it goes public). It can't be undone.
- **`pm-counts-run-2`:** the counts script and the Slack line. Output to HOST only. HOST's comparison for 2643 is in 01MANCGEBC. If the older-than-two-days number hasn't fallen, the job isn't running: a fault for Lead. Never ask for the log line again.
- **`pm-2577-rollback-token`:** HOST's go is 01MANDBFB4. On the masked form: HOST (names check, rotation at 11 months) and Pard (register row the same day).
- **`pm-seat-test-key`** (by Fri 01-15; Pard's check goes red 01-08): tell Web before xian starts; Web checks after.
- **`pm-invitation-sent`:** on "sent", a one-line name-free fyi to HOST. Not before the holiday weekend is over.
- **`pm-vision-talk`:** optional. Prep: `docs/internal/planning/vision-talk-prep-2026-12-24.md`. The projects question was answered 12-05; never re-ask it.
- **`pm-2533-vpn`:** after the v0.9.0.1 push and Docs' reset.
- The rest: 2572, 2683, 2473 (answer to Lead), 2439, OpenAI sitting, 2468, 2703 counts, posture paper, 2608.

### The documents sitting (goal 2: 2813 with 2814, pull request 2832, which replaces 2826), Mon 12-28 or later
- **12-25 04:39:** rebuilt as 10762a6a93 with the four test clean-ups. Arch's review and HOST's custody read both hold (01MAPKC5TA, 01MAPKDT97). 2832's Tests run is GREEN (51785888329: 29,253 passed, 0 failed). Lead's notice is in (01MAPNDZ6W); the day is on card `pm-docs-snapshot-day`. **On the answer: tell Lead the same hour, and Janus.** On the day: Lead lands at 07:00 (or on the answer), mails me "ready" about an hour later; then I card the exact steps below (counts first, snapshot last; dispatch within 30 minutes; not after 20:00). The counts script gains `uploaded_files.rows`, `artifacts.rows`, `artifacts.owner_not_a_user` and, after the migration, `documents.by_kind` (built as a7bf39c80a; Arch and HOST passed it 12-25; Lead lands it for today's promotion or the next, before Mon). **So the day has two counts runs: one before the snapshot, one after the update is served.** Same command, output to HOST only. The new counts must be served before the first run.
- **Order in the sitting:** counts and Slack lines first; Lead says everything is ready; snapshot last; Lead releases within 30 minutes (Arch), with nothing else promoted in between. If a check fails, take a fresh snapshot.
- **Snapshot steps (from 12-13):** (1) `FLY_NO_UPDATE_CHECK=1 fly volumes list -a piper-morgan-db`, check the volume is still `vol_vdendmlqy9z1nnx4`; (2) `FLY_NO_UPDATE_CHECK=1 fly volumes snapshots create vol_vdendmlqy9z1nnx4 -a piper-morgan-db`; (3) after a minute, `FLY_NO_UPDATE_CHECK=1 fly volumes snapshots list vol_vdendmlqy9z1nnx4 -a piper-morgan-db | head -3`, until the newest reads `created`, not `waiting`. xian pastes ids, sizes and times only; I send Lead the id and time.
- xian's 12-07 word covers this migration. Say in plain words what it does first.

### Waiting on the team
- **Router (xian ruled 12-24):** 2809 (choice 2, first), 2810 (choice 4), 2811 (three arms). Arch's seams and CXO's bars are on main; HOST's GO before each paid run; behind goal 2. Results come to me, then xian decides choice 3. Neither build is a yes to serve.
- **2600:** repo seeded; tools moving. CIO tells me when steps 5 and 7 are tested; I name the cutover window (a morning between 06:01 and 10:01, no promotion, no sitting). The stall alert moves to v4, to Exec and CIO. Open: Duet's login, asked through Janus 12-24 (f297e47701); pass it to CIO and HOST.
- **2827:** loosens the release precheck. Ask xian only once a built change has HOST's read.
- **2764:** a local Slack read; blocked on a test workspace, which may need xian. Weigh it before asking.
- **2608:** CIO's full read is Mon 12-28 START; put it in front of xian then.
- **2611:** closed for xian. HOST wants one line, "30", if xian ever reruns the listing.
- **Key register:** live in mediajunkie `docs/api-orgs-and-keys.md`. Same-day rows. Pard asks xian for the gaps once.
- **Writing page:** website issue 60 closes when xian sees a late post work.
- **Memory index:** CIO brings the lasting choice by 2027-01-25; if not, ask.
- 2763 (CXO); 2766 (HOST); 2635 closes on the next mod install (Pard or xian); methodology audit 12-29 (CIO).

## Whenever fold: no graveyard (xian 12-13 evening)
xian, 12-13: "let's just make sure whenever doesn't become a graveyard." The rollup's Your hand keeps this week's cards on top, and the rest sit folded under "Whenever you like". **Every Monday START, walk each folded card:** do it (it moves up with a reason), drop it (ask the owning seat whether it still matters, and remove it if not), or hand it to a seat (if a rule no longer requires xian). A card folded for two Mondays running goes to xian as a one-line keep-or-drop. First walk: Mon 12-14 START. **Added 12-17:** a folded card that a seat is waiting on, or that has a date, never stays folded. Move it up at once. Two misses in one day: the scope line sat under To discuss, and the board field sat folded.

## Standing word
- Promote gate: "Yes, changes that only make the check stricter can go ahead with Arch's approval, although I should still be informed." I tell him the same hour.
- Tell-one-agent (11-23): he tells the agent he's working with; it propagates.
- xian works with Janus and relays answers from there; keep the rollup current.
- When xian states a preference, write it into the skill, template or script that does the work in the same turn.

## Rules I keep
- **Spend approval relays go as `--type ruling-relay`** (HOST 01M9ZZ7Y8W, 12-16): one mail per run, xian's words quoted, the run's bounds stated. HOST narrows the binder (`approval_is_exec_mail`) to that type after 12-16's runs; until then any Exec mail of the day unlocks a run, so never hand out an id that isn't meant as a relay. Minting one needs xian's direct OK in my session (auto-mode refused it 12-16 until he allowed it).
- Timestamps only from `TZ=America/Los_Angeles date`. The rollup stamp only via `scripts/exec-rollup-bump.py` (12-12 slip: typed 06:30 and 06:33 at 06:26). No seat runs `fly`; a live read of beta's database or Fly is xian's hand. A refusal is final. Keychain off-limits without his permission. Never direct a seat to read its `.env`.
- Outside people's names and addresses: never in this repo, logs, mail v4 or the rollup; private designinproduct memo plus a name-free pointer. In conversation with xian, name the person.
- Pages and steps for xian link every file; check a source holds what a step needs before naming it.
- Before re-asking xian anything, grep decisions.log.
- At STOP: rewrite this file, list the other seats' closes, end the log with `<!-- DAY-CLOSED: YYYY-MM-DD -->` as its last line.

## Still-open context
- 2506 stopgap, ONLY on xian's yes to "a beta account is on OpenAI" (Lead 01M90NZTYS).
- 2303 archive/restore/delete_project flip word: card when Lead reports Arch's conditions met.
- Buttondown newsletter consent (HOST 01M991JKMM): raise when a newsletter is planned.
- HOST's beta memory read before D3a (01M9929QE6): card it when D3a nears.
- Owed row key 1715-review (Filed: 2026-10-31): issue closed; walk only if xian wants it.
