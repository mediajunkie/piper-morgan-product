# Exec carry-forward

**Rewritten 2026-12-03 22:02 PST at STOP.** Model: Opus 5.5. History: `git log -p -- dev/active/exec-carry-forward.md`. Last session log: `dev/2026/12/03/2026-12-03-0422-exec-code-log.md` (closed).

**STATE: LIVE on LaunchAgent** `com.xian.pm-exec-cycle`, firing at :01 on hours 6, 10, 14, 18 and 22. Empty CronList is normal.

**Mail v4:** `python3 scripts/mail4.py inbox --role exec` every wake (timeout 200000+). Ack one at a time; retry on "cannot lock ref". A message can be missing from the listing (01M8J94596): if a seat cites a mail id I haven't seen, `git grep` it in `~/Development/piper-morgan-mail` at origin/HEAD.

**Clock rule live:** no estimated minutes in commits, mail or logs. Headings: `scripts/log-entry.sh "title" >/dev/null`. Times in backticks.

## Fri 12-04 START
1. Bump the rollup to Friday, day 8 of 14: regex `v1298, rebuilt [0-9:]+ PST Fri 12-04` (DONE at the 05:09 mail wake, with the 072 review card). Rewrite the hot card: yesterday's post is distributed; today is the alpha-callback steps (2282).
2. Check the 12-03 closes. At 22:01, docs and cio were still open; the other 8 were closed.
3. xian's yes-or-no items on the rollup (v1287):
   - DONE 22:19: xian YES (Janus memo 22:02) to the 2457 migration `x2457extid` promotion; relayed 01M8ZV9QR1, decisions.log. Lead promotes in the window. Beta 016b433cf6 already has w2474owner. After the promotion, Arch's check is beta /health `id_shared_now` reading a number. Relay his word to Lead (cc Arch, PPM, HOST).
   - 2504, the deploy-mcp migration guard. It needs his yes because the 11-17 word covers the promote gate only; offered: widen it. Lead builds it at 06:46 and holds the push.
   - Branch sweep plus CIO's weekly Action (CIO 01M8Y99M0B). If yes: relay to CIO; xian runs the paste; expect 16.
   - Fri 2282 card, steps (1) to (3). After his report: PPM briefs Web, HOST records the custody rows, PZ reads `github_issues.available`, PPM ticks the rows.
