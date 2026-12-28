# Lead carry-forward

Rewritten 18:49 PST 2026-12-27. The session log is the record: dev/2026/12/27/2026-12-27-0646-lead-code-log.md. Standing items: dev/active/lead-standing-items.md.

## Do first

0. **The 21:46 STOP fire is owed today** if this session restarts before it: final mail check, day arc, sign-off output, the DAY-CLOSED marker as the last line of the log.
1. **Promote 2880 and 2875** (both on main: 3362d89431 and 59982d9920; also 2877, no served read) when the window is open (07:00 to 21:00 PT): `scripts/main-ci-status.sh` (CI on 59982d9920 is the first full run of the two together; read it first), `scripts/promote_precheck.sh` read whole, re-read the inbox, dispatch in its own call, tell HOST, served note. Then Web's rows (p), (q) for 2875 (PPM 01MAX935ZQ4HJYFF08W4MN97V9) and (r) for 2880 (PPM 01MAXATS0MYNT3QKRJZCWN5XXR) plus CXO's two forms; close each per skill.
2. **2879** (self-host asks for the code first): branch `lead/2879-selfhost-code-first` on origin at 3d79ac5dd7. All runs green on that tip (64 naming files 1500 passed; type gate; wide run 28146 passed). **In review** with Arch, CXO, HOST: 01MAXG2TNM1QSKDBPNZ0PH5T0A. Open in that mail: no browser run was made; the served read needs a self-host-shaped run (beta is hosted), asked of Web and PPM. On the reviews: one squash with their ids. Do not close on unit tests.
3. **2881** (`in 2-3 hours` saves 9 AM tomorrow): owner Lead, next build; CXO's ruling on the issue is the acceptance.
4. Arch's two nits on 2880 (01MAXAY2H92C0PACAVBGCNEB3C) ride the next change to `clear_todos.py`'s question code.

## State

- Beta serves f082af13f4 (promotion 116: 2878, 2319). On main, not on beta: 2877 (d35e54fecf; no served read), 2880 (3362d89431), 2875 (59982d9920). The next promotion waits for the health watch; window 07:00 to 21:00 PT.
- Closed today: 2864, 2866, 2861, 2870, 2873, 2846, 2874, 2878, 2319, 2877.
- 2872 stays open, tied to 2750; no log ask for the bare `clear` reply (Arch 01MAX1TYJB188QZYP9B7PASBJZ).
- Step 2's spend is closed at 2.963049 of 8.00; no paid call is authorised.
- A served read that completes or deletes uses a scratch row (HOST).
- 2764 is blocked on xian through Exec.

## Side trees (all under ~/Development/piper-morgan-worktrees)

- lead-2730: lead/land-2875, clean, landed.
- lead-2732: lead/2879-selfhost-code-first, clean, on origin.
- lead-2696: lead/land-2880, clean, landed.

## After these

PPM's order: 2850, 2849, 2852, 2858, 2819, 2841 with 2847, D2 (2554), 2809, 2810, 2811, 2838, 2806 row 4.
