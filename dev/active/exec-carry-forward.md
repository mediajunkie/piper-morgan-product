# Exec carry-forward

**Rewritten 12-19 22:01 PST (STOP fire).** Model: Opus 5.5. Last log: `dev/2026/12/19/2026-12-19-0423-exec-code-log.md` (closed). Rollup v1621 (1797742864-2591). History: `git log -p -- dev/active/exec-carry-forward.md`.

**STATE: LIVE on LaunchAgent** `com.xian.pm-exec-cycle`, firing at :01 on hours 6, 10, 14, 18 and 22. Empty CronList is normal.

**Mail v4:** `python3 scripts/mail4.py inbox --role exec` every wake. Read, then ack, one id at a time, in place: never a loop, never read into a file. Since 12-12 mail4's `ack` refuses an id `read` never printed here (override `--unread-ok "why"`, logged). Send with `--require-read`; roles as separate args. A "cannot lock ref" fetch race reads NOT MEASURED: re-run. v3 memos (Janus, Pard) still land in `mailboxes/exec/inbox/`: read, then plain `mv` to `read/`.

**Clock rule:** no estimated minutes anywhere (stamp-check refuses a minute written with an x). Quoted heredocs only. Never `git add` or `git mv` a mailbox file.

## Resume here (xian paused 12-19 afternoon; "back later today or tomorrow")
- **Done with him 12-19 (decisions.log; don't re-ask):**
  - Vendor facts all in: GA 2 months for both settings, reset ON, /privacy live 15:44; Buttondown; DPAs (GA 2025-09-03, Vercel Pro is a condition, Buttondown); support@ is his alone, 14 days promised, 48 hours aimed.
  - Analytics goes OPT-IN with a GDPR and California banner, no clock. Branch `web/analytics-consent-opt-in` f8c885f; HOST's two gaps closed. Still open: Safari, Firefox, screen reader, then his push go.
  - Ship #074 discussed. Goals 2/6 met, 3 in progress, 1 not started. Theme "Root Causes". Scaffold at docs/public/comms/drafts/weekly-ship-074-draft-2026-12-19.md, which he writes; pub Tue 12-22; Comms fact-checks after.
  - Version meanings (0.9.1 = public beta before 1.0) fixed everywhere; CIO's lint in build with HOST's review.
  - 1.0 scope ruled: the nine and the out-list; 0.9.1 gate = epic R + HOST six + conditions 1 and 4; sprint 5 triage (moved, not closed).
  - Standing: early word to him when a goal heads for a miss.
  - Export: a real try this week.
  - Spend caps loosen (HOST proposes numbers, then his OK).
  - 2577: a real rollback when Q&A is clear (Lead sends the card after the 2582 read on 12-20).
- **Next with him, in order:**
  1. The 12-30 title (1 "It Works on My Prompt", 2 "Tested on the Boss", 3 keep "Measure the Prompt Your Users Get"). Relay to Comms with a decisions.log line.
  2. The counts sitting: about 23 lines, 20 to 30 minutes, needed by Tue 12-22 for 2159. The 2580 line is still needed (Lead 01MA8FH5X5).
  3. The OpenAI sitting: Terms finding 3 only (Lead 01MA8GR55K: seats already screen on OpenAI).
  4. 2267 sign-in check. 5. 2683 turn. 6. 2572 Usage page headline (Web isn't an admin).
  7. 2063: no counsel lined up (xian 12-17, via Janus); options on the rollup under Your word (PPM 01MAA3VE9B, HOST's conditions 01MAA45WSA). When he picks and sends, tell HOST the send day for the hole check. 8. HOST's spend numbers when they arrive.
  9. 2726 count (HOST writes the statement). Then the rest of Your hand.
- **Evening 12-19 (after he paused):**
  - Version lint on main (19984bb9d5); all three root-cause steps are done.
  - 2547's OpenAI key ask withdrawn (Lead 01MA8GR55K): seats already screen on OpenAI.
  - 2547 decline warning, then eased: a fallback was set before the next result (Arch 01MA8X3SVY, CXO and PPM yes); a cut-down OpenAI read about $1.30 fits $1.84. Lead reads to PPM Mon 12-21 evening.
  - New card: the Slack secrets look (`FLY_NO_UPDATE_CHECK=1 fly secrets list -a piper-morgan`, names only) for Lead 01MA8K4RZW.
  - Spend card: HOST 01MA8F8E4D still awaits his yes; the OpenAI line bound for the first time tonight.
  - Beta still 5d92eb1766; main 14/14 green at 22:01.
- **Waiting on the team:**
  - Lead: the 2580 yes/no; the Slack sender-only build; the decline on the Anthropic screen; the 2547 OpenAI-leg test (Arch routine read).
  - CIO: lint. HOST: spend numbers. PPM: scope into the milestone and plan.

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
- Memory index bytes (12-20): CIO owns it (01MABHNV8G). The generator change on `cio/memory-index-prefix` waits on Arch's review, with a HOST read. CIO brings the lasting choice (merge memories, or the per-type split) to Exec for xian when headroom falls under 1,500 B or by 2027-01-25, whichever comes first. If it hasn't arrived by 01-25, ask CIO.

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
