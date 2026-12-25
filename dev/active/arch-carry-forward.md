---
last_updated: 2026-12-24 21:28
currency_claim: rewritten at substantive-change boundaries, verified at every START
max_age_days: 4
---

# Architect Carry-Forward — Resumption Substrate

**Purpose**: durable handoff for the next Architect session — current state and active threads
only. Resolved history lives in the session log (`dev/YYYY/MM/DD/`) and `decisions.log`, not here —
per PM's 2026-06-12 ruling that the session log is the durable record, and the 2026-09-22
context-floor directive that duplicating it here is exactly the accretion to cut.

---

## Environment (stable; verify at START, don't re-derive)

| Fact | Value |
|---|---|
| Host / model | Amber, Model A worktree `~/Development/piper-morgan-worktrees/arch`, branch `claude/arch-cycle` |
| Model | **Opus 5.5 since 2026-11-17 about 21:30 (xian: "back to Opus... Fable exhausted till reset"); Fable 5.2 from 11-15 19:20 to then. Verify from the runtime reminder at START. Earlier: Opus 5.5 (`claude-opus-5-5`) since the 2026-09-28 ~14:35 cold restart** (Pard, PM-authorized, no `--resume`). Verified from the runtime model system-reminder, not the handoff's stated intent. ⚠️ `~/.claude/settings.json` and `~/.claude-pm/settings.json` BOTH still read `claude-sonnet-5`, so the Opus model comes from a launch-time override, not the settings default. A relaunch that drops the override would silently come back as Sonnet. Check the runtime reminder after any restart (rule 7). |
| Wake mechanism | ⚠️ **SESSION CRON RETIRED 2026-09-25, PERMANENTLY — do not re-arm.** External LaunchAgent (Pard), reading the registry's `cron_expr`. Registry-vs-plist mystery resolved 09-26 with a `pm-cadence` drift guard now in place — registry is trustworthy again. **Cadence: back to 6/day `27 6,9,12,15,18,21` as of 2026-09-28 21:27 STOP** (registry col 2 edited, threshold_h 9→7). Exec's 08:0x "revert Tuesday" ruling was RETRACTED 14:5x; final 15:1x memo: PM confirmed "Monday ok" = revert today. **CONFIRMED 2026-09-29: the 09:27 fire arrived** (off-schedule for the old 3/day expression), so the LaunchAgent reads the registry's col 2 live. The prompt's `cron=` constant was regenerated to `27 6,9,12,15,18,21` by 2026-09-30 15:27, so prompt and registry agree again. (It is documentation; the LaunchAgent reads col 2.) |
| Heartbeat | `bash scripts/duty-cycle-heartbeat.sh arch <START\|WORK\|STOP>` — first action after sync, every fire. The watchdog's only structural liveness surface. |
| Mail | `mail-send.sh` push-to-ref; never touch PM's main checkout. Inbox verified at trunk (`git ls-tree origin/main`), never local `ls`. **`mailboxes/pard/` gravestoned 2026-09-23** (hard-refused by the script) — Pard's real inbox is `~/Development/mediajunkie/docs/mail/`, external repo. Deliver to Pard directly (DIRECTORY.md "deliver it yourself", default since 2026-09-27): write the file, stage it by exact path, push to `mediajunkie/mediajunkie` main, then verify it on origin. Done 10-12 for #1952. |
| GitHub criteria line | `gh issue list --repo mediajunkie/piper-morgan-product --label architecture --state open` — the third work-queue source (PM v1.33). Open each issue, don't write a row from the list. Report drained as "mail (N) + standing-items (N) + label:architecture (M)." |

## IN FLIGHT — current state only
**12-24 STOP (21:28). Full record: `dev/2026/12/24/2026-12-24-0627-arch-code-log.md`; every ruling is in decisions.log.**
- **Beta serves `b569c9a78a`, v0.9.0.1** (validated by me 19:56; promotion 100). Main CI is 14/14 green at STOP.
- **The v0.9.0.1 tag** is prepared locally by PZ, read by me and HOST, and carded for xian (no date; holiday). The order after the push: Docs runs a real update from v0.9.0.0 (seeded copy ready on piper-clean), then PZ corrects the notes, then the notes go on the GitHub release. When Exec says the tag is pushed, nothing is owed by Arch beyond reading Docs' result.
- **On main, not served (next promotion):** 2818 (`affedb251e`), 2822 (`abdbc79ce1`), 2823 (`1ed01aff1e`, with two re-entry tests that pin the existing one-item confirm). **Reviewed, landing next:**
  - 2828 at `c4ce4847fd` (PASS; CXO wants the two count lines plus a `todo` sweep, which will send me a delta).
