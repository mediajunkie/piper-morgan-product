# Lead carry-forward

Rewritten 2026-12-18 12:43 PST. Log: `dev/2026/12/18/2026-12-18-0509-lead-code-log.md`. Standing items hold the durable rows; this is the state a resumed session needs.

## Served
- Beta serves `25ae018d59` (promotion run 50364985166). No migration since `b2651split`.

## On main, not yet served
- Log line (`4005d4c760`), standup and conversations census (`e0aa6e2f09`), **2707** removal (`8b2587f38d`).

## Ready, waiting on a green main (push gate refuses code while main is red)
- **Census step 3:** merged locally in the lead tree as `709f964029` (branch `lead/2159-step3-kept-keys` `061cb50986`; Arch 01MA5C82SMH576EGKRH3DPFRY6, HOST 01MA5CABPFQZRCXQ4DB76WWFZR; suite 24984 passed). Push with `MAX_RETRIES=10 scripts/push-main.sh`.
- **2713** (timing tests assert a median): `lead/2713-median-timing` `049f6fd5c4`, pushed, at Arch for the one review (01MA5E8SCPFR5WNGMX8DSJ39T1). Routine.
- **2710** (hard rule 9; neutral in public; NO pushed branch): local in `../lead-2696` on `lead/2710-row-linkage`, `ded292ecbd`. Both passes (HOST 01MA5DEFRS5HZW6FVYGWEBRQXC, Arch 01MA5DFRZ1WK7042QQ0M583YGG); suite 24980 passed; mypy at ceiling. Goes straight to main with the promotion behind it. Review files: `../lead-kept-2568/review-2710/`. Arch's size condition: past about two million rows on beta, split the statement before it serves (HOST's count is with xian via Exec). After it serves: HOST asks for one served read; then the public write-up on the issue.
- **Main's red:** GitHub checkout failures on Actions (network errors, no test ran); re-run with `gh run rerun <id> --failed`. Tests run 50376464677 on `8b2587f38d` was on its third attempt.

## Then
- **One promotion** carrying 2707, the census, 2713 and 2710: `scripts/promote_precheck.sh` read whole, re-read the inbox, dispatch in a separate command. No code push while it runs. Then: served hash to Arch, HOST, Web, CXO, PPM; Web reads the to-do page (no Share control, no dead link) for CXO; close 2707 per skill.
- **2712:** remove the two knowledge write routes with delete-module-safely (PPM 01MA5B3RVQYSK629A3RMJB9RAN; HOST reads, Arch reviews). Name in the diff that the graph then has no writer; five code constructions of the to-do service, none passes a knowledge service.
- **Key-prefix change** (HOST's go, after 2710 serves): record provider and pass or fail only; grep readers of the stored field first and name them (Arch).
- **2159 step 3 remainder:** 16 JSON columns wait on counts (HOST to Exec to xian) or the turn-column ruling; README build with CXO's sentences (01MA59QPYG73KACHRAVWX24BD7, 01MA549XJFX4ZZERBWD9TZ57GW); composition read of the standup generator before delivery.
- 2704 waits for PPM's sprint 5 set (12-24). 2703 migration branch (local `52bca5df7d`) waits for xian's counts and word. 2580 step 3 (`lead/2580-step3-reminders` was local in `../lead-2696`; that tree is now on the 2710 branch). 2698 open, no fourth wording.

## Lessons from today worth keeping in view
- A mail id, a file path and a count are copied from output, never typed. Refresh the mail-id list before checking ids.
- A sizing claim is a guess until the plan is read: run `EXPLAIN ANALYZE` before mailing one.
- A subagent's trace is spot-checked at the source before it is mailed, and the mail says which claims were re-read.
- A key literal with a single-writer guard is never spelled in a note; point at its home.
- One heavy process at a time includes the ten-second test runs.

## Spend ledger (09:28 read; nothing spent since)
Anthropic day $4.8072 (month $47.2745); OpenAI day $0.8032 (month $15.8924). A PLANNED mail to HOST precedes every keyed run, on a fresh read.

## Blocked on others
- 2683 close (xian's turn); 2614 close (xian's MCP app deploy, via Exec); 2692 (site page 404); closes of 2653, 2640, 2643, 2661, 2647, 2610 item 1 on HOST's served reads; 2267 (owner:web, blocked on xian).
