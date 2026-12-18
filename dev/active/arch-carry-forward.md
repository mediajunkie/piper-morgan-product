---
last_updated: 2026-12-17 21:28 PST (12-17 STOP)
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

- **Rule-9 store item (12-18, mail 01MA4PEAXY to Lead and HOST):** ruled by mail. Read Lead's diff and migration when sent, and write the decisions.log entry only once the fix is served. Neutral wording only until then.
- **12-18 morning:** 2698 is served (Web's Zebra ask says 5 of 17, and CXO passed the Anthropic half); it stays open for the OpenAI residual. 2683's turn is released to xian. 2426 is escalated to Exec once (01MA4WS28B), with no further escalation. 2159 step 1 is served; step 2 is ruled, and step 3 starts with the writer reads (todo_items, conversation_turns, insights first). 2524 is passed with conditions. 2106 is closed. The 2580 step 3 sorting note is on the issue (comment 7841696996).
- **12-18 09:30:** 2426: xian said yes, and the ADR-083 D6 amendment is ACCEPTED. The build `78695f0124` passed review with one whole-turn test owed; next comes landing, then the promotion validate, then Web's served read and xian's 2683 turn. 2524: (b) is NO-GO, the third wording dropped, so it stands at (c). The no-word-lost handler step lands alone, and I review its diff. Whether to take (a) to xian is PPM's call. 2159 step 3: the JSON rules are ruled and the insights precondition is met. Still to come: the counts (xian via HOST) and the to-do share-route trace (Lead).
- **12-18 12:40:** On the served build: 2426 and 2524 (c), both closed. On main, not served: 2707 removal and the standup census change. Kept-keys `061cb50986` has PASS from Arch and HOST and lands on its suite. Under review, by mail only: 2710's patch has PASS from Arch and HOST; it lands on a green main with a promotion straight behind, and I validate that promotion. 2712: Lead removes the write routes, then I review. The graph is out of Production (2714, Fast Follow); the learning plan names both no-input stores. 2713 is ruled (median over repeats, bar kept); Lead builds and I review. Waiting on HOST's counts from xian.

**12-17 STOP:** main CI 14 of 14 green. The GitHub reconnect family is closed on served replies: 2682, 2701 and 2702 (CXO 01MA3N55XF). 2696, 2424 and 2695 closed. 2697 and 2700 fixed.
- **2698 (the floor's "5 of 17" count), candidate 3 `8328c02724`:** built, not screened. On 12-18's ledgers, OpenAI first, 72 calls, against CXO's bar 01MA2QYNXM (OpenAI at most 1 of 12 failing closings, Anthropic 0 of 12, the capped line word for word; the neighbour rerun). It's the last wording. If it fails on OpenAI only, Arch and CXO weigh it against main's false "all", and a per-account provider read goes to xian through Exec only then. Beta's default provider is Anthropic by code; whether any account is OpenAI-only is unverified. Then I review the build and landing. 2683 stays open until 2698 serves.
- **2691:** one row ("is github connected?"), owner:arch. Reopen trigger: the next accepted catalog change's full corpus.
- **Rules from today:** an unanswered sample is unmeasured, handled as the bar says beforehand. A HOST-authored guard change passes on `Arch-Review:` plus `Custody-Author: host` (warn-only until 12-30). A pre-arm connection check asks the resolver plus `from_degradation`, never a fresh router `initialize()` (the #1279 leak). One `is_cutover` predicate serves every gate. Which issue holds which work is PPM's call, not mine.
- **2692:** lands after Web's `/what-changed/` page answers 200 (404 at 18:27). **2680:** read the first real smoke-failure capture. **2685:** CIO's real-floor report about 12-28.
- **Standing, unchanged:** 2580 step 3; 2538; 2514; 2149; the 2643 dry run; 2582 step 2; 2666; 2665; 2615; the floor-category census. 2577 and Q15 are on xian's card.
- **Open small:** the withdrawn `lead/2424-list-reads-project` stays on origin.

**12-14 STOP and earlier:** their threads are closed or carried above. The full text is in this file's git history (`git log -p dev/active/arch-carry-forward.md`).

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
