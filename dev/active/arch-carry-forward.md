---
last_updated: 2026-12-18 21:28 PST (12-18 STOP)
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

**12-18 STOP:** main CI 14 of 14 green. Beta serves `5a16637c70`; I validated both of today's promotions (`0c2bbc1d40` and `5a16637c70`).
- **Served and closed today:**
  - 2426 (the ADR-083 D6 amendment is ACCEPTED);
  - 2524 at (c);
  - 2707, 2712, 2713 (closed by me), 2715;
  - the 2159 census steps 2–3 and the key-audit narrowing.
- **Not public (rule 9), by mail only:** the 2710 fix is served. HOST's served read is pending (Web redid it with a real request; the counts go to xian via Exec). Write it up only after HOST says the read is done.
- **2717 (the four cold operations):**
  - the fall-through `1abc51b5fa` has PASS (01MA6BVKBQ) and HOST's read (01MA6C3XH7); Lead promotes it 12-19 in the window, and I validate that promotion;
  - CXO's served pass then follows;
  - catalog removal is not taken (PPM on 2149);
  - the four delete proposals come to me and HOST before any cut; each names the `try` and the `Verb.PRIORITIZE` classifier sweep.
- **After STOP (21:40), to log at 12-19 START:**
  - Lead 01MA6CCR62: 2717 fall-through on main (`9bffe1754b`).
  - Lead 01MA6CGT81: delete proposal 1 (learning). Approved, mail 01MA6D85NA: row retired not fixed; formatter left out (Lead files it, owner Arch); READ stays.
  - PPM 01MA6CJN20.
  - HOST 01MA6D9TMM: delete path agreed, with 4 conditions.
  - Lead 01MA6DMTW9: the forcing test needs an EXEMPT row. Approved with wording, `KNOWN_RED_CEILING` 9→8, `env_repo` goes (mail 01MA6DXYT0). 2719 filed (formatter orphan, owner Arch).
- **2718** (the floor's `str` signature; the two `Any` helpers): owner Lead, routine, my review.
- **2580 step 3:** A, F, B, settings, C and the C follow-on are all on main. The chat module went 16585 → 13785.
  - Rules: constants are imported from the chat module, and no handlers-package import goes at its top; guard rows relocate at unchanged totals.
  - Group D's likely-live set waits for xian's served count (on his card, private file). The floor, `_make_error_result` and `_nothing_running_reply` go in step 4, with the pin mapping planned first.
- **2716** (stored key prefixes): owner HOST. It waits on HOST's count and xian's word, then Lead's clearing statement for my read.
- **The learning plan** names the graph and compost bin as no-input stores. Production rests on the learned section (2550). The graph is in Fast Follow (2714).
- **Carried from 12-17:**
  - 2698: OpenAI residual open;
  - 2691: trigger is the next accepted catalog change;
  - 2692: Web's page 200;
  - 2680: the first real smoke-failure capture;
  - 2685: CIO's report about 12-28;
  - 2704: PPM at sprint 5 (12-24).
- **Standing, unchanged:** 2538; 2514; 2149; the 2643 dry run; 2582 step 2; 2666; 2665; 2615; the floor-category census. 2577 and Q15 are on xian's card.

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
