# Exec carry-forward

**Updated at the 12-29 STOP.** Model: Opus 5.6. Log: `dev/2026/12/29/2026-12-29-0602-exec-code-log.md`. Amber restarted late on 12-27 and runs macOS 27.3.1. If this conversation did not survive, this file and that log are the whole handoff. History: `git log -p -- dev/active/exec-carry-forward.md`. Settled answers from 12-07 to 12-12 are in decisions.log and in this file's 12-23 version.

**Pages (run `get_artifact` for the live version before updating; both are private, so no `shared_live`):**
- Rollup, v1790 = 1798610623-1a7b, slug `309c0e0d-8c65-43b9-b048-971b1d4de0a0`, https://claude.ai/artifact/719UZ4h1NELjEwWZbDCceT. File `dev/active/exec-attention-rollup-current.html`. Any call of `python3 scripts/exec-rollup-bump.py` bumps it (`--new-day` once, at a day's first rebuild; the `<h1>` date is by hand). Then `publish_files` with `as: index.html`.
- Card page, 1798600475-82ab, 14 cards, slug `a355c89b-edab-4f15-b7ec-4ce07fabdece`, https://claude.ai/artifact/MApa6ur6wdiuJcw7rxKoc9. Build into `<scratchpad>/cards-page/index.html`: `python3 scripts/exec-cards-page/build.py --cards dev/active/exec-attention-cards.json --out OUT --agent Exec --title "Piper: what needs you" --sprint 5 --below dev/active/exec-cards-page-below.html --banner "..."`. Check with `node dev/active/exec-cards-page-check.js <scratchpad>` (card count, errors 0). Banner now: "One click is due today, and nothing stops if it waits. No other card is due before Fri 01-15."
- Say "updated", never "published".

**STATE: LIVE on LaunchAgent** `com.xian.pm-exec-cycle`, firing at :01 on hours 6, 10, 14, 18 and 22. Empty CronList is normal.

**Mail v4:** `python3 scripts/mail4.py inbox --role exec` every wake. `mail4.py read ID` and `check` take no `--role`. Read, then ack, one id at a time: never a loop, never through a pipe. Send with `--require-read`; roles as separate args. A fetch race or timeout reads NOT MEASURED or NOT SENT: re-run. v3 memos (Janus, Pard) still land in `mailboxes/exec/inbox/`: read, `mv` to `read/`, then `scripts/mail-send.sh`.

**Every fire and wake:** `db_list` on the card page's `answers` and `notes` (slug `a355c89b-edab-4f15-b7ec-4ce07fabdece`). Handled so far: 6 answers, 3 notes. Act or relay, tell Janus the same hour. Build and update: `scripts/exec-cards-page/README.md`. The feed `dev/active/exec-attention-cards.json` changes with every rollup change; Janus reads it too. An answered id is never reused.

**Every START:** `python3 scripts/xian_gate_markers.py` (CIO, 12-29; Arch passed it). It lists open gates on xian in the two plan files. Exit 1 is a finding: `git fetch` in the mail clone and re-run before believing it, then get the ask onto a card. Exit 3 is not measured, never clear. It sees one gate per row.

**Clock rule:** no estimated minutes anywhere. Quoted heredocs only.


