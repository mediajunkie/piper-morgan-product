# Exec carry-forward

**Updated at the 01-01 START.** Model: Opus 5.6. Last log: `dev/2026/12/31/2026-12-31-0601-exec-code-log.md` (closed). If this conversation did not survive, this file and that log are the whole handoff. History: `git log -p -- dev/active/exec-carry-forward.md`. Settled answers from 12-07 to 12-12 are in decisions.log and in this file's 12-23 version.

**Pages (run `get_artifact` for the live version before updating; both are private, so no `shared_live`):**
- Rollup, v1875 = 1798846337-4c87, slug `309c0e0d-8c65-43b9-b048-971b1d4de0a0`, https://claude.ai/artifact/719UZ4h1NELjEwWZbDCceT. File `dev/active/exec-attention-rollup-current.html`. Any call of `python3 scripts/exec-rollup-bump.py` bumps it (`--new-day` once, at a day's first rebuild; the `<h1>` date is by hand). Then `publish_files` with `as: index.html`.
- Card page, 1798846291-7020, 8 cards, slug `a355c89b-edab-4f15-b7ec-4ce07fabdece`, https://claude.ai/artifact/MApa6ur6wdiuJcw7rxKoc9. Build into `<scratchpad>/cards-page/index.html`: `python3 scripts/exec-cards-page/build.py --cards dev/active/exec-attention-cards.json --out OUT --agent Exec --title "Piper: what needs you" --sprint 5 --below dev/active/exec-cards-page-below.html --banner "..."`. Check with `node dev/active/exec-cards-page-check.js <scratchpad>` (card count, errors 0). Banner: "Nothing is due this week."
- Say "updated", never "published".

**STATE: LIVE on LaunchAgent** `com.xian.pm-exec-cycle`, firing at :01 on hours 6, 10, 14, 18 and 22. Empty CronList is normal.

**Mail v4:** `python3 scripts/mail4.py inbox --role exec` every wake. `mail4.py read ID` and `check` take no `--role`. Read, then ack, one id at a time: never a loop, never through a pipe. Send with `--require-read`; roles as separate args. A fetch race or timeout reads NOT MEASURED or NOT SENT: re-run. v3 memos (Janus, Pard) still land in `mailboxes/exec/inbox/`: list them every round with `python3 scripts/mailbox_root.py --ls mailboxes/exec/inbox`, read, then file each with `python3 scripts/mailbox_file.py exec NAME` (never `mv`).

**Every fire and wake:** `db_list` on the card page's `answers` and `notes` (slug `a355c89b-edab-4f15-b7ec-4ce07fabdece`). Answers were 0 at the 12-31 STOP, so any answer is new. 13 notes, all relayed. Act or relay, tell Janus the same hour. Build and update: `scripts/exec-cards-page/README.md`. The feed `dev/active/exec-attention-cards.json` changes with every rollup change; Janus reads it too. An answered id is never reused.

**Every START:** `python3 scripts/xian_gate_markers.py` (CIO, 12-29; Arch passed it). It lists open gates on xian in the two plan files. Exit 1 is a finding: `git fetch` in the mail clone and re-run before believing it, then get the ask onto a card. Exit 3 is not measured, never clear. It sees one gate per row.

**Clock rule:** no estimated minutes anywhere. Quoted heredocs only.


