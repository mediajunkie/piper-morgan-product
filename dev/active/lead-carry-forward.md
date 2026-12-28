# Lead carry-forward

Rewritten 21:51 PST 2026-12-27. The session log is the record: dev/2026/12/27/2026-12-27-0646-lead-code-log.md. Standing items: dev/active/lead-standing-items.md.

## Do first

1. **Promote 2880, 2875, 2879 and 2881** (all on main: 3362d89431, 59982d9920, 218168dff5, fcc6f0a7c5; also 2877, no served read; no migration) when the window is open (07:00 to 21:00 PT). The Tests run on fec4fb9db5 (2880, 2875, 2879 together) completed success before STOP; **CI on fcc6f0a7c5 (with 2881) was not read**: `scripts/main-ci-status.sh` first. Then `scripts/promote_precheck.sh` read whole, re-read the inbox, dispatch in its own call, tell HOST, served note. Then Web's rows: (p), (q) for 2875 (PPM 01MAX935ZQ4HJYFF08W4MN97V9), (r) for 2880 (PPM 01MAXATS0MYNT3QKRJZCWN5XXR), (u) for 2879, (v), (w), (x), (y) for 2881 (PPM 01MAXKEGZY3MN8CR714HFGBJXF). Close 2880, 2875 and 2881 per skill on those.
2. **2881 landed after the 12-27 log was closed** (reviews arrived by mail wake after STOP): one squash fcc6f0a7c5 with Arch-Review 01MAXKCJDY8ZEV0E7JWAPY5TQB, CXO-Review 01MAXKCGWN6PMPTQKXN2KWZTX0, Custody-Read 01MAXKGBQ9D9K3GMHPS4Q64229; equality check read before the push (4 files equal 6858d9d38f; nothing differs under services, tests, web, templates, scripts); custody 1 commit, 0 guard touches; push rc 0. Landing note 01MAXM594QVD08H06HD9VA4AYK. **Tomorrow's first log entry records this**, since nothing may follow the day-closed marker. PPM widened 2876 to the relative amounts that now ask (weeks, half an hour, a few minutes, decimals).
3. **2879 stays open** for Web's self-host-shaped browser run (rows (s), (t) in PPM 01MAXG7N912R1075A3KSMMKTEM), under HOST's conditions (01MAXGA9638T5MVCNG4JCB18SQ) and Arch's (01MAXGDNAYJTGDHQRSX8YRSYW1), from main at or after 218168dff5 once Tests is green (landing note 01MAXH2BDCGB3XYAF4KXF6GDZJ). Close only on the quoted browser rows and CXO's judgement.
4. Arch's two nits on 2880 (01MAXAY2H92C0PACAVBGCNEB3C) ride the next change to `clear_todos.py`'s question code.
5. A habit to keep: an equality check before a landing push goes in its own call and is read first (the 2875 landing went out before I read it; the difference was 2880 only).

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
- lead-2696: lead/land-2881, clean, landed.

## After these

PPM's order: 2850, 2849, 2852, 2858, 2819, 2841 with 2847, D2 (2554), 2809, 2810, 2811, 2838, 2806 row 4.
