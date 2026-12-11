---
last_updated: 2026-12-11 14:20 PST (pre-restart handoff)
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

**12-11 so far (to 14:20, before Pard's restart for Claude Code 2.1.346):** main 13/13 green at 12:27; beta `11da29d767` (promotion 33). Promotions 29 (2578 alone), 30 (2621 alone), 31 (2619 repositories, the 2617 heading, the counts script), 32 (2595 alone) and 33 (2614 code; the MCP app serves it at xian's deploy) validated today. 2619 served on both halves (close it). 2622 census read (links by turn id; feedback.conversation_context added; widened test rule). Every ruling is in decisions.log (12-11).
- **Ruled today:** 2619, 2622, 2621's shape, 2617, 2605 (with HOST's 13 conditions), and the 2577 design and diff. Passed: 2578 (four conditions, all met), 2606 both parts, 2607, 2603, 2624, 2574, the mail4 NOT SENT line, 2595, the counts script. 2063 packet read for my rows.
- **With xian (via Exec):** the 2577 landing yes; the 2608 trial; the 2621 backfill (count, then --write, then count; at 0 on all five columns I tell Comms, CXO and Docs to remove "Standups aren't encrypted yet"); the counts command; 2625 (the mobile prototype: delete or keep); the 2600 repo creation.
- **Read when they land:** 2580 step 0 (Lead, now); 2582 step 0 (Lead builds, Arch reads); the 2622 build and its dialog; 2615's migration (with the clear-route condition); 2616; step 0 of 2580 and 2582; the first 2577 dry run (a release-history refusal means the served- tag gets its own yes).
- **Habits from today:** Drain lines in the skill's full form (blocker; clears; asked). cc Lead only on rulings Lead builds. When a change alters what's installed, grep .github/workflows for code run inside the image.

**12-10 STOP (2026-12-10 21:27):** main 13/13 green; beta `9768a7c1de` (promotion 27: 2590 viewport, 2588 routers at import). Promotions 26 (work items closed) and 27 validated today. The weekly meter reset at 21:00; sprint 4 opens Friday (2578 first, then 2577). Every ruling is in decisions.log (12-10).
- **Learning (xian: end-to-end learning gates the Production milestone):** the deep dive and the ruling are in `docs/internal/architecture/learning-history-and-canonical-store-2026-12.md` (Arch sections 1, 2 and 4; Docs section 3). Ruled: a `learned` section in `personalization_contexts` (ADR-075 amended); accepted items only, through ADR-086 grants; `learned_patterns` is evidence only; V2 is the first writer; per person, never pooled. Deliberate correction words are kept, visible and deletable; no content is extracted from a person's work (posture line 10). Build is 2615 (Lead, PPM's order; a migration: my read, HOST custody, xian's word).
- **Call record (posture paper):** one owner-scoped table, one row per call under a grant; `user_grants.evidence` is computed from it. Issue 2616, built with V1's first grantable acting. The posture paper is with xian.
- **1.0 scope line (PPM's proposal):** nine conditions; with xian.
- **Builds I read when they come:** 2603 (Q4 option A, CIO, sprint 4), 2614 (MCP colleague-model failed reads; my shape is on the issue), 2577 and 2578 (Thursday night on), the A7 and A8 smalls, 2580 and 2582 step 0.
- **2600 (mail move, sprint 5):** mine is the read of the 107 readers, after CIO's plan.
- **Waiting on xian via Exec:** the signed-in check; the alpha issuer host; the JWT prefix compare; the work-items row count; the secure_credentials names-only count; /login on his phone; the board field rename.
- **Lesson (12-10):** I acked four mails by subject line and claimed "no objection" to a paper I hadn't read. CIO's require-read caught it. Read before ack, always; the refusal now labels "acked, never printed by read here".

**Older blocks (12-09 back to 10-27) were cut 2026-12-11 (2606's state-file size note).** Full text: `git show 50b41893cd:dev/active/arch-carry-forward.md`. Every ruling in them is in decisions.log, and durable owed items are in `arch-standing-items.md`. Read the old file before saying an older thread is closed.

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
