# Plan: extract the chat module by intent family (issue 2580)

**Author:** Arch, 2026-12-09. **Status:** plan for Lead to build in PPM's order. The ceiling half of 2580 already landed (`chat_module_lines`, "at most", 22,883).
**Source:** an outside review's finding A1 (Major), agreed 12-08 (mail 01M9BV88AK).

## What exists today (measured 12-09 on origin/main)

`services/intent/intent_service.py` is 22,883 lines. Almost all of it is one class: `IntentService`, lines 1141 to 22883, with 203 methods totalling 21,426 lines.

Its methods group by name into these families (a heuristic split by name; it is the sizing, not the cut):

| Family | Lines | Largest methods |
|---|---|---|
| Pipeline (turn processing, dispatch) | 3,961 | `_process_intent_internal` 2,577; `_dispatch_action_rail` 556; `_maybe_dispatch_multi_intent_inversion` 433; `process_intent` 395 |
| GitHub issues | 3,859 | `_handle_create_issue` 692; comment 412; close 402; reopen 396; update 393; review 324; list 314 |
| Todos and lists | 1,043 | |
| Standup | 867 | `_handle_standup_query` 460 |
| Documents | 714 | `_handle_update_document_notion` 342 |
| Calendar, meetings, week | 591 | |
| Projects | 166 | |
| Everything else (attention, changes, floor, productivity, shared helpers) | 10,225 | `_handle_attention_query` 437; `_handle_changes_query` 279 |

**The precedent exists.** `services/intent_service/` already holds about 80 extracted modules. `document_handlers.py` is the handler-shaped one: module functions that call existing services, imported lazily inside the method that uses them.

**The real coupling is the tests, not the callers.**
- 136 test files read the module's source text: 267 references to `intent_service.py` or `inspect.getsource`. Most are source pins, such as "the only read of X is the refusing comparison". Moving a method out of the file breaks every pin that greps the file for it.
- 17 test files patch `IntentService` methods by name (30 references).

## The rules for every move

