# Exec carry-forward

**Rewritten 12-17 22:01 PST (STOP fire).** Model: Opus 5.5. Last log: `dev/2026/12/17/2026-12-17-0602-exec-code-log.md` (closed). Rollup v1572 (1797573712-c4a5). History: `git log -p -- dev/active/exec-carry-forward.md`.

**STATE: LIVE on LaunchAgent** `com.xian.pm-exec-cycle`, firing at :01 on hours 6, 10, 14, 18 and 22. Empty CronList is normal.

**Mail v4:** `python3 scripts/mail4.py inbox --role exec` every wake. Read, then ack, one id at a time, in place: never a loop, never read into a file. Since 12-12 mail4's `ack` refuses an id `read` never printed here (override `--unread-ok "why"`, logged). Send with `--require-read`; roles as separate args. A "cannot lock ref" fetch race reads NOT MEASURED: re-run. v3 memos (Janus, Pard) still land in `mailboxes/exec/inbox/`: read, then plain `mv` to `read/`.

**Clock rule:** no estimated minutes anywhere (stamp-check refuses a minute written with an x). Quoted heredocs only. Never `git add` or `git mv` a mailbox file.

## Resume here (12-18 START)
- **OVERDUE (due 12-17, unanswered): the 1.0 scope line** (PPM 01MA0KBQ1K; my reply 01MA0KECGQ). It is the first card under Your word. Needs xian's three yes/no answers or a new date. At 12-18 START, retitle the card "was due Thu 12-17". Relay his answer to PPM and HOST, with a decisions.log line. PPM carries any new date. Don't mail PPM to say it's late: PPM knows.
- **OVERDUE (due 12-17): vendor facts (2063).** xian gave three to Duet. No Duet or Janus report in designinproduct as of 18:01. The card asks which three, or for Duet's answers, plus the rest.
- **Board Iteration field (PPM 01MA3THBKZ; my reply 01MA3TPV03):** first under Your hand (v1571). Add `Sprint Iteration`, type Iteration, from 12-11, two weeks. The Epic rename is optional. The field is absent by GraphQL at 21:41. Relay "done" to PPM the same hour.
- **2426 Q1:** third card under Your word. "Yes to 2426" or "no". The read_status question is answered by the mirror (Arch 01MA28P2AP). 2424 and 2695 are served and closed, so only the consult widening waits on xian.
- **2698:** candidate 3 lands as an interim (Arch 01MA4N57VE, CXO 01MA4N249G, HOST custody 01MA4N3P87). The OpenAI residual stays open on 2698. **xian's 2683 turn goes back on his card when Web's served read of 2698 passes** (CXO condition 5), not at landing. The per-account provider read (a resolve_default_provider counts script: Lead writes, HOST reads, xian runs) is a goal-2 item, not blocking anything.
- **2691:** narrowed to one row ("is github connected?" gets the capability list, honest). No router entry; it reopens at the next catalog change (Arch). Nothing for xian.
- **MCP app deploy card:** 2614 is now Blocked on it (Lead 01MA3TQQHM). Still "whenever"; no new ask.
- **2439 "What changed" first entry:** second card under Your word (v1560/1561). Asks "the nine lines are the entry" or "I'll write it". On the first, one sentence to Web in Web's session covers all three merges: "The nine lines are the entry. Web may merge the talks separator branch, the what-changed branch and the heading shift branch to website main." (the heading shift is web/blog-heading-shift a829cac; CXO passed it 01MA36G501 and owes two live reads after landing) Branch web/what-changed-2439 9a3097c; Comms fact-check 9 of 9 match (01MA184TNR); the date becomes the merge date. Optional: line 5 semicolon fix ("Piper shows the exact GitHub change before writing it. Saying no changes nothing."). PPM agrees the lines are chosen, not worded (01MA17DBKN); my reply 01MA176V3H.
- **2683: ON HOLD until 2698 is served (CXO 01MA2YXKQB); the card says WAIT. Bring it back after 2698 serves.** Was: CXO's one turn on xian's own account (fresh conversation, "show me the todos in the Launch project", whole reply to CXO via me). Beta serves 5fa78bfd19. If he declines, CXO closes the floor half on the caveat in two weeks.
- **Spend binder:** only a `ruling-relay` id from Exec lifts the day line (ff81aad186, on main 12-17). Minting one needs xian's direct OK in my session.
- **Trailers (decisions.log 12-16, two lines):** a guard path alone needs `Custody-Read:` only. `Arch-Review:` is added when the change also touches a migration or Arch was asked to review it. If the check can't tell, require Custody-Read and log Arch-Review (Arch 01MA0JYNXX; relayed to Pard, mediajunkie a827721267). HOST sets the blocking rule before 12-30. HOST-authored guard change: passes on Arch-Review plus an author marker (HOST 01MA2CVQ6R, Arch 01MA2CWWS2; decisions.log 12-17). Relayed to Pard (fddca306cd), marker `Custody-Author: host` agreed and coded (Pard 48d9a4d). HOST told (01MA2DRAZT): the binder change 98880c349f lands with it beside Arch-Review.
- **Evaluators (HOST 01MA2YR2TM):** three questions on Your hand (beta account and which invite; among the 12-07 six; what team adoption means). Names are in designinproduct only. Relay the answers to HOST.
- **xian, 12-14 late:** "let's try to run through those waiting items tomorrow, I'll address as many as I can, if we can go over them one at a time." He did not check in with Exec on 12-15 (word came via Comms only: 2675 fix quietly, talks page go). Still in force. When he checks in: walk the rollup's waiting cards ONE AT A TIME (2675 disclosure and line 8; client name 1 and 2; 2473 Alpha home; 2577 settings then token; Web's line; tag ruleset; JWT check; counts run; OpenAI sitting; 2533 VPN run). Re-verify each card against its source before raising it.
- **Ship 073 DONE (12-15), distributed.** Ship 074 kickoff is the next Ship step (`ship-kickoff.sh --if-due` each fire).
- **Talks page (website 58):** xian's yes on seven, Nat Geo left out; Comms to Web 01M9XBXJTT (acked read). Web builds; CXO words. Off the rollup at v1542. xian's GO to publish (Comms 01M9XCZHS3, acked read); Web's push to website main was refused by its permission check: it needs xian to say to Web directly "Web may merge the talks page branch to website main." (card on v1546; Web 01M9XDA6T8, my reply 01M9XDVEAD). LIVE 12-15 (8782505..3fc7e82); served checks pass (Comms 01M9XE3DAQ, CXO 01M9XEKE1Q, Web 01M9XF2Z70; no real screen reader). Separator aria-hidden fix (web/talks-separators 36d33a6, CXO yes) waits on xian's direct "Web may merge the talks separator branch to website main." (card v1548; Web 01M9XFQPMM).
- **12-15 beta (informed only):** 2681 served on 70e8c2235d (Web 01M9X3Y4XP), CXO pass 01M9X400MX, closed. 2684 eight phrases served, none conversational (Web 01M9X4SBFB); 2684 still open (Lead/Arch).
- **Yesterday (on rollup v1540):** beta promoted 19:45 to 12eb85a697 (2639 Connect buttons, 2580 moved code, 2597, 2529, 2679, 2627; no migration; Arch validated 01M9VX1EEC). Web 01M9VXA676 and CXO 01M9VXQHTV: 2639 passes on what was seen, 2580 met; 2681 filed (milestones reply names an unmentioned repo, low, owner:lead). Earlier: 12:07 promotion (2660, 2677, both closed); 2335 closed by PPM.
- **v3 file inbox: EMPTY (12-15 14:01 fire).** All kept-back memos read and filed: batches 6-10 (78 memos) 803510ae2, 4257dbbb7, 612621148, 28de35079, 13b6a779b. All Oct-Nov, all superseded; nothing re-opened (HOST 10-30 rule-8 note is covered by xian 12-10/12-12/12-13 no-history-rewrite rulings).
- **2533 VPN run:** xian's card item 1, no time set; Docs keeps the VM (01M9VT8Q16).
- **Served 12-14:** 07:17 promotion (2651 rounding, 2674 hint; 9c4d0da3ac); 08:36 promotion (2675 fix; f0563860c5). 2675 closed: served on Web's 8 turns (CXO, HOST). Follow-up 2677 (three wording gaps, owner:lead). 2523 closed by me (no recurrence; 2676 filed by Lead).
- **xian's word cards:** (1) 2675: FIX QUIETLY (xian 12-15 via Comms 01M9XBYKFE). 2439 nine lines CHOSEN (12-13), lines 8 and 9 worded by xian 12-15 (Comms 01M9XD0MWV); the entry wording is OPEN: card v1560 asks "the nine lines are the entry" or "I'll write it" (Comms 01MA172MB8). Web has the page on branch web/what-changed-2439 9a3097c; one sentence covers both merges (Web 01MA174CXB); left: placement (Web, CXO), Comms fact-check rows 1 and 4, rule row 3 (PPM 01M9XD5BH3). Beta-first was ALREADY decided 12-13 (scaffold line 21); card removed v1546. Rows 1+4 ticked (Comms). Lead builds the Settings footer link after Web's /what-changed/ page has its first entry. Exec takes the via-Exec step in the row 3 rule (01M9XD6R9P). (2) Client name: "1 yes/no, 2 yes/no" (1 = HOST adds to the private check, false-stop count first; 2 = replace in 205 current files, HOST prefers non-log docs only). (3) 2473 "Alpha is home, yes or no" (then label to Lead).
- **xian's hand:** 2577 settings, then token after HOST's go; Web's line (`ials.txt`, 30 not 31); tag ruleset then PZ preps v0.9.0.1; JWT first-six check; counts run (to HOST); OpenAI sitting (ready).
- **Whenever walk done 12-14:** 15 to 8 folded. Kept: admin screenshot (CXO), compose sitting (Web), 2600 repo (by 12-25), board fields, Slack review 1514, beta GitHub reconnect, staging GitHub app cleanup, 2468 sitting is on top. Next walk Mon 12-21; a card folded both Mondays goes to xian as keep-or-drop.
- **Unanswered from xian:** the fly question (HOST could propose); 2136 non-admin seat identity (xian and PPM to place).

