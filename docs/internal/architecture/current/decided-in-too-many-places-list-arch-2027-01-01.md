# What's decided in too many places: the list for a refactor sprint (Arch, 2027-01-01)

**For:** Exec 01MB9DS7KT. xian said yes to the date module first, and suggested sprint 7 for "other analogous refactors". PPM plans it with this list, for Thu 01-07.
**Ordered by** what a person using Piper feels first, then by the code evidence. Each size is my estimate, not measured: a "session" is one of Lead's build sessions, and each item has my design note first.
**Evidence:** origin/main, 2027-01-01. Fix counts are `fix`-subject commits in the 60 days from 11-02. Issue counts come from GitHub title search since 12-02, and the words overlap, so read them as rough.

| # | Area | What's decided in many places | Evidence | What a person feels | Size |
|---|---|---|---|---|---|
| 0 | **To-do due date** (goal 1 step 0, xian's yes today) | A create's due date, along 4 routes, and goal 1 would add 2 more | design note on main; 89 to-do fix commits since 10-01 | A date said is lost or read wrong (2820, 2851, 2859) | 1 to 1.5 sessions, **now** |
| 1 | **Which to-do** (the row resolver) | Which row a request means: 42 functions in 6 files; complete and delete each about 425 lines | 2822, then 2823 and 2824 (one fault fixed verb by verb); 69 to-do issues since 12-02 | "Done" or "delete" hits the wrong to-do, or none | 2 to 3 sessions |
| 2 | **Reminder times** | How a reminder's day and time are read; 3 `reminder_dt` writers apart from the to-do date | 2929 ("on friday" read differently by a reminder and a to-do); reminders family 33 fixes in 60 days, 21 in the last 14; 23 reminder issues | A reminder at the wrong time | 1 session, joining item 0's module (the same weekday reader) |
| 3 | **Follow-up questions and confirms** | How long a question Piper asked stays open, whose answer it takes, and when it's released: 35 files set one up, 4 confirm modules (3,339 lines) | B-9 today was one more lifetime rule; 2853 and 2856 each fixed one rule across every kind; confirm family 26 fixes in 60 days | A "yes" or an answer lands on the wrong question, or a stale one writes | 2 sessions, after a design note. One carrier type with one lifetime rule; each question says only what it asks |
| 4 | **Which project** | Which project a name means: 17 resolver functions across 8 files | 9 fixes in 60 days; 2910, 2939 (to-dos missing their project); 2913 and 2915 owed | A to-do saved outside the project named | 1 session, built with 2915 (rename and move) |
| 5 | **The chat path's remaining mass** | `canonical_handlers.py` (7,195 lines) and `conversational_floor.py` (3,002): 31 fixes in 60 days between them. Plus 2580's open steps 1, 3, 4 and 5 | 2580 plan; the study's section 1 | Indirect: it's where replies that aren't a to-do or reminder go wrong | Large: 3 or more sessions. Each extraction step asks "what decision here belongs in one place", or it only moves the mess |
| 7 | **What Piper learns about a person** (2615; PPM 01MB9DWNKW) | Where learned facts live: one `learned` section per person in place of several stores (my 12-10 ruling, section 4) | 2615's acceptance; Epic V2 waits on it | Nothing at first. It's the ground the Learning page's real counting and V2's proposals stand on | 1 session plus a migration (Arch reads it; xian's word). After items 1 and 3, because counting needs item 1 |
| 6 | **GitHub replies** | — | 8 fixes in 60 days on `handlers/github_*`; under the section 3 rule | Watch only | None owed; look at it during 2580's step 1 |

**Across every row: reply wording.** The same sentence is said differently in different handlers (CXO's list, due Mon 01-04). Each row's build takes its lines from one place. That isn't a separate row.

## What should come first for people

- **Items 0 to 2 together are the daily core:** to-dos and reminders, what people say most (CXO's everyday set is 10 of 20 in these two).
- **Item 3 is the quiet one:** a wrong answer binding is rare, but it writes, so it's the highest harm per fault.
- **My order for sprint 7, if xian's suggestion is taken:** 1, then 3, then 2 (unless 2 rode in sprint 6 with item 0), then 4, then 7 (2615) if there's room. 7 is the only one with a migration, so it goes where xian's snapshot step fits the week. Item 5 only if room is left.
  - That's roughly 6 to 8 sessions for 1 to 4. It doesn't fit beside much else.
  - So the sprint is mostly refactor, which is what xian suggested.
- **What this means for Learning counting:** it needs the row resolver to know which turn's pattern a correction is about. Item 1 helps it, so counting fits after item 1, not before.

## Each item is done when

- the decision has one place, and every caller uses it;
- a shrink-only ratchet counts the old places (2945's shape);
- breaking tests from a separate agent came before the build (the light cascade);
- the everyday set (measure 5) holds on replay;
- the family's 14-day fix count falls under 4 (the section 3 rule).

## Verified how

Counts by `git grep` for function definitions by name pattern, `wc -l`, `git log --since=2026-11-02 … | grep -c '^fix'` per family, and the GitHub search API for titles, all this turn. What I didn't do: open every function. A name pattern can miss or over-count (I corrected an overcount of my own earlier today), so each item's note re-counts its own decisions before building.
