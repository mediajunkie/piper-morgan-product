# Served-run plan: #1705, "same Piper" grants resource (MCP-path increment 6)

**Status: plan only, not a runnable script.** No MCP tool or resource exists for this yet (1705
is unbuilt — "waits only on its build slot" per the readiness file). This is the pre-write Exec
asked for: the exact turns, ready to drop into a script the day the resource ships. Writing it
now surfaced one correction to the readiness file's own served-run column (below), which matters
for whoever builds the increment, not just for PZ's eventual run.

**Verified how:** read `web/api/routes/grants.py`, `services/trust/grants.py` and
`services/trust/grant_words.py` at `origin/main` (not from the readiness file's prose, from the
code itself) — the read/revoke API, the one capability shown today, and how granting actually
happens. Layer: source read, nothing run.

## Correction to the readiness file's served-run column

`docs/internal/planning/g6-mcp-increments-readiness-2026-12-06.md` row 1705 says: "Grant
`act_without_asking` on the web page, read it through the connector, revoke it on the page, and
read it again." **The grant half is wrong against current code.** `web/api/routes/grants.py`'s
own docstring: "There is no turn-on route in the first build: the one row shown cannot be turned
on from the page." `services/trust/grants.py`: `NOT_GRANTABLE = frozenset({ACT_WITHOUT_ASKING})`
— `grant()` raises `GrantRefused` for it. `act_without_asking` is instead the existing working-mode
preference from issue 1510, set in chat ("just do things directly from now on",
`consent_gate.py:534`), and `has_grant` reads that preference directly — there is no separate row
to grant. **Revoke is correct as written**: the page's "Take back" button calls
`POST /api/v1/settings/grants/act_without_asking/turn-off`, which sets the working mode back to
collaborate (`_turn_off_working_mode`), and the next `has_grant` read sees it immediately (no
cache).

Flagging this to PPM (1705's owner) and Arch (ruled it's a read) separately — it changes how the
test account is set up for the served run, which the readiness file's wording would get wrong if
followed literally.

## The run, once 1705 ships (resource name a placeholder — fill in from the actual build)

Seat account: a disposable one, allowlisted for the sitting (xian's paste, per #2242), not
`pz-q8-fresh` (Q8 is closed and keyless; this needs a connected MCP session).

1. **Baseline, no grant set.** Fresh account, working mode never declared. Read the MCP
   grants resource through the connector. Expect: `act_without_asking` reads as not granted
   (`none`/`false`, whichever shape the resource returns) — B1's "an account with no grants
   reads 'none', not empty or failed."
2. **Set the grant via chat**, not the page (the only way today): send
   `"just do things directly from now on."` in a chat turn on the web app, same account.
   Confirm the chat's own reply acknowledges the mode change (read the turn's text).
3. **Read the MCP resource again.** Expect: `act_without_asking` now reads as granted. This is
   the increment's core proof — "same Piper," the resource and the chat surface agree because
   `has_grant` is the one reader for both.
4. **Revoke on the page.** Sign in to the web app, `/settings/what-piper-may-do`, click
   "Take back" on the `act_without_asking` row. Confirm the page's own response text
   (`grant_words.turned_off_line`) and that the row now shows off.
5. **Read the MCP resource a third time, same session, no new connection.** Expect: the revoke
   shows up on this next read — ADR-086's "from your next message" promise, and the no-cache
   note in `revoke()`'s own docstring. This is the row most worth getting right: a resource that
   cached the second read would pass step 3 and silently fail step 5.
6. **Rubric rows (A to C, per #2168):** B7 specifically — the resource reads grants only, and its
   response text claims no proactivity beyond what's granted (it must not say "so I'll just do
   X" — that's a different gate). Quote the resource's literal returned text for B7, not a
   paraphrase.

## What's still open before this is actually runnable

- The resource's name, its MCP tool/resource registration, and its exact response shape are
  Lead's build — none of that exists yet, so steps 1, 3 and 5 above are turns to run, not yet
  callable code.
- The disposable seat account and its #2242 allowlist sitting are xian's hand, same shape as Q8.
- `UNPROMPTED_UPDATES` and `HINTS` are in `CAPABILITIES` but not yet in `grant_words.SHOWN` (one
  row shown today) — if 1705 ships reading all three capabilities rather than just
  `act_without_asking`, add their rows to this plan rather than re-deriving it; they likely
  can be read the same way, but check each one's grant mechanism before assuming it matches
  `act_without_asking`'s working-mode special case (`_FROM_WORKING_MODE` is a frozenset of one
  today; `UNPROMPTED_UPDATES`/`HINTS` would use the plain `grant()`/`revoke()` row path, not chat).
