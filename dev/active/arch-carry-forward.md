---
last_updated: 2026-12-15 06:32 PST (12-15 START)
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

**12-15 START (2026-12-15 06:32):** 2685 landing validated (`8e4a16bb88` tree = merge of `2b4eca9d72`; 22 tests pass; HOST accepted the floor-0 proofs; the real-floor report is about 12-28, CIO's, and I read it then). 2683 read from source: the unregistered action floors (no write), reach is xian and no principal only; lever ruled conditional on the 12-04 vs 12-14 base sha256 (01M9X1TSAT, asked of Lead). Owed: rule the lever when the sha comparison arrives. 2684 waits on Lead's per-row trace; I read the relabels.

**12-14 STOP (2026-12-14 21:27):** beta `12eb85a697` (promoted 19:45, no migration, `b2651split`). I validated it: its 8 runtime commits are each one I reviewed (01M9VX1EEC). Main CI 14 of 14 green. Rulings are in decisions.log (12-14).
- **On main, not served:** 2681's reconnect line (`2b0927441b`, go 01M9W05W6Y; CXO's words passed). 2596's env-read census and its two ceilings (shape go 01M9VX1M8S; HOST's Custody-Read 01M9VWZWKW). The 2537 model-JSON helper. At the next promotion, validate each and ask Web for the three GitHub asks plus one failed-for-another-reason read.
- **2568 (Sonnet 5.5 on the default tier), running:** day one started at about `21:16` (Lead 01M9W22C0G). It runs program-checked ×3 arms, then classification plus condition 5 on 4.6. Day two is classification on both 5.5 arms; ethics and prose come later.
  - The bar (decisions.log 12-14): program-checked passes of 6 ≥ 4.6, and a benign refusal fails the arm. Ethics is HOST's probe-set bar. Prose is CXO's blind 20 inputs. Untraced calls stay on 4.6 by name.
  - Classification is scored on `routing_corpus_1283` with the alias rule and a rail-precedes column (01M9W1PY1R).
  - **Owed by me:** if 4.6's condition-5 cells fall below 12-04's 24 of 24, Lead sends it to me before any 5.5 cell is read. Read that, then each stage's table against the bar, when Lead's ACTUAL mails arrive.
- **After close (12-14, written at 21:44; logged in decisions.log; goes into the 12-15 START entry):** day one ACTUAL was $3.05. Program-checked meets the bar on both 5.5 arms. 4.6's condition 5 was 23 of 24; the prompt pin passes, so it's sampling. I ruled one ×6 rerun of the cell and that day two proceeds (01M9W3N0Y2). Owed: read day two's classification table and the rerun.
- **Later (written at 22:05):** the 5.5 `between_tools` low arm FAILS classification (01M9W4VPTP); adaptive runs next on another day. 2683 (4.6 reaches the hidden entry 1 in 4 on the Launch cell) is the live finding: I asked what the app does with the unregistered action. Watch 2683 and 2684.
- **2685 (branch sweep; updated at 22:48):** go on the code at `2b4eca9d72` (the staged-index refusal and the cycle-branch skip; 01M9W6D0N5, then this go). HOST's PASS is 01M9W6NK78. CIO lands after HOST reads the dry run. Validate the landing when it's on main.
- **2580:** step 2 is done (GitHub lists and projects moved; projects on main at `12eb85a697`). Step 3 next: `_github_list_read_failed`, `_handle_list_reminders_query`, the list remainder. 2682 ("what shipped this week" stale grant) rides with step 3.
- **2675 closed** (fail-closed numbered delete). **2639, 2596 closed.**
- **Next, unchanged from 12-13:** the 2643 dry run (HOST rules); the 2582 step 2 build; 2666's claim-table migration; 2665's callers; 2615's migration. 2577 and Q15 are on xian's card (identity limit, root fix 2136).
- **Lesson today:** my 12-09 "967 env reads" came from a `'*.py'` pathspec that matched every Python file. Scope a pathspec before quoting the count (corrected on 2596).

**12-13 STOP:** beta was `1e05be911a`; its promotions were validated and its threads carried above or closed. The full text is in this file's git history.

**12-12 STOP:** beta was `761934f683`. Its threads (the promotion, the held branches) closed today. The text is in this file's git history.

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
