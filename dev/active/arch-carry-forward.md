---
last_updated: 2026-12-28 21:30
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

## 12-28 threads (as of 21:30, STOP)
- **Beta serves cc766eda66** (promotion 120). Promotion 121, tomorrow at the first READY precheck, carries 2892, 2894 step 1, 2896 and 2894 slice A.
- **Validated today:** 2849, 2850, 2852, 2858, 2885, 2882, 2884 (batch 1 and item 4), 2889, 2887, 2888, 2886, 2892, 2894 step 1, 2896, 2894 slice A.
- **Escape design (decisions.log 12-28):** a person's text is escaped where a reply is written (`markdown_literal`); stored replies keep the escapes; plain readers strip with `plain_text()` (renderer-faithful, code left alone); a writer census (ceiling 165) and a reader census (in a test); `_escape_echo` keeps its entity layer.
- **2894's next slice (Lead):** `_quote_list` deletion (Rule 0 yes, 01MB034K32); summaries escaped at each echo with two pins; the 40 templates on a second list with an AST call-site test; a net for bare-title lists over `numbered_pick_lines` and `listed` call sites. I review each.
- **Served rows after 121 (Web, CXO):** the saved file from a helper list over 500 characters; 2886's two unread rows (a list over the cap, session activity); slice A's rows, with "expected, later slice" labelled.
- **2891:** buildable; beta count via Exec at build; I read the migration.
- **Lesson 12-28:** I gave Web a served input guessed from the code, and it was wrong. Give an input that a test or code path proves, or say I don't know.
