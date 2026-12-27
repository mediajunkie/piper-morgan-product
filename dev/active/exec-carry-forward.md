# Exec carry-forward

**Rewritten 12-25 at the 22:01 STOP.** Model: Opus 5.6. Last log: `dev/2026/12/25/2026-12-25-0438-exec-code-log.md` (closed). START 12-26 ran at 06:01: nothing new. Rollup: v1746. Card page: 13 cards. Read both live versions with `get_artifact` before updating. History: `git log -p -- dev/active/exec-carry-forward.md`. Settled answers from 12-07 to 12-12 are in decisions.log and in this file's 12-23 version.

**STATE: LIVE on LaunchAgent** `com.xian.pm-exec-cycle`, firing at :01 on hours 6, 10, 14, 18 and 22. Empty CronList is normal.

**Mail v4:** `python3 scripts/mail4.py inbox --role exec` every wake. Read, then ack, one id at a time: never a loop, never through a pipe. Send with `--require-read`; roles as separate args. A fetch race or timeout reads NOT MEASURED or NOT SENT: re-run. v3 memos (Janus, Pard) still land in `mailboxes/exec/inbox/`: read, `mv` to `read/`, then `scripts/mail-send.sh`.

**Every fire and wake:** `db_list` on the card page's `answers` and `notes` (slug `a355c89b-edab-4f15-b7ec-4ce07fabdece`). Handled so far: 3 answers, 2 notes. Act or relay, tell Janus the same hour. Build and update: `scripts/exec-cards-page/README.md`. The feed `dev/active/exec-attention-cards.json` changes with every rollup change; Janus reads it too. An answered id is never reused.

**Clock rule:** no estimated minutes anywhere. Quoted heredocs only.


