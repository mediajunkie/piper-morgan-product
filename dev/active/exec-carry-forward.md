# Exec carry-forward

**Rewritten 2026-12-06 22:02 PST at STOP.** Model: Opus 5.5. History: `git log -p -- dev/active/exec-carry-forward.md`. Last session log: `dev/2026/12/06/2026-12-06-0601-exec-code-log.md` (closed).

**STATE: LIVE on LaunchAgent** `com.xian.pm-exec-cycle`, firing at :01 on hours 6, 10, 14, 18 and 22. Empty CronList is normal.

**Mail v4:** `python3 scripts/mail4.py inbox --role exec` every wake. Read, THEN ack, one at a time. Send with `--require-read` (it refuses while any unread mail waits; `read` it, not just ack). Roles as separate args.

**Clock rule:** no estimated minutes anywhere (the stamp-check scans command text and logs too). Quoted heredocs only. Never `git add` a mailbox file on a branch (guard M-3 blocks the whole command; use `scripts/mail-send.sh`).

## Mon 12-07 START
1. Bump the rollup to Monday (source `dev/active/exec-attention-rollup-current.html`, v1360 at close; regex `v13\d\d, rebuilt [0-9:]+ PST Sun 12-06`). Move "Today" to yesterday; drop Sat's feed; keep the queue.
2. Check the 12-06 closes: docs, cio and the second web log (0619) were open at 22:01; the other 8 closed.
3. `gh issue list --label owner:exec` against the rollup (2523, 2506, 2473, 2468 open at close). Each needs a card or a reason.
4. Beta at close: bc8764fc34 (promotion 17, V1 user_grants), healthy; main CI 12 of 12 green.
5. The first promotion of the day carries the V1 reader move (09b6a3aed6..2ea1f9326d, no migration); Web smoke-checks after. Watch for Lead's and Web's mail.

## xian's queue for Monday (rollup queue, in order)
1. Beta sends: DONE 12-07 (update to 14; self-host A and B; five waitlist invitations; waitlist empty). HOST has names privately (designinproduct d26b17c051, 3ba71ed20c). Web auditing the sign-up path to Buttondown (01M98ZBKM6); Web and CXO watch new accounts' first turns.
2. Ship 072 week review in conversation (he agreed: after the beta invitations). ship-kickoff says reviews 9/9, synthesis written, not discussed, no draft. Ship publishes Tue 12-08. Notify Janus after the talk.
3. 2533 VPN self-host run, "Let's plan to do the VPN self-host test tomorrow" (12-06). About 30 minutes. Get a time; tell Docs (Docs fast-forwards the VM first). Card: `dev/active/self-host-2533-run-card-DRAFT-2026-12-05.md`. Part 1 ready; 2538 landed.
4. llms.txt v2: DONE 12-07, website f95cff9, verified live; Janus told (designinproduct 78daf7df28).

## Coming dates
- `~/.claude-pm` sign-in: renewed 12-01, ends 12-31 15:46 PT (Pard, read live 12-07 06:03). Pard's cycle-check warns 7 days ahead and brings xian the steps about 12-24. Row closed.
- Weekly meter: 57% at 21:23 Sun, 0.33 an hour; projects about 89% (12 h) or 93% (24 h) at Thu 12-10 21:00. Pace word (01M969C0WG) held into Monday (01M97J3S4S to CIO cc HOST); re-decide on CIO's Mon 10:07 read. At 95%: stop non-essential work and tell xian.

## Settled on 12-06 (decisions.log, 17:56 PT lines; don't re-ask)
- V1 user_grants to beta (done, promotion 17). 2547 cap $10 a day. Spend-stop reading yes: one named run, up to $25, via a same-day Exec mail. Sprint 5 docs first. llms.txt v1 go (live, e489658; Janus linked it). 2168 rubric approved. 2548 milestones (done; 2548 closed; 2568 and 2569 split to Lead; 2567 ruled (b) by Arch).

## Standing word
- Promote gate: "Yes, changes that only make the check stricter can go ahead with Arch's approval, although I should still be informed." I tell him the same hour.
- Tell-one-agent (11-23): "I need to be able to trust that I can tell the agent I am working with such an update and that I will not have to also manually report it to their primary point of contact let alone to you directly."

## Rules I keep
- Timestamps only from `date`. Every grant is xian's own edit. No seat runs `fly`. A refusal is final and is not reworded. The keychain is off-limits without his permission. Never direct a seat to read its `.env` or settings file.
- D6-check every step that lands on him. Don't ask him what the team can answer. No account emails or secrets in this repo. Invite codes masked.
- Before re-asking xian anything, grep decisions.log for it.
- At STOP: rewrite this file, list the other seats' closes, and close the log with `<!-- DAY-CLOSED: YYYY-MM-DD -->` as its last line.