## Whenever fold: no graveyard (xian 12-13 evening)
xian, 12-13: "let's just make sure whenever doesn't become a graveyard." The rollup's Your hand keeps this week's cards on top, and the rest sit folded under "Whenever you like". **Every Monday START, walk each folded card:** do it (it moves up with a reason), drop it (ask the owning seat whether it still matters, and remove it if not), or hand it to a seat (if a rule no longer requires xian). A card folded for two Mondays running goes to xian as a one-line keep-or-drop. First walk: Mon 12-14 START. **Added 12-17:** a folded card that a seat is waiting on, or that has a date, never stays folded. Move it up at once. Two misses in one day: the scope line sat under To discuss, and the board field sat folded.

## xian's hand items
- This week's five are under Resume here. Folded on the rollup: 2468 sitting with PZ, 2267 email sign-in, MCP app deploy, optional 2622 purge --write, vendor facts (2063, before 12-17), board fields, 2600 repo.

## Waiting on xian's word (walk when the hand items clear)
- posture paper; board fields; phone login; Medium skim (Docs suggests dropping it); P3 sooner? (projects plan; nothing required).

## Waiting on the team
- CXO and Web unacked backlogs: CIO's mail4 archive under HOST's conditions; CXO may use my filter (01M9M1J9XE).
- Arch reads Lead's 1576 pin change (an assertion change).
- 2655 held on its branch until after Sunday's promotion (Lead).

