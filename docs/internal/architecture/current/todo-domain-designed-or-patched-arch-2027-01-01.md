# The to-do area: designed, or patched? (Arch, 2027-01-01)

Answer to xian's question through Exec (01MB9C6WY2): "Are we being cavalier about our technical design, ignoring domain-driven design, checking the architectural plan with Arch…?" This is Arch's part: is the to-do area designed, would a domain model have prevented this week's faults, and what changes before goal 1 is built on it.

## Short answer

**Patched, not designed.** The to-do area has no model of its own decisions. Three questions every to-do turn must answer (**which row**, **which date**, **which project**) are each answered in many places, one per verb or per path, and this week's faults mostly happened where two of those places disagreed or one was missing. My reviews checked every patch at the diff (Exec's count: 76 of 76 code commits carry an `Arch-Review:` trailer). They did not step back and rule that the decisions belong in one place. That's my miss: my role card's drift line is "rulings made from memos without opening the code", and the subtler version here is rulings made one diff at a time without reading the whole module they were growing.

## What the code shows (origin/main, read 2027-01-01)

- **`services/intent_service/todo_handlers.py` is 5,935 lines, with 134 functions.** It holds row matching, date reading, reply wording, armed questions and the reminder clarify workflows together. It changed in 19 commits from 12-25 to 01-01.
- **The to-do area is about 13,800 lines** across 16 files under `services/`. 5 other files hold row-picking code too: `delete_todo_pick.py` (2,202), `clear_todos.py` (1,191), `todo_line_pick.py` (676), `todo_select_resolve.py` and `grouped_confirm_ordinal.py`.
- **Which row:** 42 functions across those 6 files whose names say they resolve, pick, match, target, pool or select. 20 of them are in `todo_handlers.py` and 16 in `delete_todo_pick.py`. Complete and delete each have their own target handler (`handle_complete_todo_targets`, about 430 lines; `handle_delete_todo_targets`, about 420).
- **Which date:** 42 functions in the to-do files name due, date, when or time. A create passes `due_date=` from 6 places in `todo_handlers.py` (3 to-do, 3 reminder) and 2 in `todo_project_attach.py`; the service layer (`todo_management_service.py`, `todo_service.py`) only stores what it's given. The router's due words are read through `_router_due_date` (and `temporal_utils.read_router_due_date`), reached from 4 modules by different routes: `todo_handlers.py`, `workflow_entries.py` (line 857), `write_confirm_words.py` (line 276) and `todo_project_attach.py` (via `_bound_due_date`). *Corrected 2027-01-01 from a first version that counted a display tag, a list field, a comment and a docstring as writers.*
- **The domain `Todo`** (`services/domain/models.py`, line 1592) is a data record with `complete()`, `reopen()`, a title property and permission checks. It decides nothing about rows, dates or projects. ADR-029 (domain services mediate) is held at the route layer by ratchets, but nothing holds the chat handlers to a to-do domain service.

## This week's faults, by the decision they broke

33 issues with "to-do" in the title were filed from 12-25 on (GitHub search, 01-01). 3 are not product faults (2838 corpus, 2845 deploy image, 2854 trace), which leaves 30. **This classification is my reading of the titles plus the ones I reviewed. It's judgement, not a measured count.**

| Decision | Issues | Would one place have prevented it? |
|---|---|---|
| **Which row** (12) | 2822, 2823, 2824, 2835, 2842, 2847, 2865, 2869, 2874, 2878, 2821, 2830 | **Mostly yes.** 2822's fault (the wrong pool when a reminder is due) was fixed in one verb, then found again in "other verbs" (2823) and "two more verbs" (2824). One resolver shared by every verb is fixed once. |
| **Which date** (6) | 2820, 2851, 2855, 2859, 2929, 2937 | **Mostly yes.** 2820 (the project question's record drops the date), 2851 (the classifier road), 2859 (one phrasing read, a sibling not) and 2929 (a reminder and a to-do read "on friday" differently) are paths that each read the date their own way. 2855 and 2937 are reading faults that one reader would still have had, but fixed once. |
| **Which project** (4) | 2910, 2913, 2915, 2939 | **Partly.** 2910 and 2939 are router and language faults. 2913 and 2915 are missing features. |
| **Routing, words, display** (8) | 2837, 2844, 2857, 2860, 2894, 2911, 2936, 2938 | **No.** These aren't domain faults. |

**About 17 of 30 (the row and date rows, less 2855 and 2937) I'd expect a to-do model to have prevented outright, or to have turned into one fix instead of several.** That's a judgement with an error bar, not a count.

## What I'd change before goal 1 is built on it

Goal 1 (2810's reader, 2773's answer turn, 2939's namer) adds **more date and project decisions** to exactly this layer. Built as it stands, it becomes a seventh and eighth place that decides a due date.

1. **Before goal 1: one date decision.**
   - A to-do domain module (`services/todo/`) holds one function that decides a create's due date from what the turn has: the router's args, the reader's details, the person's day and time zone.
   - Every create path calls it: verb-first, the classifier road, the project question's record, the title question's answer (2773), and the reader (2810). The reader date rule (01MB90J918) lives there.
   - A ratchet test counts the modules that set a to-do's due date on create. The ceiling is the new module, and it can only go down.
   - This is goal 1's own ground, so it isn't a detour. Lead sizes it. My estimate (unmeasured) is one session, mostly moving code, with the existing date pins as its tests.
2. **Goal 1 then builds on it.** The namer calls the existing project attachment (`todo_project_attach.py`), not a new parse. Project is the third decision; it gets its one place when 2915 (rename and move) is built.
3. **Next, not before goal 1: one row decision.**
   - One target resolver with one pool (to-dos and due reminders, each labelled by kind), shared by complete, delete and clear. The verbs then decide only what happens to the row.
   - It's bigger (the 42 functions), so it goes in sprint 6's held room for found work, with its own design note from me first.
   - From today, a ratchet on the count of row-resolving functions stops it growing while it waits.
4. **My review changes, from today:**
   - Every to-do change's review names which of the three decisions it touches, and whether it goes through the one place.
   - A fault found again in a second verb or path is a design fault, not a second patch: it comes to me for a ruling before it's fixed.
   - For goal 1 I write the design note before Lead builds (the audit-cascade gate Exec asked for), not only the review after.

## What this doesn't answer

Whether the audit cascade and adversarial tests lapsed, and why, is CIO's and Lead's part. Sprint room is PPM's. Whether goal 1 waits for step 1 is a sequencing call for xian through Exec. My recommendation is yes: the date module first, because goal 1 is mostly date decisions.

## Verified how

- Line and function counts: `wc -l` and `grep` on origin/main, this turn.
- Writers: `git grep "due_date\s*="` over `services`.
- The domain `Todo`: read at `services/domain/models.py` line 1592.
- Commits: `git log --since=2026-12-25` on the handler file (19).
- Issues: the GitHub search API (33 total), titles read. I didn't open every issue body; the classification is judgement.
