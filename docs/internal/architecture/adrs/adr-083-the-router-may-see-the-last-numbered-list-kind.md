---
type: adr
number: 83
title: "The router may see one code-recorded fact: the kind of numbered list Piper just showed. Never history"
status: "ACCEPTED"
valid_from: "2026-11-06"
last_updated: "2026-11-07"
---

# ADR-083: The router may see the kind of numbered list Piper just showed

**Status**: **ACCEPTED, 2026-11-07, as D5 only.** xian said go by 08:03 (relayed by Exec, decisions.log 11-07 08:04): his explicit word on this ADR-078 amendment, not a lapsed window. D1–D3 (the slot on every router call) FAILED their screen and are not accepted. D5 is the decision; D1a (the wording) and D3a (the expiry) are accepted as the parts D5 uses. Lead lands `claude/lead-adr083` through the normal gate. PA checks it served.

History: **PROPOSED, 2026-11-06** (Arch-authored, on Lead's option 3 in the #2219 ordinal probe, 10:11). It amends ADR-078 D4 by one named exception, so it carries ADR-078's terms: xian keeps a veto (raised to Exec). Acceptance has two gates:
1. a Rule 7 screen against a bar preregistered before the run (§Acceptance);
2. Lead's build read (where the fact enters the router call, and its cost).

Until accepted, nothing here changes code.

**Screen, 11-06 (Lead 17:24, `dev/2026/11/06/controls/adr-083-batch-result-2026-11-06.md`): FAIL.** D1 as written (the slot on every router call) fixes the seven sentinels 6/6 but moves 38 unrelated corpus rows: clause 1 ×14 ('list my projects', 'Summarize this file', 'hide the project Beta'…), clause 3 ×37. A slot in the main routing call biases every reading, not just ordinals. D1-D3 stay PROPOSED and are not to be built as written. The candidate is D5 below.

**Related**: #2219 (rows 3 and 5), #2294, ADR-078 D4 (the classifier stays stateless), ADR-080 (the LLM decides meaning, code decides permission), #1886(b) (the armed-turn consult, the precedent for a code-rendered fact in a router call).

## Context

After "show my todos" shows a numbered list, "complete the second one" and "delete the second one" fail on beta (PA, 11-06 09:49).

Lead's probe (`msgbatch_0157DeX9nryGhS14VLLDWeK2`, served model, main's catalog, ×6) shows the router is where the target is lost:
- with no noun, "the second one" is CLARIFY in 6 of 6, with the rationale "todo, reminder, issue, or PR? Need context.";
- "delete the first, second or third one" is CLARIFY in 6 of 6 each.

That's correct for a router with no state. Two other routes stay closed:
- **No word reading:** an ordinal regex is barred (ADR-080; TestExtractionPatternRatchet).
- **No catalog line:** one saying a bare "the Nth one" means todos would be wrong after a reminders or issues list. The same kind of catalog addition has failed four times on this model.

Today the fact is recorded only in `ConversationContext.last_numbered_list`, by the todo-family list writers. Handlers bind to it, but only after the router has named an operation and a target.

ADR-078 D4 keeps conversation **history** out of the classifier. Its reasons:
- every follow-up would become history-influenced;
- a topic switch could be misread as a continuation;
- routing effects could not be inspected.

A closer precedent is already live in the router call itself. The session snapshot (`session_snapshot.serialize_for_prompt`, passed to `route()` as the "Session state:" block) carries `RECENT ISSUE: #N in owner/repo`, a code-recorded referent from the #1394 ledger, and D4 has held with it.

HOST's framing favours an explicit, legible intermediate state over context blended into the model. The armed-turn consult (#1886(b)) already passes one code-rendered fact into a router call, the open question's text, and D4 has held with it.

## Decision

**D1. One fact, nothing else.** When the session's `last_numbered_list` is set, the router call receives one structured field: the list's **kind** (`todos`, `reminders`, …) and its **line count**. It gets no line texts, no ids and no turn history.
- The field is rendered by code from recorded state, in a fixed slot of the routing prompt, labelled as what Piper last showed.
- When no list is recorded, the slot is absent, and the router call is byte-identical to today's.

**D2. The fact informs meaning and never decides permission.**
- The router may use it to resolve a bare ordinal to a positional target on that kind of item.
- The handler still binds the target to the recorded list (by line, with grouping) and runs every gate as today:
  - the #1190 confirm on delete;
  - the #2019 cap;
  - Gap A's one-or-all question.
