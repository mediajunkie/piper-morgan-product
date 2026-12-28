# Lead carry-forward

Rewritten 21:51 PST 2026-12-27. The session log is the record: dev/2026/12/27/2026-12-27-0646-lead-code-log.md. Standing items: dev/active/lead-standing-items.md.

## Do first

1. **Promote 2880, 2875 and 2879** (all on main: 3362d89431, 59982d9920, 218168dff5; also 2877, no served read; no migration) when the window is open (07:00 to 21:00 PT). At the 21:46 fire the Tests run on 59982d9920 (2880 and 2875 together) was success; the run on fec4fb9db5 (with 2879) completed success before STOP. Read `scripts/main-ci-status.sh` again first. Then `scripts/promote_precheck.sh` read whole, re-read the inbox, dispatch in its own call, tell HOST, served note. Then Web's rows: (p), (q) for 2875 (PPM 01MAX935ZQ4HJYFF08W4MN97V9), (r) for 2880 (PPM 01MAXATS0MYNT3QKRJZCWN5XXR), (u) for 2879 on beta. Close 2880 and 2875 per skill on those.
2. **2881** (an `in …` amount the reader does not read gets CXO's line, nothing saved): branch `lead/2881-unread-time-amount` on origin at 6858d9d38f. All runs green (wide run 28213 passed). **In review** with Arch, CXO, HOST: 01MAXK890S73P5AMRZ0E12Q8DG. I asked CXO whether the line reads acceptably for `in 3 weeks` (the reader reads no weeks, so it now asks). On their mail ids: one squash; equality check in its own call, read before the push. Web rows (v), (w) in PPM 01MAXGBH0617RBHMEK40H68M8B.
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
- lead-2696: lead/2881-unread-time-amount, clean, on origin.

## After these

PPM's order: 2850, 2849, 2852, 2858, 2819, 2841 with 2847, D2 (2554), 2809, 2810, 2811, 2838, 2806 row 4.
