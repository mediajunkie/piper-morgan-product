# Plan: one event loop, then retire the per-call engine (issue 2582)

**Author:** Arch, 2026-12-09. **Status:** plan for Lead to build in PPM's order. Nothing is built until this has been read.
**Source:** an outside review's finding A3 (Major), agreed 12-08 (mail 01M9BV88AK).

## What exists today (measured 12-09 on origin/main)

- `AsyncSessionFactory.session_scope_fresh()` (`services/database/session_factory.py` line 182) builds a new engine on every call: `pool_size=1`, no pre-ping. It yields one session, and on exit closes it and disposes the engine. Its docstring cites issue 442, "Future attached to a different loop".
- **119 uses** across services and web:
  - `web/api/routes`: 53
  - `web/api/dependencies.py`: 22
  - `services/integrations/slack`: 7
  - `services/auth/token_blacklist.py`: 7
  - `services/intent_service/document_handlers.py`: 5
  - other files, 1 to 3 each
- **The global engine:** `services/database/connection.py`, `db = DatabaseConnection()`, initialized lazily on first `get_session()`. It has `pool_size=10`, `max_overflow=20` and pre-ping, the settings tuned for Fly's proxy (issues 2085 and 2101). Seven route and service sites also call `await db.initialize()` by hand.
- **The server runs one loop:** `main.py` ends with `asyncio.run(main())`, and uvicorn serves inside it. The two `asyncio.run` calls before it (the migration check and `is_setup_complete`) don't touch the global engine: the first builds a sync engine, and the second already uses `session_scope_fresh`.
- **Tests run many loops:** pytest-asyncio 0.21.1 in auto mode gives each test function its own loop. The global engine binds its pool to whichever loop first opens it, so in tests a second test can draw a connection whose futures belong to a closed loop. That is the likeliest live source of the 442 error today. On hosted, a second loop would need a thread with its own loop that touches the database; none was found. `asyncio.to_thread` work is synchronous, and the loop watchdog doesn't touch the database.

## Two hazards a naive replacement would hit

1. **Commit semantics differ.** `session_scope()` commits on clean exit (contract issue 1193). `session_scope_fresh()` never commits: it only closes, which rolls back anything not committed. Swapping one for the other at a call site that writes without committing would turn a silent rollback into a commit. Each site moves to a scope with the **same** semantics. A non-committing scope on the global engine (`session_scope(commit=False)`, or a named `read_scope()`) is added first.
2. **Pool behaviour changes.** Today each fresh call opens and closes its own connection. Moving 119 sites onto a pool of 10 plus 20 overflow changes concurrency limits and adds pre-ping. That is the benefit (no connect per request, no churn against Fly Postgres), but it needs a measured before and after on staging.

## Steps

**Step 0: measure before changing anything (one change, no behaviour change).**
- `DatabaseConnection` records the running loop's id when it creates its engine. `get_session()` compares it with the current running loop. On a mismatch it logs one structured event, `db_engine_loop_mismatch` (both loop ids, the caller's module), and carries on as today.
- Run the full suite once with that event counted. Leave it on beta for a day of normal use.
- Expected: mismatches in tests, zero on hosted. If hosted shows any, that entry point is found and fixed first, and the rest of the plan waits.

