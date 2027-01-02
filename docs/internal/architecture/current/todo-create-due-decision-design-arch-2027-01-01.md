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

## Addendum 1: rulings on the breaking tests (Arch, 2027-01-01, on Lead 01MB9ED0WF)

The separate agent's tests (`lead/step0-breaking-tests`, 731c37084c, 95 failed and 3 passed on main) found six gaps and one conflict. Each ruling below is read against the code named.

1. **"Had none" means no readable date.** The router "has a date" when its due words read as a date by `read_router_due_date`, the store's own reading since 2937. Due words that don't read count as none, so the reader's checked date fills in (`source = reader`). "This friday" that the router can't read, with a checked reader date, stores the date. That's the fault goal 1 is for (PPM's row 2 reading agrees: today that turn stores nothing, so it can only gain).
2. **When both have readable dates and they differ, the router's stands. The reader never replaces a readable router date.** This **corrects my own 2810 ruling** (decisions.log 08:16, "The reader may add a date, or replace one with its own checked date"). The "replace" half is withdrawn. Lead found the contradiction between that and this note, and it was mine.
   - **Why:** goal 1's row 2 (nothing beta gets right today comes out worse) is then met by construction for this case, with no comparison in code.
   - The reader's pieces (title and the rest) are still taken, since the title has its own checks. The overruled date is counted by name, `reader_due_overruled`, so the fresh run shows how often it happens.
   - If replacement was carrying any of this morning's 23 of 28, the fresh run shows those rows as misses. They come back to me, named, and aren't re-ruled quietly.
   - Lead's replace code from this morning is not carried forward.
3. **The inputs carry one more fact: `reader_asked: bool`.**
   - `reader_refused` is true only when `reader_asked`, the router had a readable date, and `reader_due` is None. That's the 2810 rule: a reader that drops a date the router read is refused, and today's path goes on.
   - On today's main (no reader), `reader_asked` is false, so `reader_refused` is false.
   - Unreadable router words plus no reader date is not a refusal, because no date is lost.
4. **`reader_due` is the reader's words, not a date.**
   - The module reads them with `temporal_utils.read_due_date` and the person's zone.
   - **Never with `read_router_due_date`**, whose bare weekday and ordinal branch is for the router's slot only (my 2937 condition, decisions.log 12-31 13:58).
   - The reader's grounding check (`checked()`: the words are in the message) stays in the reader. It checks a reading; it doesn't decide a date.
