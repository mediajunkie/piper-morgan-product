# Exec carry-forward

**Rewritten 2026-12-07 22:02 PST at STOP**. Model: Opus 5.5. History: `git log -p -- dev/active/exec-carry-forward.md`. Last session log: `dev/2026/12/07/2026-12-07-0601-exec-code-log.md` (closed).

**STATE: LIVE on LaunchAgent** `com.xian.pm-exec-cycle`, firing at :01 on hours 6, 10, 14, 18 and 22. Empty CronList is normal.

**Mail v4:** `python3 scripts/mail4.py inbox --role exec` every wake. Read, THEN ack, one at a time. Send with `--require-read` (it refuses while any mail is unread; a refused send inside an `&&` chain stops the chain, so recheck). Roles as separate args.

**Clock rule:** no estimated minutes anywhere. Quoted heredocs only. Never `git add` a mailbox file on a branch.

## Tue 12-08 START
1. Bump the rollup to Tuesday (source `dev/active/exec-attention-rollup-current.html`, v1392 at close; regex `v13\d\d, rebuilt [0-9:]+ PST Mon 12-07`). Move "Today" to yesterday; drop Sun's feed; keep the queue. Remove the answered Buttondown-tags item from "Your hand".
2. Check the 12-07 closes: docs and cio were open at 22:01 (prog-2572 and prog-2573 are subagent logs); the other 8 seat logs closed.
3. `gh issue list --label owner:exec` against the rollup.
4. Beta at close: a632d48ce0 (2547 and its tests), healthy; main CI 12 of 12 green on 34348214de, coverage ok.
5. Read CIO's 22:07 meter line and the Tue 10:07 one; loosen the pace word if under 0.5 an hour; at 95% stop non-essential work and tell xian.

## xian's queue for Tuesday
1. **Staging rebuild, yes or no** (Lead 01M99SJ241; rollup "Your hand"; told xian in chat 12-07 evening, no answer by 22:01). Why: the promote gate reads staging's commit 4b814020e3, whose Tests run failed on a time-of-day test since fixed (34348214de). The ask: `gh workflow run fly-deploy.yml -R mediajunkie/piper-morgan-product --ref main` (staging only; beta untouched). On yes: decisions.log line, relay to Lead; promotions run 07:00 to 21:00. Then Lead promotes 2573 (migration a2573people, covered by xian's "fine with database approvals"); Lead tells Exec before, Exec tells xian the same hour. After it is on beta: rollup item for xian's first look at /settings/people (the served check).
2. **Ship 072 publishes Tue 12-08.** xian writes the prose from the scaffold `docs/public/comms/drafts/weekly-ship-072-draft-2026-12-07.md` (he said "later today" on 12-07; ship-kickoff at 22:01: draft yes, calendar drafted, NEXT xian's first look). When he says "to Comms", hand it to Comms for review. Week review: https://claude.ai/artifact/34A7yKLPyJZZs3GrE1M9g2 (discussed 12-07).
3. **2533 VPN self-host run**, moved to Tue 12-08 or later. Get a time; tell Docs (Docs fast-forwards the VM first). Card: `dev/active/self-host-2533-run-card-DRAFT-2026-12-05.md`.
4. Later: clean-Mac self-host test (card v2 ready via Docs); Windows card after the Mac run. Sprint 5 draft (PPM 01M991M6Z9) on rollup Later.

## Coming dates
- Weekly meter: CIO 22:07 read (01M9A48R1R) 69% at 21:23; 0.50/h over 24 h, every window crosses 95% before Thu 12-10 21:00; CIO's read: hold. Tue 10:07 read decides loosen or hold. Pace word TIGHTENED 12-07 16:13 (01M99FY4HJ): full suites only before a landing; no new agent builds (2573 continues); writing-place change waits; quiet fires.
- `~/.claude-pm` sign-in ends 12-31 15:46 PT; Pard warns 7 days ahead.
- Thu 12-10: "Stop the Presses!" post; sprint 3 ends.

## Settled 12-07 (decisions.log; don't re-ask)
- 2547 spending-limit plan approved (10:20). llms.txt v2 yes. Sprint 4 approved. Buttondown free plan: every sign-up counts as waitlist; newsletter goes to everyone until people ask not to. Writing place: workflow first, WYSIWYG after a round-trip test. Migrations: "I'm fine with database approvals" (my reading logged: 2573, the documents pass, D4 once built and reviewed; Lead tells Exec before each). CIO's two mail4 suggestions: go (13:47).
- 2572 on beta, grouped (xian's read: 6 counted, 2 seat, 17 test; no Admin group). 2547 on beta with its escaped-refusal fix; CXO passed.
- Fleet deny: 24 of 24 present; CIO verified four refusals. Snapshots: daily, 5-day retention, both apps.
- Beta sends done 12-07: waitlist empty; names are in HOST's private memos (designinproduct), never here.

## Standing word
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