## Last on the topic list (xian 12-12)
- Which seats mostly react to mail and what backlog each could pick up; PZ's next MCP and plugin steps. Bring a per-seat read: last real work, open standing items, next steps.

## Settled 12-12 (decisions.log; don't re-ask)
- Sign-in never reveals whether an account exists. Nine answers: no history rewrite; Terms provider A; T25 yes; undo for to-dos; 2577 yes; 2608 (a)+(b) as a trial; 2625 kept privately, deleted from main; CIO's proposal good, sprint 4 stretch process goal, CIO owns.
- 2532 cadence yes with subdot releases; third digit for meaningful epic completions. Downloads read dropped. Web's allow removed, nothing added. The DigitalOcean droplet is gone (xian's only droplet is his personal blog). SENTRY_DSN not set in Vercel. 2651 "Yes it can go out tomorrow."
- Item 10 live (hooksPath to piper-guards, Pard's ff job). Q8 PASS (key removed and revoked). Promotions 37 to 42 served. 2582 health counts on beta (0 mismatches at 18:01).

## Settled 12-11 (decisions.log; don't re-ask)
- Ship 073: 5 of 5 met (CXO's goal-5 line); "Doors Open"; week goals = a subset of the sprint's goals plus an optional process goal.
- Projects sketch narration dropped as a blocker (misunderstanding); PPM proceeds; goal 4 met on its commitment (P1 2628, P2 2629, P3 2630; order P3, P1 after D4, P2). The reminder is retired.
- Recurring patterns get root causes and checks wired into the workflow, never rules in heads (memory feedback_recurring_patterns_get_root_causes_and_workflow_checks). Item 10 yes.
- The Family Resemblance: "a legal-tech company" (served). No hero image in the Ship.
- 2621 backfill done on beta (all 0 not encrypted); the /privacy line and the guide updated. Backups "up to about five days" stands (5 snapshots, oldest 4 days); the five-day set is live on the website pages; the account page is Lead's to match.
- Klatch hold lifted 14:04 (Janus); old Klatch commit ids map through Janus.

## Settled 12-10 (don't re-ask)
- Learning gates Production; no sprint reorder. Board = current-iteration kanban via clean metadata + owners moving Status. Company-name: only The Family Resemblance obfuscated; other mentions innocent. Customer feedback: federate + native (epic after documents). Q4 option A (2603).

## Settled 12-09 (don't re-ask)
- Sprint 3: all five goals met. Mobile is a Production goal (2591); admin pages desktop-only, degrading gracefully. 2590 tag in sprint 4. Company names: both, "a legal-tech project" and "a government digital-services firm". S2: pace it in stages. Kudos to the team on the outside review.

## Settled 12-08 (don't re-ask)
- Ship 072 is published and on LinkedIn (distributed). 2573 is closed, xian's check passed. Alpha gate password: not reused, closed. Client company name: abstract it. Uninstall the old plugin: yes. "There should be no alpha anymore" (direction; details to discuss). Prioritize the review's Majors we agree with.

## Settled 12-07 (decisions.log; don't re-ask)
- 2547 spending-limit plan approved (10:20). llms.txt v2 yes. Sprint 4 approved. Buttondown free plan: every sign-up counts as waitlist; newsletter goes to everyone until people ask not to. Writing place: workflow first, WYSIWYG after a round-trip test. Migrations: "I'm fine with database approvals" (my reading logged: 2573, the documents pass, D4 once built and reviewed; Lead tells Exec before each). CIO's two mail4 suggestions: go (13:47).
- 2572 on beta, grouped (xian's read: 6 counted, 2 seat, 17 test; no Admin group). 2547 on beta with its escaped-refusal fix; CXO passed.
- Fleet deny: 24 of 24 present; CIO verified four refusals. Snapshots: daily, 5-day retention, both apps.
- Beta sends done 12-07: waitlist empty; names are in HOST's private memos (designinproduct), never here.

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
