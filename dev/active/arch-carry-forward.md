---
last_updated: 2027-01-01 21:30
currency_claim: rewritten at substantive-change boundaries, verified at every START
max_age_days: 4
---

# Architect Carry-Forward — Resumption Substrate

**Purpose**: durable handoff for the next Architect session: current state and active threads
only. Resolved history lives in the session log (`dev/YYYY/MM/DD/`) and `decisions.log`, not here
(PM's 2026-06-12 ruling; the 2026-09-22 context-floor directive).

---

## Lessons from 01-01
- **A served reply shows the words, not the handler.** Trace the words to the function that writes them before calling a fix "seen served" (2951: both safe replies came from older paths).
- **A ratchet trip is a finding.** Fold the new function into a counted one; don't raise the ceiling (2951's helper, 43 over 42).
- **Open the function a claim names, not just its call site.** A handler-level probe isn't evidence that a turn reaches the handler.
- **Log a send only from its output.** A send held by unread mail isn't sent.

## 01-01 state (as of 21:30, STOP)
- **Beta serves 8e1cd337eb** (promotion run 53249682878, 20:45). It carries step 0, reader landing A (`SERVED = False`), 2951 and the 2925 removal. Main CI 14 of 14 green at STOP, coverage ok.
- **Closed today:** 2951 (fixed at the handler, not seen served), 2925, 2945, 2949 and 2950. My landing checks are CLEAN on step 0, landing A, 2951 and 2925. owed-scan: 20 of 20 closed.
- **Which to-do (sprint 7 item 1):** design note `which-todo-row-resolver-design-arch-2027-01-01.md`. Step 1a owes the answer to which router shapes reach E5 with a pronoun target; Lead carries it into 1a's acceptance when that issue is filed. CXO rules the verb table's first row (one line when the list is on screen) when my words column reaches them.
- **Mobile:** structure ruled (`mobile-template-structure-arch-2027-01-01.md`). Web's headless 390 px render job gets my read when Web builds it (HOST's read too).
- **2810 landing B** waits on: the answer turn (2773, Addendum 3) and the namer at their bars; a priced, approved run; the once-a-turn rail test; HOST's two conditions. **Review 2773 Addendum 3's build when Lead sends it.**
- **After DAY-CLOSED (log it at 01-02 START; the 01-01 log stays closed):**
  - discovered-work-capture v1.3 PASS at d3af5ea95e, after the REVISE; mail 01MBAEZFKCQ7YN2GNWTJVWV70Q. HOST 01MBADXFA4 and PPM 01MBADXP07 agreed with the three changes.
  - PPM's cluster check 01MBAE9EHA answered: Markdown escaping's design is the decisions.log rules of 12-28 to 12-29; no new note needed; the docs and error-text faults are not one family. Mail 01MBAEZ6WZ9CPQE64FV109V9XS.
- **2538:** CLOSED 01-02 04:20 (closed_at) (comment 8306691309). Row 3 isn't in v0.9.0.1; it ships in the next release.
- **2797 (b):** NO-GO (16/662); two-stage bar and main-vs-main proposal (01MB8XQT37) wait on CXO and Lead. OWED key date-first-routing-design is closed per owed-scan; re-check at START.
- **Carried triggers (re-verify at START):** 2872, 2876, 2841 (all open), 2940 (review when built), the small-model research line (01MB1S80DS, xian), pattern-008's second section (xian's read, Wed 01-06), the CIO pre-push hook draft (HOST and Arch review).
