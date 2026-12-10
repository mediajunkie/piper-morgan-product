# Exec carry-forward

**Rewritten 2026-12-09 22:02 PST at STOP**. Model: Opus 5.5. History: `git log -p -- dev/active/exec-carry-forward.md`. Last session log: `dev/2026/12/09/2026-12-09-0602-exec-code-log.md` (closed).

**STATE: LIVE on LaunchAgent** `com.xian.pm-exec-cycle`, firing at :01 on hours 6, 10, 14, 18 and 22. Empty CronList is normal.

**Mail v4:** `python3 scripts/mail4.py inbox --role exec` every wake. Read, THEN ack, one at a time. Send with `--require-read` (it refuses while any mail is unread; a refused send inside an `&&` chain stops the chain, so recheck). Roles as separate args.

**Clock rule:** no estimated minutes anywhere. Quoted heredocs only. Never `git add` a mailbox file on a branch.

## Thu 12-10 START
1. Bump the rollup to Thursday (v1415 at close; regex `v(\d+), rebuilt [0-9:]+ PST Wed 12-09`, int+1; title "Thursday 10 December"; Wed's feed to Yesterday, drop Tue's). Sprint 3 ends today (day 14 of 14).
2. Closes at 22:01: docs, arch and cio were open; the other 7 seats closed.
3. Beta at close: 1af8c6f3a3. Main CI: 13 of 13 green.
4. QUIET THURSDAY (after STOP, 22:19, from CIO 22:07: 85%, today's pace reaches ~93.6% at the reset): finish units in hand (the second fix's 07:00 promotion counts), no new builds, 2577 and 2578 both at the Thu 21:00 reset, full suites only before a landing (Exec 01M9F9QDD8). CIO reads at Thu 10:07; over 95% means stop.

## Thursday with xian
- Medium crosspost of "Stop the Presses!" owed by xian (Docs); live https://pipermorgan.ai/blog/stop-the-presses/.
- 10:19 stop, LIFTED after noon by xian (01M9GSERHS; decisions.log). Publishing always goes ASAP under any pace word. xian may want to refine the stop rule with Exec: raise it at a calm moment.
- Learning gates Production (xian 12-10, decisions.log); Arch+Docs history deep dive first (01M9GJZ49C). Board = current-iteration kanban; PPM after xian adds the Iteration field.
- Tessera may be working on the globe project on Amber (xian 12-10): a likely source of the disk drop.
- Amber disk (Docs 01M9FTRXF2, 03:17): 48 GB free, falling about 14 GB a day (a clip render tonight). The piper-clean VM (9.4 GB) is held for 2533; Pard has the 5.8 GB lima cache. If 2533 has no time this week, tell Docs to delete the VM. Watch the free space: at that rate it's about 3 days.
- **Sprint 4 walk-through.** PPM's read: https://github.com/mediajunkie/piper-morgan-product/blob/main/docs/internal/planning/sprint-4-goals-read-2026-12-10.md (PPM re-reads it in the morning; Lead and Arch correct capacity by 09:30). It carries the non-Major items table (01M9EVA9CN), the ten lapses (01M9ES4ZJ3: epic R "Ready for outside users" is the biggest), the board question (an Iteration field for two-week sprints, which xian would add in the GitHub UI), and Q4 (CIO and Arch measured 2.0% red; they recommend A plus migrations from a green branch).
- **The second security fix** (details private, in mail) promotes from 07:00 (Lead 01M9F4MKKQ). Then HOST's served read and a decisions.log line. xian's optional row count (the steps are in chat, never in a public file).
- **Company name, published posts:** does the ruling cover them? Comms 01M9F6AJ7H. HOST says yes, with two caveats: edits don't unpublish, and was consent ever given (01M9F6NM4S). 8 website files carry either name. Asked xian in chat at 21:39; no answer yet.
- **S2 archive:** my report to Janus (designinproduct 688e3d1401): move old mail out in sprint 5, keep dev/ public with the guard, hold the history rewrite. xian answers via Janus. The old dump row is xian's own test account: change that password anywhere real he reused it (designinproduct 600cd57b6b).
- **Row 8 push paths:** proposal sent (95e57fc7d7); review-rule words sent (1e1356c151). Janus puts all three repos to xian as one yes or no.
- **Still on his rollup:** the JWT six-character compare; an optional fresh sign-in check; the compose page's first look; the discussion items (Spec's four, alpha's issuer move, the 12-19 pick, hide-chat); the whenever steps; 2533 VPN.

## Outside review (private: designinproduct docs/mail)
- Majors: S1 served. Closed: 2576, 2579 and 2581. 2580 is open for extraction (Arch's plan on main). The narrow upgrade is served. 2582's plan is on main. Held: 2577 and 2578.
- Non-Majors: placed in PPM's sprint 4 table. Item 5 (hide unready nav) is in the second fix. user-guide.md retires to a pointer (CXO passed the words). Arch's A8 and A7 are in sprint 4.
- Done today: company-name change (both parts, HOST verified). 2599 roster check landed with HOST's hash file. Mobile epic 2591 (CXO bar; admin pages degrade gracefully; the 2590 tag ships in sprint 4). The site-children step in lint.yml passed HOST and Arch.

## Coming dates
- Pace word LIFTED 12-09 16:11, then TIGHTENED again 22:19 for Thursday (01M9F9QDD8).
- Thu 12-10: "Stop the Presses!" post; sprint 3 ends; the meter resets at 21:00. Sprint 4 starts Fri 12-11.
- `~/.claude-pm` sign-in ends 12-31 15:46 PT; Pard warns 7 days ahead.
- **Own rule from 12-09:** write the log line only after a send confirms, never in the same command as the send. Open findings and history items never go in a public file before they're served.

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
