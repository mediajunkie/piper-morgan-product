# Exec carry-forward

**Updated at the 01-01 STOP, 22:03.** Model: Opus 5.6. Last log: `dev/2027/01/01/2027-01-01-0422-exec-code-log.md` (closed). If this conversation did not survive, this file and that log are the whole handoff. History: `git log -p -- dev/active/exec-carry-forward.md`.

**Pages (run `get_artifact` for the live version before updating; both are private, so no `shared_live`):**
- Rollup, v1883 = 1798866725-958e, slug `309c0e0d-8c65-43b9-b048-971b1d4de0a0`, https://claude.ai/artifact/719UZ4h1NELjEwWZbDCceT. File `dev/active/exec-attention-rollup-current.html`. Any call of `python3 scripts/exec-rollup-bump.py` bumps it (`--new-day` once, at a day's first rebuild; the `<h1>` date is by hand). Then `publish_files` with `as: index.html`.
- Card page, 1798854375-df28, 9 cards, slug `a355c89b-edab-4f15-b7ec-4ce07fabdece`, https://claude.ai/artifact/MApa6ur6wdiuJcw7rxKoc9. Build into `<scratchpad>/cards-page/index.html`: `python3 scripts/exec-cards-page/build.py --cards dev/active/exec-attention-cards.json --out OUT --agent Exec --title "Piper: what needs you" --sprint 5 --below dev/active/exec-cards-page-below.html --banner "..."`. Check with `node dev/active/exec-cards-page-check.js <scratchpad>` (card count, errors 0). Banner: "Nothing is due this week."
- Say "updated", never "published".

**STATE: LIVE on LaunchAgent** `com.xian.pm-exec-cycle`, firing at :01 on hours 6, 10, 14, 18 and 22. Empty CronList is normal.

**Mail v4:** `python3 scripts/mail4.py inbox --role exec` every wake. `mail4.py read ID` and `check` take no `--role`. Read, then ack, one id at a time: never a loop, never through a pipe. Send with `--require-read`; roles as separate args. A fetch race or timeout reads NOT MEASURED or NOT SENT: re-run. v3 memos (Janus, Pard) still land in `mailboxes/exec/inbox/`: list them every round with `python3 scripts/mailbox_root.py --ls mailboxes/exec/inbox`, read, then file each with `python3 scripts/mailbox_file.py exec NAME` (never `mv`).

**Every fire and wake:** `db_list` on the card page's `answers` and `notes` (slug `a355c89b-edab-4f15-b7ec-4ce07fabdece`). Answers were 0 at the 01-01 STOP, so any answer is new. 13 notes, all relayed. Act or relay, tell Janus the same hour. Build and update: `scripts/exec-cards-page/README.md`. The feed `dev/active/exec-attention-cards.json` changes with every rollup change; Janus reads it too. An answered id is never reused.

**Every START:** `python3 scripts/xian_gate_markers.py` (CIO, 12-29; Arch passed it). It lists open gates on xian in the two plan files. Exit 1 is a finding: `git fetch` in the mail clone and re-run before believing it, then get the ask onto a card. Exit 3 is not measured, never clear. It sees one gate per row.

**Clock rule:** no estimated minutes anywhere. Quoted heredocs only.


