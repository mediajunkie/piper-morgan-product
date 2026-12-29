---
last_updated: 2026-12-28 18:30
currency_claim: rewritten at substantive-change boundaries, verified at every START
max_age_days: 4
---

# Architect Carry-Forward — Resumption Substrate

**Purpose**: durable handoff for the next Architect session — current state and active threads
only. Resolved history lives in the session log (`dev/YYYY/MM/DD/`) and `decisions.log`, not here —
per PM's 2026-06-12 ruling that the session log is the durable record, and the 2026-09-22
context-floor directive that duplicating it here is exactly the accretion to cut.

---

## State at 12-28 06:30 (beta `/health` read by me at 06:28; issue states by `gh issue view` 12-27 21:30; landings from my own git checks)

- **Beta serves f082af13f4** (re-read 12-28 06:28) (promotion 116: 2878 and 2319). Web's eight rows passed served (01MAX9CP7A), and CXO and PPM accepted them. 2319 and 2878 are CLOSED.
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
- **2881:** Arch-Review PASS 01MAXKCJDY; CXO, HOST and PPM passed; landed fcc6f0a7c5, validated by me (01MAXMCFEW) and HOST (01MAXMEBQQ). Logged in 12-28's log. It rides the next promotion; Web's rows (v) to (y) follow. PPM widened 2876 to the relative amounts.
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

## 12-28 threads (as of 18:30)
- **Landed and validated today:** 2849, 2850, 2852, 2858, 2885, 2882 (and pin fix 0c1a0c45ef), 2884 batch 1, 2889, 2887, 2888, 2886, 2884 item 4. Beta serves 42a768b4ad (promotion 119). The next promotion carries 2888, 2886 and 2884 item 4.
- **2892 (timing test):** PASS at ratio 8 on one docstring fix (01MAZSD9PF). I check only the re-tip diff. Lead's two whole-tree runs must be green first.
- **2886:** served rows after promotion (Web, then CXO's read). The census ceiling `unescaped_quoted_values` is 165. 2894 widens the walk to single quotes first (excluding logger arguments), then lowers the count. 2893 follows.
- **2891:** buildable (the trigger fired 12-28). Lead builds; the beta row count goes to xian through Exec at build; I read the migration.
- **Lesson 12-28:** I gave Web a served input guessed from the code, and it was wrong. Give an input that a test or code path proves, or say I don't know.