1. **One family per change, by moving code, never rewriting it.** A method's body moves unchanged into `services/intent_service/handlers/<family>.py` as a module-level async function, `async def handle_<name>(svc: "IntentService", ...)`, where `handle_<name>` is the method's name without its leading underscores (`_handle_x` becomes `handle_x`; a moved helper `_helper` keeps its name or becomes `helper`, nothing else). The test helper `chat_path_function_source` matches both spellings (12-11 ruling). `svc` is the service instance; the function reads only what the old method read from `self`.
2. **The method stays as a one-line delegator** until no test patches it by name. Then it is deleted in a later change. This keeps the 17 patching files working without edits in the move itself.
3. **No behaviour change in a move.** The diff is moves plus imports. The full suite and the corpus run must be unchanged. For a move that touches neither the routing catalog nor the router's prompt, the corpus run is shown by identical router input: the hash of `build_routing_prompt` for a fixed utterance and of `_SYSTEM_PROMPT`, equal on main and the branch, plus the full suite (whose corpus fixtures cover the rest). The paid router run is for a change to that input (12-11 ruling, step 1). Any fix found while moving is its own commit, before or after.
4. **The ceiling is lowered in the same commit**, to the new count (2580's "at most" rule).
4a. **Every READ line from `scripts/check_chat_move.py`** (a test that patches a chat-module name the handlers module imports) **is answered in the move's commit body:** "not on a moved path", or "patch target moved to the handlers module". A patch on the chat module no longer reaches a moved handler that imported the name (12-11 ruling, from step 1's three READ lines).
4b. **A pin that reads a sentence from chat-path source compares the joined string from the syntax tree** (`ast` gives one `Constant` for adjacent literals), not raw text with its indentation. A raw-text pin keyed to layout breaks on a pure move (12-12, the calendar move's 2151 pin). Existing raw-text pins are converted when a move breaks one, and the change is named in the commit body.
5. **No new dispatch sites.** Registration stays in `workflow_entries.py`, and `MAX_DISPATCH_SITES` never rises.
6. Read `docs/internal/architecture/current/intent-routing-stack.md` before the pipeline step, and update it in that step.

## Steps

**Step 0: make the source pins follow the code (one change, tests only).**
- Add one test helper, `chat_path_source()`. It returns the text of `intent_service.py` plus every file under `services/intent_service/handlers/`, each with its path as a header line.
- Move the source reads onto it (136 was every test file naming the path or using any `getsource`; Lead counted 56 that read the chat module's source, 45 needing a change, 12-11): a scripted replace, then a read of each changed assertion.
- A pin that must hold for one file only (for example "this name appears exactly once in the module") says which file. The helper exposes per-file text too.
- With this landed, a move never breaks a pin that is still true, and a pin that breaks is telling the truth.
- **Pins keyed by path** (per-file ratchets, allowlists, file lists, the line ceiling) stay keyed by path. The move that relocates their code updates them in the same commit: a per-file count or allowlist entry moves with the code so the chat-path total is unchanged, and the commit body names each pin it moved. A rise in the total is a new site, not a move (12-11 ruling).

**Step 1: GitHub issues (3,859 lines).**
- It is the largest self-contained family, and its seven handlers share helpers (`_router_list_issue_args` and others at module top). Those helpers move with it.
- The typed-number write gate (2459, 2460) moves untouched. HOST reads this step, because it is the write path to people's repositories.

**Step 2: standup, documents, calendar, todos and lists, projects.** One change each. Each is under 1,100 lines and is mostly handler methods.
- *Correction, 2026-12-14 (Lead's ast read, Arch's ruling):* "Todos and lists" was a name match. It holds no to-do handler, since those already live in `services/intent_service/todo_handlers.py`. Its 1,043 lines are:
  - five GitHub list reads (PRs, milestones, releases, labels and branches; 746 lines). These move in this step to `services/intent_service/handlers/github_lists.py`.
  - `_github_list_read_failed`, which has readers in two modules. It moves in step 3.
  - `_handle_list_reminders_query`, 42 lines. It moves in step 3.
  - the three list-remainder helpers, which are turn state read by the pipeline. They move in step 3 or 4.

**Step 3: the "other" 10,225 lines.**
- First a sorting read: which are shared helpers, used by several families, and which are handlers. That read is a short note on the issue, and it decides the cut.
- Helpers move to `services/intent_service/chat_helpers.py` (or join an existing module that already owns the concept).
- Attention, changes, floor and productivity each become a handlers module.
- Module-level constants and helpers left behind by step 2's family moves go here too (12-12 ruling, documents move). A constant or helper with exactly one reader moves into that reader's handlers module. One with several readers goes to the shared helpers module. The step 2 moves stay pure function moves, because the checker counts any other changed statement. Known so far: `_clarification_truncation_tail` (read by `handlers/github_issues.py` and the chat module), and `_MAX_DOCUMENT_TITLE_CHARS`, `_MAX_DOCUMENT_TITLE_WORDS` and `_NOT_A_DOCUMENT_NAME_WORDS` (read only by `handlers/documents.py`).

**Step 4: the pipeline, last.**
- `_process_intent_internal` (2,577 lines) is split into named stages along the routing stack's own layers: pre-classification, classification, the rails, dispatch, and the reply floor.
- This is the one step that changes structure, not just location. It gets its own short plan from me after steps 1 to 3 land, against the routing-stack doc and the corpus.
- Target after step 4: `intent_service.py` holds the class, its constructor, `process_intent` and the delegators. Somewhere around 2,000 lines, to be measured, not promised.

**Step 5: delete the delegators** that no test patches any more, file by file, lowering the ceiling each time.

## Acceptance per step

- The full suite and the corpus run are unchanged: same pass count, same skip count, no new xfail.
- The ceiling is lowered to the measured count.
- `git diff --stat` shows moves and imports only (moved bodies byte-identical, checked by a diff of each moved function's text between old and new place).
- The "moved bodies identical" row is checked by `scripts/check_chat_move.py BASE HANDLERS_FILE` (added with step 1 by Lead): it compares each moved function's syntax tree with the method at the base ref, each delegator's shape and signature, and that nothing else in the chat module changed.
- No route, dispatch site or reply text changed.
- Each step is one landing; I validate it against this plan.

## Not in this plan

- Splitting `IntentService` into several services, or changing its constructor's dependencies. That is a later design question, once the code is visible in families.
- The classifier and the router prompt files.

## Verified how

- An `ast` pass over the file: top-level spans, `IntentService` method count and lines, the largest methods, and the name-based family totals above.
- The `services/intent_service/` listing and `document_handlers.py`'s head.
- git grep counts in `tests/` of source reads (267 in 136 files) and of `IntentService` patches (30 in 17 files).
- The `MAX_DISPATCH_SITES` references.
- Not run: any move, the suite, the corpus.