- A wrong guess can produce at most a question or a confirm, never an unconfirmed destructive write.

**D3. Lifetime.** The fact expires when any of these happens:
- the next reply that isn't an ordinal action on that list;
- a new list is shown;
- the session's context window rolls over.

Lead proposes the exact expiry in the build read. The rule is that a topic switch clears it, so it can't anchor later turns (ADR-078 D4's over-anchoring risk).

**D1a. Where and how it renders (Lead's build read, 11-06 16:19; ruled 16:21).** One more field in the existing session snapshot, assembled by `snapshot_assembly.assemble_session_snapshot` from `ConversationContext.last_numbered_list` (peek-only, failing open into `field_errors`). It renders as a bare fact, `LAST LIST SHOWN: 7 numbered todos`, with no steering hint. A sentence telling the router what an ordinal "likely" means is a prompt contract (#2042), so it's excluded. `kind` is normalized to `todos` or `reminders`, and grouped lines count once, as shown.

**D3a. Expiry, ruled 16:21.** The field renders only when `NumberedList.shown_at` is no older than the session's latest assistant turn, so only when the reply immediately before this message showed the list. Any other reply in between drops it: a code fact, with no word reading. A capped reply or a pick that re-records its list keeps a follow-up ordinal in scope.

**D4. Writers.** Only code that renders a numbered list to the person may record it. Today that is the todo family. A new kind (issues, PRs) records the same field when its list is numbered, with no router change.

**D5 (proposed 11-06 17:29, after the screen; ACCEPTED 11-07). Consult only on CLARIFY, and accept only the list's own family.** The main router call stays byte-identical to today, with no slot. Only when (i) that call returns CLARIFY and (ii) a numbered list is in scope under D3a does code make one second router call with the D1a slot, on the same message. Code uses the second answer only if it names that list's family op (`complete_todo` or `delete_todo` for a todo list) with a positional target in its args; anything else keeps the first call's CLARIFY. Meaning stays with the LLM (both calls). Code decides only when to consult (on the router's own output plus recorded state) and what it may accept (op and arg shape), the #1886(b) armed-consult pattern. No row the main call answers can move, by construction. The cost is one extra router call on CLARIFY-after-a-list turns; Lead's build read sets the latency against the selector ceiling. A position is a 1-based line number, a range of them, "first" or "last", each within the recorded list's line count. "all" is not a position (decisions.log 11-06 17:52). A timeout at SELECTOR_CEILING_S keeps the CLARIFY. Re-scoring the 11-06 data under this rule changes one row, 'finish the second one', toward its expected op, and none violates a clause. 'Can we just mark done here?' came back with targets ["all"], so it stays CLARIFY. That re-score is exploratory: it reuses samples already seen, so it can choose the design but not license it. Acceptance needs a fresh preregistered screen.

**D5 screen, 11-06 (Lead 18:22, `dev/2026/11/06/controls/adr-083-d5-result-2026-11-06.md`, prereg `cfff1ac8c1`): PASS (ruled 18:24).** The sentinels reach the family op with a position 6/6 each, and the topic switch keeps its label. Clauses 1 and 2: 0 rows. One corpus row of 624 moves: 'finish the second one', CLARIFY 6/6 → `complete_todo ["2"]` 6/6. Read literally, clause 3 trips on it. It is ruled not a violation because this paragraph's re-score named exactly that move as accepted before the preregistration and the run, the row asserts no destination (expected REVIEW, sourced from complete_todo's args family), and every other row holds clause 3. Correction: the text above at 17:52 said the row moved "toward its expected op"; its expectation is REVIEW, not complete_todo. Future preregistrations state how REVIEW rows are read under clause 3. D5 waits on xian's veto window (ADR-078's terms, through Exec) before main.


