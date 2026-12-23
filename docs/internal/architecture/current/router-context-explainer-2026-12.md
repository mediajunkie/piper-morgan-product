# What the router sees: the technical half

Status: Arch draft, for xian's sprint 5 router-context discussion (OWED key `router-context-explainer`). CXO writes the experience half, and HOST checks the field-by-field read. Read from source on origin/main on 2026-12-23. Line references are by function name, not number.

## The question

xian asked whether prompting the router without the conversation is too naive. In short: the router never sees earlier turns of the conversation. On an ordinary message it sees a short, bounded summary of session state. While Piper has a question open, the main router call stands down. The code that owns the question then makes its own router call, which by default carries no session state. At two questions, it carries one line describing the open question.

*Corrected 2026-12-23. The first draft said no router call happens while a question is open. That is true of the main call only. Exec (01MAJ9REDT) and HOST (01MAJABJE7) caught it from source.*

## 1. An ordinary message (no question open)

`inversion_live` builds one request through `build_routing_prompt` in `services/intent_service/inversion_router.py`. In order, it holds:

1. **The system instructions:** fixed text. The only argument guidance in them is one general line, "Extract obvious arguments … into args as simple key/value strings".
2. **The operation catalog:** one line per operation, `- {name}: {router_description or description} (e.g. "{example}")`. Each operation has one example slot. Since 2796 step 1 (`f89c6d53a5`), an operation may carry a router-only line (`router_description`) that people are never shown.
3. **Session state** (`_session_state_lines`), only when the snapshot isn't empty. It is the serialized `SessionSnapshot` (`session_snapshot.serialize_for_prompt`), capped at 1,800 characters. These labelled lines are each left out when empty:
   - `RECENT ISSUE: #N in repo`
   - `LAST LIST SHOWN: <count> numbered <kind>`. This is the count and kind only, never the items (ADR-083).
   - `DECLARED MODE: …`
   - `STORED CLEAR-VERB: …`
   - plus entity names, up to 20.
4. **The message itself:** `User message: '<text>'`.

**What it doesn't see:** any earlier message or reply, the items of a list, or the contents of a to-do or reminder.

## 2. A message while a question is open

**The main call stands down.** When the snapshot has an open question (`pending_offer_kind`), an active process (`active_process_type`) or a draft in compose, `inversion_live` stands down before its router call (`route="legacy"`, `reason="armed_snapshot"`). The `OPEN QUESTION … (yes/no confirm)` line that `serialize_for_prompt` can write reaches only the shadow observer (`inversion_shadow.py`).

**The code that owns the question makes its own router call.** That code calls `classify_armed_reply` (`armed_turn_consult.py`), which calls the same `route()` and builds the same prompt (`build_routing_prompt`) as an ordinary turn: system instructions, the whole catalog, and the answer's text. There are seven call sites: `todo_handlers.py` (2), `drafted_issue.py` (2), `clear_todos.py`, `link_repo_ask.py` and `add_project_clarify.py`.

**By default that call carries no session state.** At two carriers it carries one line, `- pending offer: <summary>`. This is ADR-078 D4a, approved by xian on 12-22:
- the reminder time question: `set a reminder for "<task>"; waiting for the time`;
- the drafted-issue title question: `file the drafted issue "<title>" in owner/repo`.

That line holds words the person typed earlier (a task, a title) and sends them to the provider on the answer turn. That is HOST's custody point. The line isn't under the snapshot's 1,800-character cap. Whether it is bounded where the record is built hasn't been traced, so it's unverified.

**The code owns the result.** The consult only says what the answer means; the question's code decides what is written.

**The reminder task question ("what should I remind you about?") is where D4a failed twice.** The router was given the line and still read a one-word answer as something else: 12 of 36, then 24 of 42. That is the slot-fill problem.

## 3. Why they differ

- **ADR-083's 11-06 screen** kept list items out of the router, for two reasons: the size bound, and so that what the router reads in a person's list never decides a write.
- **ADR-078 D4:** while a question is open, the code that asked it owns the answer. That way a yes or no can never be re-routed into some other operation. This follows ADR-080's split: the LLM decides meaning, code decides permission. An open question is a permission state, so code holds it.

## 4. What today's measurements add (12-23)

**Every attempt at the slot-fill case so far has worked inside the whole-catalog consult, and each has failed:**
- the D4a summary line on the reminder task question: 12 of 36 (12-22);
- lever (b): T 24/42;
- a `create_reminder` catalog sentence, which moved the 2788 dentist sentence's date key 6 of 6.

That is the case for trying option 2 below: a reading that isn't a catalog choice at all.

