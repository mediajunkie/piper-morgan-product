# Patch on patch: when we've done it, what it cost, the sign to stop (Arch, thread 2, 2027-01-01)

**For:** xian's deep dive, thread 2 (Exec 01MB9CV4SZ): "the 'rules on rules' is about patching and whack-a-mole… I want to make sure we are making real progress and not just moving the messes around." The joined study goes to xian by Wed 01-06. This is Arch's part, drafted early, with the counts.
**Builds on:** `todo-domain-designed-or-patched-arch-2027-01-01.md` (the to-do answer).
**How measured:** git on origin/main, this turn. A "fix commit" is a commit whose subject starts with `fix`, counted per file. That undercounts fixes written as `feat` or `refactor`, and counts a commit once however big it is. Sizes are `wc -l` at the last commit before each date.

## 1. The times it happened

**Extraction regexes (to 08-29).**
- **Signs:** every missed phrasing got its own regex, and the rounds were numbered (v64 by 08-29).
- **How it ended:** xian's challenge. "NO MORE EXTRACTION-PATTERN WHACK-A-MOLE" (decisions.log, 08-29): a missed phrasing became a corpus row, argument extraction moved into the router's slots, and `TestExtractionPatternRatchet` froze the regex counts.
- **Lesson:** the fix was to move the decision to one place (the router) and freeze the old surface. That worked: the ratchet still runs (`tests/test_architecture_enforcement.py`, line 3367).

**The dispatch branches (to 1124).**
- **Signs:** one `elif intent.action` branch per new action in the chat module.
- **How it ended:** the `WorkflowEntry` registry and `MAX_DISPATCH_SITES`, a shrink-only ratchet (CLAUDE.md, "Code conventions").
- **Lesson:** the same move. One place, and the old pattern frozen. `MAX_DISPATCH_SITES` is at 0 today (same file, line 527): every branch retired.

