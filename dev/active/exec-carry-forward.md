# Exec carry-forward

**Rewritten 2026-12-04 22:02 PST at STOP.** Model: Opus 5.5. History: `git log -p -- dev/active/exec-carry-forward.md`. Last session log: `dev/2026/12/04/2026-12-04-0509-exec-code-log.md` (closed).

**STATE: LIVE on LaunchAgent** `com.xian.pm-exec-cycle`, firing at :01 on hours 6, 10, 14, 18 and 22. Empty CronList is normal.

**Mail v4:** `python3 scripts/mail4.py inbox --role exec` every wake. Read, THEN ack, one at a time; retry on "cannot lock ref". If a seat cites a mail id I haven't seen, `git grep` it in `~/Development/piper-morgan-mail` at origin/HEAD.

**Clock rule:** no estimated minutes anywhere (the stamp-check scans command text too). Headings: `scripts/log-entry.sh "title" >/dev/null`. Quoted heredocs only (`<<'MAIL'`); the guard refuses an unquoted one holding a backtick. Batch log commits: one per stretch of work.

## Sat 12-05 START
1. Bump the rollup to Saturday (source `dev/active/exec-attention-rollup-current.html`, v1315 at close; regex `v13\d\d, rebuilt [0-9:]+ PST Fri 12-04`). Move "Since this morning" to yesterday; keep the queue.
2. Check the 12-04 closes: docs and cio were open at 22:01; the other 8 closed.
3. `gh issue list --label owner:exec` against the rollup (2506, 2473, 2468, 2457, 2282 at 12-04; 2282 closed). Each needs a card or a reason.
4. Re-measure churn (CIO's 12-05 measurement); CIO scopes the logs-repo idea after it.
5. Lead's 07:00 window promotes 2467 (01M923RDQ2). If xian resumes 2457 AFTER a promotion, retake the before-read (beta /health `services.github_app_refresh` id_shared_now and passes) and tell Web the new baseline. At 22:01 12-04: 58cc5e7f9d, id_shared_now 0, passes 8.

## xian's one-at-a-time sequence (agreed 12-04; where he paused)
1. 2457 second-account check, PAUSED at setup step 2 ("Connect Your AI") before dinner. Next: make key `second-account-2457` in `piper-morgan-test` (https://platform.claude.com/keys/api-keys, unverified past sign-in), choose Anthropic, paste it, Account step (username, password, code), skip Projects, finish; Connect GitHub in the private window, screenshot; press Test in his normal window, screenshot; delete the key. Then relay the result to HOST, Web, PPM and Lead.
2. Lift decision: PPM's memo (https://github.com/mediajunkie/piper-morgan-product/blob/main/docs/internal/planning/invite-lift-memo-2026-12-04.md) says the only open condition is 2457 (PPM 01M92B5JC5 corrected two served lines 21:34). Then the cohort note: xian sends from his mailbox, HOST supplies text and recipients (PDR-008 3.3).
3. Confirm he deleted `clean-run-2026-12-04`; tell HOST.
4. Beta secrets card: list, unset GITHUB_OAUTH_CLIENT_ID and GITHUB_OAUTH_CLIENT_SECRET, list again (2503 cleanup, 2519 answer).
5. Ship 072 week review (https://claude.ai/artifact/34A7yKLPyJZZs3GrE1M9g2): goals, theme, writer, doc-discussion date. Ship publishes Tue 12-08. ship-kickoff: synthesis written, not yet discussed; no draft until he has.
6. Branch sweep paste (expect 16).
7. Later tray: 2523 staging retry yes/no (my read: yes), fleet-deny paste, Fly reads, optional lima cache (5.8 GB), Slack leftover disconnect, Google project rename after 2473.
8. CLAUDE.md log-push batching yes/no (CIO 01M912MM7Q final text; HOST and Arch yes).
9. Rollup direction pick, thread 5caf26ba (roadmap https://claude.ai/artifact/1uC5NU9VMsKGwUKtnFvk7i; my lean Hybrid).
10. Projects vision page questions (https://claude.ai/artifact/UK6LB27QjfxtXDebF1LPrW), then the four steps of the document work (plan/architecture/roadmap/design, gap analysis, factor into Production sprints). Do not quote his "between you and me" framing to the team.
11. Discussion topics; sprint 4 draft (https://github.com/mediajunkie/piper-morgan-product/blob/main/docs/internal/planning/production-sprint-4-draft-2026-12-04.md); value-prop page (docs/internal/product/value-proposition-read-2026-12-04.md, with PPM); llms.txt plan when Janus brings it (nothing ships before his yes).

## Coming dates
- `~/.claude-pm` sign-in ends 12-08 07:38 PT. xian and Pard have it; confirm with Pard on Mon 12-07 that it was renewed.
- Sat 12-05 post "Writing It Down Is Not Enough" is xian's to write.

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

## Still-open context (older threads trimmed; see git history)
- 2506 stopgap, ONLY on xian's yes to "a beta account is on OpenAI": Lead's value (01M90NZTYS) is the mirror minus COMPLETE_TODO. The secret may also hold FRAMING_HINT, so the card first prints the current value and removes only COMPLETE_TODO. Arch reads the card before it goes up. R4(b) active keys: openai 4 (likely all xian's).
- 2468 served line needs a never-connected seat connector (PZ 01M9101D2R, HOST 01M9102T82): xian, not urgent.
- OpenAI ceiling: $4/day and $20/month across seats in `scripts/dev_key_binding.py`; the key itself capped at $25/month.
- Capacity (xian 12-04): subagents with anti-gaming briefs; one review for routine changes (CLAUDE.md); second test DB landed; no new seat.
- 2512 back in Production at low priority; 2524 interim served ("tomorrow" kept, "next friday" not).
- Two by-name flip words coming to xian (not yet ripe; each after Arch's conditions, local measure and mirror commit): (a) 2526 LINK_REPO with UNLINK_REPO (Arch 01M93CNMVQ, PPM 01M93CMKJ1); (b) 2303 archive_project with restore_project and a new delete_project READ entry, after a rule-7 screen (Arch 01M93CCFBK). Neither holds the lift. Card them when Lead reports the conditions met.
- Spend 12-05: OpenAI $1.7826 (2510 screen), Anthropic $2.2793 (corpus x1, my go 01M93C42HW).
- Self-host invitations (xian via PPM 01M93GFTTR, "plan sounds good"): two candidates in role words (A: an alpha/beta tester reluctant to put real data on hosted; B: waitlist, evaluating for his team). HOST's drafts: docs/internal/planning/comms/self-host-invitation-notes-draft-2026-12-05.md; CXO reads words. Trigger: 2519 landed AND Docs' key re-run passed. xian mints codes himself (12-05: "I want to invite *everyone* on the waitlist when we are ready. I can mint the codes."). Machines unknown, so the notes ask. NO hosted-for-teams goal (xian's correction via PPM 01M93J3AV7): he means a self-hosted copy with multiple logins at the host's discretion; gap 2533 (Arch proposes loopback plus an owner-run HTTPS front; HOST rules the guard). Self-host send trigger: 2519 LANDED 08:55 (8a23e64b32); Lead's guide re-run is next. 2532: self-host releases.
- When xian mints waitlist codes (HOST 01M93HVMHJ): raw codes only in his send and a 0600 file, masked in mail; dry run, then apply; after the send he tells HOST the date, count and batch by role; no more codes than recipients. HOST reruns the PDR-008 P2 re-hold check each fire (clean at 08:51).
- 2533 run (Arch 01M93KKWSD): after Lead's guard lands and Docs' section is ready, the run's second device and the VPN (Tailscale Serve) sign-in are xian's hand through me. Card it when Lead says the guard landed.
- Production epics proposal for xian's planning session (his step 4): docs/internal/planning/production-epics-proposal-2026-12-05.md (PPM 01M93NAMS1). V1-V4, D1-D8 (D3 split a/b/c), P1-P3 provisional, S1. Two non-code prerequisites are xian's hand through me (Arch 01M93NDZQ3): 2244's served row, and the beta machine's free memory read now.
- PZ wants one fresh beta account for Q8 and Q6 (01M93N66FE); HOST yes (01M93NKWAS): xian mints one extra code in his next mint sitting; PZ redeems; erase after on his word.
- 2526: mirror commit conforms (Arch 01M93NDZQ3); Lead sends the exact secret-edit ask for xian's by-name flip word (01M93NV5WN).
- Watch: the Opus default for summarize on Anthropic accounts (PPM 01M93NWJSY). If Lead finds it was chosen, it goes to xian's planning session with a price table.
- Smoke key without docs/ (CIO 01M93S438S): ready to land on Lead's or CIO's merge; installing it into the common hooks dir is xian's or Pard's hand. Ask Pard when it lands.
- 2526 flip (Lead 01M93S5R4X): xian's two commands (printenv, then secrets set with link_repo,unlink_repo appended to the printed value). Promotion 10 landed 11:24 (beta 0d82a686c6, Lead 01M93TTDQ7); CARDED on rollup v1322. Stop if the first prints nothing or either token already.
- Self-host invitations: trigger 2519 MET 12-05 (landed, re-run passed); now HELD on 2538 (mistyped saved key claims 'in use'; PPM 01M93VRPNR, agreed 01M93VSZ42). Card the notes and B's code step when 2538 lands and Docs re-runs.
- 2519 stays open only for xian's beta secret-names read (rollup card 2); same read closes 2516 row 3 and lets llms.txt say 'holds no model key'.
- Self-host notes FINAL (HOST 01M93VSPNZ): docs/internal/planning/comms/self-host-invitation-notes-draft-2026-12-05.md, with an interim 2538 line; B's code via scripts/mint_prod_invite.sh (dry run, --apply 1, masked to HOST). CXO re-reads B's hosted paragraphs (server-log and backup-retention claims). Option for xian: send now with the interim line, or wait for 2538 (PPM's lean, mine too).
- Self-host invitations: PPM withdrew the 2538 hold (01M93VTQWJ); CARDED on rollup v1325 (artifact 1352). CXO re-reading B's two hosted paragraphs (01M93VWF4W); update card when done.
- From 12-05: send seat mail with `--require-read` (mail4 on main 5907341093). I acked one mail before reading on 12-05 (fetch-lock race); this makes the read-first rule mechanical for sends.
- xian (via PPM 01M94D6P5H): epics ratified in shape; sprint 4 is V1 first; D-pass to sprint 5; associations confer no permission; 2547 (per-account spend cap) and 2548 (model steering) filed; CIO plus Pard research cheaper models (Haiku 5.5 the lever).
- V1 (ADR-086, trust as visible grants): the one step on xian is his word on the promotion carrying the user_grants migration (Arch 01M94DWF08). Ask at promotion, not at build.
- Sun 12-06: walk the Ship 072 week review with xian in conversation (his word 12-05: discuss tomorrow; Ship publishes Tue 12-08). Waitlist invitation plan (PPM, HOST; 01M94EYKZK) for him to read tomorrow.
- Anthropic $10 day stop: I read xian's card 'Anything bigger needs your yes' as an approved relay lifting the line for that run (01M94F4XAC). Confirm with xian Sun 12-06, and tell him: approvals are same-day exec mails, ceiling $25 per approved run (HOST 01M94FX36X); above $25 is a guard change on his word. Until then no run over $10 without my relay.
- Approval relays for over-$10 Anthropic runs: name the run and cap in the mail subject (convention; the binder checks only that the id is a mail from exec).
- Owed from xian: delete the beta ANTHROPIC_API_KEY's key in the Anthropic console and name it; then a fly secrets list re-read; then llms.txt 'holds no model key' (Docs, Janus).
- Letters must lose the 'can't unlink from chat' line (2526 served, CXO 01M94MPJCQ). HOST strikes (01M94MR40E); I rebuild the letter merge page (docs/internal/planning/comms/beta-letter-merge-2026-12-05.html) from the files before xian sends.
- V1 migration y2135grants (Lead 01M94N0V7R, built ae8df01cba, Arch and HOST reading): xian's one-sentence yes 'yes, the user_grants table may go to beta' needed before landing (a migration on main blocks promotions). Asked 12-05 evening.