**2796 (the dentist to-do losing its date) is the same root seen from the other side:** the router packages arguments without being told the operation's shape.
- A router-only line that names the keys (`text`, `due`) fixed the packaging: 18 of 18 rows used the canonical keys.
- Its first wording broke "add a to-do for tomorrow": the router invented a title.
- The second wording ("leave text out when they gave none") passed table 1, 6 of 6 on all six rows. The full corpus run was in progress at the time of writing.

**The lesson:** naming an operation's arguments helps, and each sentence has to be measured, because it changes what the router invents as well as what it splits out.

## 5. The options for the discussion (no ruling here)

1. **Today, including D4a.**
   - The main call stands down while a question is open.
   - Each question's code makes its own catalog consult, stateless by default, with one summary line at two carriers.
   - It's predictable and already measured. Slot-fill on the reminder task question stays unsolved.
2. **A separate, narrow reading (Arch, 01MAHXMQSP).**
   - A small model call with no catalog that asks one thing: "is this message the answer to this question, or something else?". It is given the question and the answer, nothing more.
   - Code still decides what is written.
   - It's a new outbound call shape (custody reads it fresh), and it costs one more call per answered question.
   - It is **not** D4a: D4a puts a line inside the whole-catalog consult, and that is what failed.
3. **A bounded slice of earlier turns.**
   - This is the widest change: a new store and read of what a person typed, sent to the provider (custody), more tokens on every message, and the whole corpus re-measured.

4. **A per-operation reading of a request's details (added 12-23, Exec 01MAJCNQ9Y).**
   - The router only chooses the operation. For an operation that takes details, a second small model call is given only that operation's fields (for a to-do, `text` and `due`) and the message. Code then checks and parses them as now.
   - It is aimed at ordinary first messages, which options 1 to 3 don't reach: 2796 (the dentist to-do's date) and 2776 (`at 25:99`).
   - **Why:** each of today's three catalog lines that fixed one operation's details also steadily moved other operations' readings; in 2796 step 2b, 8 of 9 moves were confirmed, mostly 6 against 0. A per-operation reading never reaches the router's choice.
   - **Cost:** one more call on the turns that use it, and a new outbound call shape that HOST reads fresh.
   - **A precedent already exists and is live (traced 12-23 13:45):** `services/slot_filling/slot_extractor.extract_slots` (issue 765) is a per-operation reading. It takes one operation's `SlotTemplate` (its fields) and the message, and returns those fields.
     - Two handlers use it on served turns: `update_document` (`DOCUMENT_UPDATE_TEMPLATE`) and the issue-comment road (`COMMENT_ISSUE_TEMPLATE`).
     - **Both pass `conversation_history`** (`build_recent_history`), up to the last 8 turns, each cut to 500 characters. So earlier turns already reach a provider on those two roads, though never the router.
   - Two stricter per-operation readings are also live, both ruled by Arch for the same reason: `todo_select_resolve` (11-06) and `milestone_resolve` (11-01). Each starts only on the router's pick, returns a selector or an index, and falls back to today's behaviour on failure (Lead 01MAJDDDQX).
   - **The conversational reply (the floor) also gets recent history** from the same builder (Exec 01MAJDF5H4).
   - **Option 4 for `create_todo` and `create_reminder`:** a template each on the existing extractor, under the selector modules' discipline:
     - it starts only on the router's pick;
     - **no conversation history**;
     - code guards every returned value as today;
     - a failure falls back to today's path;
     - logs hold field names and counts, never values.
   - It is not built for those two and hasn't been measured.

**What stays fixed whichever is chosen:** the router never decides a write on uncertain meaning, and code keeps the permission (ADR-080).

## Fields that reach the provider (HOST's table, from source, 01MAJABJE7)

| Field | Ordinary message | Question open: the main call | Question open: a carrier's own consult |
|---|---|---|---|
| System instructions | yes | none, stands down | yes, the same |
| Operation catalog | yes, whole | none | yes, whole (`derive_routing_grammar`) |
| Session state | the snapshot lines, at most 1,800 characters, when non-empty | none; shadow observer only | none, except at two carriers: one line `- pending offer: <summary>`, which holds the person's earlier words |
| The message | yes | not sent to the router | yes, the answer turn's text, trimmed |
| Earlier turns | no | no | no |

*Beyond the router (traced 12-23): the slot extractor (`extract_slots`) sends up to the last 8 turns, each cut to 500 characters, with the message on the `update_document` and issue-comment roads. That is a separate model call made after routing, not the router. "Earlier turns: no" above is about the router only.*
