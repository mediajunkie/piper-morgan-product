---
last_updated: 2026-12-22 06:28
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
**12-21 21:27 (STOP), re-verified 12-22 START against GitHub: 2768, 2770, 2771, 2773, 2774, 2776, 2777, 2759, 2750 open and owner:lead; 2763 owner:cxo; 2775 closed.**
- **Beta serves `d1d8cff502` (promotion 81, run 50971402850):** 2770 `5980f2b171` and 2768 fix 2 `83a31850a9`. The first dispatch (50963460092) failed at the digest read, before any change. Served-passed today: 2547 A, E, 2755, 2757, 2761, 2762, 2769, 2768 fix 2.
- **On main, not served:** the sentence follow-up `aa5e2da594`, validated (CXO's fallback is in; the old sentence is gone from services). It promotes once the window opens at 07:00. **2768 closes after its served read**, with the named-group road deferred by URL to 2750.
- **2770:**
  - Landed as measured, a named exception in decisions.log: 3 of the 4 release rows pass, and `list my meetings at 3pm` still binds on CLARIFY. The issue stays open.
  - The served read waits for a lead-up traced to arm the time question (2776 blocks the 25:99 lead-up).
  - The catalog candidate tests first whether `classify_armed_reply` gets `pending_offer_summary`. All on 12-22's spend: Lead plans, HOST gives the GO, I set the bars before the run.
- **2771:** design approved. The line follows the dropped offer's declared effect (option 1; CXO accepts). Owed from Lead: the build and its PLANNED (8 kinds x6, the latency median and slowest, the floor-offer non-READ row). If the floor line reads stiff, the fix is in the registry.
- **2776** (an unarmed model-written time question), **2777** (due-tomorrow doesn't narrow), **2773** (the `for tomorrow` title: ask for the title, keep the date), **2774** (never label an unconverted time): all Lead's, placed by PPM. Rules for 2773 and 2774 are in decisions.log.
- **2775:** CLOSED (seen at the 12-22 START via gh; both landings validated 12-21).
- **2759:** candidate A's corpus PLANNED is 12-22 (Lead; timing HOST's).
- **2763:** CXO option 1, placed; its router PLANNED comes once built.
- **Roster `--add`** (HOST): validate it when it lands (the `line_hits` condition, 01MAD3HFW6).
- **2746 p2 / 2747 p2:** ride Lead's PLANNEDs. CXO re-asks 2746 p2 after Thu 12-24; 2732 is held by CXO to 12-24.
- 2547 ruled (A served; the OpenAI cell is 2760). 2750 (clear_todos live: HOST's custody note first, then xian through Exec), 2751, 2752, 2772: Lead's.

**12-20 and earlier blocks were cut 2026-12-21** (in the 12-20 session log and this file's git history).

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

