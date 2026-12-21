---
last_updated: 2026-12-21 15:27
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
**12-21 15:27 (WORK), supersedes the 12:27 block where they differ:**
- **Served on beta `87bc4096b8` and passed by Web and CXO:** 2547 A (2547 may close; 2760 holds the OpenAI cell), E (2746) and 2755.
- **On main and validated, riding the next promotion together:** 2757 `7004774b41`, 2761 `ff47bf562d` and 2762 `05214194f1`. Web's served read follows.
- **2759:** candidate B failed the corpus (12 flips). "Descriptions first" is withdrawn as a default (decisions.log; memory `feedback_router_description_edits_scatter_more_than_examples`). Candidate A's corpus PLANNED comes from Lead on 12-22, timing HOST's. If A fails, the fix shape is the main call seeing the shown list (ADR-083, CXO).
- **2763** (spend READ op): option 1 ruled by CXO, placed by PPM. It gets its own router PLANNED once built.
- **Roster `--add`:** waiting on HOST's self-check revision.


**12-21 12:27 (WORK), supersedes the 09:27 block where they differ:**
- **On main and validated:** 2758 `8122576a63` (served on beta `12400780a8`; closed); 2547 A `5c267669b1`; E `ec0296a0a4`; 2755 `160b0ac61e`. A, E and 2755 ride the next promotion together; then come Web's served reads for each.
- **2547 is ruled: A lands under the fallback tie** (01MACZ7X2H, decisions.log). The OpenAI cell is 2760, which records B's lever.
- **2757 is approved pending the measured run** (01MAD12GN8): `9c92e43feb` plus CXO's (a), with the release line on the grouped confirm only, built via `note_released()` beside the READ mark (01MAD22N5C). Bar: at least 5 of 6 to the list op, yes/no controls, and E's rows 5 and 11 as controls on the combined tree (01MAD4HFB5). 2759's two rows: I rule their expected outcomes when the PLANNED arrives with Lead's trace.
- **The roster `--add` tool (HOST `ddebe346ba`) is approved on one condition:** a `line_hits` self-check, refusing a term that can never fire (01MAD3HFW6). Validate it when it lands.

**12-21 09:27 (WORK), supersedes the START block where they differ:**
- **E + clarify ending + 2755** on `lead/2746-none-ends` `824ed238f8`: Arch PASS (01MACSTNBX), HOST PASS (01MACSK3FZ). They land after **run 4** meets its bars (GO given, cap $1.30). I judge the ACTUAL.
- **2757** (PPM): clear's verb question marks at its RELEASE; the grouped confirm gets a `read_op_claims_turn` read. Follow-up commits, measured in the next whole-turn run.
- **2754:** a pick's list is the shown list for the floor's view. Write positions wait for a served read.
- **2747 p2 candidate 4:** candidate 2's rules plus CXO's positive sentence, and the view carries `created_at` ("newest" means created, per CXO). Bars unchanged.
- **2752 served** (`3592bc9f85`); its turn 2 arming over the set is safe. **2758:** part a fails closed when labels are duplicated (ahead of the run-4 landings); part b groups before the cap (01MACTF7TX).
- D5 accepting `all` for delete_todo is approved in principle; it rides the next router PLANNED.

**12-21 06:27 (START), the current state (12-20 STOP block, re-verified with gh):**
- **Beta serves `da2de0a713`:** 2582 family 2, 2748 (both halves), 2744, the 2745 clear half, 2746 p1. Web's served reads pass; 1191 sessions with 0 loop mismatches.
- **On main, not served:** 2747 p1 (`4a523d5136`, validated). It goes in the next promotion.
- **2746:**
  - p1 is served and stays (01MABC7M1D). CXO re-asks if p2 slips past Thu 12-24.
  - **E** (`lead/2746-none-ends`, `c4a9eb17c5`): a release clears the armed-turn flag, so the ordinary consult runs. HOST PASS, conditional on the whole-turn pin covering all four kinds. Lead builds the harness at 12-21 START, then sends one PLANNED.
  - **Measured run bar** (x6, whole-turn): no write without a confirm; purple and hmm route none at least 5 of 6; show my to-dos and delete 2 reach their op at least 5 of 6; the questions reach the floor.
  - p2 one-or-all: CXO's third wording is in candidate 3. **If it fails, that kind's release ends in code (pre-ruled 01MABGMVJQ).**
- **2747 p2:** candidate 2 is NO-GO (the calendar neighbour 3 of 3; unverified places 19 of 168). Candidate 3 (`lead/floor-part2-c3`, `14ffc74b16`) is built.
  - **Bars** (01MABGMVJQ, 01MABGR1DM): 0 false; the no-list line verbatim on position rows only; all eight neighbours at x6 in both arms; a regression means 2 or more of 6 worse; at most 1 unverified place; the release rows show no question or offer at all, at least 5 of 6.
- **The next PLANNED (Lead to HOST)** carries E's six messages, candidate 3, `delete all of them` with a list shown (2752), and delete's "to-do" corpus row (2745: the router keeps the noun in the name, 6 of 6). **I judge its ACTUAL against the bars above. No bar moves (rule 7).**
- 2749: the checkout-time measure on the three setup blocks is mine, read when Lead's fix lands.
- 2744, 2745, 2748 and 2729 CLOSED. 2426 CLOSED 12-18 (standing row cleared).
- **2547:** OpenAI credits deadline Mon 12-21 18:00 (xian via Exec); else candidate A under fallback clause 4 on Tue 12-22.
- Memory index: CIO applied the prefix form 12-20 (19,689 B); guard is Pard's 24,000 B cap; nothing owed by me.
- 2750 (clear through the flip; xian's live-set word through Exec when its screen is ready), 2751, 2752: Lead's, placed by PPM.
- #1855 seam census: ask for it once 2746 p2 is served (floor offer sightings: three today).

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

