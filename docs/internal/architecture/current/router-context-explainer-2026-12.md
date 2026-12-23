# What the router sees: the technical half

Status: Arch draft, for xian's sprint 5 router-context discussion (OWED key `router-context-explainer`). CXO writes the experience half, and HOST checks the field-by-field read. Read from source on origin/main on 2026-12-23. Line references are by function name, not number.

## The question

xian asked whether prompting the router without the conversation is too naive. In short: the router never sees earlier turns of the conversation. On an ordinary message it sees a short, bounded summary of session state. While Piper has a question open, the router isn't asked at all.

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

When the snapshot has an open question (`pending_offer_kind`), an active process (`active_process_type`) or a draft in compose, `inversion_live` **stands down before any router call** (`route="legacy"`, `reason="armed_snapshot"`). The turn goes to the legacy path that owns the question. So the `OPEN QUESTION … (yes/no confirm)` line that `serialize_for_prompt` can write reaches only the shadow observer (`inversion_shadow.py`), never the live router.

This is why the reminder task question's "slot-fill" problem exists. When Piper asks "what should I remind you about?" and the person answers in one word, the router never sees the question, so it can't read the answer as the missing part.

## 3. Why they differ

- **ADR-083's 11-06 screen** kept list items out of the router, for two reasons: the size bound, and so that what the router reads in a person's list never decides a write.
- **ADR-078 D4:** while a question is open, the code that asked it owns the answer. That way a yes or no can never be re-routed into some other operation. This follows ADR-080's split: the LLM decides meaning, code decides permission. An open question is a permission state, so code holds it.

## 4. What today's measurements add (12-23)

**Two carriers failed on the slot-fill case:**
- lever (b): T 24/42;
- a `create_reminder` catalog sentence: it moved the 2788 dentist sentence's date key, 6 of 6.

Both tried to fix, through the catalog, something that is missing context.

**2796 (the dentist to-do losing its date) is the same root seen from the other side:** the router packages arguments without being told the operation's shape.
- A router-only line that names the keys (`text`, `due`) fixed the packaging: 18 of 18 rows used the canonical keys.
- Its first wording broke "add a to-do for tomorrow": the router invented a title.
- The second wording ("leave text out when they gave none") passed table 1, 6 of 6 on all six rows. The full corpus run was in progress at the time of writing.

**The lesson:** naming an operation's arguments helps, and each sentence has to be measured, because it changes what the router invents as well as what it splits out.

## 5. The options for the discussion (no ruling here)

1. **Keep the stand-down and keep earlier turns out (today).** It is cheap and predictable. Slot-fill stays code-owned and blunt.
2. **Show the router the open question, without giving it the answer's permission.** The router reads the question line and may say "this answers the open question". The code that owns the question still decides what is written. This would be one router call per answered question, plus a new reader of the question's text, which is HOST's to read.
3. **Show a bounded slice of the last turn or two.** This is the widest change. It's a new store and read of what a person typed for the router (custody), it costs more tokens on every message, and the whole corpus would need re-measuring.

**What stays fixed whichever is chosen:** the router never decides a write on uncertain meaning, and code keeps the permission (ADR-080).

## Fields that reach the provider: the two cases side by side

| Field | Ordinary message | Question open |
|---|---|---|
| System instructions | yes | no router call |
| Operation catalog | yes | no router call |
| Session-state lines (bounded, ≤1,800 chars) | when non-empty | no router call (shadow only) |
| The message | yes | no router call; the legacy owner reads it |
| Earlier turns | no | no |
