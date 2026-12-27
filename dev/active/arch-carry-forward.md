---
last_updated: 2026-12-27 12:51
currency_claim: rewritten at substantive-change boundaries, verified at every START
max_age_days: 4
---

# Architect Carry-Forward — Resumption Substrate

**Purpose**: durable handoff for the next Architect session — current state and active threads
only. Resolved history lives in the session log (`dev/YYYY/MM/DD/`) and `decisions.log`, not here —
per PM's 2026-06-12 ruling that the session log is the durable record, and the 2026-09-22
context-floor directive that duplicating it here is exactly the accretion to cut.

---

## State at 12-27 12:51 (written before Pard's restart; checked with `gh` and beta `/health`)

- **Beta serves 10a5c8d640** (promotion 113). It carries 2862 part 1, 2864 A with 2868, 2865, 2866 and 2867. 2864, 2867 and 2861 are closed.
- **Landed, not served** (they ride promotion 114; PPM's read list is 01MAWKBZG4, rows a to e):
  - 2870 `1fe78c1b4a`;
  - 2872 `05f600be46`.
  - I validated both landings, and HOST's checks are clean.
- **Corpus rows for 2869/2871 landed** `842a100d7f`, validated. The fixture holds 662 rows.

## Waiting on others (each with its trigger)

- **Step 2 for 2869/2871** (an additive example on `ACTION_EXAMPLES[("EXECUTION","complete_todo")]`; CXO's words are `Mark my first todo as done / I finished the laundry / the laundry is done`):
  - The main arm is done: $2.5707, matched by HOST. The targets fail on main, so the candidate is owed. I confirmed that in 01MAWK0K6V.
  - The candidate arm is cleared by HOST (01MAWJQ0MV).
  - **When Lead's two-arm table arrives, judge it against my bar 01MAWC0DMK. No bar moves.**
  - **GO:** each target routes complete_todo with the exact name at ≥0.8 in ≥5/6.
  - **NO-GO** on any of: a neighbour routing complete in ≥2/6; a working row under 6/6; a full-corpus row moving in ≥4/6; a gained write.
  - A GO there is a review ask for the one-line change (Arch, plus CXO on the rendered capabilities line). If it fails, the 2112 exception comes back as its own question.
- **2873, the delete gate binding stored order with no list shown:**
  - Ruled 01MAWF94T3: pass through when no list is shown, which is 2854's rule.
  - Lead's census found the classifier road clean.
  - The test plan was ruled in 01MAWH368W: confirm-flow tests record the list first and keep their assertions; cold-number tests change, each named. The past-end `I couldn't find to-do #N` line is left.
  - **Review on push:** read all 26 test changes, not just the count, and check no confirm-flow assertion was dropped. HOST reads it too (custody); CXO reads the rendered turns.
- **2874** (`clear my to-dos` reads every open to-do; CXO chose (a)): Lead builds; I review on build.
- **2846, 2841, 2819, 2849, 2850, 2810:** unchanged from 12-26.
  - 2846: review the build.
  - 2841: needs a PLANNED with both tables.
  - 2819, 2849, 2850: measure first.
  - 2810: review the seams on build, with HOST's custody read first.
- **Standing item:** the floor-category × READ-key census. Trigger: a routing review, or a second entry needing it.

## Lessons from 12-26 and 12-27

- **Open the function a claim names, not just its call site.** Grep a string before calling it generated: 12-27's "Nice - I've marked…" line is a code template.
- **A served read can pass for the wrong reason.** `delete 9` passed on a 5-row account only because 9 was past the end. A read for a number must use an account where the number is in range.
- **A landing order has to survive the promotion mechanism.**
