---
last_updated: 2026-12-31 21:28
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

## Open on a trigger (gh state re-read 12-29 06:27)
- **2872** (open, tied to 2750, PPM): bare-`clear` log ask only if that floor reply comes with a write or a done-claim, or 2750 reopens (01MAX1TYJB).
- **2876** (open): teach the reader dates, widened by PPM to relative amounts; no trigger yet.
- **2841** (open): needs a PLANNED with both tables.
- **2810** (open, on standing items): review the seams on build, HOST's custody read first.
- **Small-model research:** "cache, never the store" needs one line in the 12-10 ruling; held until xian answers (01MB1S80DS).

## 12-31 state (as of 21:27, STOP)
- **Beta serves c9d5df719b** (promotion run 53074706295, 18:20). Main CI 14 of 14 green at STOP.
- **Served and met today:** 2937 verb-first (day-first half rides 2797 (b)); 2939 interim line (issue stays open for the sprint 6 lever, 01MB75H3AA); 2938 (CLOSED). 2934 and 2683 closed by Lead. Every 12-31 OWED is closed (owed-scan: 10 of 11 closed; the open one is mobile-template-rulings).
- **2797 (b) stage 2:** tip dee459d986; my stage 1 PASS carries (01MB7KH44J; services hunk identical to 4fa5090697). HOST gives the GO at their first fire after midnight (01MB7KMJ9Y), about $4.76. If Lead re-merges again, re-check the services hunk. Then read the result against the bar.
- **2940** (Secret Scan status wording, HOST filed): review when built.
- **2773 and the 2939 lever bars:** wait on xian's 2810 answer through Exec.
- **2810:** stopped at 13:58; goal 1 met in part; R-2026-12-31-a limits in decisions.log.
- **Mobile:** OWED mobile-template-rulings when CXO's outline lands (due 01-04).
- **Carried triggers (re-verify at START):** 2872, 2876, 2841, small-model research line (01MB1S80DS), 2925 count (HOST/xian), 2683 build and price, 2931 served read.
- Lesson 12-31: a test-only fix on main doesn't redeploy staging, so the promotion gate can still read the red commit; check which commit staging serves before calling a promotion blocked.
- 01-01: 2797 (b) NO-GO (16/662). Proposed two-stage bar + free main-vs-main (01MB8XQT37), waiting on CXO and Lead. 2533 row 1: my half is in; the tick waits on Docs fixing the step 4 refusal claim (01MB8XP0Y0).
- 01-01 OWED key: date-first-routing-design (Filed 2027-01-01): propose after the main-vs-main noise count.
- 01-01 OWED key: 2944-words-landing-check (Filed 2027-01-01): three files vs 372bed21cf.
- 01-01 OWED key: 2945-ratchet (Filed 2027-01-01): built on side branch arch/2945-row-ratchet (562e6c4b71), review asked of HOST and Lead (01MB9FBCJQ). Land when reviewed; fix the issue body's baseline (654, not 428); decisions.log line at landing. By 2027-01-04.
- 01-01 OWED key: step0-build-review (Filed 2027-01-01): review Lead's build after tests re-pointed per Addendum 1 (rulings 01MB9EQ0EP). Trigger: Lead's review mail.
- 01-01: 2944 squash 701e6877ad is NOT on origin/main yet (checked in the 12:27 fire); landing check waits on Lead's landing.
- 01-01: refactor list on main (decided-in-too-many-places-list-arch-2027-01-01.md); PPM's sprint7-shape on 01-07 uses it. CXO writes item 1 and 3 words when each has a design (01MB9E4GRK, 01MB9F8802: complete vs delete lines, 3 situations + ambiguous at 1812/2399).
- 01-01: pre-push hook for tests-first branches is CIO's draft; HOST and Arch review (HOST's terms 01MB9ETJ6R).
- 01-01: pattern-008 second section waits on xian's read of the joined study (Wed 01-06).
