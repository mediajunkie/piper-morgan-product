# Which to-do: one row resolver (sprint 7, refactor item 1) — design note

**Author:** Arch, 2027-01-01. **Status:** draft plan gate for sprint 7 item 1 (R-2027-01-01-i: sprint 7 is the refactors, "which to-do" first). Lead builds; a separate agent writes the tests first, as for step 0.
**Precedent:** `services/todo/create_due.py` (step 0, issue 2945): one pure decision, handlers gather and pass it down, a replay with zero differences before any behaviour changes.
**Source of the map:** a read-only survey of the code at origin/main today (Explore agent, Opus), with the claims this note rests on re-read by me (marked *read*). Claims marked *survey* are the agent's, not yet re-read; step 1's tests verify them.

## The problem in one paragraph

"Which row does this request mean" is decided in at least eleven entry points. It's decided differently for complete, delete and clear, and three large pieces sit outside the six files the 2945 ratchet watches. The same steps are written two or three times: name pools, ordinal pools, the unresolved reply, matching a name against the shown lines, and computing the shown lines themselves. The copies have drifted. That drift is why "done" or "delete" hits the wrong to-do, or none: 69 to-do issues since 12-02, with 2822, 2823 and 2824 one fault fixed verb by verb.

## Entry points (survey; the line numbers are the survey's)

| # | Route | Where |
|---|---|---|
| E1 | complete, router targets | `handle_complete_todo_targets`, todo_handlers.py |
| E2 | complete, no targets (legacy, message regexes) | `handle_complete_todo` |
| E3 | complete, floor write ask | `complete_todo_write_ask`, floor_write_ask.py (outside the ratchet) |
| E4 | delete consent gate (runs first) | `build_todo_delete_confirmation`, destructive_confirm.py (outside the ratchet, about 265 lines) |
| E5 | delete, router targets | `handle_delete_todo_targets` |
| E6 | delete, legacy | `handle_delete_todo` → `arm_delete_pick` |
| E7 | clear | `run_clear_todos`, clear_todos.py (re-dispatches to E1 or E5) |
| E8 | clear's verb answer | `handle_clear_todos_verb_answer` |
| E9 | the answer to a which-one pick | `handle_delete_todo_pick_turn` (654 lines), plus the shared binder `reminder_clear._resolve_pick_target` (outside the ratchet) |
| E10 | the answer to one-or-all | `handle_todo_group_line_turn` |
| E11 | an ordinal answer to a grouped delete confirm | `handle_grouped_confirm_ordinal_turn` |

**Which sentences reach which entry (added 01-01 21:05, from 2951's first served read, Lead 01MBABY5JF):**
- A bare "delete it" in a new chat, with no list shown, reached E6 on beta, not E5. The reply Web quoted is the no-list kind choice that `handle_delete_todo` arms (`arm_delete_kind_choice`, todo_handlers.py, under `last_numbered_list(...) is None`). So the 2951 guard at E5 wasn't reached.
- Which router shapes reach E5 with a pronoun target is not traced. Lead's guess is "delete it" right after a list was shown; it is unverified, and the second served read (HOST's yes, 01MBACA956) tests it.
- So the replay and step 1a must not assume E5's pronoun case is common. They count what reaches each entry, by route, rather than take it from the handler's tests. *Verified how:* the reply's constant found in `delete_todo_pick.py` and its one handler caller located by grep, this turn. What the router sent on Web's turn is not measured; only a beta log would show it.

## Rulings

**1. One decision, two halves, in `services/todo/row_reference.py`.**
- **The request half:** `decide_row_reference(RowRefInputs) -> RowRefOutcome`. It's pure: it reads nothing, calls nothing and writes nothing.
- **The answer half:** `bind_pick_answer(PickRecord, AnswerReading) -> RowRefOutcome`. It's also pure, and one binder replaces `_resolve_pick_target`, `_label_bind`, `ordinal_only_position` and `_answer_scope`.
- **Handlers gather the inputs:** the rows, the shown list, the armed record, the zone and the router's reference. They run the outcome: the write, the confirm, the question, the record. They decide nothing.

