# Served-run plan: #1701 (GitHub issue draft) and #1702 (todos/reminders), MCP-path increments 2 and 3

**Status: plan only, lighter than 1705's — the account-keyed draft-store migration doesn't exist
yet** (checked: no `draft` table in `alembic/versions/` or `services/database/models.py` as of
this read). Both increments need it (Arch's write-tool ruling, HOST's conditions, 12-06); xian's
word on the migration is holder 1 for both, still open. This plan carries the turns the readiness
file already specified, organized so the run can start the day the migration and the tool land —
it is not a correction to anything (unlike 1705's plan), since neither increment has shipped
enough code yet to check the shape against.

**Verified how:** `gh issue view` 1701 and 1702 (current comments, both last updated 12-06,
HOST's draft-store conditions); grep for a draft-store migration (none found); readiness file's
per-increment table. Layer: issue text and a repo grep, nothing run.

## Shared shape (both increments, per Arch's 12-06 ruling)

- The MCP tool only **drafts** — same entry/handler as chat, writing into the new draft store,
  never directly into the real table (issues, todos).
- **Confirm happens on Piper's web page**, under the person's own session — neither a tool call
  nor MCP elicitation is the yes.
- Drafts **expire and are deleted**, not just ignored (HOST's condition).
- The web confirm checks the draft's account against the signed-in session (HOST's condition) —
  a draft confirmed by a different account must refuse.
- One audit row per confirm, in the same transaction; the outcome quoted back is read from code,
  never asserted by the tool.

## #1701 — create a GitHub issue from natural language

1. **Setup:** a disposable repo PZ creates, with seat-github-1's GitHub App installed on it only
   (not the account's other repos) — same disposable-target pattern as other served runs.
2. Through the MCP connector, ask for an issue to be filed (natural language). Expect: a draft
   response naming where to confirm — **and no issue exists on GitHub yet** (read the repo to
   check).
3. Confirm on the web page, signed in as the same account. Expect: the issue is filed on GitHub,
   and the tool's earlier claim is checked against the real outcome (quote both).
4. **Refusal rows:** a second confirm attempt on the same draft (already consumed); a confirm
   attempt from a different signed-in account on the same draft (principal check); confirm after
   the draft's expiry; and a draft requested against a repo the App isn't installed on.
5. **Cleanup:** remove the disposable repo after.

## #1702 — todos and reminders

1. Through the connector, draft an add and a complete. Confirm both on the web page.
2. Expect: the same todo is visible on the web app afterward (one store, not two) — list it
   through the connector to check it reads back the same row, not a separate MCP-side copy.
3. **No delete tool on MCP** (rubric A) — check the curated tool list the connector exposes has
   no delete entry, not just that delete happens to be unimplemented.
4. **Reminder delivery is pull-only** (PPM's read, to be put to xian when 1702 comes up) — a due
   reminder should NOT arrive unprompted through the connector; it appears only when asked. This
   is the row most likely to get built wrong if someone assumes MCP push parallels the web app's
   own reminder surface — flag it to whoever builds this, not just test it after.

## What has to happen before either is runnable

- xian's word on the draft-store migration (holder 1) — nothing below that is buildable.
- The curated tool/resource names themselves (Lead's naming, UQ-14 on 1701).
- A #2242 allowlist sitting for the disposable seat account, same as every other MCP served run.
