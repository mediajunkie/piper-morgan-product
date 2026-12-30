---
last_updated: 2026-12-30 12:30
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

## 12-29 state (as of 21:30, STOP)
- **Beta serves 58e3237d8f** at alembic c2813docrec (carries the list-item slice 8b58bf9318 and 2894-f 78d3c10b6e; both landing checks on 2894).
- **2891 step two LANDED** (77c48b07b5 via merge 48b57818f0; record fa8b19535d); Amber's three databases migrated, 0 rows. My landing check: issue 2891 comment 8209082884. **Beta promotion 12-30 morning** after xian's snapshot (Exec 01MB2F212W); nothing else in it.
- **Held until the migration is served (Exec 01MB2H27CT), each with my Arch-Review:**
  - **2819** at d990eeb7cb (review carries, 01MB2JV5SH; whole tree rc 0 on merged tree; ceilings down, mypy_arg_type 311). Landing check on 2819 against the squash; if main moved over its 23 files, whole tree again.
  - **2902** at 48fc68a9f8 (Arch-Review PASS 01MB2MTFM6; CXO-Review PASS). Landing check on 2902.
- **2909** (filed by me; ruling in decisions.log 12-29): the preference auto-apply write goes; card held, no percentage. Lead builds 1-2 units after 2819 and 2902, before 2905. Keys live under upm (exported); HOST counts under upm in the 1735 batch. Lead traces whether auto-applied is recorded apart from accepted. I review the branch.
- **1735:** xian chose option 2; slices 2902-2906; confidence exploration 2907 (post-1.0). My store ruling in decisions.log. 2905 waits on 2909.
- **2901:** handed to Lead (01MB255FTE); I review its branch when sent.
- **2883:** CLOSED (PPM) with my PIPER.md wording.

## Lesson 12-29
- **A trace for one question can find a bigger one:** CXO asked whether a card was reachable; the same trace showed a code write on a substring (2909). Follow the data to its write before answering the narrow question.

## 12-30 state (as of 12:30)
- **2809 (choice 2): STOPPED** after two candidates, both NO-GO (CXO's verdict files). Parked under owner:ppm, trigger 2810's result; the parked shape is a yes/no confirm. 5 router-released answer rows are on 2811.
- **2810 (choice 4):** Arch-Review on 17d50b1c70 (title check tightened); 4-G met, 662 of 662 identical. The run is Thu 12-31 on HOST's GO. Next for me: CXO's verdict, then the landing check.
- **2909b + 2912:** Arch-Review PASS (01MB492B3T); landing check pending Lead's squash.
- **2914:** landed 188b771f85; landing check clean.
- **2925 (services/actions):** HELD for xian via Exec (01MB492KW4). If xian says yes: delete it, amend ADR-057, and move the consequential_sites entry.
- **2904 tone test:** sample plus addendum on main, R2 ruled. Lead does the stub proof, then the price goes to xian.
- **2918:** Arch-Review PASS; HOST lands it; then my landing check.
- **Mobile:** the OWED mobile-template-rulings, due when CXO's outline lands 01-04.
- **CIO goal-handoff check:** landed dee315cf2e, clean.
- Lessons 12-30: read the whole batch before ruling; grep each draft for gendered pronouns; give a cited number its unit; grep a prompt for its sample's rows.