**Amended 2026-12-11 (Arch, after step 0's count):** the suite already bypasses the global engine on the `session_scope` path, through conftest's autouse `_1452_session_scope_nullpool` fixture (a NullPool engine per test). Step 0 counted 2 mismatches on a clean suite (one each from `schema_validator` and `ethics_audit_cleanup_job`), with the weak-reference comparison. "Mismatches expected in tests" was wrong. The revised step 1 is below; the original text follows it, superseded.
- A total-calls counter sits beside the mismatch counter (`get_session calls: N, loop mismatches: M`), so the suite's number has a denominator.
- Step 1 is now: trace why each of the two stray callers reaches `get_session` past the fixture, and fix it. Then the suite reads 0. The fixture stays; no run without it.
- The gate before step 2 is beta's log after step 0's promotion (34, `27c7a63734`, 12-11 16:45 PST). Fly's log buffer may not hold a day, so xian reads it twice on 12-12, at least 8 hours apart, with HOST's command (a count, the buffer's span and the caller values). The gate passes on 0 mismatch lines in both reads, with the spans covering some signed-in use. Any mismatch stops the plan until that caller is fixed.
- Step 4's suite pin guards callers that bypass `session_scope`; beta's log guards the server.

**Step 1 (original, superseded 2026-12-11): give tests one loop per session, or a per-loop engine for tests only.**
- Preferred: a test-session-scoped event loop in conftest. pytest-asyncio 0.21's `event_loop` fixture can be overridden at session scope. The global engine then lives on one loop for the whole run.
- If test isolation needs per-test loops, the fallback is an autouse fixture that disposes the global engine after each test (`await db.close()`), so the next test opens a fresh one on its own loop.
- Either way, the full suite with step 0's counter must read **zero** mismatches before step 2.

**Step 2: own the engine in the server's lifespan.**
- `web/startup.py`'s lifespan calls `await db.initialize()` at start-up and `await db.close()` at shutdown, so the engine is created on the server's loop, once.
- The 16 hand-written `await db.initialize()` calls in services and web (files.py 8, auth.py 5, user_timezone.py 2, user_context_service.py 1; counted 12-11, the plan first said seven) stay as harmless no-ops (they return early when initialized). They are removed in step 4.
- Add `read_scope()` (or `session_scope(commit=False)`) next to `session_scope()`.

**Step 3: move the call sites behind a ratchet.**
- New key `session_scope_fresh_calls` in `scripts/ratchet_ceilings.json` at today's count (119; re-measure at build time), shrink-only, equal discipline.
- Move by family, smallest risk first:
  1. `web/api/dependencies.py`, 22 sites. These already commit after the yield (issue 470), so `session_scope()` minus their own commit is exact.
  2. Read-only route families.
  3. Auth and token blacklist.
  4. Slack.
  5. The rest.
- Each family is one commit. It names the scope chosen per site and why (committing or not), and lowers the ceiling.
- After each family lands, staging runs; HOST reads the auth family.
- **As built, 12-20 (Arch's rulings in `decisions.log`, 2026-12-20):** the detector is `scripts/check_session_scope_fresh_calls.py`. It counts uses from the syntax tree, 94 at introduction, not lines. Sites move to `session_scope_no_autocommit()` and keep their own commit. Pre-serve `asyncio.run` sites stay on the fresh scope and are listed with reasons in `scripts/session_scope_fresh_exemptions.json`. Order after the dependencies family: web routes, Slack, the rest, auth and the token blacklist last.
- **Second family, web routes, 12-20:** 43 sites in nine route files (`setup`, `settings_integrations`, `files`, `artifacts`, `ui`, `lists`, `intent`, `projects`, `admin_consequential`) moved to `session_scope_no_autocommit()`, each keeping its own commit; ceiling 82 to 39. `web/api/routes/auth.py` waits for the auth family. `web/utils/llm_key.py` waits for the Slack family, because a Slack handler calls it. Tests that double the old scope by name for a moved site now double both names.

**Step 4: delete.** When the count is 0, `session_scope_fresh()` and `_create_fresh_engine_and_session()` are deleted with skill `delete-module-safely`, along with the hand `db.initialize()` calls. Step 0's event stays as a guard. Its count must stay 0 in the suite, which is pinned as a test.

## Acceptance

- The step 0 counter reads 0 in the full suite and on beta for a day.
- The ratchet key reaches 0, and the two functions are gone.
- No commit-semantics change at any site: each family's commit says per site which scope it took and why.
- Before and after on staging: request latency on three routes from the dependency family, and Postgres connection count at rest and under a short burst.
- HOST read the auth and token-blacklist family.

## Not in this plan

- Any change to Alembic or the sync migration engine (`get_sync_migration_url`).
- The scripts' own engines (`scripts/`). They run in their own processes, so they are out of scope.

## Verified how

- Read `session_factory.py` in full.
- Read `connection.py`: `initialize`, `get_session` and `close`.
- Read `main.py` lines 465 to 503; `is_setup_complete`'s session use; the `migration_checker`'s engine; and `web/startup.py`'s lifespan grep.
- git grep counts of `session_scope_fresh` by directory, and of `asyncio.run`, threads and `to_thread` across services, web and main.py.
- pytest.ini and requirements.txt for the pytest-asyncio version.
- Not run: the suite, any server, any count on beta.