4. (12-04 07:23: 2457 SERVED on beta 19c3184628, id_shared_now 0, with 2506 fix. PZ CLEAR 07:25, 01M90THJ2B; line RESTORED as ready on v1294. PZ re-reads main each fire until it runs; an alembic commit re-holds it.) Formerly HELD: the MCP deploy line (2471's last row). It comes after the 2457 promotion and PZ's clear (PZ 01M8ZSJ860, Arch 01M8ZSMAJ2 standing rule). Then restore it as ready.
5. Not urgent on the rollup: three Fly reads; the 2503 dry-run `seen` read (relay to Lead and Arch); the fleet-deny paste; the Staging app cleanup; the Buttondown paste.
6. Done 12-03: "Ready or Not" distributed (blog, Medium, LinkedIn). Sat 12-05 is titled "Writing It Down Is Not Enough", xian's to write. Blog tooling streamlined (draft-blog-post v2.0 and review-pm-draft, 85beb127b9). Lead's 85 branches deleted. 2503 is placed in Production C; Arch ruled step 2.

## Coming dates
- Alpha callbacks (2282 row): "no use" MET 11-28 13:29 (Web 01M8J0T8S7, in the issue body). xian removes from 12-04. Steps asked of PPM cc HOST and Arch (01M8YH4MRG) by 12-04 06:01; the consent-page row may ride along. Each app keeps exactly one callback, wildcard unticked.
- `~/.claude-pm` sign-in ends 12-08 07:38 PT (Pard 12-01). xian renews with logout plus login; Pard checks the PM seats after. xian 12-04: "I think Pard and I are on top of the logging-in process" -- no rollup reminder; just confirm with Pard on 12-07 that it was done.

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
- Step G FINISHED 12-01: part 2 passed after the redo, part 3 PASS (PZ 01M8SKDN7P), the Ending (allowlist 2 to 1; seat connector removed), and the 2342 revoke (xian about 17:05). Open: Web/Lead read rejected 1 and the card for 2342; then xian's seat-github-1 GitHub reconnect (timing his; HOST: reconnect only after the read, in the seat's own session, the consent naming the seat); PPM 01M8T4GPWQ lists the rows that wait on it.
- Hold Lead's promotions only while he's actually in a step. Released 11-30 06:50 (01M8PEY23F to PA cc Lead); mail Lead AND Web (2469 served reads on seat-github-1, released by PPM 01M8PRB82V) to pause when xian starts a step. Promotions run 07:00 to 21:00. The 2474 promotion still needs xian's yes (rollup v1229, now asked without waiting on Step G).
- Afterwards: Slack card Disconnect (harmless leftover); the manual-credentials card on the Calendar page goes to CXO (they'd deprecate it).

## xian, not urgent
- 2471: xian said yes 12-02 (decisions.log). Three Fly reads (`fly` account on Amber, MCP builder 2472, log retention). Fly-deny paste (on the rollup card); then PA runs three refusals. Tue 12-01 document discussion hour. `rm -rf ~/cutover-tmp`. Optional: rename the board field "Sprint" to "Epic" (rename only).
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
- 2457 (one GitHub login on two Piper accounts): Lead is building it (PPM: next, 12-03). Arch ruled (B): a nullable, indexed column `external_account_id` on connector_bindings, no unique constraint, an additive MIGRATION. The promotion carrying it needs xian's yes through Exec, asked at promotion, not at build. Put it on the rollup when Lead reports it served on staging, with `alembic current` quoted. The refresh-token known limit uses HOST's wording (01M8ZGZEPM). If the backfill finds a double binding, HOST brings it to xian through Exec as a count.
- 2503: xian's dry-run `seen` read is on the rollup's not-urgent list (v1283). Relay the count to Lead and Arch on the issue. Arch ruled step 2: the honest "may stay valid" line, no classic revoke.
- MCP deploy (2471's last row): HELD per PZ 01M8ZSJ860 (12-03 21:48). The MCP app reads ConnectorBinding, which now maps external_account_id. Order: first the 2457 promotion on xian's word, then the MCP dispatch, after PZ re-reads main and says it's clear. The rollup line says to wait (v1285).
- MCP deploy guard: xian's yes is needed. His 11-17 standing word covers the promote gate only, and I offered him the option of widening it. Lead builds it at the 12-04 06:46 fire and holds the push until I relay. It's on rollup v1286. Reply to Lead was 01M8ZT88FG.
- 2506 (12-04 START): on OpenAI, "make handle mean mark it done" marks a todo done (Lead 01M90NRB4M, local 3 of 3). Beta's live set has complete_todo per `scripts/inversion_phase3_deletion_gate.py` CURRENT_LIVE_CATEGORIES and my 10-09 printenv read; treated as affected, not read today. FYI on rollup v1290. Arch picks the lever; if it needs the secret edited, bring xian the exact line the same hour (my reply 01M90NV904).
- 2506 served pair (CXO's bar, both providers) needs an OpenAI-keyed seat account: xian's to make or decline (Lead 01M90NP2B4). Ask it when R1 lands, not before. PPM 01M90NXT4R: 2506 not added to the invite hold (I agree); the lift memo names it as a known OpenAI risk; 2507 to 2509 placed.
- 2506 stopgap, ONLY on xian's yes to "a beta account is on OpenAI": Lead's drafted value (01M90NZTYS) is the mirror minus COMPLETE_TODO, 15 tokens. Caution: the secret may also hold FRAMING_HINT (not in the mirror). So the card must first have him print the current value; the new value is the current one with only COMPLETE_TODO removed. Arch reads the card before it goes up. R2 is clean: clear_todos is not live by the mirror, so the beta harm is complete_todo only. R3 is filed as 2510.
- 2457 served refusal row: OFF xian's card (12-04 thread, Arch 01M90WQ80J, HOST 01M90WSEPD). No browser can hold both sessions inside custody (2283 plus F.2). It waits for a second Piper account of xian's own after the lift. Asked PPM (01M90X4E7B) to keep it out of the lift conditions so the lift doesn't wait on itself.
- 2457 own-second-account: PPM 01M90X4VTG (crossed my loop note) makes the served row a lift precondition and asks xian to mint one invite code for his own second account (PPM recommends yes). On rollup v1295 as "one more yes or no". If yes: get the mint and sign-up steps from Lead and HOST (full URLs), plus a time with Web; run Web's stop line (01M90WGFJN) with his second account in seat-tester-1's place; delete the account after.
- HOST 01M90XCE6D, custody for the self-code: only on xian's own quoted yes through me; the mint on HOST's seat needs him present in HOST's pane (or Lead runs it); dry run then one --apply; raw code only in a 0600 file under ~/.piper-shared/, masked form in mail; he redeems it himself in a private window; a roster line in role words; delete via the erase path on his word; Web's stop line applies, and he quotes the cards. PPM 01M90X6SKG: no loop; self-code if he agrees, else the first step after the lift.

## Open threads from xian 12-04 morning
- Doc-model discussion TODAY: task 01M910GBVZ (Arch collects one page of decisions, with CXO and PPM; Lead cc). Relay his answers back.
- Clean-machine guide run moved into sprint 3 if it fits: task 01M910GTKQ (PPM, Docs, Lead, HOST).
- Build capacity vs governance: inputs from Lead and CIO (01M910GWS0); then xian and I decide.
- Retro on 2457 handoff: CIO 01M91068JH, waiting on Lead and PPM answers.
- 2468 served line needs a never-connected seat connector (PZ 01M9101D2R, HOST 01M9102T82): xian, not urgent; offer after today's card.
- OpenAI: $4/day across seats (hand-held until Lead's ceiling lands); the key carries $25/month enforced (CIO 01M90ZZQH9).
- Clean-machine guide run = sprint 3 item 4b (PPM 01M910TG00). Docs builds a Lima VM on Amber with no host mounts and checks the forwarded ports. Step 5 is xian's: make a NEW key in the Anthropic test workspace for this run, type it at step 5's prompt in the VM's terminal, revoke it afterwards (HOST 01M910WA3T). Put it on the rollup when Docs says the VM is ready; verify the console URL first (platform.claude.com).
- Churn: 454 commits on main since 05:00 (190 merges, 43 log(exec), the most of any seat). From this point I batch log commits: one per fire or work stretch. CIO proposes the cohort rule (01M9112Y1G). PPM is already batching.
- Capacity inputs are in: Lead 01M910YE69 (short of a way to land: a 14-minute serial suite, a push race; subagents yes; Programmer not yet; wants a second test DB). CIO 01M910QN4F (499 mails vs 112 commits; (a), hold (b); one reviewer for routine units). PPM withdrew its (b) lean. Synthesis for xian.
- Doc discussion: Arch's draft page has five decisions (01M910P4R2); PPM added decision 3 and a possible sixth (01M910S2JA). Arch sends this afternoon.
- Retro 2457: owner labels created; 21 issues labelled (PPM 01M910YMF4); CIO adds the START step; Lead's account (01M910ZARQ). The finding comes from CIO.
- PPM's value-proposition one-pager on main (01M910M6EE); put on the rollup for the talk.
- Rollup comments (12-04). Thread 5caf26ba, the redesign direction: open, waiting on xian's pick (Inbox, Levels, Cockpit). Thread e00d6ee4, Staging app step: fixed with a link, resolved. Thread 89c6b3a7, pa slug: answered with the repo check; task 01M911FV5A to HOST and CIO. Rule from his comment: every step carries its own link and never refers to an earlier chat ("the one you opened this morning").
- Doc-model page ready (Arch 01M911AS5K): six decisions, all four seats agree. Walk it with xian at "discuss open topics".
- Lead asked to hold pushes 09:24 for ten minutes (01M911AWW5).
- CIO churn proposal 01M9123ZW5 (245 pushes 05:05 to 09:15, 199 log-only, 5 code): (1) the pre-push cache key leaves out dev/active/ (Arch rules; the hook install is Pard's or xian's hand); (2) log-only commits pushed once per wake, a CLAUDE.md change that needs xian's word through me after Arch and HOST answer; (3) keep merges. Lead 01M9128913 confirms (1) from the hook log. Re-measure 12-05.
- 4b step 5 card is on rollup v1302 (task 6). Docs deletes the VM after steps 6 to 9; then xian revokes the key. Mention the revoke when Docs says done.
- Owner labels (PPM 12-04): owner:exec issues are the ones whose next step is xian's hand, through me: 2506 (OpenAI served read), 2473 (Google home), 2468 (seat connector for the served line), 2457 (self-code run), 2282 (callbacks and consent). At START, list `gh issue list --label owner:exec` against the rollup; each needs a card or a reason.
- 2457 resume: retake the before-read of beta /health id_shared_now and passes AFTER the sixth promotion lands and BEFORE xian resumes (HOST 01M91YYS2M); tell Web the new baseline.