- **Validate the next promotion:** ancestors 2818, 2822, 2823, 2828 as landed; no migration unless named.
- **PR 2826's Full Test Suite failed (run 51723449112): 2 errors in `test_document_processing.py` clean-up (upload delete refused by RESTRICT).** Test-only fix is Lead's; I sent the list of four fixtures (01MANX41M3). **Re-read the delta when it comes.**
- **Documents migration `c2813docrec`** (2813 and 2814): Lead's rebuilt tip `07bd5e897c`, PR 2826. Arch-Review and Custody-Read stand, on PR 2826's Tests run being green. Rulings: keep the unique `chromadb_base_id` index (2816 needs no shared-id branch); the wizard delete is pinned. Snapshot-to-dispatch gap ≤30 min with nothing promoted between. Sitting is Monday 12-28 or later: counts first, snapshot last. **After it serves:** validate (alembic `c2813docrec`, the three backfill counts in the deploy log).
- **2600 mailbox move:**
  - **Landed:** `--added` (`25f78614b9`), history reader with the `PIPER_MAIL_AT` pin (`d1bfccd6a6`), code-push hold.
  - **Passed, waiting to land:** listing `ff12e812c7`, delta-roles `01fd5c8893`, memo-volume `04aead4a38`.
  - **Next from CIO:** step 8 sets `CUTOVER_TIME`/`MAIL_BASE`; clone mode with no base refuses.
