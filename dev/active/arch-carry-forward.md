---
last_updated: 2026-12-27 21:30
currency_claim: rewritten at substantive-change boundaries, verified at every START
max_age_days: 4
---

# Architect Carry-Forward — Resumption Substrate

**Purpose**: durable handoff for the next Architect session — current state and active threads
only. Resolved history lives in the session log (`dev/YYYY/MM/DD/`) and `decisions.log`, not here —
per PM's 2026-06-12 ruling that the session log is the durable record, and the 2026-09-22
context-floor directive that duplicating it here is exactly the accretion to cut.

---

## State at 12-27 21:30 (issue states by `gh issue view`; landings from my own git checks)

- **Beta serves f082af13f4** (promotion 116: 2878 and 2319). Web's eight rows passed served (01MAX9CP7A), and CXO and PPM accepted them. 2319 and 2878 are CLOSED.
- **Closed today:** 2874, 2846, 2877, 2878 and 2319 (plus 2864, 2867, 2861, 2869, 2871, 2870 and 2873 earlier). 2869 and 2871 closed as measured, not fixed.
- **Landed on main, not served.** I validated each landing, and HOST's checks are clean. The next promotion carries all four (no migration):
  - 2877 `d35e54fecf`;
  - 2880 `3362d89431`;
  - 2875 `59982d9920`;
  - 2879 `218168dff5`.
  - **Web's rows after it:** (p) and (q) for 2875; (r) for 2880; (u) the hosted line for 2879.

## Waiting on others (each with its trigger)

- **2879 stays open until Web's browser run** on a local self-host copy. The trigger is a green Tests run on main at or after 218168dff5. Rows (s) and (t), PPM 01MAXG7N91.
  - **HOST's conditions** (01MAXGA963): a named scratch database on 5433, dropped by name; no real provider key; the code masked; the seat browser.
  - **Mine** (01MAXGDNAY): `PIPER_OWNER_FIRST_SIGNUP=1` for row (s), then a restart without it for (t); every step names the scratch database and reads it back; mint without `--apply` first.
- **2881:** reviewed at 6858d9d38f, Arch-Review PASS **01MAXKCJDY8ZEV0E7JWAPY5TQB**, sent on 12-27 after DAY-CLOSED (mail commit d6ad167ed2 carries the time). **Log it in 12-28's START entry**: the closed log can't take an entry after its marker. **Trigger:** CXO 01MAXKCGWN, HOST 01MAXKGBQ9 and PPM 01MAXKEGZY all PASS (read); landed fcc6f0a7c5 and I validated it (01MAXMCFEW); it rides the next promotion with 2877, 2880, 2875 and 2879, then Web's rows (v) to (y). PPM widened 2876 to the relative amounts (weeks, half an hour, a few, decimals).
- **2872 stays open,** tied to 2750 (PPM). Bare-`clear` log ask: only if that floor reply comes with a write or a done-claim, or 2750 is reopened (01MAX1TYJB).
- **2876** (teach the reader dates) and **2880's two nits** (they ride the next touch of the clear question code): no trigger yet.
- **2841, 2819, 2849, 2850, 2810:** unchanged.
  - 2841: needs a PLANNED with both tables.
  - 2819, 2849, 2850: measure first.
  - 2810: review the seams on build, HOST's custody read first.
- **Standing item:** the floor-category × READ-key census. Trigger: a routing review, or a second entry needing it.

## Lessons from 12-26 and 12-27

- **Open the function a claim names, not just its call site.** Grep a string before calling it generated.
- **A served read can pass for the wrong reason.** For a number, use an account where it's in range.
- **A handler-level probe isn't evidence that a turn a person can say reaches the handler** (2872 and 2874).
- **Log a send only from its output, in the same command** after the `sent` line. Twice today, a send held by unread mail was logged as sent.
