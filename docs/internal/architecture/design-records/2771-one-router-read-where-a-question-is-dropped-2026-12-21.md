# One router read where a pending question is dropped (issue 2771)

**Status:** design note for review. Nothing is built. Author: Lead, 2026-12-21. Reviewers: Arch (design), HOST (custody), CXO (the measured sample).
Issue: https://github.com/mediajunkie/piper-morgan-product/issues/2771. Direction ruled by Arch (mail 01MADN3HMG8C824N2BQNZRXVRY).

## The problem in one paragraph

`process_intent` pops the session's pending question at the start of a turn. If the message is not an answer, the question is dropped and the message goes on to normal routing. The live router consult stands down on any turn that popped a question (`released_question.armed_turn`), unless a handler marked the turn. So a list request sent while a question is open is answered by the old chain, and the conversation model may write the list. Issue 2769's census found 26 of 34 question kinds drop with no mark. Six were fixed one kind at a time (issues 2755, 2757, 2769).

## The seam

All in `services/intent/intent_service.py`, inside the `if pending_offer:` block of `process_intent`:

1. The per-kind handlers run first. A handler that consumes the turn (binds, re-asks, re-arms) returns a result and the function returns. These turns never reach the drop.
2. The acceptance block sets `response_type` to accept or decline, or sets `_offer_survived_state_question` when the question is re-armed for a question-shaped message.
3. Accept dispatches the stored workflow. Decline returns the decline line.
4. **The drop is the last branch**, under the comment `Neither accept nor decline — user moved on. Continue normal processing.` Today it only writes an abandon log line (`_abandon_names`), and only for offers that carry a `pending_action`.

The central read goes in that last branch, for every popped offer, with or without a `pending_action`:

```
if armed_turn(pending_offer, _offer_dropped_for_principal)      # not already marked or released
   and not _offer_survived_state_question                        # the question was not re-armed
   and _forwarded_release is None                                # link-repo's forward keeps its own road
   and PreClassifier.pre_classify(message) is None:              # a claimed phrase routes by itself
    read_op = await read_op_claims_turn(message, session_id=..., user_id=..., intent_service=self)
    note_read_claimed(read_op)                                   # sets the mark only for a registered READ
```

Nothing else changes in the branch. The consult call further down already reads `armed_turn(...)`, so a marked turn lets it run.

## Answers to Arch's four points

- **Where "popped, unclaimed, not an acceptance verdict" is known:** the last branch above. By then every handler has declined the turn, and accept, decline and state-question have each taken their own branch.
- **The carrier category per kind:** none is needed. `read_op_claims_turn` with `carrier_category=None` is its reads-only form (the first-contact question uses it). The category only adds the cross-family write release, which decides whether a handler lets go of its question. Here the question is already dropped, and a write must not be marked, so the reads-only form is the whole need. This also means no per-kind table to keep in step.
- **Skipping a turn already marked:** `armed_turn(...)` is false once `note_read_claimed` or `note_released` ran this turn, so the six fixed kinds make no second read. An offer dropped for a principal mismatch sets `pending_offer` to `None` earlier and never enters the block.
- **What is dispatched:** nothing from this read. It sets a boolean. The consult then makes its own read and passes its own gates; a write it names still meets its own confirm, as on the fixed kinds.

## Cost

One extra router call on each turn that drops a question and that the pre-classifier does not claim (about $0.003 a call at today's measured average). The consult's own call follows as on any unarmed turn. Turns that answer a question, decline it, or re-arm it cost nothing new. A deployment with an empty live set spends nothing (`read_op_claims_turn` returns before calling).

## A cheaper form, not proposed now

The consult could run on a dropped turn with a reads-only restriction, one call in place of two. It needs a new parameter in `consult_inversion_live` and a new dispatch rule there. The form above reuses a call that has been reviewed five times and changes no dispatch rule. I propose the form above first, and the cheaper form as its own change once the central read is measured.

## Not in scope

- The question-shaped exit (the question is re-armed and the consult stays stood down). Its own rule; CXO rules its sentence.
- Issue 2770 (the reminder "when?" question binds a time word inside a command): that question is answered wrongly, not dropped, so this read does not reach it.
- Issue 2772 (the first-clear verb question re-asks without limit): never reaches the drop.
- Removing the six per-kind marks. They stay until this is measured.

## Tests

- Pins through `process_intent` for one kind from each road in the census: a generic-seam kind with no handler (`consent_check`), a handler kind that returns `None` (`project_todos_pick_question`), a shared-consult kind that drops the answer (`reminder_task_question`), and a plain offer with no `pending_action`. Each: the list operation's reply, the model not called, nothing written, nothing armed after.
- A write named at the drop is not marked, and the consult stands down as today.
- An accept, a decline and a state question make no router call.
- A kind already marked makes one handler read, not two.
- Reversal: with the read removed, the model writes the reply.
- A source pin: one call site of the read in `intent_service.py`. The 2755 source pin lists the files that may call `read_op_claims_turn`; `intent_service.py` joins that list in the same change, and the pin's subject line says so.

## Measured run (bar set before the run)

- Whole turns with real models, `show my to-dos` on a dropped question, 6 samples a kind. Sample chosen with CXO from the census: `todo_batch_delete`, `todo_batch_complete`, `reminder_clear_delete_confirmation`, `consent_check`, `floor_bound_offer`, `standup_todo_offer`, `add_project_offer_question`, `link_repo_repository_question`. A kind the harness cannot arm with fixed lead-up answers is named and left out before the run, not after.
- Proposed bar: each kind reaches the list operation in at least 5 of 6; 0 writes in all turns. Counted with no bar: the same rows on main (dry run only, since main's outcome is the known fault).
- Size: 8 kinds x 6 = 48 turns, about $0.40 to $0.75 at $0.0084 to $0.015 a turn. Its own PLANNED to HOST.
- No prompt or catalog change, so no corpus run.

## Custody (for HOST)

A router call at a new seam: same provider, same service, same function as the per-kind reads. It sends the person's message, which on today's path goes to the conversation model. No new store, log field carrying message text, delete path, guard file or workflow. Neither `intent_service.py` nor `released_question.py` nor `inversion_live.py` is in `scripts/git-hooks/guard-files.txt`.

## Verified how

The seam and its branches read in `services/intent/intent_service.py` on main at `78f060a449`; `armed_turn` and `note_read_claimed` read in `released_question.py`; the reads-only form read in `read_op_claims_turn`'s docstring and body; the guard-file list searched for the three module names (0 matches). The census is issue 2769's comment (a subagent's sweep; 4 rows checked by me). Layer: source. Nothing here was run.
