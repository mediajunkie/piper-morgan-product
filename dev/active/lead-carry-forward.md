# Lead carry-forward

Rewritten 18:49 PST 2026-12-27. The session log is the record: dev/2026/12/27/2026-12-27-0646-lead-code-log.md. Standing items: dev/active/lead-standing-items.md.

## Do first

1. **Close 2878 and 2319** on Web's served rows (asked 01MAX882YPZTJ16Z8GRSV8A39V): rows (l) to (n) for 2878, (h) to (k) and (o) for 2319. Per skill close-issue-properly. Then tick 2854's rows.
2. **Close 2877** (landed d35e54fecf) when the Tests run on main's tip is green; no served read.
3. **2880** (clear question bullets above five): branch `lead/2880-clear-question-bullets` in ../lead-2696, committed LOCALLY as 9b1f42e2f5, not pushed. A wide run was started during the evening WORK fire, writing to /private/tmp/claude-501/s/864106691684/scratchpad/m1227/wide2880.txt and was at 9% when Pard's restart notice came (18:58 PST). After a restart: if that file ends with a pytest summary line and no `^FAILED`, use it; otherwise rerun the wide run (nothing else beside it). Then push the branch, review mail to Arch and CXO (rendered turns; one 2878 assertion changed and named in the commit), squash, promote, Web read.
4. **2875** (two repositories ask): ../lead-2730 on `lead/2875-two-repos-ask`, committed LOCALLY as wip c4b7de1077, not pushed. CXO's ruled statement (01MAX8S1DVT9S4WVN48DJ0VRSX) and Arch's ruling (01MAX8GP179CGNS05ZD39M46P0) are applied but NOT YET RUN. Owed: the pin file, the narrow run (both enforcement files must pass untouched), mypy gate, wide run, amend the wip message into a real one, push, review (Arch, CXO has passed the behaviour and reads the rendered turns, HOST for the write path), squash.
5. **2879** (self-host setup): nothing built. Gate list and four design questions sent to CXO, Arch, HOST: 01MAX91E5WN25W5Q2NHENAWQKV. Build on their answers.
6. A waiter on the Tests run for main's tip after 2877's landing was running in the old session; after a restart read `scripts/main-ci-status.sh` instead.

## State

- Beta serves f082af13f4 (promotion 116: 2878, 2319). On main, not on beta: 2877 (d35e54fecf). The next promotion waits for the health watch; window 07:00 to 21:00 PT.
- Closed today: 2864, 2866, 2861, 2870, 2873, 2846, 2874.
- 2872 stays open, tied to 2750; no log ask for the bare `clear` reply (Arch 01MAX1TYJB188QZYP9B7PASBJZ).
- Step 2's spend is closed at 2.963049 of 8.00; no paid call is authorised.
- A served read that completes or deletes uses a scratch row (HOST).
- 2764 is blocked on xian through Exec.

## Side trees (all under ~/Development/piper-morgan-worktrees)

- lead-2730: lead/2875-two-repos-ask, wip commit c4b7de1077, local only. Mine; do not discard.
- lead-2696: lead/2880-clear-question-bullets, commit 9b1f42e2f5, local only.
- lead-2732: lead/land-2877, clean, landed.

## After these

PPM's order: 2850, 2849, 2852, 2858, 2819, 2841 with 2847, D2 (2554), 2809, 2810, 2811, 2838, 2806 row 4.
