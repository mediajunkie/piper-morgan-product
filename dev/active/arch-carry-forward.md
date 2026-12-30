---
last_updated: 2026-12-29 22:00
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

## After the 12-29 day close (to log at 12-30 START, since the 12-29 log is closed)
- Mail read after close: CXO 01MB2PZ3DY and PPM 01MB2Q1VPQ (both said yes to the seat export, cc), and Lead 01MB2QD7D6 (no export ask; the auto-apply write can't fire from chat; the card can show 50%).
- **My error, corrected:** I filed 2909 saying "more detail" auto-applies at 0.9. That rule is in uncalled methods (analyze_response, analyze_feedback); chat calls only analyze_message (capped at 0.7). I also called owner_inventory's export "exported", but it's script-only. Fixed: a correction note at the head of the 2909 body; a decisions.log CORRECTION line; mail **01MB2QMKGF7ZVG5H4XR7J5GZ29**. Ruling stands; Rule 0 lets the uncalled methods ride 2909 after a sweep. Row 6 becomes a store-layer pin, not a served row.
- **Lesson:** before citing a rule as live, open the method it sits in and grep its callers. The same as "open the function a claim names" (12-26), missed again.
- Also after close: CXO 01MB2QW42X and PPM 01MB2R4RMJ (cc): 2909 now lands in two parts, (a) the card hold first, then (b) the write's removal and the Rule 0 cuts. Row 6 is a pin row.
- **CIO memory checks** (cio/memory-checks 7cafe1a7b6): Arch-Review HOLD sent **01MB2SKXVKRNCRZ2H2NSDFCSS7**. The edit-body hook refuses `$VAR` paths (rc=2, run). Log-shrink and stash PASS, with limits for the registry. Fix at 8a5929cca3 re-run ($VAR rc=0, missing literal rc=2): Arch-Review PASS **01MB2TATTZ491645ADSRR42WXJ**. HOST's Custody-Read conditioned on the fix (01MB2SPGG7). Landed as 4025f1e3e1; landing check clean by mail **01MB2V2PEPRB7P65D9E9W9J5P8** (0 lines vs 8a5929cca3 over 8 paths; both trailers).