**2. Inputs, the smallest set that covers E1 to E11 (the survey's candidate, kept):**
- `verb` (complete | delete | clear) and `reference`. The reference is what the router named: tokens, a pronoun, "the overdue one", or nothing.
- `exclude`, `rows_open`, `due_reminders`, and `shown`, the one `NumberedList` (see ruling 4).
- `said_noun`, `recent_created`, `clear_bound_ids`, `person_today`, `zone`, `delete_cap`.
- The answer half takes the armed record and an `AnswerReading`: the ordinal, label, name index and overdue indices, produced upstream by the existing readers until ruling 6 moves them.

**3. Outcomes, a closed set:**
- `Act(rows)`, complete only;
- `Confirm(rows, …)`;
- `AskWhich(lines, labels, head)`, where head is one of today's named heads;
- `AskOneOrAll(line)`;
- `AskVerb(rows)`, clear only;
- `Say(kind)`, with today's kinds;
- `Release`.

Whether each outcome also records a new shown list is a field of the outcome, not a side effect: `record_as_shown`.

**4. One definition of the shown lines.**
- Today there are three: `_shown_line_numbering` keeps empty slots, `_shown_lines` drops them, and `_ordinal_pool` counts done rows.
- **The ruled one keeps empty slots,** the 2675 rule that later numbers never shift (*read*: destructive_confirm.py's docstring states it; delete_todo_pick.py's `_shown_lines` drops closed lines).
- In step 1 each caller keeps today's numbering, behind a named parameter, so the replay stays identical. Step 3 collapses them to the ruled one, as a behaviour change with its own tests.

**5. Verb differences become one policy table, data not branches.**
- Each difference the survey lists becomes a named field of a per-verb policy in the module:
  - the pronoun guard;
  - the overdue ask;
  - grouped lines (one-or-all against the first copy plus a grouped confirm);
  - the name source and threshold;
  - the positional-miss pool;
  - the `clear_bound_ids` check.
- **In step 1 every field carries today's value for its verb**, so the replay shows zero differences.
- Each field is then ruled on its own, in step 3, by whoever owns it:
  - the structure is mine;
  - what a person sees is CXO's;
  - a fault is Lead's to fix against its issue.
- The one already filed: delete has no pronoun guard (https://github.com/mediajunkie/piper-morgan-product/issues/2951, *read*: `_is_pronoun_only_target` is called on the complete paths only, and `resolve_router_targets`' partial match is `name in title`).

- **CXO's condition (01MBA1VP40):** the policy table carries a words column holding today's lines per verb, for example complete's and delete's different not-found lines. It goes to CXO before step 3 rules any value. CXO writes one set of words per situation, not per verb.

**6. ADR-080: code decides permission, not meaning. Staged, not in step 1.**
- The survey names six places where code reads meaning from the message with regexes, beside or instead of the router:
  - the legacy complete's number and name;
  - the delete gate's named read;
  - `_split_completion_clause`;
  - `said_noun` choosing the pool;
  - the clear-versus-delete passthrough;
  - clear's verb fallback.
- Binding an answer inside a closed list the person was shown (an ordinal, a label) is permission, and stays in code.
- **Step 1 moves the readers unchanged** into the gathering step, so they're in one place and visible. Each one's replacement by the router's or a reader's answer is its own item after step 3, with its own measured run. It isn't a refactor side effect.

**7. The ratchet follows the real boundary.**
- 2945's six files miss three real resolvers (E3, E4, and the reminder_clear binder). They also count non-resolvers: the create-title and list-selector functions, and the copy and record builders (*survey*).
- **In step 1, Lead widens the file set** to include `destructive_confirm.py`, `floor_write_ask.py` and `reminder_clear.py`'s binder. The new count is measured and set tight in the same commit, with the reason in its subject (rule: a raised bound must say why; this one widens the scope, it doesn't loosen it).
- After that, the count and the largest function only fall, step by step.

## Steps (each on the step 0 method: the plan gate, tests first by a separate agent, my breaks, a differential of zero, then the landing)

1. **Step 1, the request half, behaviour frozen.**
   - Build `decide_row_reference` and route E1, E5 and E7 through it.
   - E4, E2, E3 and E6 gather into the same inputs.
   - Replay against main: zero differences.
   - No fault is fixed in this step, including 2951. A fix found here is filed and waits, so the replay means something.
2. **Step 2, the answer half.**
   - Build `bind_pick_answer`, and route E9, E10 and E11 through it.
   - Give the pick, one-or-all and confirm records one shape (survey: there are four today).
   - Replay: zero differences.
3. **Step 3, the rulings that change behaviour, one at a time:**
   - the shown-lines definition (ruling 4);
   - each verb-policy field (ruling 5), (2951 is fixed before step 1, in sprint 6's found-work room, per PPM 01MBA0ZGT7; its tests join the replay);
   - the survey's other faults once they're verified (below).
   - Each is its own landing, with a test that fails on main.

**Re-sized (Lead 01MBA01JTX; Arch 01MBA07FDT8TAKGRD6JNR48R8F):**
- Step 1 splits: **1a** is E1, E5 and E7 plus the harness and the widened ratchet, about 1.5. **1b** is E4, the delete gate.
- **Step 1a owes one answer (added 01-01, from 2951's close; PPM's condition 2 in 01MBACZ2SW):** which router shapes reach E5 with a pronoun-only target. The harness drives E5 with router arguments, and 1a's write-up names the sentences that produce those arguments, or says none was found. Two served reads on 8e1cd337eb, each sentence run once on one account, reached older paths: "delete it" in a new chat reached E6's no-list kind choice, and "delete it" after a list reached `render_pick_question`'s pick, by its words. 2951's guard was not seen served.
- E2, E3 and E6 stay in place through step 2. In step 3 each is moved with its reader replaced, or deleted if it's shown unreached (counts from beta logs by xian's hand through Exec, or from the router's grammar).
- Step 2 is 1.5 to 2. A record in the old shape at the landing re-asks once.
- Steps 1a, 1b and 2 total about 4 to 4.5. Step 3 counts by rulings.

Lead's first size in the refactor list was 2 to 3 sessions. This note's map says three large pieces were missing from that count, so **Lead should re-size before sprint 7's plan is fixed.** I'd expect 3 to 4.

## The survey's other faults, not yet verified (step 1's tests verify them before anything is filed)

- A grouped confirm reached from the router path (`todo_batch_delete`) takes no ordinal answer: no `group_copy_ids`.
- Clear's `_candidate_pools` ignores `numbered.groups`, so clear's ordinals count only each line's first id.
- The reading-conflict release in the pick turn skips `note_released()`, which every other release calls.
- A done row is answered two ways: the pick-answer complete says "can't find", while E1 says "already done".
- From 2951's build (Lead 01MBA32CH2, 01MBA33XKH):
  - With an exclude, the pronoun guard is skipped, and "all except it" can match "it" to "kitchen" as the excluded row.
  - The delete gate and the handler read a named target differently: `name:kitchen` is "couldn't find" at the gate, and "clean the kitchen" in the handler.
  - The verb table gains a deliberate row: delete asks when ANY target is a pronoun, complete when ALL are.
- `resolve_named_todo_target`'s docstring says completion never calls it, but E2 and E3 do.

## What this note doesn't decide

- The order of sprint 7's items (PPM), the words of any question (CXO), and the build's shape below these seams (Lead).
- The reminder-clear pick (issue 1605's parallel resolver): not surveyed. It joins in step 2 if its binder is the same one, or it's named as out of scope then.

Verified how:
- The 42 functions listed by AST over the ratchet's six files this turn.
- The survey's report read whole.
- Re-read by me: `resolve_router_targets`' partial match, the complete pronoun guard and the grep for its callers, `_shown_lines` in delete_todo_pick.py, the 2675 docstring in destructive_confirm.py, and the reading-conflict branch's opening lines.
- Everything else marked *survey* is the agent's reading, not mine.
