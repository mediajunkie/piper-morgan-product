# Lead carry-forward

Rewritten 18:49 PST 2026-12-27. The session log is the record: dev/2026/12/27/2026-12-27-0646-lead-code-log.md. Standing items: dev/active/lead-standing-items.md.

## Do first

0. **The 21:46 STOP fire is owed today** if this session restarts before it: final mail check, day arc, sign-off output, the DAY-CLOSED marker as the last line of the log.
1. **Promote 2880, 2875 and 2879** (all on main: 3362d89431, 59982d9920, 218168dff5; also 2877, no served read; no migration) when the window is open (07:00 to 21:00 PT): `scripts/main-ci-status.sh` first (CI on the tip is the first full run of the three together), `scripts/promote_precheck.sh` read whole, re-read the inbox, dispatch in its own call, tell HOST, served note. Then Web's rows: (p), (q) for 2875 (PPM 01MAX935ZQ4HJYFF08W4MN97V9), (r) for 2880 (PPM 01MAXATS0MYNT3QKRJZCWN5XXR), (u) for 2879 on beta. Close 2880 and 2875 per skill on those.
2. **2879 stays open** for Web's self-host-shaped browser run (rows (s), (t) in PPM 01MAXG7N912R1075A3KSMMKTEM), under HOST's conditions (01MAXGA9638T5MVCNG4JCB18SQ) and Arch's (01MAXGDNAYJTGDHQRSX8YRSYW1). Web runs it from main at or after 218168dff5 once Tests is green (landing note 01MAXH2BDCGB3XYAF4KXF6GDZJ). Close only on the quoted browser rows and CXO's judgement.
3. **2881** (an `in …` amount the reader does not read asks and saves nothing): built in ../lead-2696 on `lead/2881-unread-time-amount`, local commit 6858d9d38f, not pushed. Rulings: CXO 01MAXGBNPHGNXMJXH0CF1ZYV01 (the line, the pins), Arch 01MAXGDXDYJ5BVSQ3TGZ7HQTGK (the helper shape), PPM 01MAXGBH0617RBHMEK40H68M8B (Web rows (v), (w)). Pins with 2319's file 84 passed; with the check off 10 fail; the 115 naming files plus both enforcement files rc 0, 3959 passed. A wide run was started on that commit, writing /private/tmp/claude-501/s/864106691684/scratchpad/m1227/wide2881.txt (type gate output in mypy2881.txt beside it); if it has no pytest summary line, rerun. **Owed:** push the branch, review mail to Arch (helper and the two call sites) and CXO (rendered turns), with these as-it-falls rows said plainly: `in 3 weeks`, `in half an hour`, `in a few minutes`, `in 1.5 hours` now ask (the reader reads none of them; before, each saved 9 AM tomorrow); `put the cake in for 2 hours` does not ask; I added `min`, `mins`, `hr`, `hrs` to Arch's unit list. Then squash, promote, Web rows.
4. Arch's two nits on 2880 (01MAXAY2H92C0PACAVBGCNEB3C) ride the next change to `clear_todos.py`'s question code.

## State

- Beta serves f082af13f4 (promotion 116: 2878, 2319). On main, not on beta: 2877 (d35e54fecf; no served read), 2880 (3362d89431), 2875 (59982d9920), 2879 (218168dff5). The next promotion waits for the health watch; window 07:00 to 21:00 PT.
- Closed today: 2864, 2866, 2861, 2870, 2873, 2846, 2874, 2878, 2319, 2877.
- 2872 stays open, tied to 2750; no log ask for the bare `clear` reply (Arch 01MAX1TYJB188QZYP9B7PASBJZ).
- Step 2's spend is closed at 2.963049 of 8.00; no paid call is authorised.
- A served read that completes or deletes uses a scratch row (HOST).
- 2764 is blocked on xian through Exec.

## Side trees (all under ~/Development/piper-morgan-worktrees)

- lead-2730: lead/land-2875, clean, landed.
- lead-2732: lead/land-2879, clean, landed.
- lead-2696: lead/2881-unread-time-amount, local commit, not pushed. Mine; do not discard.

## After these

PPM's order: 2850, 2849, 2852, 2858, 2819, 2841 with 2847, D2 (2554), 2809, 2810, 2811, 2838, 2806 row 4.
