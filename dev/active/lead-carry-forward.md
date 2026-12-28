# Lead carry-forward

Rewritten 18:49 PST 2026-12-27. The session log is the record: dev/2026/12/27/2026-12-27-0646-lead-code-log.md. Standing items: dev/active/lead-standing-items.md.

## Do first

0. **The 21:46 STOP fire is owed today** if this session restarts before it: final mail check, day arc, sign-off output, the DAY-CLOSED marker as the last line of the log.
1. **Promote 2880, 2875 and 2879** (all on main: 3362d89431, 59982d9920, 218168dff5; also 2877, no served read; no migration) when the window is open (07:00 to 21:00 PT): `scripts/main-ci-status.sh` first (CI on the tip is the first full run of the three together), `scripts/promote_precheck.sh` read whole, re-read the inbox, dispatch in its own call, tell HOST, served note. Then Web's rows: (p), (q) for 2875 (PPM 01MAX935ZQ4HJYFF08W4MN97V9), (r) for 2880 (PPM 01MAXATS0MYNT3QKRJZCWN5XXR), (u) for 2879 on beta. Close 2880 and 2875 per skill on those.
2. **2879 stays open** for Web's self-host-shaped browser run (rows (s), (t) in PPM 01MAXG7N912R1075A3KSMMKTEM), under HOST's conditions (01MAXGA9638T5MVCNG4JCB18SQ) and Arch's (01MAXGDNAYJTGDHQRSX8YRSYW1). Web runs it from main at or after 218168dff5 once Tests is green (landing note 01MAXH2BDCGB3XYAF4KXF6GDZJ). Close only on the quoted browser rows and CXO's judgement.
3. **2881** (an `in …` amount the reader does not read asks and saves nothing): ruled (a) by CXO 01MAXGBNPHGNXMJXH0CF1ZYV01 (the line and the pins), Arch 01MAXGDXDYJ5BVSQ3TGZ7HQTGK (one helper `unread_time_amount`, asked first in `parse_reminder_time` and the consent gate, returns None when the reader reads the phrase alone, reuse 2319's marker with a kind), PPM 01MAXGBH0617RBHMEK40H68M8B (Web rows (v), (w)). My read of the reader is on the issue (comment 8139653350). Build next.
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
- lead-2696: lead/land-2880, clean, landed.

## After these

PPM's order: 2850, 2849, 2852, 2858, 2819, 2841 with 2847, D2 (2554), 2809, 2810, 2811, 2838, 2806 row 4.