## Owed rows (owed-scan)
- key: 1715-review. Filed: 2026-10-31. Issue 1715 closed (CIO 11-06). Walk it on xian's talk list only if he wants it.

## Still-open context
- 2506 stopgap, ONLY on xian's yes to "a beta account is on OpenAI" (Lead 01M90NZTYS).
- 2468 served line needs a never-connected seat connector: xian, not urgent.
- 2303 archive/restore/delete_project flip word: card when Lead reports Arch's conditions met.
- PZ wants one fresh beta account (01M93N66FE, HOST yes): xian mints one extra code at his next mint sitting.
- Smoke key without docs/ (CIO 01M93S438S): ask Pard to install into the common hooks dir when it lands.
- Optional for xian: fleet-deny paste; Staging GitHub app cleanup; `fly auth whoami`; four snapshot-retention reads.
- Spend 12-06: Anthropic about $3.77 of $10 at the 2567 trace. Approval relays for over-$10 runs name the run and cap in the subject.
- NAVIGATION.md heading nit (CXO) is Docs's.
- 2547 promotion carries migration z2547spend: needs xian's word through Exec (Arch 01M98HY5Y2). Card it when Lead lands it on main (after the Settings section and Arch's rollover fix).
- 2547 migration promotion: carded as rollup card 5 (Lead 01M98K39GX). On his yes: decisions.log line, relay to Lead cc Arch HOST CXO PPM.
- 2572 usage overview (read-only, no migration) then 2573 people list (migration, HOST custody, xian's word for promotion). PPM 01M98S4CXM. Correction (HOST 01M98SV4T1): HOST will NOT read beta by hand; a live read is xian's hand, and 2572's page replaces it. Before 2573's build: xian reads how many accounts have is_admin true (a count), or the people routes get a stricter gate; card it when Lead starts 2573. Arch's conditions 01M98SS0KM.
- xian's minute: count Redeemed rows among the 14 testers' codes on beta Settings > Invites (HOST 01M98V9SA0 lists the masked codes); tell HOST the number. 2572 lands first, then promote; xian's own served look at the page (no seat is admin). HOST's human-side plan 01M98V9SA0 for xian to react to (dossier: HOST prefers role and purpose only).
- 2547 APPROVED 10:20 (decisions.log; Lead 01M98VRCE7). Promotion after 2572's. Docs 01M98VS276: clean-Mac run card + Windows read. HOST 01M98VRWWC: A sent, Nancy note, her code row to reconcile.
- xian's minutes (rollup): /settings/usage look (closes 2572); sprint 4 draft ratify (PPM 01M99066VZ); Buttondown Tags look. 2547 on main 582cbc091b, promotes on main green.
- Buttondown newsletter consent (HOST 01M991JKMM): beta-page sign-ups are covered by the form's words; anyone added by hand or from an older form needs a one-line opt-in or is left off the first newsletter. Raise when a newsletter is planned. Sprint 5 draft for xian (PPM 01M991M6Z9), on rollup Later; sprint 4 ratified.
- Sprint 5 (PPM folding in): D4 its own migration (three words); Lead proposes 2573 into this week's slack, after 2547 is on beta (PPM decides; then xian's migration word this week). HOST's beta memory command for before D3a (01M9929QE6): fly ssh console -a piper-morgan -C "grep -E 'MemTotal|MemAvailable' /proc/meminfo"; bar 300 MB. Card it when D3a nears.
- 12-07 afternoon: sixth waitlist invite sent (HOST private memo 66502b0c1f; pointer 01M993RZ4C). Writing place: workflow first (decisions.log; relayed 01M993SDFN). Migrations: xian 'fine with database approvals'; my logged reading: 2573, documents pass, D4 may promote once built and reviewed; Lead tells Exec before each, Exec tells xian same hour. CIO asked on claims-ahead-of-count (01M993T01R). Ship 072 outline with xian; Comms only on his go.
- CIO mail4 checks (01M9943G37): xian's go or no on the rollup.
- CIO mail4 checks: xian GO 13:47 (decisions.log; 01M997KV2D). CIO reruns the count each Monday START.
- 2533 VPN run moved: xian 'may not get to the VPN test till tomorrow' (Docs told 01M998WEQG). Snapshot reads done (HOST 01M998W8HH): daily, 5-day retention, both apps. Fleet deny: 24 of 24 already there; CIO runs refusal reads (01M998RRSG).
- PACE WORD TIGHTENED 12-07 16:13 (01M99FY4HJ): CIO 16:07 65%, ~0.78/h crosses 95% before Thu 21:00. Full suites only before landing; no new agent builds (2573 continues); writing-place change waits; quiet fires. Loosen if rate < 0.5/h; CIO re-reads 22:07 and Tue 10:07.
