# Exec carry-forward

**Handoff rewrite 2026-12-13 19:29 PST** (restart onto Claude Code 2.1.346, xian's go via Pard; mid-day, not a STOP). Model: Opus 5.5. History: `git log -p -- dev/active/exec-carry-forward.md`. **Today's log is open:** `dev/2026/12/13/2026-12-13-0601-exec-code-log.md` (resume it; DAY-CLOSED not written yet; the 22:01 STOP closes it).

**STATE: LIVE on LaunchAgent** `com.xian.pm-exec-cycle`, firing at :01 on hours 6, 10, 14, 18 and 22. Empty CronList is normal.

**Mail v4:** `python3 scripts/mail4.py inbox --role exec` every wake. Read, then ack, one id at a time, in place: never a loop, never read into a file. Since 12-12 mail4's `ack` refuses an id `read` never printed here (override `--unread-ok "why"`, logged). Send with `--require-read`; roles as separate args. A "cannot lock ref" fetch race reads NOT MEASURED: re-run. v3 memos (Janus, Pard) still land in `mailboxes/exec/inbox/`: read, then plain `mv` to `read/`.

**Clock rule:** no estimated minutes anywhere (stamp-check refuses a minute written with an x). Quoted heredocs only. Never `git add` or `git mv` a mailbox file.

## Resume here (12-13 evening, at the restart)
- **Promotion one:** xian's snapshot `vs_MX2q1QVnaM9t0b6LPmpVMRK` created 2026-12-14T02:47:50Z (18:47:50 PST), relayed to Lead (01M9S7DA83, 01M9S98PFD). Lead holds code pushes to main until it finishes (01M9S8TN66; log, state and mail pushes are fine). Wait for Lead's done mail, then HOST's post-serve reads. The six held landings, promotion two, and Web's OpenAI turn move to Mon 12-14.
- **2577:** `beta-rollback` exists (xian, sole reviewer; the misnamed `beta-rollbacks` is deleted, gh api checked). HOST reads it (01M9S9MAYB), including whether `can_admins_bypass: true` stays; then xian mints the token (`-x 8760h`, FLY_API_TOKEN_BETA_ROLLBACK in that environment, masked form to HOST).
- **2618 and 2590:** Web's emulated phone read passed and CXO passed it (01M9S9F7Q4); Lead closes both. Remove the card if it's still on the rollup.
- **2611:** xian ran the listing (no unmasked string; output in session only). Web's allow still has `Read(~/.pipe…ials.txt)`, which xian couldn't find; I asked HOST for the exact text to give him. Lead's and PZ's edits are confirmed.
- **xian asked why only he runs fly.** Answered: his org-wide login, and the 12-07 shared deny. The levers are an app-scoped read token, or scripted one-click workflows; both are HOST custody decisions. I offered to have HOST propose one, and he hasn't answered.
- **Done today:** 2598 (14 files moved private, filename scan 0, filename check on main 249306d235); phone check 2618/2590 moved to Web emulation (CXO ruling 01M9S8P49B); talks: Comms waits on xian's yes to seven items plus the Nat Geo URL (Comms log 11:31); Ship 073 is Tue 12-15 (xian writes Mon).
- **Rollup v1522** (published 1552): Your hand has 11 cards on top, and the rest folded (see the walk below).
- **My slips today:** CLAUDE.md over the size cap (main red about 25 min; now gated), a reply-to folder that doesn't exist (now refused by the script), and a reply misaddressed to HOST. Memories saved.

## Sun 12-13 START
1. Bump the rollup with `scripts/exec-rollup-bump.py --new-day`; title "Sunday 13 December"; Saturday's feed to Yesterday, drop Friday's.
2. Closes at 22:01 Sat: docs and cio open; the other eight seats closed.
3. **Sunday's promotion, in this order:** (a) HOST's second 2582 read (at or after 23:12 Sat, or at START); (b) when HOST says it is mailed and Lead is ready, ask xian for the snapshot (card on the rollup: `fly volumes list`, `snapshots create`, `snapshots list`, all with FLY_NO_UPDATE_CHECK=1), relay his `snapshots list` line to Lead; (c) Lead's precheck, then the promotion carrying 2651 (`b2651split`, xian: "Yes it can go out tomorrow."), 2640, 2643, 2653, plus 2532, 2652, 2647, 2650; no 2655 commit. Arch validates (alembic diff `b2651split` alone); HOST's five post-serve reads (01M9PVHM57); 2643's served read needs xian's counts run (`never_connected_older_than_2_days`), 2640's needs the `holding_markup` and credential-name counts (expected 0).
4. **First self-host tag v0.9.0.1** after the promotion: card the tag ruleset (xian sets it, HOST reads it, no bypass), then xian's push line from PZ's route. Subdots for these; the third digit is reserved for meaningful epic completions.
5. CIO step 7 (archive the old hooks) is due at CIO's 16:07 fire.
6. Ship 073 ("Doors Open"): outline at docs/public/comms/drafts/weekly-ship-073-draft-2026-12-11.md. xian writes prose after his weekend blog post; his first look gates the Comms handoff; publishes Tue 12-15.

## Whenever fold: no graveyard (xian 12-13 evening)
xian, 12-13: "let's just make sure whenever doesn't become a graveyard." The rollup's Your hand keeps this week's cards on top, and the rest sit folded under "Whenever you like". **Every Monday START, walk each folded card:** do it (it moves up with a reason), drop it (ask the owning seat whether it still matters, and remove it if not), or hand it to a seat (if a rule no longer requires xian). A card folded for two Mondays running goes to xian as a one-line keep-or-drop. First walk: Mon 12-14 START.

## xian's hand items (all carded on the rollup)
- Three settings deletions (Lead's ssh/scp BatchMode lines; PZ's `Bash(scripts/deploy-mcp.sh)` keeping `--dry-run`; Web's `Read(~/.piper-shared/web-agent-alpha-credentials.txt)` allow), then HOST re-runs the 2611 listing.
- 2577: create environment `beta-rollback` (xian sole reviewer), HOST reads, then the deploy token (`-x 8760h`) as `FLY_API_TOKEN_BETA_ROLLBACK`, masked form to HOST.
- 2468 sitting with PZ (fly ssh route, never the local DB).
- OpenAI Terms test (fresh account, OpenAI key only, $4 daily limit, remove and revoke after); then Comms finishes the Terms provider line after Web's served turn.
- 2618 phone check; 2267 email sign-in check; MCP app deploy; optional 2622 purge --write; remaining vendor facts; board; 2600 repo.

## Waiting on xian's word (walk when the hand items clear)
- 1.0 scope line; posture paper; board fields; phone login; Medium skim (Docs suggests dropping it); P3 sooner? (projects plan; nothing required).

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
