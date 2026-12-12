# Exec carry-forward

**Rewritten 2026-12-11 22:02 PST at STOP**. Model: Opus 5.5. History: `git log -p -- dev/active/exec-carry-forward.md`. Last session log: `dev/2026/12/11/2026-12-11-0602-exec-code-log.md` (closed).

**STATE: LIVE on LaunchAgent** `com.xian.pm-exec-cycle`, firing at :01 on hours 6, 10, 14, 18 and 22. Empty CronList is normal.

**Mail v4:** `python3 scripts/mail4.py inbox --role exec` every wake. Read, THEN ack, **only the ids I read** (never a loop over the live inbox: 12-11 20:37 slip). Send with `--require-read`; roles as separate args. A "cannot lock ref" fetch race reads NOT MEASURED: re-run.

**Clock rule:** no estimated minutes anywhere. Quoted heredocs only. Never `git add` or `git mv` a mailbox file on a branch (plain `mv` plus `scripts/mail-send.sh`).

## Sat 12-12 START
1. DONE 06:01. (Bump the rollup with `scripts/exec-rollup-bump.py`, `--new-day` at the first rebuild of a day; never type the stamp.) title "Saturday 12 December"; Friday's feed to Yesterday, drop Thursday's).
2. Closes at 22:01: docs and cio were open; the other nine seats closed.
3. Ship 073: discussed 12-11, theme "Doors Open". Outline at docs/public/comms/drafts/weekly-ship-073-draft-2026-12-11.md (calendar drafted). NEXT: xian writes the prose after the weekend post, then his first look gates the Comms handoff; publishes Tue 12-15. No hero image (Step 4c retired v1.16).
4. Promotion 37 is from 07:00 (Lead): 2580 step 1, 2632 (security; keep everything plain until served, HOST trimmed the issue) and 2631. Main is 14/14 green at STOP (the 2632 pin fix at 53ce76228e). After it is served: the counts rerun (carded), then Web's 2632 served check and 2631 keyboard walk.
5. Sync-pm-local failed at STOP (fast-forward refused, left untouched). Re-run at START; if it fails again, say so to xian; never touch PM's checkout.

## Saturday's hand items for xian (all carded)
- **Item 10: DONE 12-12.** Job loaded 09:30, runs clean, switch 10:38, HOST step 6 passed 10:43. CIO step 7 due 12-13. Card retired; undo line in the feed.
- **2582 log reads:** two runs of HOST's command, the first after 09:00 and the second at least 8 hours later; relay to HOST and Lead (cc Arch), with whether the spans held signed-in use.
- **PZ's code, then the 2468 sitting (Sat morning, after the blog post):** masked code back, then tell PZ and HOST; the listed counts for the allowlist add and remove, relayed to PZ and HOST.
- **2611 rerun on Amber** (the first ran on faoilean, 0 of 13): the output goes only to a private designinproduct note; tell HOST and CIO the path; HOST writes the per-seat summary.
- **Optional 2622 purge --write** (HOST go; the count was all 0): relay to HOST; then Web lands the /privacy safety-check line on HOST's read.
- **Counts rerun after promotion 37:** relay to HOST; any uuid_not_a_current_user row goes to HOST the same turn.
- **2618 phone check** (three pages); **2267 email sign-in check**; **MCP app deploy** (PZ cleared; PZ reads after).

## Waiting on xian's word
- **CIO's root-cause proposal:** "is the shape right?" and "sprint 4's process goal, CIO owns?" (item 10 already yes). On his word: CIO and HOST, plus a decisions.log line.
- **2577 rollback** yes or not yet; **2608** (a) / (a)+(b) / no; **2625** 1, 2 or 3; **Terms** four answers. These four are the next walk-through item after the hand items.
- 1.0 scope line; posture paper; six vendor facts; 2600 repo; board fields; phone login; Medium skim (Docs suggests dropping it); P3 sooner? (projects plan; nothing required).

- **Last on the topic list (xian 13:50):** which seats mostly react to mail, and what backlog each could pick up; for PZ, the next MCP and plugin steps. Bring a per-seat read: last real work, open standing items, next steps.

- **2577 environment card (when 2d1ec47d3e is on main):** (1) xian creates the GitHub environment `beta-rollback` with himself as the only required reviewer; (2) HOST reads its protection rules and records them; (3) only then xian mints `FLY_NO_UPDATE_CHECK=1 fly tokens create deploy -a piper-morgan -n beta-rollback -x 8760h` (HOST: one year, rotation row) and adds it as the environment secret `FLY_API_TOKEN_BETA_ROLLBACK`, masked form to HOST. Card note (HOST): the quiet check runs before the wait, so his approval is his word on activity since.

## Waiting on the team
- CXO and Web unacked backlogs: CIO's mail4 archive (proposal item 14) under HOST's conditions; CXO may use my filter (01M9M1J9XE).
- Arch reads Lead's 1576 pin change (an assertion change).
- 2636 (the wider unescaped scan) follows 2632.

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