**The chat module (`services/intent/intent_service.py`, 2580).**
- **Growth:** 8,946 lines in March, 12,149 in August, 16,568 in October, 20,732 in November, 22,531 on 12-01.
- **Fixes:** 139 fix commits from 08-01 to 12-08, and **50 in the two weeks before 11-01 alone**.
- **Who named it:** an outside review, on 12-08. Nothing inside measured it.
- **Cost so far:** a six-step extraction plan. 43 commits in `services/` or `tests/` name 2580, and steps 0, 1, 3, 4 and 5 are still open. The file is 10,695 lines today.
- **Lesson:** the extraction moves code **unchanged** (bodies byte-identical, by design, so it's safe). So it shrinks the file but doesn't change where any decision is made. The moved handlers went to their own files under `services/intent_service/handlers/` (documents, calendar, GitHub lists, settings and others), and 2,918 lines of dead families were deleted outright. Extraction is a precondition for redesign, not a redesign.
- *Corrected 2027-01-01: a first version said part of `todo_handlers.py`'s growth was code moved out of the chat module. That was my inference, never checked, and it's false: no 2580 commit touches `todo_handlers.py`. The to-do file grew on its own, from new fixes and features.*

**The document family (2132, 10-23).**
- **Signs:** xian, 10-23: "systematic, not whack-a-mole".
- **How it ended:** one table (router op, classifier action, handler) per served verb, every cell a real handler or an honest line.
- **Lesson:** a table of the whole family beats fixing the cell someone hit.

**The to-do family (now).**
- **Growth:** `todo_handlers.py` went 583 lines (August), 1,893 (October), 4,225 (December), 5,935 now.
- **Fixes:** 89 fix commits on the to-do family since 10-01, with 9 in the two weeks to 10-15, 11 to 11-15, and **28 in the two weeks to 01-01**.
- **Issues:** 69 with "to-do" in the title filed since 12-02.
- **Who named it:** xian, on 01-01. See the to-do answer.

## 2. What the history says

**It's seen in the numbers weeks before anyone names it.**
- The chat module's fix rate was visible in August and hit 50 in a fortnight by November, five weeks before the outside review.
- The to-do family crossed 9 in a fortnight by mid-October, eleven weeks before xian's question.

**We have no meter on it.**
- Each fix was reviewed: my trailer is on every code commit.
- Reviews read one diff. Fix rate is a property of a family of files over weeks, and no step reads it.

**What ended it each time:** one place for the decision, plus a shrink-only ratchet on the old way. Shrinking a file (2580) makes the code easier to read and redesign, but on its own it changes no decision's place, so the faults keep coming wherever the decision still lives in many copies.

## 3. The one sign: stop patching, design first

One rule, joining PPM's count (01MB9CDJPG), CIO's line (01MB9CH2QR, items c and d) and my recurrence rule (01MB9CBJ5Y).

**A module family is "in design" when any one of these is true:**
1. **Fix rate:** 8 or more fix commits touching the family in the trailing 14 days. Mechanical, from `git log`. This is the sign that would have fired earliest.
2. **Fault rate:** more than 5 faults filed against the family in a week (PPM's count at STOP).
3. **Recurrence:** the same fault fixed in a second verb or path (2822, then 2823 and 2824).

**What "in design" means:**
- The next change to the family is my design note (the cascade's plan step). The fixes after it follow the note.
- A tester-facing fault may still be fixed the same day, labelled a stop-gap in its subject, and the note must cover it.
- **It ends** when the note's build has landed and the 14-day fix count is under 4.

**Families are named, not inferred:** to-do (`todo_handlers`, `clear_todos`, `delete_todo_pick`, `todo_line_pick`, `todo_select_resolve`, `todo_project_attach`); reminders (`reminder_*`, `destructive_confirm`); chat (`intent_service`); GitHub (`handlers/github_*`). A new module joins a family when it's created.

**Checked by:** a script that prints each family's 14-day fix count, run at PPM's STOP and in CIO's audit measure. A family over 8 with no design note open is a finding, not a note. CIO builds the script as part of the light cascade's checks (it's control plane). I'll review it.

**Tested against the history, this rule would have fired:**
- chat: 08-15 (17), 10-15 (16), 11-01 (50), 11-15 (20);
- to-do: 10-15 (9), 11-15 (11), 01-01 (28);
- reminders: 01-01 (21).

It wouldn't have fired for reminders before this fortnight (at most 3 in any earlier window). So it's quiet on quiet families, and it would have caught both big ones months earlier.

## 4. Where it's happening now

Top files by fix commits in the last 30 days (fixes/all, lines):
- `todo_handlers.py`: 36/63, 5,935 lines
- `intent_service.py`: 16/68, 10,695
- `clear_todos.py`: 14/23, 1,191
- `delete_todo_pick.py`: 13/20, 2,202
- `reminder_copy.py`: 13/18, 487
- `destructive_confirm.py`: 11/18, 1,816
- `reminder_clear.py`: 10/22, 3,788
- `canonical_handlers.py`: 10/15, 7,195
- `handlers/github_issues.py`: 6/12, 3,774

**Reminders: yes, it's happening now.**
- 21 fix commits in the last 14 days, and 40 since 10-01, across `reminder_*` (4,275 lines) and `destructive_confirm.py`.
- 23 issues with "reminder" in the title since 12-02.
- Reminders share the date decision with to-dos (2929, "on friday"), so step 0's module is the place to start. The reminder time readers join it as the next step. The rule above puts reminders in design from today.

**GitHub replies: not yet by the numbers.** 6 fixes in 30 days on `github_issues.py`, 20 issues with "github" in the title since 12-02. Watch it, with no design note owed yet. 2580's step 1 (the GitHub extraction, 3,859 lines) is the natural moment to look.

**Also worth a look:** `canonical_handlers.py` (7,195 lines, 10 fixes in 30 days). It's below the rule, but the second-biggest file in the chat path.

## 5. What I'm changing, as Arch

- Each fire I check the family fix counts, until CIO's script exists (by hand: `git log --since` per family).
- No more "approve the patch" on a family that's in design without a note open. The patch waits, or ships labelled stop-gap.
- 2580's remaining steps get a design question alongside each move: what decision in this code should live in one place? Extraction alone moves the mess.

## 6. The old DDD standards: reuse, refresh or restate (xian's question via Exec 01MB9D6QCT)

**Reuse as written: "Stop when patching".**
- `docs/internal/architecture/architectural-guidelines.md`, "Architecture-First Approach", item 5: "**Stop when patching** - Multiple quick fixes signal architectural work needed." Last changed 06-11.
- This is this study's lesson, word for word, written down six months ago. Nothing reads it at the moment it matters.
- The wording doesn't need changing. It needs the section 3 rule to make it fire, and a pointer from the rule back to it.

**Reuse as written: pattern-008 and ADR-029 (domain services mediate outside systems).**
- `patterns/pattern-008-ddd-service-layer.md`: "Application Layer → Domain Service → Integration Layer → External System".
- The two shrink-only ratchets (web and storage imports) hold it at the edges. It's sound, and it's enforced.

**Restate (one missing half): the domain decides, the handler asks.**
- Pattern-008's DDD covers only mediating outside systems. No standard on main says the other half: **a decision about a domain object** (which to-do, its due date, its project) **lives in one domain function, and handlers call it rather than decide.**
- That half is what the to-do area lacks, and no ratchet could enforce what was never written.
- I'd add it to pattern-008 as a second section rather than write a new pattern.
- Its first instance is step 0's `decide_create_due`, and its enforcement is 2945's ratchet. One example, one check, no new document.

**Refresh: `current/models/domain-models.md`.**
- It lists `Todo` as "Item with lifecycle semantics" and names `handle_complete_todo_targets` as the first consumer of the resolve step. That's accurate, but it describes the decisions as living in a handler.
- After step 0, it should name `services/todo/create_due.py` as where a create's date is decided, and say the row resolver is owed.

**Refresh: `current/domain-services.md`.** It documents the MarkdownFormatter and similar services, and nothing for to-dos or reminders. It needs a to-do entry when step 0 lands, not before.

**Summary for the joined study:**
- DDD hasn't been lost from the record: half is written and enforced, and the "stop when patching" signal is written and not enforced.
- The half that's missing (domain decisions in the domain) is one section in pattern-008, with step 0 as its worked example.
- Nothing needs rediscovering. One thing needs restating, and one existing line needs a trigger.

## Verified how

- Sizes: `git show <commit before date>:<file> | wc -l`.
- Fix counts: `git log origin/main --no-merges --since/--until --format=%s -- <files> | grep -c '^fix'`.
- The 30-day table: an `awk` over `git log --name-only`.
- Issue counts: the GitHub search API, titles only.
- 2580's body read over REST; the decisions.log lines for 08-29 and 10-23 read.
- All run this turn. What I didn't measure: fixes not labelled `fix`, and the size of each fix. The thresholds (8, 4) are my judgement, calibrated on these ten dates, not a fitted model.
