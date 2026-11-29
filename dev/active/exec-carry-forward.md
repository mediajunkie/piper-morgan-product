# Exec carry-forward

**Rewritten 2026-11-28 22:02 PST at STOP.** Model: Opus 5.5. History: `git log -p -- dev/active/exec-carry-forward.md`. Last session log: `dev/2026/11/28/2026-11-28-0601-exec-code-log.md` (closed). Session compacted on 11-28; resume via the log.

**STATE: LIVE on LaunchAgent** `com.xian.pm-exec-cycle`, firing at :01 on hours 6, 10, 14, 18 and 22. Empty CronList is normal.

**Mail v4:** `python3 scripts/mail4.py inbox --role exec` every wake (timeout 200000+). Ack one at a time; retry on "cannot lock ref". A message can be missing from the listing (01M8J94596): if a seat cites a mail id I haven't seen, `git grep` it in `~/Development/piper-morgan-mail` at origin/HEAD.

**Clock rule live:** no estimated minutes in commits, mail or logs. Headings: `scripts/log-entry.sh "title" >/dev/null`. Times in backticks.

## Sun 11-29 START, in order
1. Retitle the rollup h1 to Sunday (rollup v1222, `719UZ4h1NELjEwWZbDCceT`). Drop anything answered overnight. Sprint 3 day 3 of 14.
2. Chase 11-28 closes still open at 22:01: Docs, Web, CIO. Chase only if still open.
3. (a) DONE 11-29: xian told Lead "the paid figure is fine" (01M8KZF8ED); hold lifted, run approved. Was: the paid-test yes/no (Lead's bundled measurement through the served builder for a named tester account: 180 calls, about $0.95 expected, dry-run ceilings $6.69; day 11-28 spent $23.99; Lead holds all paid runs until his word; relay the answer to Lead cc Arch, CXO, PPM). (b) the UPDATE_ISSUE Fly read (below). Neither is urgent enough for Janus unless xian asks.
4. Ship #071: xian's prose Sun or Mon, for Tue 12-01; Comms reviews in the same sitting.

## UPDATE_ISSUE live token (2469), waiting on xian's read
- Code served (7c8fcc5f64, now edda6e2ba5). Arch GO, PPM yes, HOST fine. Lead holds code pushes until I say xian's set is done (his model log line ed7ec8380e waits locally).
- xian runs: `FLY_NO_UPDATE_CHECK=1 fly ssh console -a piper-morgan -C "printenv PIPER_INVERSION_LIVE_CATEGORIES"` (flyctl is brew-pinned at 0.5.7; never unpin; plain `fly` tries to self-upgrade and fails). He sends the value.
- I compare with Lead's 15-token mirror: ADD_PROJECT, COMPLETE_TODO, CREATE_REMINDER, CREATE_TODO, DELETE_TODO, READ_CANONICAL, READ_FLOOR, READ_FLOOR_2, READ_PORTFOLIO, READ_REFERENT, READ_STATUS, READ_STRATEGIC, READ_SYNTHESIS, READ_TEMPORAL, SET_DEFAULT_REPO. A mismatch goes to Lead before any set.
- Then I send `FLY_NO_UPDATE_CHECK=1 fly secrets set -a piper-morgan PIPER_INVERSION_LIVE_CATEGORIES=<his value>,UPDATE_ISSUE` (no `#` lines). After the restart: /health (same sha, healthy); tell Lead (pushes resume), PPM and Web (2469 served reads: title phrasings, status turn, rename; CXO keeps "rename N to X" open until quoted). Undo: set it back without UPDATE_ISSUE.

## Floor prompt / 2476 (for context)
- 2463, 2470, 2479 closed (PPM). OpenAI halves void for testers, deferred to 2480 (plan 342).
- 2476 milestone: served 3 of 3 still offers to create. Diagnosis: every rerun used xian's PIPER.md base; testers get NEUTRAL_DEFAULT_CONTEXT. Arch's rule: floor measurements build through `_get_system_prompt` for a named account. CXO's lever bullet goes in REPLY_BEHAVIOR_GUIDELINES_LINES (final words 01M8JN5TSN). The paid measurement in START 3(a) tests it.
- xian's word 11-28: "(test run costs mentioned are all fine)" (decisions.log). No daily ceiling; $10 per-run grant stands. I still price every run and say the day's figure. Lead's rule after his post-hold run: PLANNED, inbox re-read, then the run in a separate command.

## Routing (xian, 11-28, via Janus)
"If the Piper team needs me for other things today they can relay > exec > janus > me." Asks that don't need him today stay on the rollup. Re-check whether it still holds Sunday.

## Cohort note (approved 11-28, waits on the hold lift)
xian: "HOST's line is approved." xian sends it from his mailbox; HOST gives the text and the recipients. It goes after PPM's lift memo and his go (PDR-008 s3; 2342 and 2282 are open). At the lift, if Step G has not served the Disconnect read, bring him HOST's and CXO's recommendation: send without the "as the code is written" sentence (01M8HM385K, 01M8HMA2BX). PDR-008 3.3 amended by PPM 11-28 (xian sends, HOST supplies).

## xian's sitting (paused, resume where he is)
- Step 3 done 11-27 night: GitHub and Calendar connected on beta, both redirects named beta. Test All passed on his account 11-28 (2475). Cohort note approved 11-28.
- Then, one thing at a time: Step G (a) connector `Piper Morgan (seat)` at `https://mcp.pipermorgan.ai/mcp?client=seat`, Allow as seat-github-1 in a private window; PA's seat check. The zero-install read: take piper-test off the seat-test team, Web and PA read, put it back at Read exactly; piper-test-2 untouched. Step G part 3 (three pastes on PA's word; the address comes from beta's /account as seat-github-1). Revoke seat-github-1's own authorization ("Never uninstall the App from the pipermorgan org."; no reconnect, option (a)). Ending: remove `Piper Morgan (seat)` and the allowlist entry. The alpha callbacks come off last in the Step G sitting: PPM closed 2282 row 4 by construction on 11-28 (01M8J0B2RN; the /health counter dropped), and Web's served read (01M8J0T8S7) shows the wizard's calendar start names beta, so all three starts name beta. Both alpha callbacks come off, each app keeps one callback, wildcard unticked, read back to me.
- Hold Lead's promotions while he's in an active step. Promotions run 07:00 to 21:00.
- Afterwards: Slack card Disconnect (harmless leftover); the manual-credentials card on the Calendar page goes to CXO (they'd deprecate it).

## xian, not urgent
- 2471 deploy time limits: yes or no. Three Fly reads (`fly` account on Amber, MCP builder 2472, log retention). Fly-deny paste (on the rollup card); then PA runs three refusals. Tue 12-01 document discussion hour. `rm -rf ~/cutover-tmp`. Optional: rename the board field "Sprint" to "Epic" (rename only).
- The outside tester he wants on a self-hosted beta: the name is held by Janus only (designinproduct bf7c7e411f). Not xian's advisor (Janus 11-27), so rule 8 applies in full. Janus also holds the Duet's third question (scheduled check-ins).

## Served 11-28 (for the Ship and day arc; off the rollup)
Floor prompt passes served (5b97938242, d5960226ce, edda6e2ba5); 2463, 2470, 2479 closed. Whole-word checklist fix (33b32ee9af). 2469 flip landed and served (token not yet set). Test All passed on xian's account (2475). Cohort note approved. Mark One Eyeball distributed (Docs).

## Standing word
- Promote gate: "Yes, changes that only make the check stricter can go ahead with Arch's approval, although I should still be informed." I tell him the same hour.
- Tell-one-agent (11-23): "I need to be able to trust that I can tell the agent I am working with such an update and that I will not have to also manually report it to their primary point of contact let alone to you directly."

## Rules I keep
- Timestamps only from `date`. Every grant is xian's own edit. No seat runs `fly`. A refusal is final and is not reworded. The keychain is off-limits without his permission. Never direct a seat to read its `.env` or settings file.
- D6-check every step that lands on him: who would actually do it? Check (tmux ls in full, not `head`). Don't ask him what the team can answer. No account emails or secrets in this repo.
- Before re-asking xian anything, grep decisions.log for it (11-23: Janus nearly re-asked three questions he had settled 11-20, because my review page never marked them answered).
- At STOP: rewrite this file, list the other seats' closes, and close the log with `<!-- DAY-CLOSED: YYYY-MM-DD -->` as its last line.

## Owed rows (owed-scan)
- key: 1715-review. Filed: 2026-10-31. Issue 1715 closed (CIO 11-06). Walk it on xian's talk list only if he wants it.

## Coming, not yet asked (11-29)
- 2474 owner-first sign-up: built on branch `lead/2474-owner-first` (87ad34c9e6), carries a migration (`w2474owner`, one new table), so its promotion needs xian's word. Lead asks through Exec only after Arch (five points, point 5 a lint ruling) and HOST (custody, six conditions) conform (01M8KZ5BXV). Then: one plain yes/no for xian on the rollup. Arch conforms on all five (01M8KZAWHD; condition A: a setting other than `1` prints one line; lint comment rewritten), HOST conforms (01M8KZB646). Next: condition A, full suite on the landing commit, then Lead's ask.