## Resume here (Fri 01-01)
0. **Ship #076** (Fri 12-25 to Thu 12-31, a progress Ship): reviews 9/9; **synthesis written 01-01**, `docs/internal/planning/comms/ship-reviews/ship-076-week-review.html`, page https://claude.ai/artifact/KLxhgbAP7CBFGT5qDi9LkU (slug 948df469-4d0e-4f24-9b79-257391c65dd5, 1798829016-0be2). Four questions for xian, Mon 01-04; no draft until xian has discussed it, then add the `<!-- discussed: -->` marker. Settled facts went to all seats (01MB8T7ZRD): documents met 12-30; Launch is a real project; 34 updates. Out Tue 01-05. Sat 01-02: check sprint 5 by hand (day 9).
2. **2810: xian said YES, "Yes, as a sprint 6 goal" (01-01 10:36, R-2027-01-01-e; ends with sprint 6 or when it's on beta).** All seats told (01MB98ZX6Z; not a spend approval). Scope is the card's: the reader, the answer turn for 2773, 2939's create namer; Anthropic at first; nothing half finished; nothing beta gets right comes out worse. Date-first (2797) is outside it and needs its own word before serving. PPM: the sprint 6 order by Thu 01-07, and whether building may start before Fri 01-08. R-2026-12-31-b stays ended.
   - **The simple fixes stop at 17 of 28** (2937 and 2938 on beta, read right). **2797 (b) is NO-GO** (01-01: 16 of 662 rows moved, bar 0; $4.7635; 01MB8XA0FV); xian told. I asked CXO and Arch whether any router change can pass "no row moves" on one sample, and Lead, Arch and PPM for the 2810 facts by Mon 01-04 06:00 (01MB8XKQ5S): expected count, whether date-first is inside the piece, size and price.
   - **2810's facts:** 23 of 28 on 12-31, at most 25, goal bar 26 unchanged; three to four sessions, two runs, $4 to $5 (Lead 01MB8YEV4Y). The reader may add or replace a date, never remove one (Arch 01MB90J918). The first run is on a tree with 2937 and 2938. Arch's date-first design is reviewed, its bar written, and placed on 2797 as a follow-on after the piece.
   - **Router bar settled** (CXO 01MB8YA1HF, file `router-prompt-change-bar-two-stage-cxo-2027-01-01.md`): one pass, then six repeats of any row that differs. Main moves 7 of 661 rows against itself (01-01, Lead 01MB90T8QF), so repeats are needed for the next candidate. Paid recordings are now committed to the repo (Arch's rule; the 12-27 ones were lost).
   - **2939** ("to Launch" taken as a verb): the interim line is on beta and read right; the issue stays open for the real fix, sprint 6, with the dates piece.
2a. **xian's deep dive (01-01): "I'd like to get us back to those roots" (DDD and TDD), and an end to patching and whack-a-mole.** CIO owns thread 1, Arch thread 2, PPM and CXO the progress measures; joined study to xian by Wed 01-06. Facts: the cascade ran on xian's word and was never enforced; it lapsed by neglect in July (last full run 08-01); the flywheel text names TDD once and DDD never, but both are written down elsewhere (pattern-008, ADR-029, methodology-01) with no pointer from anything an unattended agent reads; Lead (01MB9D3F08): "drift, not a decision"; step 0 is one session, no paid run; about 17 of 30 to-do faults were preventable by one place per decision (Arch). **xian said yes (01-01, chat): the one date module (step 0) comes first; Lead's hold is lifted for it, with a separate agent's breaking tests first.** Janus asked whether it needs its own ID (eb47598bfe). xian suggests sprint 7 for analogous refactors (a suggestion, not a ruling): Arch lists them, PPM brings a plan Thu 01-07 and re-times the Learning counting plan (card taken down). **The joined study is with xian (01-01 12:45):** https://claude.ai/artifact/WfEnYee3omHvhvyjq5qBst (slug f02fc7a5-d767-4049-8de4-e433031b242f, 1798842002-5014; file `docs/internal/planning/back-to-our-roots-2027-01-01.html`). Cards `pm-flywheel-two-sentences` and `pm-roots-trial`. On yes: CIO edits methodology-00 / switches on the report-only counts after Arch and HOST review; decisions line; Janus for IDs. Nothing is switched on before that. Everyday sentences, first pass: 16 of 20 (3 after a yes), 3 fail, 1 untestable; next pass 01-15. Step 0's ruling ID is R-2027-01-01-e (point 6). **Step 0 is on main (e938e832b9, 01-01 14:55), not served;** it rides the next promotion. Next: the reader, in two landings; Arch's plan is Addendum 2 (the reader's reading is taken whole or not at all); a separate agent is writing the tests, nothing is built. The switch goes on only when the answer turn has met its bar too. Sprint 5 stays measured against the 12-24 goals. Sprint 6: goals about a quarter to a third of capacity, the rest held for found work (PPM, Thu 01-07).
3. **2940** (Secret Scan's failed install reads like a finding): HOST's, no urgency.
4. **xian, any day:** the OpenAI test with Web (the minute it starts, mail Lead and Web); the talk with PZ; the website push card.
- **Ship #075 is distributed** (xian posted it on LinkedIn 12-29; Docs 01MB195KXR). Nothing left on it.
- **Posts moved (12-29):** "Tested on the Boss" to Wed 01-06, xian's word to Docs. "Nobody Could See" from Sat 01-02 to Sat 01-16, my read to Comms (01MB19K7ZAZ84M345T68Y1JC1W), told to xian; if xian wants another order, mail Comms the same hour. Nothing publishes Wed 12-30, Thu 12-31 or the weekend. Put "Tested on the Boss" on the rollup's queue Mon 01-04.
- One thing at a time in chat. "let's continue to be realistic about the coming sprint" (12-24).
- **Served:** beta 618a9adc7a (01-01 about 13:40, 2944 and 2538, no migration). Asked Lead to wait for my answer before dispatching.
- **Watchdog stall alerts now come by v4 mail** from `watchdog` to exec and cio (row 11l landed 12-26, live from the 12:46 run). On a real one: run `scripts/duty-cycle-freeze-check.sh` first, then tell the seat or xian. The TEST alert was read and reported.
- **Beta database snapshot, xian's hand before a table drop:** (1) `FLY_NO_UPDATE_CHECK=1 fly volumes list -a piper-morgan-db`, check `vol_vdendmlqy9z1nnx4`; (2) `FLY_NO_UPDATE_CHECK=1 fly volumes snapshots create vol_vdendmlqy9z1nnx4 -a piper-morgan-db`; (3) after a minute, `FLY_NO_UPDATE_CHECK=1 fly volumes snapshots list vol_vdendmlqy9z1nnx4 -a piper-morgan-db`, never with `head`: the oldest comes first.

### Asked, waiting on xian (no rush)
- **"What changed" (2439) copy:** xian's, no date.

### To ask xian next, one at a time
1. The iPad's pending entry on xian's own Tailscale network.
2. One old file in `knowledge/` (workstream-reorganization, line 27) names an alpha tester by first name: change it to a role label? Low priority; ask with something else.

- **Beta guides: xian said yes, "Yes, for all four guides" (01-01 10:35, R-2027-01-01-c, standing).** CXO's words, a check against beta first, HOST on security or privacy. Docs lands the first Learning sentence; the percentage one is dropped for now: nothing is ever counted (2944; a call placed after the returns since 2025-11-12, neglect, not a decision). CXO's words: the cards say "Not counted" plus one honest line; the page stays. Nobody proposes removing them; if someone does, it goes to xian first. New guides and pages still go to xian.

### Cards open (none dated before 01-15 except the first)
- **Grant review** Tue 01-26 (CIO's row 10b4). **1735 personality settings:** xian chose option 2 on 12-29 (`docs/internal/product/personality-settings-plan-1735-2026-12-29.md`). Filed: 2902, 2903, 2905, 2906; 2907 is the confidence exploration (no sprint). The tone test failed, see 2904 below.
- **Monday walk of 12-28 is closed.** Next walk Mon 01-04; nothing of the 12-28 list is still folded (staging app done by xian 12-30). Off the list until a trigger: 1514 (Lead's Slack manifest on main), 2764's test workspace and the `tools/list` call (both ride 2247's first live sitting).
- **2577:** token made 12-30 10:44; HOST (names check, rotation about 2027-11-30) and Pard (register row) told. The real rollback test waits on xian's word.
- **Seats' test key: in seat-github-1 and working** (12-31; a model-written reply at 14:06, Web 01MB72846D; HOST's row written). Deleting the old key is optional and xian's hand; it lapses Fri 01-15. Pard told. 2924 is the keys page's fault (sprint 6 candidate).
- **`pm-invitation-sent`:** on "sent", a one-line name-free fyi to HOST. Not before the holiday weekend is over.
- **`pm-vision-talk`:** optional. Prep: `docs/internal/planning/vision-talk-prep-2026-12-24.md`. The projects question was answered 12-05; never re-ask it.
- **2473:** Mon 01-04, ask xian to look at "last used" on the two old clients again. Not moved: xian deletes them; Google can restore a client for 30 days (Lead's read, unverified wording). Moved: a client saved in xian's own local Piper is the first suspect, and HOST rules on that read (Lead 01MB51W8HQ).
- The rest: 2439, OpenAI sitting (2506).

### Waiting on the team
- **User guide:** agreed (12-30): pipermorgan.ai, plain and matter-of-fact, high-school reading level. Comms owns; plan and check lists on main; first edition to xian Wed 01-13; each edition is one push by xian.
- **Goals first (xian, 12-30):** goal 1 rests on 2810 (see the top). 2809 was stopped after two designs; 2780 and 2782 stay open; a yes/no confirm is parked until after 2810. Goal 2: met. Goal 3: inventory done as planned; xian judged the bar too low (see Mobile web).
- **2918 drill:** both emails arrived 12-30 10:18, but xian's Gmail filter hid them. xian is editing the filter (exception: "Alpha Health Watch"); on "done", tell HOST, who then closes row 3. Never rename the watch without telling xian.
- **Mini-retro: final, xian likes it.** Mine: check every goal on sprint day 4 and day 9 (sprint 5's day 9 is Sat 01-02; sprint 6 opens Fri 01-08).
- **Session secrets: closed.** 64 characters each (12-30); HOST's rule says both stay.
- **Counts of 12-30 (HOST 01MB507KM2, private):** 2716 closed on xian's word; 2703 stays open for Arch's ruling; 2710 is HOST's and Arch's to rule. To put private commands on a card: add them as `steps` in a scratch copy of the feed at build time, never in the public JSON.
- **Mobile web (2591, xian 12-30):** bar too low; CXO's outline comes to me Mon 01-04, the proposal is on main by Fri 01-08 (01MB42FJ7D), then to xian; PPM placed the skunkworks concept (after 1.0, informs only). 1.0 needs the process plus sign-in, create account and chat (xian 12-30; relayed to PPM and CXO); chat's shared templates are part of it. 2920, 2921, 2922 held, not patched. xian's notes (card `pm-2591-device-read`) go to CXO.
- **Sprint-start check: landed** (dee315cf2e, START step 1l: `python3 scripts/sprint-goal-handoffs.py`). Unread until sprint 6's page exists. Sprint 5 by hand Sat 01-02.
- **Counts (1735, 2905, 2909): done.** HOST: no data step needed; Lead builds without one (01MB4YSJRP).
- **Row 8, public-push check:** Piper's list is recorded (R-2026-12-16-b). **When xian gives a word that covers a release, a migration, `CLAUDE.md` or another flagged file: mail Janus the exact words, when and where, the same hour; Janus returns a ruling ID; the commit carries `Ruling: <ID>`.** The `personality_profiles` drop is R-2026-12-29-a, that table only. `README.md` and `docs/operations/**` pass on `Arch-Review:` or `Custody-Read:` instead (Janus, item 10); a new path needs its name sent to Janus. The blocking gate: **live for Piper since 12-30 evening** (Pard: the guard clone is past 69d5be332d; xian told). If xian's own push is stopped: get the ruling ID from Janus and give xian the exact lines. Lifting a hold: HOST gives the id before each promotion. Keep how it decides out of public files.
- **Before a promotion** Lead mails me first (12-30); answer at once whether xian is mid-check on beta.
- **2925:** built and passed (`lead/2925` e3b972042c, Arch 01MB52NRNA, HOST 01MB52T4PQ). It lands after one count from beta, HOST's line in that mail. **On xian's cards since 01-01 15:31 (`pm-2925-count`)**; the number goes to HOST only, by private mail. Zero: land as built. More: Lead keeps a show-only record.
- **Public corrections: xian said yes, standing** (R-2026-12-31-a): notes that only say something was removed or is no longer true, each checked by Arch; HOST confirms how it's recorded. New pages and claims still go to xian.
- **Branch clean-up:** card `pm-branch-cleanup` (low priority): yes to 100 a run, and a paste deleting 5 old branches, all tagged under `archive/` (I compared 6 of 6). A sixth, an outside collaborator's, is tagged and left alone. On the yes: tell CIO, HOST and Arch, and add a decisions line. The 5 held `claude/lead-*` ones are Lead's.
- **2683 and 2934: fixed and served** (xian told 12-31, invited to try it). 2927 closed on pins; a Slack read is owed. 2929 is CXO's follow-up.
- **2930 and 2931:** closed 12-31. The warmth setting is 2933, Fast Follow; it needs a new test, a price and xian's yes.
- **Website:** the first update is live (12-30 19:34) and read by Web. xian hasn't signed in to the admin since; ask how it went when they do. **Second push:** card `pm-website-second-push`, tip ce29bbc788, HOST's PASS 01MB5586YT and 01MB55RJY9. When pushed: Web reads the site; tell Janus privately. If xian finds SMTP_ names at the host, HOST says rotate or remove. If website main moves, Web re-sends and HOST re-reads.
- **Rule (R-2026-12-30-a):** never read another agent's saved conversations without xian's explicit permission. A script may enumerate things (xian, 12-30). All four transcript scripts are allowed again.
- **xian and PZ's talk** (no log of it by 12-31 22:01): a portable, personal, agent-friendly context store for Piper's users. A conversation, not a decision. PZ sends me anything decided; afterwards ask xian whether the `pm-vision-talk` card can go.
- **2904 tone test: not passed; CXO's verdict is NO-GO** (12-30). PPM applied the plan's own fail rule (01MB5109V6): warmth stays saved but unused, the page keeps saying so, no new decision for xian. 2905's other parts, 2906 and 2903 go ahead. A later test needs its own price and xian's yes.
- **Promoted 12-30 about 14:00** (run 52848400871, success; `/health` serves 85ba352958): 2914, 2909 second half with 2912, the count lines. Web's two served reads match (01MB4FPQR0); 2909 stays open for the held card.
- **PPM's sweep:** PDR pass closed 12-30, no drops: xian keeps the practice sandbox for later (card, 10:36); PDR-101 stays dormant (10-23). Other sources in sprint 6's first week.
- **Documents:** create and edit are D9 (2916), after 1.0, no date. The four-page limit for questions stays until D3b (search index); 2914 says it up front (CXO's words; Lead confirms the numbers).
- **To-dos and projects:** 2910, 2911, 2913 filed together as sprint 6 candidates; 2683 stays open for the project-list miss.
- **Banner (2161):** xian wants it in sprint 6 (12-30); it's a named candidate in the sprint 6 list; sized: the planned-update case about 3 units, first in sprint 6; needs a snapshot and yes from xian when built; the whole issue 6 to 7, plus an unreachable page that is xian's hand. If it doesn't fit, PPM says so through me.
- **Sprint 5** (to Thu 01-07; `docs/internal/planning/production-sprint-5-draft-2026-12-07.md`, first section governs). Goal 1: 2798 and 2794 closed; 2773 waits on 2810. Goal 2 (2813, 2814) served and closed 12-25. Goal 3: 2611's second row (HOST, CIO) and 2591 (CXO, Web): no sign of a start as of 12-30; team part done 12-30. 2554 (D2) is still open on GitHub.
- **To-dos:** 2841 waits for the router work (2810); 2821 is closed. Of the eight follow-ups PPM placed in Sprint 5, seven are closed and only 2841 is open, so the ask to xian is dropped (12-27). 2847 and 2849 filed 12-25. 2846 ruled: delete the module.
- **Router (xian ruled 12-24):** 2809 (first), 2810, 2811 (three arms). HOST's GO before each paid run. Results come to me, then xian decides choice 3. Neither build is a yes to serve.
- **Piper Local:** stage 1 passed on the 27B, only with the tuned prompt, which is not the app's. Any change to the app is a later call of xian's.
- **Export (2159):** goes into a sprint after the documents work (xian 12-25).
- **2600:** repo seeded; tools moving. CIO tells me when steps 5 and 7 are tested; I name the cutover window (a morning between 06:01 and 10:01, no promotion, no sitting). The stall alert moves to v4, to Exec and CIO. Open: Duet's login, asked through Janus 12-24 (f297e47701); pass it to CIO and HOST.
- **2764:** needs a test Slack workspace; rides 2247's first live sitting (Lead, 12-28).
- **Compaction window:** Lead and Exec set to 1M on xian's yes to Pard (12-28 17:03, project settings only). Pard 12-29: the 1M window works for Lead; my last four compactions were each the 55-minute idle one, which ignores the window. On xian's yes 12-29 Pard set `CLAUDE_CODE_IDLE_COMPACT_MIN_TOKENS=1000000` in my folder settings only. It probably takes effect at my next restart, which xian paces. Pard watches my next long idle stretch; if turns get too costly, tell Pard and the one line comes out.
- **Local-model test (CIO, 12-31):** naming reply options for the local 27B; Pard runs it and brings the result to xian. Caution to go with it: 4 options, not hundreds (01MB6Y9F95).
- **Small-model question (xian, through Claude Duet, 12-29):** CIO answered "not now, never the store". HOST (erase accepted, three conditions) and Arch (agrees; needs one new line in the ruling, and training only on accepted items) answered CIO 12-29; CIO passes it to Claude Duet. Nothing goes in ESSENCE or the learning ruling until xian answers the research.
- **Mail volume (R3):** xian kept the 2.65 target 11-03 (decisions.log 3003, 3004), so R19 was not re-asked. It reads 4.2; about 302 messages a day last week. Arch's cut (clean landing checks go on the issue, not in mail; trial 12-30 to 01-05) is agreed by Arch, HOST, Lead and me, and Lead started it with 2893. Staying in mail: unserved security fixes, any count from a live store, credential-custody changes, and any check that finds something (01MB1HD6QK, 01MB1HP7ZY). It stops if a promotion goes without both validations on the issue. CIO reports after 01-05.
- **2611:** closed for xian. HOST wants one line, "30", if xian ever reruns the listing.
- **Key register:** live in mediajunkie `docs/api-orgs-and-keys.md`. Same-day rows. Pard asks xian for the gaps once.
- **Writing page:** Web's compose fix is live (12-28); xian hasn't said whether a post opens without a confirm. Website issue 60 closes when xian sees a late post work. **Memory index:** CIO brings the lasting choice by 2027-01-25; if not, ask.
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
- `mail-send-external.sh` works for designinproduct and mediajunkie (live checks 12-30 and 12-31).
- Janus mail: `scripts/mail-send-external.sh ~/Development/designinproduct docs/mail <memo>` with `date: now`, then mirror the stamped copy into `mailboxes/exec/sent/` with `scripts/mail-send.sh`.
- decisions.log conflicts: append-only, keep both sides.
- **Spend approval relays go as `--type ruling-relay`** (HOST 01M9ZZ7Y8W, 12-16): one mail per run, xian's words quoted, the run's bounds stated. HOST narrows the binder (`approval_is_exec_mail`) to that type after 12-16's runs; until then any Exec mail of the day unlocks a run, so never hand out an id that isn't meant as a relay. Minting one needs xian's direct OK in my session (auto-mode refused it 12-16 until he allowed it).
- Timestamps only from `TZ=America/Los_Angeles date`. The rollup stamp only via `scripts/exec-rollup-bump.py` (12-12 slip: typed 06:30 and 06:33 at 06:26). No seat runs `fly`; a live read of beta's database or Fly is xian's hand. A refusal is final. Keychain off-limits without his permission. Never direct a seat to read its `.env`.
- Outside people's names and addresses: never in this repo, logs, mail v4 or the rollup; private designinproduct memo plus a name-free pointer. In conversation with xian, name the person.
- Pages and steps for xian link every file; check a source holds what a step needs before naming it.
- Before re-asking xian anything, grep decisions.log.
- **At every STOP, clear the handled answers off the card page** (xian, 12-30: "at the end of the day as a matter of course", provided the substance is logged; also whenever xian asks). Steps: `scripts/exec-cards-page/README.md`.
- At STOP: rewrite this file, list the other seats' closes, end the log with `<!-- DAY-CLOSED: YYYY-MM-DD -->` as its last line.

## Still-open context
- 2506 stopgap, ONLY on xian's yes to "a beta account is on OpenAI" (Lead 01M90NZTYS).
- 2303 archive/restore/delete_project flip word: card when Lead reports Arch's conditions met.
- Buttondown newsletter consent (HOST 01M991JKMM): raise when a newsletter is planned.
- HOST's beta memory read before D3a (01M9929QE6): card it when D3a nears.
- Owed row key 1715-review (Filed: 2026-10-31): issue closed; walk only if xian wants it.