## Resume here (Sat 12-26 START)
- **xian is off for the holiday weekend** but worked lightly on 12-25. Nothing is due from xian before Tue 12-29. One thing at a time in chat. "let's continue to be realistic about the coming sprint" (12-24).
- **Served:** beta 9b0959cbdc (promotion 110: 2855, 2796's date key, 2860) since about 19:40 on 12-26, healthy, 0.9.0.1, alembic c2813docrec. Web read 110: 2855 and 2860 pass; 2864 filed ('complete the overdue one' with several overdue rows). 2796's router wording is a NO-GO (12-26 20:00), no more wording tries; it rides 2810 (choice 4, approved for build and test 12-24; serving needs xian's own yes, through me). Told Lead and Arch: no card. Web read 109: 2854 and 2856 pass (2856 closed). Open from those reads: 2861 (two rows with one title, contradictory reply), 2862 (five of twelve 'done' phrasings don't complete; part 1 reviewed). Whether 'I finished X' may complete without asking would change the consent gate: Arch says that comes through me as its own question, not sent yet. Four admin pages stay unread since 2845.
- **Watchdog stall alerts now come by v4 mail** from `watchdog` to exec and cio (row 11l landed 12-26, live from the 12:46 run). On a real one: run `scripts/duty-cycle-freeze-check.sh` first, then tell the seat or xian. The TEST alert was read and reported.
- **Web read dbaf230b2e (12-26 07:23).** 2842 closed, but only partly what xian was told: a titled clear now asks "which one?" over the list and never offers the whole list; using the name is 2847. 2843 stays open ("for friday" becomes a title). 2835, 2844, 2839, 2840, 2818, 2812 pass. xian told in chat 12-26.
- **HOST's two chunk counts: settled 12-26, no card.** There is no index collection on beta, and uploads have no chunks until 2555, which now carries 2816's served chunk row. PPM closes 2816.
- **Arch's sends work again** (xian, 12-25 evening). If a seat's mail is ever refused, it messages me by session; nobody routes around it.

### Asked, waiting on xian (no rush)
- **2845: DONE 12-26.** Served, read by Web, xian told in chat, rollup and banner updated. If xian finds an admin page looking wrong, tell Lead, who puts the folder back.
- **Sprint 5 follow-ups** (asked 13:08): PPM placed 2831, 2835, 2836, 2837, 2839, 2840, 2841, 2842 as "no goal" (01MAQGE9J8). My recommendation: fine as long as they never push a goal back. Then tell PPM.
- **Ship #075** (Tue 12-29): theme "Set the Bar First", pattern "A test can pass and still miss". Outline: `docs/public/comms/drafts/weekly-ship-075-draft-2026-12-25.md`, checked by Docs and Comms. xian writes; Comms fact-checks on xian's go. "Tested on the Boss" is due Wed 12-30.
- **"What changed" (2439) copy:** xian's, no date.

### To ask xian next, one at a time
1. Docs' 17 unchecked audit boxes (01MAQ4X8TT): drop the boxes on six note-only lines; move the pattern review and the multi-agent templates to CIO; drop one obsolete folder; Docs runs five README checks on 12-28; "credit only unique additions" is xian's and CIO's. Then tell Docs, who adds hunk two for HOST's and Arch's reads.
2. HOST (01MAQ5XH7M): the weekly audit workflow file names an outside person in an old rationale line; remove it going forward or not.

### Cards open (none dated before 01-15)
- **`pm-2577-rollback-token`:** HOST's go is 01MANDBFB4. On the masked form: HOST (names check, rotation at 11 months) and Pard (register row the same day).
- **`pm-seat-test-key`** (by Fri 01-15; Pard's check goes red 01-08): tell Web before xian starts; Web checks after.
- **`pm-invitation-sent`:** on "sent", a one-line name-free fyi to HOST. Not before the holiday weekend is over.
- **`pm-vision-talk`:** optional. Prep: `docs/internal/planning/vision-talk-prep-2026-12-24.md`. The projects question was answered 12-05; never re-ask it.
- **`pm-2533-vpn`:** PAUSED at step 7 on 12-26 (xian stepped out). Done: owner account (admin, Invites page shown), HTTPS, VM and phone on the throwaway network, Piper restarted behind serve. Next: xian puts Amber's Tailscale app on the throwaway network, then signs in on device 1. CAUTION: that app is xian's remote way into Amber; only while xian is home, as a second account, and switch back after with an `ssh studio` check. The card stays. Docs sends me one line when done or stopped; then drop the card, tell Janus, tell HOST once the run's key is deleted, and remind xian to delete the key and the throwaway network.
- The rest: 2572, 2683, 2473 (answer to Lead), 2439, OpenAI sitting (2506), 2468, 2703 counts, posture paper.

### Waiting on the team
- **Sprint 5** (to Thu 01-07; `docs/internal/planning/production-sprint-5-draft-2026-12-07.md`, first section governs). Goal 1: 2798 and 2794 closed; 2773 waits on 2810. Goal 2 (2813, 2814) served and closed 12-25. Goal 3: 2611's second row (HOST, CIO) and 2591.
- **To-dos:** 2841 waits for the router fix and holds 2821's close. 2847 and 2849 filed 12-25. 2846 ruled: delete the module.
- **Router (xian ruled 12-24):** 2809 (first), 2810, 2811 (three arms). HOST's GO before each paid run. Results come to me, then xian decides choice 3. Neither build is a yes to serve.
- **Piper Local:** stage 1 passed on the 27B, only with the tuned prompt, which is not the app's. Any change to the app is a later call of xian's.
- **Export (2159):** goes into a sprint after the documents work (xian 12-25).
- **2600:** repo seeded; tools moving. CIO tells me when steps 5 and 7 are tested; I name the cutover window (a morning between 06:01 and 10:01, no promotion, no sitting). The stall alert moves to v4, to Exec and CIO. Open: Duet's login, asked through Janus 12-24 (f297e47701); pass it to CIO and HOST.
- **2764:** a local Slack read; blocked on a test workspace, which may need xian. Weigh it before asking.
- **2608:** xian read the interim 12-26 11:00 and is ready to discuss; card dropped, opened in chat 12-26. CIO's full read is Mon 12-28 START; put it in front of xian then, with the widen-or-not question.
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
