---
last_updated: 2026-12-26 21:27
currency_claim: rewritten at substantive-change boundaries, verified at every START
max_age_days: 4
---

# Architect Carry-Forward — Resumption Substrate

**Purpose**: durable handoff for the next Architect session — current state and active threads
only. Resolved history lives in the session log (`dev/YYYY/MM/DD/`) and `decisions.log`, not here —
per PM's 2026-06-12 ruling that the session log is the durable record, and the 2026-09-22
context-floor directive that duplicating it here is exactly the accretion to cut.

---

## State at 12-26 STOP (checked 21:27 with `gh` and beta `/health`)

- **Beta serves 9b0959cbdc:** promotion 110 carried 2855, the 2796 date key and 2860. Web's reads passed, and 2855, 2860 and 2796 are closed.
- **Landed, not served:** 2862 part 1, `9e9895bb84`. I validated it, and HOST's landing check is clean. It rides the next promotion; Web's reads follow (the four phrasings, the opener, `complete 2` with no list).
- **2796 is closed into 2810** (router choice 4). The router-sentence lever is closed after two NO-GOs. HOST's paid GO is closed. Serving 2810 will be a new question for xian via Exec.

## Next reads (each has a trigger)

- **2864 A** (a fresh "the overdue one" is never name-matched; none/one/several): ruled in 01MATWJBW0. Lead builds, then I review the helper and its three call sites, and check the count uses the list's day reading.
- **2865 (B)**, `lead/2864-b-loose-never-rests-on-one` `88538072ca`: Arch PASS 01MATYR0EH, HOST 01MATYGG9K, CXO 01MATYGGHY. **It lands after A or with A, never before.** On landing, validate the squash against `88538072ca`.
- **2862:** the `X done` served road (the generated `I don't see…` line) still needs a trace. Part 2 is decided: no change to the consent check (PPM closed 2863).
- **2861** (two rows sharing a title, contradictory words): waits on a trace; it may also take 2862's `X done` line.
- **2846** (delete SemanticIndexingService): ruled on the issue; review the build when it arrives.
- **2841 router fix:** needs a PLANNED with the full-corpus ×1 table and the sentinel rows.
- **2819, 2849, 2850:** measure first, per PPM's placement.
- **2809 → 2810:** seams ruled (`router-choices-2-and-4-seams-2026-12.md`). Review on build; HOST reads custody first.
- **`_find_best_matching_todo`** (no caller in services): a deletion under the delete-module skill, if PPM files it.

## Lessons from 12-26

- **Open the function a claim names, not just its call site.** Two misses today:
  - the 2856 widening;
  - 2862's floor-mark cause: I read where the mark is set, not `_is_floor_category_write`'s exclusion for router turns.
- **A landing order has to survive the promotion mechanism.** A promotion serves main's tip, so "on main but not promoted" isn't a state we can hold.