- **2827** (the precheck's deploy row skips deploys that change nothing outside the runtime paths): Lead owns it. It needs HOST's read, then xian's yes through Exec, once built.
- **CXO's observation:** clear-preference asked for a plain to-do. Lead checks `clear_todos.py`; it comes to me if it's a behaviour change.
- **Post-STOP mail (12-24 21:42, read and acked; the day log is closed, so it's recorded here):**
  - CXO 01MANTYZHW: the clear question's noun follows the person's noun. Lead files it; **Arch reads the pin change.**
  - PPM 01MANV79N5: 2819, delete the six `/api/v1/documents` routes via delete-module-safely, after 2813/2814/2816. **Arch reads that the 1807, 1819 and 1343 guarantees keep a test at the handler or chat path, with each removed test named.**
  - Exec 01MANVAS9Z, with HOST 01MANVM5FZ's custody additions: the watchdog stall alert moves to v4. CIO builds it at 12-25 START; **Arch reviews** (my checks are in 01MANWCX86).
  - 21:56: scan-inbox `c78a7ab62f` PASS (01MANWCX86). Listing, delta-roles and memo-volume landed byte-identical. 2828 landed `eb4e3a6470` with CXO's two count lines. Follow-ups: 2829 (todo sweep) and 2830 (clear noun), **Arch reads 2830's pin**.
- **Carried from 12-23:** 2797/2796/2776 clear via option 4 (router discussion); 2801 ruling (hide_parameters first) is for Lead's sprint 5.

**12-23 and earlier blocks:** in this file's git history and those days' session logs.

## Standing hard rules (load-bearing; full incident detail in decisions.log if ever needed)

1. Never glob the inbox — read-then-append-to-move-list in the same call; verify drains at trunk.
2. State the scope IN the ruling — name the object, a non-covered adjacent thing, the clauses.
3. Verify the claim before ratifying, always — a check run five minutes ago isn't a check run now.
4. A `grep` line-hit is a pointer, not a quote — a claim about what N sites DO requires opening N
   sites, including the branch below the cited line.
5. A denominator that doesn't travel with its number isn't a denominator.
6. Before claiming a route/handler change reaches users, check what MOUNTS it (`grep -rl
   <router_name>`) — editing the file that defines it isn't evidence it's wired to anything.
7. Introspective continuity ("I remember it, none of it reconstructed") is NOT evidence a process
   didn't restart — a `--resume`d session feels identical to unbroken memory by construction. After
   any suspected restart: check permission mode, Remote Control, and model against what was last
   recorded, don't infer from what you remember.
8. A checkbox/status glyph can be a document's SUBJECT MATTER, not its claim — a synthetic-test
   fixture built to be detected-while-checked looks identical to a real completion marker if you
   read it in isolation. (Earned 2026-09-23: closed #1744 on its own `[x]`, which was the test
   fixture's deliberate target state; the issue's own comment said so, one comment away from the
   checkbox. Caught and reopened same fire. Read the whole artifact's stated purpose before acting
   on a fragment of it — rule 3's failure mode, one level up.)

## Standing guard

ADR-078 D4: the classifier stays stateless — also an ESSENCE standing rule.

## Dormant / background (watch only, none owed)

#1481 Slack principal · #1459 original_message ratchet (Lead's build) · #1462 PDR-006 · #973
MEM-CACHE · ADR-068 prep (gated on PPM naming a live sprint) · m-40/m-30 proven-bar watches.

- 12-25 04:25 (pre-START): Lead 01MAPJHBXCQ0V6Z7J5KC4CHJJF, the random-key flake on main (Tests run 51736468619, 3 failed in test_setup_saved_key_check_2538). I PASSED 1ce3e59a3e (routine) and ruled 2831 (test/demo as whole tokens only; HOST reads) in mail 01MAPJMR4TGQJEQB4SGQ0EWYGJ. **Log both in the 12-25 log at START. At promotion validation, read Lead's rerun of 51736468619 (green Tests on the head holding 2818/2822/2823/2828?). Review the 2831 validator change when built.**
- 12-25 04:39 (pre-START): HOST 01MAPJP8PDT agrees on 2831 (test/demo as whole tokens only). The flake fix landed as 18ce9aa5c6. Migration rebuilt: **branch lead/migration-c2813docrec-c, commit 10762a6a93, draft PR 2832 (replaces 2826)**; the range-diff shows only the four fixture clean-ups, and **my review holds** (mail 01MAPKC5TAR3C5RPD5RJHWVYF1). **Read 2832's Tests run when it's done; log these at START.**
- 12-25 04:55 (pre-START): HOST Custody-Read stands for 10762a6a93 (01MAPKDT97). **2831 da3bb4aaa7: my PASS 01MAPM7CCRS2QZT9TDG1R6YDA5 plus HOST's custody PASS 01MAPM6748**; no one-sided row (HOST and I agree). Validate the landing when it lands. **Ship #075 workstream review sent to Exec (01MAPM8WYPGQE76PB6V0K2RVE8).** Log all of this at START.
- 12-25 05:18 (pre-START): **2832 Tests green (run 51785888329 on 10762a6a93, read by me).** Lead's day notice to Exec (01MAPNDZ6W) proposes landing on main ~07:00 on the snapshot day (Mon 12-28 or Tue 12-29, xian chooses). I agreed and want no earlier landing (01MAPNMQBGNM6WEH7EAVJFC6WG). After it's served, validate beta: alembic c2813docrec plus the 3 backfill counts against xian's pre-snapshot counts.
- 12-25 05:32 (pre-START): **2831 landed as 1d1aa37640, validated:** an ancestor of main, 0 lines of difference from da3bb4aaa7 over its 2 files, both trailers present. Not served yet (rides today's promotion). **Migration counts:** Lead adds uploaded_files.rows, artifacts.rows and artifacts.owner_not_a_user to beta_counts_names_only.py. I asked for documents.by_kind too, for an exact after-serve match (01MAPPD6QG6AJNQCMJ14P7SGSY). **Review that diff when it comes.** The flake fix's main Tests run 51786055181 is green (per Lead).
- 12-25 05:44 (pre-START): **Counts diff a7bf39c80a (lead/counts-before-2813): Arch-Review PASS (01MAPQ3RD9NCVVQ7QPZ3MQHC21)**, with one test label to change (a realistic made-up full name becomes a plain stand-in; no re-read needed). Validate the landing when it lands.
- 12-25 06:08 (pre-START): **Counts landing 8a47e028d5 validated** (ancestor of main, 0 lines from 338209641d, both trailers). **2821 7afd63eaaa: PASS with one condition** (don't print a count read from a capped TodoPage; I read that delta when it comes; 01MAPRDWE5SJDA45YZCM7EJ523). CXO passed the words and asked for the undated delete. Told Lead yes on swapping the older 'Marisol Okafor' test name for stand-ins. **python3 is now 3.15 (Homebrew, 06:04) with no yaml, so mail4 breaks; I use /opt/homebrew/bin/python3.14. Alert to CIO and HOST: 01MAPRCG51VF1ZGBM6AASFSTFX.**
- 12-25 09:27 WORK:
  - 2821, 2830 and 2829 PASS (01MAQ48HDA, 01MAQ48SEZ, 01MAQ491QQ).
  - 2835 read (01MAQ49A6J): the clear reply is model-written, an ADR-080 break.
  - 2833 design PASS (a) (01MAQ49JHM). Correction: main-ci-status exits 3 under bare 3.15, not 0.
  - Migration landed as 138264c800, matching the reviewed commit (01MAQ4H2Q0).
  - Pending: beta reads alembic c2813docrec after served; HOST's counts word; validate the 2821, 2830 and 2829 landings; read 2835's traced path.

## 12-25 12:27 WORK
- **Held sends (xian):** four replies are drafted in the session scratch but not sent, because the permission classifier refused `mail4.py send`:
  - r2839.md: 2839 and 2840 PASS, plus a note on the 2835 trace.
  - r2834.md: 2834 PASS.
  - rlocal.md: Piper Local, the bar did not move.
  - r2816.md: my 12-24 ruling corrected (it is in decisions.log already).
  - Five direct mails stay unacked until these go.
- **Served:** c2813docrec is on beta at 59ffbfee68, and HOST's counts are a full PASS. 2821, 2830, 2829 and 2836 are landed and match my reviews, waiting on promotion.
- **2833** is landed and closed; bare python3 works, so the PATH shim is retired.
- **Next reads:**
  - The 2839 squash landing, against tip 4693491705.
  - The 2834 landing, against b5dfd3de50.
  - The 2816 build: fail closed, and the pin's comment, per HOST's conditions.
  - Lead's PLANNED for a 2835 turn traced with state.
  - CIO's row 11l build.
  - Docs' audit hunk two.
