---
last_updated: 2026-12-12 21:27 PST (STOP)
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

**12-12 STOP (2026-12-12 21:27):** beta still `761934f683` (no promotion today). 2582 counters at STOP: 873 sessions, 0 mismatches, uptime 22628 s. Main CI 14 of 14 green. Every ruling is in decisions.log (12-12).
- **Tomorrow's promotion (Lead), validated by me:** the order is HOST's second 2582 read (at or after 23:12, or HOST's START), then xian's snapshot through Exec, then the precheck and dispatch. It carries `b2651split` (2651), 2640 (4833d8c7f4), 2643 (a8416d1f76), 2653 (0d2d638a5f) and 2659 (test only). Check: the alembic diff is `b2651split` alone; ancestors include 6346af22ce, 7bc2463428, 8e583cd104, e005f592c6, 53a8cc865a and the three above; **no commit from 2655, 2658 or 2661** (held on branches, since the promotion copies main's tip and has no sha input); the beta release output is quoted with its upgrade line (HOST); Web's beta spending-limit page read is first after it.
- **Held on branches until after the promotion:** 2655 (passed: a195e24e15 through 7293b51589, one set, Custody-Read 01M9PJ2AY4), 2658 (40c37caf87 passed), 2661 (three commits passed, ending 1a89da8c7b). Validate each landing.
- **After the promotion:** the 2643 dry-run `eligible` against xian's counts number (HOST rules on turning DRY_RUN off; I read that change). The 2582 step 2 build. A precheck that quotes `alembic_revision` (Lead; I judge "only tightens").
- **Filed today:** 2660 (fold the 904 include-done word list into the list selector), 2661, 2659.
- **Lessons today:** grep decisions.log through for the issue before ruling (I ruled 2650 three times; memory written). Check the deploy mechanism before prescribing (I told Lead to "name a sha" and there is no sha input).

**12-11 STOP (2026-12-11 21:27):** beta `8c8764fefd` (promotion 36: 1516, 2618). Main Tests was red from Lead's 2632 (a standup pin); the fix landed at 53ce76228e, and its Tests run on 065f2e0f53 was in progress at STOP. Promotions 29 to 36 were validated today. Every ruling is in decisions.log (12-11).
- **On main, not served:** 2580 step 1 (f5e6350ab4, validated on main: chat module at 19,587), 2632, 2631 (6e777d74bf), the credential count split (5b2b2f5ab4), 2582 step 1 (67c6717dfa). **Promotion 37** is tomorrow from 07:00 (Lead), on a green Tests run. Validate it: the sha, ancestry, the diff stat, the release line.
- **Item 10 (guard install route):** steps 2, 3 and 4 and the route-aware hook check (e0583b263f) are on main. "Guard custody" CI is live (a `Custody-Read:` trailer on guard and gate commits). Pard's job passes HOST's read. Next: xian loads the job, two clean runs, the switch, then HOST's check. The installed-hook test reads red on Amber until the switch (that's honest, not skipped).
- **Rulings today (after the restart):** 2580 rules 1, 4a (answer the READ lines) and 3 (identical router input plus the suite stands in for the paid corpus run when the catalog and prompt are unchanged). 2582 step 0, step 1 and step 2's shape. 2622 purge (served). 1516, 2618, 2631 and 2632 (my 2632 pass missed removeShare; HOST caught it; fixed). Item 10 step 3 and 4 points. The corpus stays out of custody; filed 2633 (a row floor, owner:ppm). Projects gap read (P1 to P3).
- **With xian (via Exec):** the two 2582 beta log reads on 12-12 (at least 8 h apart; step 2 builds after both read 0); the names-only counts after promotion 37; the item 10 load and switch; the 2577 landing yes; the 2608 trial; 2625; 2600; the 2614 MCP deploy.
- **Read when they land:** 2580 step 2; 2582 step 2's build; 2636 (the wider escape scan; integrations.html first); 2633; 2615's migration; 2616; the first 2577 dry run.
- **Lessons today:** ack by id after reading, never by looping over a fresh inbox list. Check send output before logging "sent" (the guard refuses a tree hash: use --git-unchecked with a reason). Reading one page whole and taking the rest on tests misses a site class (removeShare). A test that checks a folder's name doesn't check what's in it.

**Older blocks (12-10 back to 10-27) were cut 2026-12-11 (2606's state-file size note).** Full text: `git show 50b41893cd:dev/active/arch-carry-forward.md`. Every ruling in them is in decisions.log, and durable owed items are in `arch-standing-items.md`. Read the old file before saying an older thread is closed.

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
