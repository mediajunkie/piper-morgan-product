# Exec carry-forward

**Rewritten 2026-11-30 22:01 PST at STOP.** Model: Opus 5.5. History: `git log -p -- dev/active/exec-carry-forward.md`. Last session log: `dev/2026/11/30/2026-11-30-0601-exec-code-log.md` (closed).

**STATE: LIVE on LaunchAgent** `com.xian.pm-exec-cycle`, firing at :01 on hours 6, 10, 14, 18 and 22. Empty CronList is normal.

**Mail v4:** `python3 scripts/mail4.py inbox --role exec` every wake (timeout 200000+). Ack one at a time; retry on "cannot lock ref". A message can be missing from the listing (01M8J94596): if a seat cites a mail id I haven't seen, `git grep` it in `~/Development/piper-morgan-mail` at origin/HEAD.

**Clock rule live:** no estimated minutes in commits, mail or logs. Headings: `scripts/log-entry.sh "title" >/dev/null`. Times in backticks.

## Tue 12-01 START, in order
1. DONE 12-01 06:02: rollup v1232 retitled Tuesday, day 5; Ship on the top card.
2. DONE 12-01: Docs, CIO closed overnight; Arch and PPM chased (01M8RYM0RR).
3. Ship #071 publishes TODAY (Tue 12-01) and xian had not given his first look by 22:01 Mon. Tell him first thing; if he can't look today, ask Comms what a one-day slip costs, and bring him that rather than pushing.
4. ANSWERED 12-01 09:03: 2469 test-repo writes are standing for Web (relayed 01M8S90PYE); promote beta (Lead 01M8S90MKW); skill review accepted (2486 closed; FOLD tasks 01M8S91KG9); Ship written today. Step G: xian found the steps too vague, so plain steps (password to clipboard, private window, claude.ai Settings Connectors, Connect, alpha.pipermorgan.ai/login as seat-github-1, check "Signed in as seat-github-1", Approve) are on rollup v1236, to run after Lead's promotion finishes.
5. Promotion hold: released 11-30 06:50. Mail Lead AND Web to pause when xian starts a step.
6. Queued for the next promotion, besides 2474: 2257 (7cc4aa7587), 2452 backlog zero (3892403b77, aec1506f1a), 2485 (209406010c, c7e72aa423), all without migrations. Ship #072 arc: the full-suite backlog is at zero, so any failing test turns main red.

## Coming dates
- `~/.claude-pm` sign-in ends 12-08 07:38 PT (Pard 12-01). xian renews with logout plus login; Pard checks the PM seats after. Put it on the rollup by 12-06.

## UPDATE_ISSUE live token (2469): SET 11-29
xian set it with Lead (01M8M1FQ12: 15 names plus update_issue); /health healthy edda6e2ba5 at `08:09` and `08:26`; Lead's pushes released (01M8M230SC). 2469 served reads: read turns passed 11-30 (Web 01M8PRH3HC; issue 7 doesn't exist, the repo has one issue, 1); the title write was refused by Web's classifier and waits on xian's go (START 4a); if seat-github-1's GitHub authorization is revoked, reconnect is xian's hand first (HOST bound 3).

## Floor prompt / 2476 (for context)
- 2463, 2470, 2479 closed (PPM). OpenAI halves void for testers, deferred to 2480 (plan 342).
- 2476 (11-29): landed seam fix b29c5e5002 and arm D in the served manifest 48c32f2aaa (milestone declines 10 of 10 on the tester base). Router description work and the label row's floor work stopped; the label offer is deferred to a served-report trigger (2482). No more 2476 spend planned. Next promotion carries 2474, the seam fix and D: waits on Step G done plus xian's yes.
- xian's word 11-28: "(test run costs mentioned are all fine)" (decisions.log). No daily ceiling; $10 per-run grant stands. I still price every run and say the day's figure. Lead's rule after his post-hold run: PLANNED, inbox re-read, then the run in a separate command.

## Routing (xian, 11-28, via Janus)
"If the Piper team needs me for other things today they can relay > exec > janus > me." Asks that don't need him today stay on the rollup. Re-check whether it still holds Sunday.

## Cohort note (approved 11-28, waits on the hold lift)
xian: "HOST's line is approved." xian sends it from his mailbox; HOST gives the text and the recipients. It goes after PPM's lift memo and his go (PDR-008 s3; 2342 and 2282 are open). At the lift, if Step G has not served the Disconnect read, bring him HOST's and CXO's recommendation: send without the "as the code is written" sentence (01M8HM385K, 01M8HMA2BX). PDR-008 3.3 amended by PPM 11-28 (xian sends, HOST supplies).

## xian's sitting (paused, resume where he is)
- Step 3 done 11-27 night: GitHub and Calendar connected on beta, both redirects named beta. Test All passed on his account 11-28 (2475). Cohort note approved 11-28.
- Then, one thing at a time: Step G (a) connector `Piper Morgan (seat)` ADDED 11-29; Connect and Allow as seat-github-1 in a private window still to do; PA's seat check. The zero-install read: take piper-test off the seat-test team, Web and PA read, put it back at Read exactly; piper-test-2 untouched. Step G part 3 (three pastes on PA's word; the address comes from beta's /account as seat-github-1). Revoke seat-github-1's own authorization ("Never uninstall the App from the pipermorgan org."; no reconnect, option (a)). Ending: remove `Piper Morgan (seat)` and the allowlist entry. The alpha callbacks come off last in the Step G sitting: PPM closed 2282 row 4 by construction on 11-28 (01M8J0B2RN; the /health counter dropped), and Web's served read (01M8J0T8S7) shows the wizard's calendar start names beta, so all three starts name beta. Both alpha callbacks come off, each app keeps one callback, wildcard unticked, read back to me.
- Hold Lead's promotions only while he's actually in a step. Released 11-30 06:50 (01M8PEY23F to PA cc Lead); mail Lead AND Web (2469 served reads on seat-github-1, released by PPM 01M8PRB82V) to pause when xian starts a step. Promotions run 07:00 to 21:00. The 2474 promotion still needs xian's yes (rollup v1229, now asked without waiting on Step G).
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
- 2474 owner-first sign-up: LANDED cfc52fa231 (Lead 01M8M2VH1M); Arch (01M8M350XX) and HOST (01M8M35V9P) conform. Promotion carries migration `w2474owner`: xian's yes/no is on the rollup (v1226), asked after Step G. Docs' guide steps 6 and 8 written (HOST's two safety suggestions to Docs).