## Resume here (Wed 12-30)
- **Log these at START (done at the 03:14 mail wake, before today's log existed):** Pard's memo on `Web-key-for-testing` (xian's own test key, ends 01-20; Pard's card, not mine) read, filed and answered: no known consumer, but xian may have it in an own Piper account. CIO 01MB2TW66Q read: three memory-rule guards landed (4025f1e3e1); nothing needs xian. Canary PASS. At the first rollup rebuild, change the "Optional, key name" line: the key ends 01-20 and Pard's card asks whether to renew it.
- **FIRST at START: 2891's beta half** (see the 2891 line). xian has not named a time yet: ask in the first reply, and ask xian to stay off beta when Lead's quiet half hour starts.
- **Ship #075 is distributed** (xian posted it on LinkedIn 12-29; Docs 01MB195KXR). Nothing left on it.
- **Posts moved (12-29):** "Tested on the Boss" to Wed 01-06, xian's word to Docs. "Nobody Could See" from Sat 01-02 to Sat 01-16, my read to Comms (01MB19K7ZAZ84M345T68Y1JC1W), told to xian; if xian wants another order, mail Comms the same hour. Nothing publishes Wed 12-30, Thu 12-31 or the weekend. Put "Tested on the Boss" on the rollup's queue Mon 01-04.
- **Compose page fix (website):** Web's commit 2f88c5cfc6ba pushed by xian 12-28 and deployed. Served read is xian's: Ship 075 opens with no confirm. Then drop task 1 and tell Web.
- One thing at a time in chat. "let's continue to be realistic about the coming sprint" (12-24).
- **Served:** beta 58e3237d8f (12-29, read by me 19:00; 2894's comment echo alone), after 9d4e513697 (read 17:36; Lead's run 52655031905, 2894's list-item slice), after 2bcee90aa4 (promotion 125, 15:47; more of 2894) and c6ab26d7fa (promotion 124, 14:06; 2898 closed, 2894's third slice, 2891 step one), after 4b15832944 (promotion 123, about 11:40; 2893, closed), 986ac46252 (promotion 122, 09:03; 2894's second slice) and 68d9314c18 (promotion 121, 07:05; 2892, 2896, 2894 step 1 and slice A). Web read both; CXO accepted; 2886 and 2896 closed. Coming: 2891 step two (reviewed by Arch and HOST; draft pull request 2899; Lead mails me one ask for snapshot, beta yes and `piper_morgan`), 2894's remainder. A plain "archive X" runs without a question by rule (Arch, PPM, CXO, HOST 12-29); not a finding.
- **2891 (drop `personality_profiles`): APPROVED by xian 12-29, local then beta after a snapshot** (01MB2775TMRCYSNGM91HT5TGV9; decisions.log). Count in hand (HOST). Branch tip ec4f1f9f20, Tests rerunning; two small items of Lead's go first. Then Lead lands, migrates Amber's databases, then mails me "ready to promote". Timing: slipped 12-29 evening (the push gate refused an untested squash); MOVED TO THE MORNING of 12-30 by me on Lead's recommendation. LANDED 12-29 (77c48b07b5) and the three local databases migrated, 0 rows each. 2819 is reviewed (d990eeb7cb) and HELD off main until the migration is served, with every other runtime change, so the promotion carries only the migration. Arch's landing check is clean. Morning: ask xian for a time, ask xian to stay off beta for the quiet half hour, wait for Lead's "ready to promote". No other promotion before it. Send the steps in chat AND a phone notification; if xian doesn't answer in about 5 minutes, mail Claude Duet to signal xian (designinproduct docs/mail), at xian's word. THEN: give xian the snapshot steps in chat, card and rollup (create, then list; app piper-morgan-db; volume id read first; 30 minutes from snapshot to release) and pass Lead the id and time. Steps (from 12-13): (1) `FLY_NO_UPDATE_CHECK=1 fly volumes list -a piper-morgan-db`, check the volume is still `vol_vdendmlqy9z1nnx4`; (2) `FLY_NO_UPDATE_CHECK=1 fly volumes snapshots create vol_vdendmlqy9z1nnx4 -a piper-morgan-db`; (3) after a minute, `FLY_NO_UPDATE_CHECK=1 fly volumes snapshots list vol_vdendmlqy9z1nnx4 -a piper-morgan-db | head -3`, until the newest reads `created`.
- Earlier builds: cc766eda66 (promotion 120, 12-28 about 19:10). Before it: 42a768b4ad (promotion 119, 16:01; 2882, 2887, 2889 closed). Before it: 3720c1f93f (promotion 118, 12:17; 2885 and 2880 closed on Web's served read). Before it: fcc6f0a7c5 (promotion 117, 07:06; 2875, 2879, 2881, 2849 closed), f082af13f4 (promotion 116: 2878, 2319), read live 19:53 on 12-27. Web read all six of 12-27's promotions. Closed 12-27: 2846, 2861, 2862, 2864 to 2871, 2873, 2874 (2869 and 2871 measured, not fixed). Also closed: 2877, 2878, 2319. Open: 2872 (no served turn reaches its wording), 2876, 2891. 2796's router wording is a NO-GO (12-26); it rides 2810 (choice 4; serving needs xian's own yes, through me). Four admin pages stay unread since 2845.
- **Watchdog stall alerts now come by v4 mail** from `watchdog` to exec and cio (row 11l landed 12-26, live from the 12:46 run). On a real one: run `scripts/duty-cycle-freeze-check.sh` first, then tell the seat or xian. The TEST alert was read and reported.
- **Web read dbaf230b2e (12-26 07:23).** 2842 closed, but only partly what xian was told: a titled clear now asks "which one?" over the list and never offers the whole list; using the name is 2847. 2843 stays open ("for friday" becomes a title). 2835, 2844, 2839, 2840, 2818, 2812 pass. xian told in chat 12-26.
- **Arch's sends work again** (xian, 12-25 evening). If a seat's mail is ever refused, it messages me by session; nobody routes around it.

### Asked, waiting on xian (no rush)
- **"What changed" (2439) copy:** xian's, no date.

### To ask xian next, one at a time
1. The iPad's pending entry on xian's own Tailscale network.
(Closed 12-29: xian answered the audit boxes with Docs in conversation. Docs' workflow change is with HOST and Arch; three items go to CIO. Card dropped.)

### Cards open (none dated before 01-15 except the first)
- (Answered 12-29: grant kept; next review Tue 01-26, CIO's row 10b4.) **1735 personality settings: xian wants a real plan** (drop, in between, or full layer), PPM with CXO and Arch, CIO copied (01MB277EX3VNM1XM9J7R0ZA18T). FINAL on main (`docs/internal/product/personality-settings-plan-1735-2026-12-29.md`, PPM 01MB299ZSV). xian CHOSE OPTION 2 on 12-29 (decisions.log; relayed to PPM). Still to come through me: Lead's price for the floor test, for xian's yes before any run; the use counts (Lead's lines, HOST's read, xian's one run, numbers to HOST only); slices filed: 2902, 2904 (the test), 2905, 2906, 2903. The confidence exploration is 2907 (Dot Releases, no sprint). 2909 (code saves a person's setting on a substring match, no confirm) lands before or with 2905. xian's one counts run covers 1735's use counts and 2909's stored keys together, after 2891 is served: Lead writes, HOST reads the queries first. Issue 2902 (honest page copy) goes ahead now.
- **`pm-fly-rules-record`** (12-28): xian pastes one line in CIO's session. Drop the card when CIO reports `--check` OK.
- **`pm-session-secret-check`** (12-28, HOST): answer is match or no match only. On a match, tell HOST before anything else.
- **`pm-staging-oauth-cleanup`** (12-28, Arch): two edits, or xian says drop. Deleting the app outright is not in it.
- **Monday walk of 12-28 is closed.** Next walk Mon 01-04; only the staging app is still folded, also a card (2572 read by xian 12-29: 7, 2, 1; PPM closes). Off the list until a trigger: 1514 (Lead's Slack manifest on main), 2764's test workspace and the `tools/list` call (both ride 2247's first live sitting).
- **`pm-2577-rollback-token`:** HOST's go is 01MANDBFB4. On the masked form: HOST (names check, rotation at 11 months) and Pard (register row the same day).
- **`pm-seat-test-key`** (by Fri 01-15; Pard's check goes red 01-08): tell Web before xian starts; Web checks after.
- **`pm-invitation-sent`:** on "sent", a one-line name-free fyi to HOST. Not before the holiday weekend is over.
- **`pm-vision-talk`:** optional. Prep: `docs/internal/planning/vision-talk-prep-2026-12-24.md`. The projects question was answered 12-05; never re-ask it.
- **2533 is finished (12-27 evening):** passed, cleanup done, its card dropped. Pard has the real all-clear (mediajunkie 5e074451d0); xian installs macOS 27.3.1 next and Amber restarts. HOST told: the only run key is deleted (01MAXCG8RF5EQQ6NXHPABGKXZE). The issue itself stays open; Docs quotes the run on 2474 and the guide. One small thing is xian's: the iPad may still show as awaiting approval on xian's own Tailscale network.
- The rest: 2683, 2473 (answer to Lead), 2439, OpenAI sitting (2506), 2468, 2703 counts, posture paper.

### Waiting on the team
- **Sprint 5** (to Thu 01-07; `docs/internal/planning/production-sprint-5-draft-2026-12-07.md`, first section governs). Goal 1: 2798 and 2794 closed; 2773 waits on 2810. Goal 2 (2813, 2814) served and closed 12-25. Goal 3: 2611's second row (HOST, CIO) and 2591.
- **To-dos:** 2841 waits for the router work (2810); 2821 is closed. Of the eight follow-ups PPM placed in Sprint 5, seven are closed and only 2841 is open, so the ask to xian is dropped (12-27). 2847 and 2849 filed 12-25. 2846 ruled: delete the module.
- **Router (xian ruled 12-24):** 2809 (first), 2810, 2811 (three arms). HOST's GO before each paid run. Results come to me, then xian decides choice 3. Neither build is a yes to serve.
- **Piper Local:** stage 1 passed on the 27B, only with the tuned prompt, which is not the app's. Any change to the app is a later call of xian's.
- **Export (2159):** goes into a sprint after the documents work (xian 12-25).
- **2600:** repo seeded; tools moving. CIO tells me when steps 5 and 7 are tested; I name the cutover window (a morning between 06:01 and 10:01, no promotion, no sitting). The stall alert moves to v4, to Exec and CIO. Open: Duet's login, asked through Janus 12-24 (f297e47701); pass it to CIO and HOST.
- **2764:** needs a test Slack workspace; rides 2247's first live sitting (Lead, 12-28).
- **2608:** xian said "End it" 12-29. Pard turns CIO's restart off and tells CIO and me; Janus drops its card. Pard confirmed it off 18:48. Done.
- **Compaction window:** Lead and Exec set to 1M on xian's yes to Pard (12-28 17:03, project settings only). Pard 12-29: the 1M window works for Lead; my last four compactions were each the 55-minute idle one, which ignores the window. On xian's yes 12-29 Pard set `CLAUDE_CODE_IDLE_COMPACT_MIN_TOKENS=1000000` in my folder settings only. It probably takes effect at my next restart, which xian paces. Pard watches my next long idle stretch; if turns get too costly, tell Pard and the one line comes out.
- **Four CLAUDE.md rules:** on main 12-29 (9d4e513697, 15,544 of 16,230 bytes); I compared it with the approved text. Done. Janus' `dinp-rules-out-of-memory` is separate.
- **Promotion push check:** already exists (`ops/code-push-hold.md`, read by `scripts/git-hooks/pre-push`); Lead, CIO and I agree to leave it, nothing to build (12-29).
- **Link checker:** CIO's branch cio/link-checker-daily checks pipermorgan.ai daily, not per push (xian's yes to Claude Duet, 12-29); Live 12-29 (93cd73789e): first push run made 0 calls to our site. CIO reads the first daily run at the 12-29 STOP. Done for me.
- **Small-model question (xian, through Claude Duet, 12-29):** CIO answered "not now, never the store". HOST (erase accepted, three conditions) and Arch (agrees; needs one new line in the ruling, and training only on accepted items) answered CIO 12-29; CIO passes it to Claude Duet. Nothing goes in ESSENCE or the learning ruling until xian answers the research.
- **Mail volume (R3):** xian kept the 2.65 target 11-03 (decisions.log 3003, 3004), so R19 was not re-asked. It reads 4.2; about 302 messages a day last week. Arch's cut (clean landing checks go on the issue, not in mail; trial 12-30 to 01-05) is agreed by Arch, HOST, Lead and me, and Lead started it with 2893. Staying in mail: unserved security fixes, any count from a live store, credential-custody changes, and any check that finds something (01MB1HD6QK, 01MB1HP7ZY). It stops if a promotion goes without both validations on the issue. CIO reports after 01-05.
- **2611:** closed for xian. HOST wants one line, "30", if xian ever reruns the listing.
- **Key register:** live in mediajunkie `docs/api-orgs-and-keys.md`. Same-day rows. Pard asks xian for the gaps once.
- **Writing page:** website issue 60 closes when xian sees a late post work. **Memory index:** CIO brings the lasting choice by 2027-01-25; if not, ask.
- 2763 (CXO); 2766 (HOST); 2635 closes on the next mod install (Pard or xian); methodology audit 12-29 (CIO).
- **Pushes:** `dev/`, `mailboxes/` and, since 2845 landed 12-26, `docs/`-only pushes start no staging deploy. Hold pushes only when Lead asks.

## Whenever fold: no graveyard (xian 12-13 evening)
xian, 12-13: "let's just make sure whenever doesn't become a graveyard." The rollup's Your hand keeps this week's cards on top, and the rest sit folded under "Whenever you like". **Every Monday START, walk each folded card:** do it (it moves up with a reason), drop it (ask the owning seat whether it still matters, and remove it if not), or hand it to a seat (if a rule no longer requires xian). A card folded for two Mondays running goes to xian as a one-line keep-or-drop. First walk: Mon 12-14 START. **Added 12-17:** a folded card that a seat is waiting on, or that has a date, never stays folded. Move it up at once. Two misses in one day: the scope line sat under To discuss, and the board field sat folded.

## Standing word
- Promote gate: "Yes, changes that only make the check stricter can go ahead with Arch's approval, although I should still be informed." I tell him the same hour.
- Tell-one-agent (11-23): he tells the agent he's working with; it propagates.
- xian works with Janus and relays answers from there; keep the rollup current.
- When xian states a preference, write it into the skill, template or script that does the work in the same turn.

## Rules I keep
- **The Ship is Monday's work** (xian, 12-27: "I rarely expect to work on the Ship before Monday unless I am well ahead of schedule"). On weekends it sits under "coming up", never at the top. The Tuesday date stands. Memory: `feedback_ship_writing_starts_monday_not_weekend`.
- **A live sitting's state comes from the seat, not its last log entry** (12-26: I wrote 2533 as step 7 from a 19:12 entry while xian had already moved on; Janus caught it).
- Global unboarded scan before the role scan; only the role scan takes `--record`.
- Janus mail: `scripts/mail-send-external.sh ~/Development/designinproduct docs/mail <memo>` with `date: now`, then mirror the stamped copy into `mailboxes/exec/sent/` with `scripts/mail-send.sh`.
- decisions.log conflicts: append-only, keep both sides.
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
