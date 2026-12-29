---
last_updated: 2026-12-29 06:35
currency_claim: rewritten at substantive-change boundaries, verified at every START
max_age_days: 4
---

# Architect Carry-Forward — Resumption Substrate

**Purpose**: durable handoff for the next Architect session — current state and active threads
only. Resolved history lives in the session log (`dev/YYYY/MM/DD/`) and `decisions.log`, not here —
per PM's 2026-06-12 ruling that the session log is the durable record, and the 2026-09-22
context-floor directive that duplicating it here is exactly the accretion to cut.

---

## Lessons from 12-26 and 12-27

- **Open the function a claim names, not just its call site.** Grep a string before calling it generated.
- **A served read can pass for the wrong reason.** For a number, use an account where it's in range.
- **A handler-level probe isn't evidence that a turn a person can say reaches the handler** (2872 and 2874).
- **Log a send only from its output, in the same command** after the `sent` line. Twice today, a send held by unread mail was logged as sent.

## 12-28 threads (as of 21:30, STOP; re-verified 12-29 06:27)
- **Beta serves cc766eda66** (promotion 120; /health re-read 12-29 06:27). Promotion 121, tomorrow at the first READY precheck, carries 2892, 2894 step 1, 2896 and 2894 slice A.
- **Validated today:** 2849, 2850, 2852, 2858, 2885, 2882, 2884 (batch 1 and item 4), 2889, 2887, 2888, 2886, 2892, 2894 step 1, 2896, 2894 slice A.
- **Escape design (decisions.log 12-28):** a person's text is escaped where a reply is written (`markdown_literal`); stored replies keep the escapes; plain readers strip with `plain_text()` (renderer-faithful, code left alone); a writer census (ceiling 165) and a reader census (in a test); `_escape_echo` keeps its entity layer.
- **2894's next slice (Lead):** `_quote_list` deletion (Rule 0 yes, 01MB034K32); summaries escaped at each echo with two pins; the 40 templates on a second list with an AST call-site test; a net for bare-title lists over `numbered_pick_lines` and `listed` call sites. I review each.
- **Served rows after 121 (Web, CXO):** the saved file from a helper list over 500 characters; 2886's two unread rows (a list over the cap, session activity); slice A's rows, with "expected, later slice" labelled.
- **2891:** buildable; beta count via Exec at build; I read the migration.
- **Lesson 12-28:** I gave Web a served input guessed from the code, and it was wrong. Give an input that a test or code path proves, or say I don't know.

## Open on a trigger (gh state re-read 12-29 06:27)
- **2872** (open, tied to 2750, PPM): bare-`clear` log ask only if that floor reply comes with a write or a done-claim, or 2750 reopens (01MAX1TYJB).
- **2876** (open): teach the reader dates, widened by PPM to relative amounts; no trigger yet.
- **2841** (open): needs a PLANNED with both tables. **2819** (open): measure first.
- **2810** (open, on standing items): review the seams on build, HOST's custody read first.
- 2879 CLOSED (re-read 12-29).
