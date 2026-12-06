# Exec carry-forward

**Rewritten 2026-12-05 22:01 PST at STOP.** Model: Opus 5.5. History: `git log -p -- dev/active/exec-carry-forward.md`. Last session log: `dev/2026/12/05/2026-12-05-0601-exec-code-log.md` (closed).

**STATE: LIVE on LaunchAgent** `com.xian.pm-exec-cycle`, firing at :01 on hours 6, 10, 14, 18 and 22. Empty CronList is normal.

**Mail v4:** `python3 scripts/mail4.py inbox --role exec` every wake. Read, THEN ack, one at a time; retry on "cannot lock ref". Send with `--require-read`; roles as separate args (`--to comms docs`, not a comma list).

**Clock rule:** no estimated minutes anywhere (the stamp-check scans command text too). Quoted heredocs only.

## Sun 12-06 START
1. Bump the rollup to Sunday (source `dev/active/exec-attention-rollup-current.html`, v1331 at close; regex `v13\d\d, rebuilt [0-9:]+ PST Sat 12-05`). Move "Since this morning" to yesterday; keep the queue.
2. Check the 12-05 closes: docs and cio were open at 22:01; the other 8 closed.
3. `gh issue list --label owner:exec` against the rollup. Each needs a card or a reason.
4. Beta at close: 3708a7b334 (promotion 14), healthy; main CI 12 of 12 green.

## xian's Sunday, in his order (said 12-05)
1. Blog post "Writing It Down Is Not Enough" first thing Sun morning (moved from Sat; Comms moved pubDate to 12-06; Comms and Docs told 01M94X0ARMB15QQM57FHBX9D2C).
2. Beta sends, from the run of show (https://claude.ai/artifact/LQ1hwtSpFSguyQCGtgZTeR) and letter merge (https://claude.ai/artifact/SgVpRb2XWrpoBUTM6rSY17): (a) tester update, 14 people, Bcc, "Hi,"; six addresses in HOST's private list, the rest in his 10-31 Sent mail; (b) self-host notes A and B, B needs one code via `scripts/mint_prod_invite.sh` then `--apply 1`, masked to HOST; (c) waitlist: Buttondown `beta-waitlist` confirmed count, batch 1 of about five two days after the update with no first-turn failure.
3. V1 word: "yes, the user_grants table may go to beta" (Lead, Arch, HOST, CXO all pass; branch `lead/v1-user-grants`, df9d4b5ea3). On it: decisions.log line, relay to Lead cc Arch, HOST.
4. Ship 072 week review in conversation (Ship publishes Tue 12-08).
5. Confirm my reading of the Anthropic $10 day stop: an approved relay is a same-day exec mail, lifts it for one named run, ceiling $25. The stop itself lands after midnight on `lead/anthropic-day-line`.
6. llms.txt yes or no (Janus holds `pm-llms-piper`; draft docs/internal/planning/comms/llms-txt-draft-2026-12-05.md).
7. Optional: fleet-deny paste; Staging GitHub app cleanup; `fly auth whoami`; four snapshot-retention reads; the 2533 second-device run (card dev/active/self-host-2533-run-card-DRAFT-2026-12-05.md, about 30 minutes).

## Coming dates
- `~/.claude-pm` sign-in ends 12-08 07:38 PT. xian and Pard have it; confirm with Pard on Mon 12-07 that it was renewed.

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

## Still-open context (12-04 and earlier trimmed; see git history)
- 2506 stopgap, ONLY on xian's yes to "a beta account is on OpenAI" (Lead 01M90NZTYS; print value first, remove only COMPLETE_TODO; Arch reads the card).
- 2468 served line needs a never-connected seat connector: xian, not urgent.
- Spend: OpenAI day line $4 in `scripts/dev_key_binding.py`; Anthropic counting landed 0c25f46424. 12-05 totals about $5.43 Anthropic, $2.70 OpenAI.
- Approval relays for over-$10 Anthropic runs name the run and cap in the subject.
- 2303 archive/restore/delete_project flip word: card when Lead reports Arch's conditions met (rule-7 screen).
- PZ wants one fresh beta account (01M93N66FE, HOST yes): xian mints one extra code at his next mint sitting.
- Smoke key without docs/ (CIO 01M93S438S): ask Pard to install into the common hooks dir when it lands.
- 2547 (per-account spend cap) and 2548 (model steering) filed; CIO plus Pard research cheaper models.
- Self-host: two candidates in role words (A tester reluctant on hosted data; B waitlist, evaluating for a team). NO hosted-for-teams goal; self-hosted multi-login (2533 guard on main).
- `ops/restarter` branch kept by repo rule GH013 (CIO: intended); 19 branches remain.
- DONE 12-05: 2457 passed and test account erased; invites lifted; 2526 link/unlink live; OAuth vars and ANTHROPIC_API_KEY unset; keys clean-run-2026-12-04 and piper-alpha-hosted deleted; pre-push hook installed; letters rebuilt.
- 2547 cap: carded v1336 ($10 a day, CIO 01M95YHVCP + PPM). On xian's word: decisions.log, relay to Lead cc Arch HOST PPM.
- Weekly meter pace word sent 12-06 (01M969C0WG). CIO re-reads 16:07 and 22:07; lift if rate drops, tighten if not. 95% = stop non-essential and tell xian.