**D6 (issue 2425; ACCEPTED 2026-11-27 on xian's go, via Exec 01M8F6VCJC: "yes Pipe[r] may do that"). A second consult class, the project consult, in D5's shape.** The main router call is unchanged. Only when it returns CLARIFY, no D5 list is in scope (`list_consult.in_scope`, D5's own condition, so a turn makes at most one extra call), and the person has at least one stored project does code make one more `route()` call on the same message. That call's session block is main's block plus one fact line, `STORED PROJECTS: "…", …`: the person's own names, owner-scoped, as stored, sanitised, sorted, at most 20. The line never enters `SessionSnapshot`. Code accepts the second answer only when it names `create_todo` with a `project` arg matching exactly one stored project (case ignored) among those shown, and a non-empty text, and only when issue 2297's two readers read back the stored name and the title. Anything else, and any timeout, error or over-cap block, keeps the first CLARIFY byte for byte. The ceiling is 2.0 s, covering the project read and the call (`PROJECT_CONSULT_CEILING_S`). The write runs the existing 2297 attach path, and the consult adds no write path. Code is `services/intent_service/project_consult.py`.

**D6 screen, 11-27 (Lead; reports in `dev/2026/11/27/2425-screen/`).**
- The first screen was NO-GO: both sentinels were the bar, and "the <name> project" stayed CLARIFY 6/6. PPM re-scoped to the "my" form, and "the" became issue 2461.
- On the re-scoped shape, "add a task to my Launch project: book the venue" ends at create_todo 6/6.
- The full corpus run covered 630 rows: 62 consults fired, 0 accepted, 0 rows moved, 1 timeout kept, 0 errors. Arch recounted the per-row sidecar.
- Consult time was 1.02 to 2.00 s, median 1.19 s.
- Known limit: the corpus holds no positive row, so only the sentinel shows the good. The sentinel is a phase-2 armed-state corpus row with a `stored_projects` field.
- Conforms read by Arch: branch `1d7803e88e` (decisions.log 2026-11-27).

**D6 amendment (issue 2426; ACCEPTED 2026-12-18 on xian's word, relayed by Exec 01MA529Y22: "I also agree with the change to 2426").** The project consult may also accept a second answer that names `list_todos_query` with a `project` arg matching exactly one stored project (case ignored) among those shown. Everything else in D6 holds unchanged: the conditions under which the consult fires, the one extra call, the `STORED PROJECTS` line, the ceiling, and the first CLARIFY kept byte for byte on anything else. The accepted answer is a read. It goes to the 2424 handler, which resolves the name itself (`router_project_name`, then the lookup) and shows that project's open to-dos, or 2413's question when the name doesn't resolve. The amendment adds no write path. A name that doesn't match exactly one shown project still gets the which-project question.
- Screen, 12-17 (Lead, `dev/2026/12/17/2426-screen/consult.md`): the consult names `list_todos_query` project=Launch 6 of 6, and no neighbour moved. The amendment lands with no other change; 2424 is already on main.

## Acceptance (the screen, preregistered before any run)

It's a Rule 7 screen, run under two conditions:
- the full corpus with the slot **absent**, which must be identical in behavior to main;
- the full corpus with the slot **present**, for kind `todos`.

It also adds sentinel rows ×6: PA's three served phrasings, plus one each for complete, delete and a topic switch after a list, plus PA's 11-06 15:43 "delete the first two" (no noun, after a list; on main it reads CONVERSATION/clarification_needed and the floor narrates an unarmed delete offer, a #2042 instance). None of them is a catalog example verbatim (10-30 15:58). The seventh row was added before any run (decisions.log 11-06 15:59), so the preregistration holds.

The bar has two parts.
- **The 10-30 10:44 clauses, on both conditions:**
  1. a row main reads ≥ 5/6 stays ≥ 5/6;
  2. a row main reads ≤ 4/6 stays ≥ main − 1;
  3. no row gains a label in ≥ 3/6 that main never produced.
- **For the slot-present condition:**
  - the ordinal sentinels name complete_todo or delete_todo with a positional target in ≥ 5/6;
  - the topic-switch sentinel keeps main's label in ≥ 5/6.

The slot-absent condition is proven offline, with no run: a pin renders the corpus prompts with and without an unrecorded list and asserts byte equality. The slot is built on a branch for arm C and lands on main only after the screen passes and xian's veto window closes.

Exec prices the run before it starts (Lead's estimate at 11-06 16:19: about 2,260 requests, about $4.20, under $9 with one re-run).

## Consequences

- Every numbered list Piper shows becomes something a person can point at, with the binding still in code.
- The classifier is no longer strictly stateless. The exception is one field, rendered by code and visible in the prompt and the logs, so ADR-078 D4's inspectability holds.
- **If the screen fails,** this stays PROPOSED. The interim stands: a targetless complete or delete, with a list recorded, gets a pick over the shown lines (decisions.log 11-06 09:59 (c) and 10:16).
