# Exec carry-forward

**Rewritten 12-23 at the 22:01 STOP.** Model: Opus 5.6. Last log: `dev/2026/12/23/2026-12-23-0511-exec-code-log.md` (closed). Rollup: v1695 = 1798124167-8f71 (12-24 06:55). Cards: 24. History: `git log -p -- dev/active/exec-carry-forward.md`.

**STATE: LIVE on LaunchAgent** `com.xian.pm-exec-cycle`, firing at :01 on hours 6, 10, 14, 18 and 22. Empty CronList is normal.

**Mail v4:** `python3 scripts/mail4.py inbox --role exec` every wake. Read, then ack, one id at a time, in place: never a loop, never read into a file. Since 12-12 mail4's `ack` refuses an id `read` never printed here (override `--unread-ok "why"`, logged). Send with `--require-read`; roles as separate args. A "cannot lock ref" fetch race reads NOT MEASURED: re-run. v3 memos (Janus, Pard) still land in `mailboxes/exec/inbox/`: read, then plain `mv` to `read/`.

**Clock rule:** no estimated minutes anywhere (stamp-check refuses a minute written with an x). Quoted heredocs only. Never `git add` or `git mv` a mailbox file.


## Resume here (Thu 12-24 START)
- **When xian says the alpha tester's beta invitation went out** (he promised it 12-22), send HOST a one-line fyi, role label only, so HOST can check the 2063 count (01MAHGQZKV). HOST reads no email: no host@ address, HOST agrees.
- **Counts run (2159, 2580, 2643): DONE by xian 12-24.** Output to HOST only (01MAMWPQ24392TF2KQCRT9ADJM); HOST passed Lead the numbers; row 191 closed. The 2643 log line came back blank 12-24. HOST ruled the data side is enough; Lead turns the dry run off, HOST reads the diff. 2643 (39e44652ff) and 2794 (3a8a0df8ba) served 12-24 about 16:23 (8242b7a7c5). Log line blank again 12-24 (after 17:08); don't ask a third time. The counts run (`documents.rows` image) decides whether the job runs. **When Lead says that release is served, give xian the same log line within minutes** (`FLY_NO_UPDATE_CHECK=1 fly logs -a piper-morgan --no-tail | grep mcp_client_prune_counted | tail -3`; output to HOST). The 2703 and 2716 counts stay by hand in four private files.
- **Sprint 4 ends Thu 12-24.** Goal 3 (export) moved out by xian's word, 12-24 12:40. Score before today's closes: 28 of 38 closed at 12-23 22:01; PPM re-reads at STOP tonight.
- **Vision talk: optional, no date.** xian, 12-24 evening: "i may have misremembered the vision context (never clarified project vision) and accidentally extended it?" The projects question was answered 12-05; nothing waits. xian wants to re-review the prep: `docs/internal/planning/vision-talk-prep-2026-12-24.md` (projects answers first), card `pm-vision-talk`. Keep sprint 5 realistic about xian's time over the holiday weekend.
- **2577's deploy token:** HOST's go 12-24 (01MANDBFB4SSDJDMMYFVFT08VK). Card `pm-2577-rollback-token`, no date. When xian sends the masked form: tell HOST (names check, 11-month rotation) and Pard (register row the same day).
- **One key register: LIVE 12-24** in mediajunkie `docs/api-orgs-and-keys.md` (private), HOST agreed, with a check that goes red 21 days before a key ends (Pard mails me for Piper keys). Same day as xian makes `beta-rollback`: name, app, expiry to Pard. Pard asks xian for the gaps once. `web-alpha-test-accounts` goes red 01-08 if the paste hasn't happened.
- **The next counts-run card has two lines:** the counts script (`documents.rows`, 2643's number) and `FLY_NO_UPDATE_CHECK=1 fly secrets list -a piper-morgan | grep -o PIPER_SLACK_INBOUND_ENABLED` (2764; blank means off). SERVED 12-24 19:53 (b569c9a78a, version 0.9.0.1). Card `pm-counts-run-2`; output to HOST only; HOST's comparison is in 01MANCGEBC. Wanted before the documents snapshot.
- **The documents snapshot (2813 with 2814, pull request 2825), built 12-24.** Told Lead not before Mon 12-28; wants one sitting with the counts run. Steps, from 12-13: (1) `FLY_NO_UPDATE_CHECK=1 fly volumes list -a piper-morgan-db` and check the volume is still `vol_vdendmlqy9z1nnx4`; (2) `FLY_NO_UPDATE_CHECK=1 fly volumes snapshots create vol_vdendmlqy9z1nnx4 -a piper-morgan-db`; (3) after a minute, `FLY_NO_UPDATE_CHECK=1 fly volumes snapshots list vol_vdendmlqy9z1nnx4 -a piper-morgan-db | head -3`, repeated until the newest reads `created`, not `waiting`. xian pastes the last output (ids, sizes and times only); I send Lead the id and time. **At most 30 minutes between snapshot and dispatch (Arch), nothing promoted in between; if a check fails, take a fresh one.** So in the sitting: counts and Slack line first, Lead confirms everything is ready, snapshot last, Lead dispatches at once. Both reads passed 12-24 (Arch 01MANMMGE3, HOST 01MANMHF2F); it waits on pull request 2825 being green, then 2818 and 2822.
- **MCP app deployed 12-24 17:29** (878976cc16); PZ's served check passed on all three.
- **Sprint 5 APPROVED by xian 12-24 12:40** (card; first section of the draft governs; Fri 12-25 to Thu 01-07). Told all seats 01MAMXE2TKP70M9R8ZWQDYCSMA. Export (2159) goes to its "if there's room" list. **Goal 2:** his 12-07 word covers the documents migration; he owes a snapshot just before the promotion. Lead gives about a day's notice; then card the steps the same hour (`scripts/promote_precheck.sh`, canonical-ops-recipes "A snapshot is a restore point"). 12-24 15:50: census done, five questions ruled (Arch 01MAN73QG); D1 about a week, D2 two to three days (Lead). One counts run to card once `documents.rows` is served (Lead tells me); it's also 2643's fallback.
- **v0.9.0.1 (first self-host release): READY 12-24 20:17.** Label on b569c9a78a, checked by HOST (01MANP5S2A) and Arch (01MANPEX8X). Card `pm-tag-push-0901`, no date. When xian says pushed: `git ls-remote --tags origin v0.9.0.1`, then HOST (reads the target) and Docs (a real update from v0.9.0.0 on the clean machine, `piper-clean`; built and waiting; Docs then resets it for 2533 and mails me) and PZ (corrects the notes to match, then posts them on the GitHub release; tell xian before it goes up). Notes draft: `docs/releases/RELEASE-NOTES-v0.9.0.1.md`, CXO's read done. The push can't be undone.
- **Sprint 4's score for #075:** `docs/internal/planning/sprint-4-close-read-2026-12-24.md` (PPM re-reads it at STOP 12-24; goal 4 corrected to met). At the #075 review, ask xian PPM's question: should export (2159) sit in a sprint before the documents pass?
- **Ship #075:** the kickoff is due Fri 12-25 (`scripts/ship-kickoff.sh --if-due`), with the portfolio refresh at that review. Re-read the calendar before asking xian for any publishing step.
- **Beta** is on 79ea92b537 (read 12-23 22:01; eight updates on 12-23). Closed and served: 2799, 2800, 2802. 2797: a, b, the time key and the noun passed served; its date-first routing rows wait on the sprint 5 discussion. 2785 waits on the 2750 flip.
- **D4a: xian's YES 12-22 (decisions.log).** Both carriers are NO-GO: 12 of 36, then 24 of 42 with a neighbour's date lost (Lead 01MAHXFP0Q). No third wording. PPM: 2782's fault stays on beta (01MAHXVD0P); 2776 and 2792 go ahead alone.
- **Router context: xian ruled 12-24 (decisions.log).** Build and test choice 2 (reminder question) and choice 4 (to-dos); neither is a yes to serve. Relayed 01MAN0MW1S7P25JHGTQBX64EEH; PPM owes the placement. Choice 3 is open until the literature is weighed: `docs/internal/planning/router-context-literature-2026-12-24.md`. xian approved the measurement 12-24 (2811; two arms). The third arm (rewrite) approved 12-24 (01MANCVA900A5A4SSRP6S92931). New: `pm-seat-test-key` (Web's steps 01MAN2CE2M; by 01-15), tell Web before xian starts and Web checks after.
- **2608 (CIO's nightly restart):** nothing changes until CIO's full read, Mon 12-28 START; put it in front of xian then. CIO has told Pard not to widen.
- **Writing page:** 1391 and website issue 54 closed 12-24. The overdue-post fix (website issue 60, b7193a9) is live 12-24 on xian's yes in Web's session. Issue 60 stays open until xian sees it work on a late post.
- **Exec's card page (prototype, 12-24):** slug `a355c89b-edab-4f15-b7ec-4ce07fabdece`; build and update steps in `scripts/exec-cards-page/README.md`. **Every fire and wake: `db_list` on `answers` and `notes`**, act or relay, tell Janus the same hour. Update it with every change to the feed. The old rollup stays until xian says otherwise.
- **2473:** second card of read-only looks is on the rollup (Alpha's client count, both other-project clients' redirect URIs, last-used dates). Relay his answer to Lead, who names removals or closes the move row.
- **Xian, no date:** 2439 page text; banner re-checks (low); Slack secrets look (Lead 01MA8K4RZW); 2577 rollback after Lead's dry-run re-run; OpenAI sitting; 2683, 2572, 2726.
- **Team, open:** 2763, spend questions (CXO); 2766, briefings to describe mail v4 (HOST tracks). CLAUDE.md brief line: add a fetch-failure fallback the next time it's touched (27 B under the cap).
- **Done with xian 12-21 (decisions.log; don't re-ask):** no counsel budget; credits added; 12-30 title "Tested on the Boss"; OpenAI key limit $40; brief by URL; 2267 PASS; 2473 Alpha stays home; client name armed; 2439 he writes it; 2063 answers live; **private invitations may widen, US only, by name, xian sends** (HOST 01MAD4T0AC).

- **Cards feed (from 12-23):** `dev/active/exec-attention-cards.json`, one ask per card, for Janus's rollup, which is where xian answers. Format: designinproduct `docs/conventions/attention-cards.md`. **Update it with every rollup change that adds, answers or changes an ask.** Keep an id until it's answered; a new ask gets a new id. His clicks reach me as Janus's v3 memos.
- **Brief pointer: done.** CIO's removal landed 12-23 (e34baeb1ef); Janus told the same day. Nothing owed.
- **2600:** xian's part DONE 12-24 13:31 (repo, App access, wiki off; all read back). Seeded 12-24 (bb50e13); steps 3, 4 and part of 5 on main. CIO tells me when steps 5 and 7 are tested; then I name the cutover window (a morning between 06:01 and 10:01, no promotion, no sitting). Open: Duet's login, asked through Janus; pass the answer to CIO and HOST.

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
