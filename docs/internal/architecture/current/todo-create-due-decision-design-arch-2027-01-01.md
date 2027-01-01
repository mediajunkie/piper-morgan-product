# Goal 1, step 0: one place decides a to-do create's due date (Arch design note, 2027-01-01)

**Status:** design note, written before the build (the cascade's plan gate). Lead sizes it; a separate agent writes the breaking tests from this note before Lead builds.
**Source:** `todo-domain-designed-or-patched-arch-2027-01-01.md`; PPM placed it as goal 1's step 0 (01MB9CDJPG). Serving goal 1 still follows R-2027-01-01-e.
**Scope:** to-do **creates** only. Reminder times and the row resolver are out of scope (see the end).

## The problem in one line

A create's due date is decided along four routes today, and goal 1 would add two more: 2810's reader (`details.due`) and 2773's answer turn (the kept date). Each route has its own idea of which source wins, and this week's date faults (2820, 2851, 2859) were routes that disagreed or dropped the date.

## What runs today (origin/main)

- `TodoIntentHandlers._router_due_date` (`todo_handlers.py`, line 3401): a bound write value wins (`_bound_due_date`), otherwise the router's due words are read (`_read_router_due_date`, then `temporal_utils.read_router_due_date`, with the person's zone and an unzoned fallback).
- Reached from:
  - `handle_create_todo` (line 3315);
  - `workflow_entries.py` (line 857);
  - `write_confirm_words.py` (line 276, the confirm words, which must say the same date that's stored);
  - `todo_project_attach.py` (lines 678 and 775, through `bound_due`, after the project question).
- `consumed_keys_this_turn` and `_with_unconsumed_due` (`todo_handlers.py`, lines 4676 and 4741) decide which router keys count as "the due".

## The design

**One module, `services/todo/create_due.py`, with one public function:**

```
decide_create_due(inputs: CreateDueInputs) -> CreateDue
```

- **`CreateDueInputs`** (a frozen dataclass) holds everything a route knows, and nothing else:
  - `router_args`;
  - `bound` (a write value armed earlier: the project question, the title question's kept date);
  - `reader_due` (2810's `details.due`, or None);
  - `message`;
  - `user_tz`;
  - `person_today`.
- **`CreateDue`** (a frozen dataclass) holds:
  - `due`: a date or None;
  - `this_year`;
  - `source`: one of `bound`, `router`, `reader`, `none`;
  - `reader_refused`: a bool. It's true when the router had a due value and the reader had none, the 2810 rule (01MB90J918).

**The order, written once:**
1. `bound`, if present. A date the person already gave, and armed, is never re-read.
2. The router's due words, read with the person's zone, exactly as `_read_router_due_date` does today. Move it, don't rewrite it.
3. The reader's `due`, only when the router had none.
4. Nothing.
- If the router had a due value and the reader gives none, the reader's pieces are refused (`reader_refused`) and the router's date stands. That's 2810's rule, now enforced in one place instead of in `apply_details`.

**Every create route calls it, and nothing else decides:**
- `handle_create_todo`, `workflow_entries.py` 857, `todo_project_attach.py` 678 and 775, 2810's reader and 2773's answer turn;
- `write_confirm_words.py` 276, so the confirm words say the date that will be stored, from the same decision object, passed through, not decided a second time.

**What moves and what stays:**
- `_router_due_date`, `_bound_due_date` and `_read_router_due_date` move into the module, and their callers switch to `decide_create_due`.
- `temporal_utils.read_router_due_date` stays where it is, as the parser. The module is its only caller on the create path; the existing guard call at line 4689 checks a phrase without storing anything.
- `consumed_keys_this_turn` stays, and reads from `CreateDue.source`.

## Pins (for the separate agent's breaking tests, and kept as the build's tests)

1. **The order:** for each pair of sources present, the winner is as above. A table test over the 4×4 combinations, with none counted as present. **When `bound` is present, the reader is not called at all** (Lead's question, 01MB9D3QKD): the test asserts the reader was never invoked, not only that `bound` won.
2. **The reader rule:** the router has a due value and the reader has none, so `reader_refused` is true and `due` is the router's. The four 2810 pins move here.
3. **One decision per turn:** the confirm words and the stored row carry the same date, for each route (no second read).
4. **The 2820 case:** a date given before the project question is stored after it (through `bound`).
5. **The ratchet (2945):** the count of modules outside `services/todo/create_due.py` that call `read_router_due_date` on a create path, or pass `due_date=` to a to-do create, is at most its measured ceiling, and only goes down. Reminder creates are counted separately and are out of this step.
6. **No behaviour change on main's corpus:** the date pins that exist today pass unchanged, and the to-do rows in the corpus recordings give the same due dates. Measured by the existing tests, with no paid run.

## Out of scope, named

- **Reminder times** (the 3 `reminder_dt` writers). 2929 ("on friday" read differently by a reminder and a to-do) is a day-reading rule the two should share. It's 2929's fix, taking the same weekday reader, not this step.
- **Which row** (the 42 resolvers) and **which project**: later steps. See the parent doc.
- **Date-first** (2797's follow-on): when it's built, it calls this function. It adds no route of its own.

## Review

- Arch reviews the build against this note. HOST isn't needed unless a stored field changes, and none does.
- A route found deciding a date outside the module after this lands is a finding against 2945's ratchet, not a new patch.
