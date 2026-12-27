# Lead carry-forward

Rewritten 11:16 PST 2026-12-27. The session log is the record: dev/2026/12/27/2026-12-27-0646-lead-code-log.md. Standing items: dev/active/lead-standing-items.md.

## State

- **Beta** serves 10a5c8d640 (promotion 113, run 52156341280): 2867, 2866, the 2864 pin. HOST recorded it (01MAWEBPM5556W4EZ480J2FX4Y).
- **2870** landed on main as 1fe78c1b4a, not on beta. Next promotion needs: Tests success on the tip it carries (run 52157085918 was in progress on ef76f73ceb), the health watch, the precheck READY read whole, the inbox re-read, then the dispatch in its own call, inside 07:00 to 21:00 PT. Then Web reads PPM's three rows (01MAWDGM8H5HGSVC8M3SBY4FH4) and it closes.
- **2867** is served. Its close waits for one more Web read I asked for (01MAWES8VXC5TZZGBPFJNV9RXP): `complete 2` and `delete 9` with no list shown on web-seed-1386, where a saved reminder is due. Web's first reads (01MAWEMMDXBSHE6156DYVPTHAY) used an overdue to-do, which never selected the changed pool.
- **2861** closed as not reproduced (3 of 3 on beta), comment 8128324380.
- **Corpus rows for 2869 and 2871**: branch lead/2869-2871-corpus-rows at d765494c39, pushed, in review with Arch (01MAWEK13TT9PNS8GHMV64AV9N). Lands as one squash with Arch's mail id.
- **Step 2 (paid)**: PLANNED sent to HOST and CXO (01MAWEX714KB40KGEK8H0QS0XX): an additive example on complete_todo, two arms, ceiling 8.00. **No call is authorised.** Needs HOST's GO, CXO's words for the example, and the rows landed first.
- **2872**: branch lead/2872-due-reminders-heading, local commit fae04bddd7 in ../lead-2730, not pushed. Wide run in background (output in the session scratch folder, m1227/wide2872.txt, status in wide2872.status). Then: mypy gate, branch push, review mail to Arch and CXO (new words), squash.
- To tell CXO with the 2872 review: with a reminder due, `clear my to-dos` lists only the due reminder under the 2768 opening; with none due, `clear 2` lists only the reminders. Measured, not changed.

## Waiting on others

- Web: the 2867 read above. Arch: corpus rows review. HOST and CXO: the step 2 PLANNED.
- seat-tester-1 has one row left completed by a served read (`send the invites`); no route reopens a to-do (issue 1931). Proposed to PPM and HOST: record the new baseline (9 rows, 4 open, completed 5).
- 2764 is blocked on xian through Exec (unchanged today).

## After these

PPM's order: the rest of 2854's table, 2846, 2850, 2849, 2852, 2858, 2819, 2841 with 2847, D2 (2554), 2809, 2810, 2811, 2838, 2806 row 4.
