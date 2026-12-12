# Exec carry-forward

**Rewritten 2026-12-10 22:02 PST at STOP**. Model: Opus 5.5. History: `git log -p -- dev/active/exec-carry-forward.md`. Last session log: `dev/2026/12/10/2026-12-10-0602-exec-code-log.md` (closed).

**STATE: LIVE on LaunchAgent** `com.xian.pm-exec-cycle`, firing at :01 on hours 6, 10, 14, 18 and 22. Empty CronList is normal.

**Mail v4:** `python3 scripts/mail4.py inbox --role exec` every wake. Read, THEN ack, one at a time. Send with `--require-read` (it refuses while any mail is unread; a refused send inside an `&&` chain stops the chain, so recheck). Roles as separate args.

**Clock rule:** no estimated minutes anywhere. Quoted heredocs only. Never `git add` a mailbox file on a branch.

## Fri 12-11 START (sprint 4 day 1; Ship 073 week)
1. Bump the rollup to Friday (v1427 at close; regex `v(\d+), rebuilt [0-9:]+ PST Thu 12-10`, int+1; title "Friday 11 December"; Thu's feed to Yesterday, drop Wed's). Swap the "Sprint 3 progress" card for a sprint 4 card: sprint 4 runs 12-11 to 12-24, and its ratified goals are in docs/internal/planning/sprint-4-goals-read-2026-12-10.md.
2. **Ship 073 kickoff:** `scripts/ship-kickoff.sh --if-due` sends it at the first Friday fire (window Fri 12-04 to Thu 12-10). Then the workstream reviews, the week review synthesis (layout per feedback_ship_week_review_layout_goals_first), and the scaffold.
3. Closes at 22:01: docs, exec, cio and one lead log (0646) were open. The other seats closed.
5. **Mail before START (read and acked):** Docs' 2063 legal packet draft 1 (01M9JH1S8Z, to PPM, cc Exec), docs/internal/product/legal-review-packet-2063-DRAFT-2026-12-11.md. PPM owns the routing. Exec's part: ask (d), the vendor-dashboard rows, goes to xian when PPM says; findings 1 to 3 change live /privacy and Terms sentences, so watch for PPM's call. Log this at START.
6. **PPM's 04:30 answer (01M9JH9VXW, acked):** /privacy findings 1 and 2 get fixed now (Comms words, CXO reads, Web lands); finding 3 is a Terms change (T1 to T9), so Comms drafts it and it goes to xian as one Terms card (provider names, the date line, T43's trash line; the 10-24 rule on OpenAI holds). Analytics-before-consent: HOST reads, then xian. Docs routes the second readers itself. 2619 filed (settings and repos on delete). **DONE 04:52 (rollup v1429): Terms card (Comms 01M9JJ8MCZ, A or B) and the six vendor facts (Docs 01M9JHXYCH) are on the rollup. 05:05 (v1430): Terms card rebuilt as four answers (providers A/B with the OpenAI-keyed seat account; trash, asks-before-deleting, encryption as one yes; encrypted backups keep or drop; which undo). Mails 05:03 batch all read and acked (CXO, PPM x4, Arch, Comms x2, HOST, Web). Arch: standups are stored plain (2621, Lead's second pull-in). Waiting: HOST's analytics-before-consent read. 05:16: Arch ruled 2622 (purge at delete, one transaction; existing DELETED rows get a one-off purge, count first, HOST reads, xian's hand runs it on beta: card it when built). Ship 073: kickoff already sent (dry-run says so); reviews 7 of 9 at 05:16 (cio, ppm, host, pa, comms, arch, web in; cxo and lead missing, nudge after Saturday midday). All ten reviews in by 05:30 (Lead plus correction). Synthesis written (fork, full omnibus read on second pass) and published https://claude.ai/artifact/7BQx3Rf3vVKec2ThH4y1oa, card on rollup, Janus told. Next: discussion with xian, then the discussed marker, then the draft. Open from it: the goal 5 words disagreement (PPM done vs CXO not started) to ask CXO before the draft. Original plan, kept for reference:** put a "Vendor dashboards, five checks" card on the Friday rollup, from packet rows PW27, PW20/21, PW33, PW20 Sentry and PA46: (1) GA4 data retention, 2 or 14 months (the page says 2 years, STALE); (2) does a sent Buttondown issue carry the unsubscribe footer, and do invitations go through Buttondown; (3) are DPAs accepted in Buttondown, Vercel and Google; (4) is a Sentry address set in the website's Vercel env (yes or no only); (5) the Google OAuth app's verification state in the Cloud console. Add the Terms card and the analytics choice when Comms' draft and HOST's read land. Don't wait for 12-17.
4. Beta 9768a7c1de, main CI 13 of 13 green. The meter resets at 21:00 Thu, and CIO's 22:07 read sets the new week's baseline. 2578 is first after the reset, then 2577.

## Waiting on xian (all on the rollup)
- **2625 mobile prototype** (PPM 01M9KAR1WV): delete folder (1), lock file only (2), keep (3). Carded v1445. On his word: tell PPM, Arch, Lead.
- **2608 cheaper-wakes trial** (CIO 01M9K8HZTR, with HOST): carded under Your word, v1442. Answers: (a) yes / (a) and (b) yes / no. On his word: tell CIO, HOST, Arch, Pard (who runs restarts); decisions.log.
- **2577 rollback job (deploy path, needs xian's yes through Exec):** card it after HOST's and Arch's reads of the diff and the dry-run. Arch 01M9K5YX6A: the first build refuses any rollback across a migration (an additive one is a hand step: Arch reads, xian decides); targets are served-before images only; ops/forward-only.txt lists points (2621 at e671f71b4f). HOST 01M9K67JYC ruled fork 2 (A): no new credential; before a migration rollback xian takes a snapshot right then and the served note carries his own `fly volumes snapshots list` line with its created-at time. The card must say a snapshot is a restore point, not a rollback, and that a rollback changes the image only, never secrets or data. Arch passed f028e0862c at 11:08 (01M9K83SCN: release-history rule a; three security shas in forward-only; a real rollback needs xian's word each time). CARDED under Your word, v1440. On xian's yes: tell Lead, HOST, Arch; decisions.log line.
- **Klatch hold (Janus 10:57):** seats told to hold mail and pushes to Design-in-Product/klatch (01M9K7ZNHT). All-clear sent 14:17 (01M9KJXYX7) after Janus's 14:04 memo. Closed. Klatch commit IDs from before 12-11 no longer resolve; Janus maps them on request.
- **2603 hook install:** carded on the rollup (Pard's four lines; installs 2603 and 2624, CIO 01M9K8MWQ4); xian says done, then tell Pard (cmp), CIO and HOST.
- **Next MCP deploy (xian's hand):** card it when PZ says it is due. 2614 landed 13:33 (0264d870ee, Lead 01M9KGCPVN): the deploy now also carries it (a failed read shows as failed, not as an empty list), and PZ reads `what_piper_knows_about_me` after it is served. Lead: nothing urgent. PZ pre-read 13:38 (01M9KGNBAH): clear, carded 13:49. On xian's "done": tell PZ (reads /health, the guard line, what_piper_knows_about_me, flyctl time) and Lead. The card says: it carries 2504's guard (first run, quote the step), and the image is about 2 GB smaller (2578, Lead 01M9JYKATE); nothing a person sees changes. It must follow any beta promotion that runs a migration, since the guard refuses otherwise (2621 had none).
- **2600 repo** (after STOP, 22:20): CIO's plan on main (mailboxes-private-move-plan-2026-12.md); xian creates private `piper-morgan-mailboxes` with HOST's conditions (HOST 22:12 mail; same collaborators as piper-morgan-mail, files only, App contents write only); Arch step 6 done (no runtime reader). Card on rollup.
- CIO 22:07: last week closed 92%, reset on time; new week even pace 0.57/h.
- **1.0 scope line** (PPM): https://github.com/mediajunkie/piper-morgan-product/blob/main/docs/internal/planning/one-point-oh-scope-line-proposal-2026-12-10.md. Three questions: the nine and the out-list, the public beta in or out (HOST's custody input 01M9GT9K22), and a sprint 5 triage.
- **Judgment-call posture paper:** https://github.com/mediajunkie/piper-morgan-product/blob/main/docs/internal/product/judgment-call-posture-2026-12.md. Two questions: which lines to keep, and the order V1 then V2 then V4. All five contributors have read it whole (Arch corrected his read, 19:05).
- **Learning deep dive** is done: docs/internal/architecture/learning-history-and-canonical-store-2026-12.md. The canonical store is ruled. Learning gates the Production milestone (decisions.log 12-10). The build needs a migration word later.
- **Board fields:** rename Sprint to Epic, and add an Iteration "Sprint" (PPM's steps on the rollup). PPM fills the field when told. Board Status meanings note: docs/internal/operations/board-status-meanings.md.
- **Optional:** HOST's three counts on beta; the JWT six-character compare; the admin Settings look; a phone check of /login (CXO already passed it on Web's measurements); a fresh sign-in check.
- **Projects sketch reminder** (goal 4; "help me remember to make time for this").
- **Medium and LinkedIn copies of The Family Resemblance:** his hand, if he wants the label there too. Comms offered "a legal-tech company" as wording.

## Done 12-10
- Sprint 4 ratified, all ten (decisions.log). Epic R is 2613, plus 2604 to 2612. The 2063 legal packet is due 12-17 (Docs).
- The second security fix is served and HOST passed it; the decisions.log line reads "no known use, count open".
- Stop the Presses! is live and crossposted. Publishing always goes ASAP under any pace word (decisions.log). The 12-10 stop was lifted.
- S2: the old mail moves out in sprint 5 (2600, CIO), with no history rewrite (decisions.log).
- Web fixed 151 posts that had been cut at their first section. The Family Resemblance label is live.
- 2590 phone viewport served and passed by CXO. The touch-size work is filed separately under 2591.
- Roster guard fixed (new matches only, an 8-word window).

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
- Remind xian to make time for the projects sketch narration (sprint 4 goal 4, his words 12-10: "help me remember to make time for this"). Raise it on the rollup and at a quiet moment each week until done.
- Promote gate: "Yes, changes that only make the check stricter can go ahead with Arch's approval, although I should still be informed." I tell him the same hour.
- Tell-one-agent (11-23): he tells the agent he's working with; it propagates.
- xian is working with Janus and relays answers from there; keep the rollup current.

## Rules I keep
- Timestamps only from `TZ=America/Los_Angeles date`. No seat runs `fly`; a live read of beta's database or Fly is xian's hand. A refusal is final. Keychain off-limits without his permission. Never direct a seat to read its `.env`.
- Outside people's names and addresses: never in this repo, logs, mail v4 or the rollup; private designinproduct memo plus a name-free pointer. In conversation with xian, name the person.
- Pages and steps for xian link every file; check a source holds what a step needs before naming it.
- Before re-asking xian anything, grep decisions.log.
- At STOP: rewrite this file, list the other seats' closes, end the log with `<!-- DAY-CLOSED: YYYY-MM-DD -->` as its last line.

## Still-open context
- 2506 stopgap, ONLY on xian's yes to "a beta account is on OpenAI" (Lead 01M90NZTYS).
- 2468 served line needs a never-connected seat connector: xian, not urgent.
- 2303 archive/restore/delete_project flip word: card when Lead reports Arch's conditions met.
- PZ wants one fresh beta account (01M93N66FE, HOST yes): xian mints one extra code at his next mint sitting.
- Buttondown newsletter consent (HOST 01M991JKMM): people added by hand need a one-line opt-in before any newsletter. Raise when a newsletter is planned.
- HOST's beta memory read before D3a (01M9929QE6), xian's hand: `fly ssh console -a piper-morgan -C "grep -E 'MemTotal|MemAvailable' /proc/meminfo"`; bar 300 MB. Card it when D3a nears.
- CIO asked on claims-ahead-of-count (01M993T01R); answer goes to xian when it lands.
- Owed row key 1715-review (Filed: 2026-10-31): issue closed; walk only if xian wants it.

- **2267 email sign-in served check (xian's hand, carded):** Web is blocked (01M9KGVRY8). On xian's result: relay each step's page text to Web, PPM and Lead.
- **2611 row 1, seat permissions inventory (xian's word, carded):** CIO's read was refused by auto mode (01M9KS9S06). I recommended "I'll run it" and asked CIO for a one-paste masked listing script, with one HOST read (01M9KSDY51). HOST passed the script at 16:36 (01M9KTVQEE), and the paste line is carded under Your hand. On xian's output, write it only to a designinproduct docs/mail -private- note, leave a name-free pointer here, and tell HOST and CIO the note's path. HOST writes the per-seat summary for the issue. If an unmasked string shows, send nothing on.
- **Fly snapshot read for 2622's backup line (xian's hand, carded):** HOST 01M9KSFA0M (detail 01M9KSF75Y). On xian's count and oldest/newest dates, relay them to HOST (cc CIO).
- **2582 beta log read (xian's hand, Sat 12-12, two reads):** count of `db_engine_loop_mismatch` lines plus the `caller` values only (Lead 01M9KVQH1K, Arch 01M9KVZ57V). Arch changed the gate (01M9KWM1KE): two reads on 12-12, the first after 09:00 and the second at least 8 hours later. It passes on 0 mismatches over spans that include real signed-in use (Exec or HOST confirms the use). HOST's command (01M9KW82MZ) is carded. Relay the outputs, as printed, to HOST and Lead (cc Arch), together with whether the spans held signed-in use.
- **2622 one-off purge (xian's hand, carded):** Lead 01M9KY5VSD. Step 1 count: relay to HOST, who answers go or hold (HOST's condition 01M9KRSPKR). Only on HOST's go is xian's `--write` run; relay its output to HOST and Lead. Both `after.conversations.deleted` and `after.ethics_audit_log.scrubbed_rows_still_holding_text` must be 0. The counts command's `feedback.conversation_context_not_empty` must be 0; if not, PPM places a plan line. The next promotion is 1516 plus 2618 together; 2618 needs xian's phone check, so card that when Lead says it's served.
- **xian 12-11 evening review (01M9M0W3XF relayed):** Ship 073 discussed, theme Doors Open, beat outline being drafted by a fork. Open: PZ's exact code-delivery step and 2468 pastes (put on the card, replacing the placeholders); Docs' one-line Medium ask (card it); PPM confirms nothing rests on the projects sketch; the Family Resemblance pick goes to Comms. Next in the walk-through: the terminal sitting, then the decisions (2577, 2608, 2625, Terms).
- **Sat 12-12 morning (xian):** PZ's code (masked form, then tell PZ and HOST) and the 2468 sitting (listed counts, relay to PZ and HOST); both are carded from PZ's 01M9M12B0K. Docs' Medium skim: Docs recommends dropping it (01M9M11QDJ); I offered xian that default. CIO's root-cause proposal is owed (01M9M1B26E); ask xian whether it becomes sprint 4's process goal.
- **CIO root-cause proposal (xian's word, carded):** 01M9M21PSZ, updated at f8a1af51af. Asks: the shape, item 10 (core.hooksPath to scripts/git-hooks; HOST's custody read first) and sprint 4's process goal. On his answers, tell CIO and HOST and add a decisions.log line. If item 10 is a yes, the 2603 hook card is replaced by that one paste.
- **2618 phone check (xian, carded):** on his yes or no per page, tell CXO and Lead.
- **Item 10 setup (xian's hand, upcoming):** Pard's launchd job (mediajunkie 314b04a) needs xian's two-line load after HOST reads the job; card it when HOST passes. The core.hooksPath paste and the recovery line come after steps 1 to 5.
- **Item 10 card (after HOST reads Pard's job and the undo line):** CIO's order (01M9M6C5N3): (1) xian loads Pard's launchd job (two lines, cp plist plus launchctl bootstrap); (2) wait for Pard's two-run check; (3) the switch: git -C /Users/xian/Development/piper-morgan-product config core.hooksPath /Users/xian/Development/piper-guards/scripts/git-hooks; (4) the check; (5) the undo line: git -C /Users/xian/Development/piper-morgan-product config --unset core.hooksPath. Card it only on HOST's two passes.
- **Item 10 carded (CIO 01M9M86Q7B, HOST 01M9M80QMT):** on xian's "loaded", tell CIO, HOST and Pard (Pard confirms two clean runs). Only then tell xian to paste the switch; then HOST checks. The commit-msg drift test is red on Amber until the switch (CIO's cio/hooks-route-aware, waiting on HOST's read).
- **Counts rerun after promotion 37 (carded):** relay to HOST; any uuid_not_a_current_user row goes to HOST the same turn.