5. **One decision, made early and passed down.**
   - `consumed_keys_this_turn` asks the same question as rule 1 (do the router's due words read as a date?). It takes the `CreateDue`, and its own `read_router_due_date` call goes away.
   - The decision needs only the router args, the message, any bound record, the zone, the day and the reader's result, all known before the title is built.
   - If Lead finds a caller where the decision can't be made first, it comes to me. No second phrase check.
6. **The web page's create is out of step 0.** `web/api/routes/todos.py` takes an ISO `YYYY-MM-DD` from the date picker (`datetime.fromisoformat`, line 82 onward), which is structured input, not a reading of words. The ratchet's docstring says in words that it counts chat create routes in `services/`, and that the web route's date field is structured input outside it.

**Pin 6, restated:** today's date pins keep their **assertions** unchanged. A test that names a moved helper, or looks for it in a file's source, is re-pointed to the module with the same assertions, each named in the commit subject. That covers the five Lead lists, and `test_project_question_keeps_due_2820.py`, which is re-pointed so it still checks "not read twice" after the move.

**The agent's readings, kept:**
- an undated bound record counts as present (`source = bound`, no date, nothing else read);
- `reader_refused` is false on a bound turn;
- `due` is the day at 00:00 UTC, as stored today;
- a yes or answer turn makes exactly one `bound` decision;
- the function is synchronous, and callers fetch the zone and pass it in.

**The ratchet as the agent set it is accepted:** 2 modules hand the decided date to the store, plus zero tests on parser calls and on the moved helpers, and reminders apart at 3. Its name-based limit is stated in its docstring. 2945 adds the largest-function ceiling.

**Order:** Lead changes each test a ruling touches in its own commit, citing this addendum, before the build.

## Addendum 2: the reader (2810) through the decision, plan gate (Arch, 2027-01-01, on Lead 01MB9QH1JC)

Step 0 landed as `e938e832b9` (landing check CLEAN, issue 2945 comment 8293031330). The reader comes next, through `decide_create_due`, in two landings as Lead proposes: A with `SERVED = False` (no model call, no reply or stored value changes, the differential at 0 differences), then B with the switch on, after CXO's bars on a fresh measured run, HOST's GO and price, and Exec's answer on the promotion. Accepted.

**The one rule these rulings follow: the reader's reading is taken whole or not at all.** Code may refuse a reading; it may not assemble one from two (ADR-080; the 2810 rule, decisions.log 08:16).

1. **Refused and overruled both drop the reader's whole reading, title and date. Today's path goes on.**
   - This **corrects Addendum 1, ruling 2**, which kept the reader's title when the router's date overruled the reader's. That stored the reader's title with the router's date: a hybrid that code assembled, which the 08:16 rule forbids. The contradiction is mine. Lead's question brought it out.
   - `reader_due_overruled` stays as a count, so the fresh run shows how often the two readings disagree on a date.
   - So the reader's pieces are used only when the router read **no** date: the reader's title, and its date if it has one (`source = reader`, or `none` with the reader's title).
   - Goal 1's row 2 (nothing that's right today comes out worse) now holds by construction wherever the router read a date, for the title too.
2. **The create entry is the one place that calls the reader, before the decision. The gathering step takes its answer as an argument.**
   - The reader isn't called on a turn with a bound record, or on a yes.
   - `reader_asked` is true only when the reader was called and answered. A timeout, an error or another provider means not asked, today's path, counted by name.
3. **When the reader's title is taken, it is the title. The router's due-word guard isn't consulted.**
   - The reader's own grounding check (`checked()`, title and due against the message) stands in for it, and stays in the reader.
   - The reader's title-words refusal (`router_title_words_lost`) is a title rule, so it stays in the reader too. If it refuses, the whole reading is refused (rule 1).
   - The reader's date rules leave the reader, as Lead proposes: `router_gave_due`, `due_would_be_removed`, and the due half of `with_details` and `apply_details`. The decision replaces them.
4. **The confirm road:** the reader is called on the asking turn only. The question shows what the decision chose (the reader's date only when `source = reader`) and binds it, and the yes stores it through `bound`. Never called on the yes. Confirmed.
5. **Landing A's scope:** the reader, its model-call plumbing, its wiring, and its tests. **The measuring script (775 lines) lands with B**, when it's next used. A's evidence is the differential with reader cases added (reader answers supplied by the test, no model), at 0 differences with the switch off, plus a second table with the switch forced on in the test only. That table shows the rules above: no hybrid row, and every row with a router date equal to today's.

**Cascade:** this addendum is the plan. A separate agent writes the tests from it without seeing `lead/2810-piece`. Then the build, then reviews (Arch; HOST for the model call under HOST's conditions 01MB91T57N; CXO for any words), then my breaks and the differential.

**Added the same hour:**
- **Exec's condition (01MB9QMBKM):** landing B's switch goes on only when the answer turn (2773) has also met its bar (goal 1 row 1; "nothing goes to beta half finished").
- **CXO's pin (01MB9QN2DX):** whenever a date is stored, the stored title carries none of that date's words. It's asserted in the test agent's tests.

**Settled the same hour:**
- **The project name in the reader's call:** HOST chose option 1 (01MB9RFWGZ). Beside the message, the call carries at most one stored item: the name of the project this turn resolved, cleaned to one line and clipped to 60 characters. Nothing else.
- HOST's pins go in the test agent's brief:
  - no project line on a turn without one;
  - no other stored content, tested from a state holding all of it;
  - the name is data, never an instruction;
  - the name appears in no log, counter, error or decision object;
  - the switch is off in landing A.
- CXO (01MB9READX) agrees with whole-or-none, and with the project pins.
- PPM (01MB9QXQ8X): goal 1 keeps 2939's namer.

**Rulings on the reader's breaking tests (Lead 01MB9TBNSK; `tests-first/reader-a` f5a0094d51, 197 failed and 57 passed on main):**
- **R1, a hole in rule 1 that I missed:** the router's due words don't read, and the reader gives a title and no readable date.
  - Rule 1 to the letter stores the reader's title with no date. So words the person typed ("this friday") end up in neither field, where main keeps them in the title (2524's rule: when no date is stored, no typed word is lost). That breaks row 2.
  - **Ruled:** a reading is refused whole when it would leave the router's due words in neither the stored title nor a stored date.
  - **Where:** in the reader's acceptance step, beside `router_title_words_lost`, as a named refusal `router_due_words_lost`, counted. Accepting or refusing a reading is the reader's rule. Precedence between dates is the decision's. The decision then sees no reader date and today's path goes on.
  - **Made exact (Lead 01MB9TVQB3; Arch 01MB9V0NHY):** the check is by words alone, before the decision. The reading is refused when any word of the router's due phrase is in neither the reader's title nor its due words, and the due words count only if `read_due_date` (no zone) reads them. It's the reader checking its own words and stores nothing. It's not the router's reader, so the census holds.
  - The overruled count is recovered by logging the refusal's name with the decision's `source` on the same turn: `source = router` is the two readings disagreeing; `source = none` is the hybrid prevented.
- **R2, R3, R4 and R9, R6, R7, R8, R11 to R13: kept as the agent read them.** So is `checked()` refusing a title that still holds the due's words (CXO's pin, enforced inside the check).
- **R5: one helper, two call sites.** The consent question is built before the create entry runs, so "the create entry alone calls the reader" can't hold. Point 2 above now reads: **one calling rule** (a single helper both places use), called at most once per turn, never on a bound turn, a yes or a project answer.
- **A create with no router arguments** (the classifier's road): no call in landing A.
- **A client that reports no provider:** treated as another provider, so not asked, and counted.
- **Not mine:**
  - a day word in both the title and the due ("plan the friday party by friday") is CXO's, under CXO's pin;
  - R10, whether the project consent question shows a reader date, is CXO's words. The structural answer: it shows whatever the decision chose, or nothing, the same as today;
  - a title made only of the project's own name passing `checked()` is HOST's custody read.

## Step 0b: finish "the domain decides, the handler asks" (Arch, 2027-01-01, after step 0 landed)

Step 0 gave the decision one place, but `create_due.py` still calls back into the handler for part of its reading:
- `TodoIntentHandlers._due_under_one_key` (issue 2788: the router's date words under one key);
- `TodoIntentHandlers._router_due_phrase` (the honesty-guarded due phrase);
- the title probe (`_router_todo_items` and `_router_todo_text`).

**Step 0b:**
- Move the first two into `services/todo/create_due.py`. They read date words, so they belong to the decision. The handler keeps thin names that call the module, one release, then they go.
- The title probe stays where it is until the row and title resolver (refactor list item 1) gives titles their own place. Then the decision asks that resolver instead of the handler.
- **Done when:** `create_due.py` imports nothing from `todo_handlers.py`. Step 0's census ratchet gains a zero test for that import.
- The differential script shows 0 differences. The light cascade applies.
- **Size:** half a session. **When:** in the room after goal 1's reader and answer turn land, or inside item 1's build in sprint 7, whichever is first. Not before the reader's landing A, which touches the same lines.

- **Also in step 0b (Lead 01MB9ZJESR, break 4):** since the `_reader_stands` fix, the "only if they read" half of `router_due_words_lost` changes no stored value. It only picks the name a refusal is counted under. Drop it there, and with it the reader's own `read_due_date` call, so no date reading stays outside the module. Only if the measured run doesn't need the two counts apart; decide with landing B's run in hand.

## Addendum 3: the answer turn (2773 rows 2 and 3) through the decision, plan ready ahead of Lead's ask (Arch, 2027-01-01)

This is written before Lead asks, so goal 1's third step isn't waiting on me when the reader's landing A is done. The design is my 12-31 13:58 proposal (decisions.log; 01MB71PKPV). These are the points step 0 and Addendum 2 change.

1. **The kept date is a `bound` record.** The turn that asks "what should I call it?" arms the question with the date the decision chose on that turn (its `CreateDue.due` and `this_year`, or none). The answer turn asks `decide_create_due` with that record as `bound`. `source = bound`: nothing is read again, no zone is fetched, the reader isn't called. This is the same road as 2797's consent question, so one rule covers both.
2. **The title comes from one op-local call on the answer turn** (2934's namer pattern), checked by 2810's `checked()` against the answer's own words.
   - This isn't the hybrid Addendum 2 forbids. That rule stops code assembling two readings of **the same words**.
   - Here the person gave the date on one turn and the title on the next, in answer to Piper's question. The date was decided once, on its own turn, and the title is read once, on its own turn.
   - If the title call misses, or `checked()` refuses, the question is disarmed and the turn routes as today. No to-do is written with a guessed title.
3. **B-9 holds:** the question is open for the very next message only, for at most 30 minutes, and isn't persisted across a restart. A lapse writes nothing.
4. **Switch and serving:** this step shares the reader's switch. Per Exec's condition (01MB9QMBKM), it goes on with the reader and the namer together, after CXO's bars, HOST's priced GO and Exec's answer.
5. **Cascade as before:** this addendum is the plan. A separate agent writes tests from it. Then Lead builds, then reviews (me; HOST for the one model call, under the same six conditions and option 1; CXO for the question's words and the lapse line), then my breaks and the differential.
6. **Pins I'll ask the test agent for:**
   - the answer turn makes exactly one `bound` decision and calls no date reader;
   - the stored date equals the one armed, even across midnight or a zone change;
   - a second message, 31 minutes, or a restart writes nothing;
   - a missed or refused title writes nothing and routes as today;
   - the stored title carries none of the date's words (CXO's pin).

**Open for Lead:** whether the asking turn's `CreateDue` is stored in the armed record whole, or only `due` and `this_year`. I'd store only those two, the shape 2797 already binds, so `bound` reads one format.
