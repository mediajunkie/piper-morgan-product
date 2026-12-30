---
last_updated: 2026-12-29 18:30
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

## 12-29 threads (as of 09:30 WORK)
- **Beta serves 986ac46252** (read 09:27): carries 2892, 2894 step 1, slice A, 2896 and 2894-b. CXO accepted the served rows (01MB1D6BDY). 2886 and 2896 CLOSED (PPM, 07:33).
- **2894-b** validated at 986ac46252 (01MB1ACRYA). HOST's condition: the echo pin `test_summary_echo_2894.py` is not weakened.
- **Census rulings today (decisions.log):** a list-item key `unescaped_list_item_values` (125, empty allow-list); a third name-keyed proxy key `bare_person_named_values` (scratch walk 315 before overlap; vocabulary in the script; a flooding word is dropped, not allow-listed), with Lead's read as the slice method. Restore and "Added {name}." go first (CXO).
- **Waiting on Lead:** 2893's review mail (38 values, quoted count 116 to 66; the floor's prompt lines allow-listed as prompt text, which needs a pin that they're read by the model, not shown). Then the third-shape slice.
- **Unasked archive:** the gate proceeds on an imperative WRITE in both modes (01MB1DCN6W, agreeing with PPM). Making it ask = DESTRUCTIVE, its own issue if CXO wants it.
- 2898 (sidebar titles) placed by PPM; CXO ruled as typed. Not mine.

## 12-29 threads (as of 12:30 WORK)
- **Landed and validated:** 2893 0c4590a4e8 (issue comment 8196151267, my condition commit 707d1ed3c6 in); 2898 5bc5e83d27 (issue comment 8198883789). Beta serves 4b15832944 (carries 2893).
- **2894-c** (0f5961c822): Arch-Review PASS 01MB1P4657, on Lead's whole-tree rc 0 on the tip before landing (rule 7). HOST Custody-Read 01MB1P6338. When it lands: validate, comment on 2894. Then 2894 keeps: intent_service.py's 17 sites (trigger: their builders move out of the module) and `_shown_value`'s split.
- **Landing-checks trial (R19 cut, 01MB1GQDN0):** live from 2893. Clean landing checks go on the issue; mail only for findings, unserved security fixes, live-store counts, custody changes. CIO reports after 01-05.
- **2891:** Lead builds (owner:lead); I review the migration; the count line goes to Exec via HOST.

## 12-29 threads (as of 15:30 WORK)
- **Landed and validated since 12:30:** 2894-c 311658377c, 2891 step one 9cdae24ed2, 2894-d 1c04c9ae4a (issue comments); link checker 93cd73789e and 96c35ab724 (by mail: no issue). Beta serves c6ab26d7fa (carries 2898, 2894-c, 2891 step one).
- **2891 step two** (lead/migration-d2891dropprofiles 23d31b22f0, PR 2899): Arch-Review PASS 01MB1XTMCH; condition met (Tests run 52624471912 success). Lands only with the beta count at 0 and xian's yes via Exec (agreed 01MB2033YS / 01MB204MCQ). Then: landing check on 2891.
- **2894 open after d:** intent_service.py's 17 sites (trigger: builders move out), template fields the proxy misses, list-item sites (125). Render of multi-line comments: CXO files a hard-break UX issue if Web's row shows them joined.
- **Small-model research:** "cache, never the store" needs one line in the 12-10 ruling; held until xian answers (01MB1S80DS).

## 12-29 threads (as of 18:30 WORK)
- **Beta serves 9d4e513697** (2894 list-item slice served, Lead 01MB29PH9R). 2894-f squash 78d3c10b6e landed and validated (issue comment 8206513131); promoted alone before the migration (HOST 01MB2A6K89).
- **2891:** hold lifted (xian's yes, Exec 01MB2775TM); beta count zero (HOST). Tip ec4f1f9f20, my review carries (14 of 14, 01MB28BMWA). Lead lands and migrates locally tonight; beta promotion probably tomorrow morning, after xian's snapshot (Exec 01MB2C86C7). Then: landing check on 2891 against the squash.
- **2819:** Arch-Review PASS 281032188f (01MB2A4PNA); HOST Custody-Read 01MB2A6K89. Lands after 2891, with the whole tree on the merged tree, the list-item ceiling read as 74. Then: landing check on 2819.
- **1735 personality plan:** final for xian (PPM 01MB299ZSV). My ruling in decisions.log (one store per setting in upm; floor-prompt lines only; learned = proposal). Nothing owed by me.
- **2901:** handed to Lead; I review its branch when sent.