## Resume here (Sat 01-02)
1. **Sprint 5, day 9: check every goal by hand today,** against the original 12-24 goals. Goal 1: 2798 and 2794 closed; 2773 and 2810 carried to sprint 6. Goal 2: met 12-30 (2553, 2554). Goal 3: 2611 closed; 2591's inventory done, process in hand. Sprint 5 closes Thu 01-07.
2. **Ship #076, "Ask Why It's There"** (12-25 to 12-31, a progress Ship, out Tue 01-05). Week review discussed 01-01; outline on main: `docs/public/comms/drafts/weekly-ship-076-draft-2027-01-01.md`. xian writes, usually from Monday; I edit; it goes to Comms only on xian's word. Comms already checked the outline's facts. It flags a correction to #075's Launch claim. Week review page: https://claude.ai/artifact/KLxhgbAP7CBFGT5qDi9LkU (slug 948df469-4d0e-4f24-9b79-257391c65dd5, 1798854073-5694).
3. **Goal 1, the to-do dates work** (xian's yes R-2027-01-01-e, to sprint 6's end or beta). On main and beta: the one date module (e938e832b9) and the reader, switched off (892b3713ae). **Next: the answer turn (2773), from Arch's Addendum 3.** The switch waits for the answer turn to meet its bar, the namer (2939), CXO's bars on a priced run with HOST's GO, and my answer on the promotion. Serving 2797 needs xian's own word. None of this is a spend approval.
4. **Sprint order: "Yes to all three; refactors first"** (R-2027-01-01-i, to the end of sprint 8). Plan: `docs/internal/planning/production-sprint-6-draft-2027-01-01.md`. Sprint 6 from Fri 01-08. Sprint 7 promises "which to-do" only (5 to 6 sessions); the other refactors are if-room. Sprint 8 is mobile's three screens, after xian sees drawings. Sprint fields set on 2939, 2797, 2161; PPM moves 2810, 2773 and 2591 at sprint 5's close. At sprint 7's close, PPM brings one card: what's left, what waiting costs, what mobile needs, and Learning counting. Planned and found sessions are counted from Fri 01-08.
5. **Back to our roots** (xian's deep dive): study https://claude.ai/artifact/WfEnYee3omHvhvyjq5qBst (slug f02fc7a5-d767-4049-8de4-e433031b242f, 1798842002-5014; file `docs/internal/planning/back-to-our-roots-2027-01-01.html`). Cards `pm-flywheel-two-sentences` and `pm-roots-trial`. On a yes: CIO edits methodology-00, or switches on the report-only counts after Arch and HOST review; a decisions line; Janus for IDs. **Nothing is switched on before that.** Measures again Fri 01-15.
6. **Learning counting:** card `pm-learning-counting-plan` (how to build it). Timing: not before sprint 9; xian was told and said "both sound fine to me" (of this and 2951; decisions.log 01-01).
7. **Mobile web (2591):** CXO's outline is in (read and answered 01-01); the proposal is due Fri 01-08, one page for xian with one decision, then drawings before any build. I card it. Lead's size: 6 to 7 sessions, range 5 to 9.

### Mon 01-04
- Walk the folded cards. Put "Tested on the Boss" (out Wed 01-06, needs xian's prose) on the rollup's queue. Ask xian to settle the title of **"Naming the Version"** (Thu 01-07) before "Tested on the Boss" goes out, because it teases it. 2473: ask xian to look at "last used" on the two old clients again; not moved means xian may delete them, and moved means HOST rules on reading xian's own local Piper.

### Dates
CIO's mail-trial read Wed 01-06 · HOST's first tests-first count from CIO Fri 01-08 · user guide first edition Wed 01-13 (pipermorgan.ai, plain, high-school reading level; Comms owns; each edition is one push by xian) · old test key lapses Fri 01-15 · "Nobody Could See" Sat 01-16 · memory index choice by 01-25 (CIO) · grant review Tue 01-26 · rollback token rotation about 2027-11-30.

### Served
- **Beta 8e1cd337eb** (01-01 20:45, no migration): 2951, the date module, the reader switched off, 2925. "By friday" stores right; "delete it" asks and deletes nothing. 2925, 2944 and 2951 are closed; 2538 is Arch's to close.
- **Before a promotion** Lead mails me and waits for my answer (one fire, then the gate). Say hold if xian is testing on beta.
- **Beta database snapshot, xian's hand before a table drop:** (1) `FLY_NO_UPDATE_CHECK=1 fly volumes list -a piper-morgan-db`, check `vol_vdendmlqy9z1nnx4`; (2) `FLY_NO_UPDATE_CHECK=1 fly volumes snapshots create vol_vdendmlqy9z1nnx4 -a piper-morgan-db`; (3) after a minute, `FLY_NO_UPDATE_CHECK=1 fly volumes snapshots list vol_vdendmlqy9z1nnx4 -a piper-morgan-db`, never with `head`: the oldest comes first.

### Asked, waiting on xian (no rush, all on cards)
- The two study cards; the Learning plan; `pm-website-second-push`; `pm-2591-device-read` (notes go to CXO); `pm-vision-talk`; `pm-invitation-sent` (on "sent", a name-free line to HOST); `pm-2439-write`; `pm-branch-cleanup` (on yes, tell CIO, HOST and Arch, and add a decisions line; the 5 held `claude/lead-*` ones are Lead's).
- **Website second push:** tip ce29bbc788, HOST's PASS 01MB5586YT and 01MB55RJY9. When pushed, Web reads the site; tell Janus privately. If xian finds SMTP_ names at the host, HOST says rotate or remove. If website main moves, Web re-sends and HOST re-reads. Ask how the admin sign-in and compose page looked; website issue 60 closes when xian sees a late post work.
- **2918:** xian is editing the Gmail filter (exception "Alpha Health Watch"); on "done", tell HOST. Never rename the watch without telling xian.
- **OpenAI test (2506):** the minute xian starts, mail Lead (hold promotions) and Web.
- **2577:** the real rollback test waits on xian's word.
- **Talks:** xian with PZ (a portable, agent-friendly context store; afterwards ask whether `pm-vision-talk` can go), and xian with Pard (Piper on a local model: a side experiment, nothing waits on it, no test planned).

### To ask xian next, one at a time
1. The iPad's pending entry on xian's own Tailscale network.
2. One old file in `knowledge/` (workstream-reorganization, line 27) names an alpha tester by first name: change it to a role label? Low priority; ask with something else.

### Standing yeses
- **Beta guides, all four** (R-2027-01-01-c): CXO's words, a check against beta first, HOST on security or privacy. New guides and pages go to xian.
- **Public corrections** (R-2026-12-31-a): notes that only say something was removed or is no longer true, checked by Arch.
- **Rule R-2026-12-30-a:** never read another agent's saved conversations without xian's explicit permission. A script may enumerate things.
- **Row 8, public-push check:** Piper's list is recorded (R-2026-12-16-b). **When xian gives a word that covers a release, a migration, `CLAUDE.md` or another flagged file: mail Janus the exact words, when and where, the same hour; Janus returns a ruling ID; the commit carries `Ruling: <ID>`.** The `personality_profiles` drop is R-2026-12-29-a, that table only. `README.md` and `docs/operations/**` pass on `Arch-Review:` or `Custody-Read:` instead (Janus, item 10); a new path needs its name sent to Janus. The blocking gate: **live for Piper since 12-30 evening** (Pard: the guard clone is past 69d5be332d; xian told). If xian's own push is stopped: get the ruling ID from Janus and give xian the exact lines. Lifting a hold: HOST gives the id before each promotion. Keep how it decides out of public files.

### Waiting on the team
- **Mail volume (R3):** clean landing checks go on the issue, not in mail (trial to 01-05); CIO reports after it. Staying in mail: unserved security fixes, live-store counts, credential custody, and any check that finds something.
- **1735 personality settings:** option 2 chosen 12-29. Warmth failed its test and stays saved, unused (2933, Fast Follow; needs a price and xian's yes). 2909 stays open for the held card.
- **Code-read faults:** tried on beta before they jump the queue, each try on HOST's own yes, security faults excepted (discovered-work-capture v1.3, d3af5ea95e). My 2951 miss started it.
- **Open with an owner:** 2940, 2703, 2710, 2766 (HOST); 2763 (CXO); 2841 (router work); 2635 (next mod install); 2924 (keys page); 2764 and 1514 (2247's first live sitting); 2916 (after 1.0); 2159 export (after documents).
- **2161 banner:** third in sprint 6; needs a snapshot and yes from xian when built.
- **2600:** repo seeded; CIO tells me when steps 5 and 7 are tested; I name the cutover window (a morning between 06:01 and 10:01, no promotion, no sitting).
- **Compaction window:** Lead and Exec set to 1M on xian's yes to Pard (12-28 17:03, project settings only). Pard 12-29: the 1M window works for Lead; my last four compactions were each the 55-minute idle one, which ignores the window. On xian's yes 12-29 Pard set `CLAUDE_CODE_IDLE_COMPACT_MIN_TOKENS=1000000` in my folder settings only. It probably takes effect at my next restart, which xian paces. Pard watches my next long idle stretch; if turns get too costly, tell Pard and the one line comes out.
- **Key register:** live in mediajunkie `docs/api-orgs-and-keys.md`. Same-day rows. Pard asks xian for the gaps once.
- **Watchdog stall alerts now come by v4 mail** from `watchdog` to exec and cio (row 11l landed 12-26, live from the 12:46 run). On a real one: run `scripts/duty-cycle-freeze-check.sh` first, then tell the seat or xian. The TEST alert was read and reported.
- **Small-model question:** nothing goes in ESSENCE or the learning ruling until xian answers the research.
- **Pushes:** `dev/`, `mailboxes/` and `docs/`-only pushes start no staging deploy. Hold pushes only when Lead asks.
- To put private commands on a card, add them as `steps` in a scratch copy of the feed at build time, never in the public JSON.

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
