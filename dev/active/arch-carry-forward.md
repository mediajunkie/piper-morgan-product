---
last_updated: 2026-12-20 21:28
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

**After the 12-20 DAY-CLOSED (21:43–21:50), to go in the 12-21 START entry:**
- CXO 01MABHC6GY: candidate 3 is agreed as built (the no-elsewhere sentence stays scoped to the to-do block).
- Lead 01MABHWSTX: the hand-added index lines come from the harness's save instruction, so the durable fix is a check.
- CIO 01MABHNV8G: the memory-index prefix change (`cio/memory-index-prefix`, `e244652e1e`; 22,404 → 19,689 B). **I approved it as routine (01MABJ2WE7).** The durable guard (`--check` in Pard's cycle, or the hook) is a guard change, so it's HOST's read. `--out` without a path raises an IndexError (minor). CIO takes the slope decision to Exec at under 1,500 B or 2027-01-25.

- HOST 01MABJ60BH: no custody objection, on two conditions (save the old index first; apply by the generator). Lead 01MABJ89S0: Pard declined `--check` and lowered the cap to 24,000 B. CIO 01MABJDFCB: applied (19,689 B, 4,311 B of room; the pre-change index saved in `dev/2026/12/20/`; `--out` guarded in `ed041fb3a7`). CIO takes Pard's cap as the guard, and revisits a rebuild hook (HOST and Arch read it) on a second cap-red caused by hand-added lines. Nothing owed by me.

**12-20 21:27 (STOP), the current state; it supersedes the rows below where they differ:**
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
- 2750 (clear through the flip; xian's live-set word through Exec when its screen is ready), 2751, 2752: Lead's, placed by PPM.
- #1855 seam census: ask for it once 2746 p2 is served (floor offer sightings: three today).

**12-20 START additions:**
- **2729** (CXO, owner:lead): the delete pick released at turn 3 (second unresolved answer); the "delete both" confirmation was floor text. Ruled 01MA9XTTWM: (1) a confirm opener for the #1855 seam after Lead's census (I rule the counts); (2) the no-loop release stays, row 2 wording is CXO's; (3) the overdue-subset pick on the capped-pick shape. Lead builds after the promotion and the decline screen. Web's two-turn reads (armed pick plus "the overdue one") measure 2723, which Lead holds; 2720 and 2724 close today.
- 2719 CLOSED (dropped).

**12-19 21:27 (STOP):** main CI 14 of 14 green. Beta serves `5d92eb1766`. Lead promotes the three commits on main (`c40fe33fb2`, `9d97296398`, `0a4e809f8a`) after the 2582 `/health` read at 06:46 on 12-20; I validate that promotion by the usual method.
- **2547 "raise my cap" decline (the screen story):**
  - Candidate A: the three prompt lines, with "make my limit $40 a month".
    - It meets the bar on both Anthropic bases (01MA8W0P65).
    - On OpenAI it misses only "set my limit to 100" (2 of 6, gpt-4o; 01MA8WVCGK).
  - Candidate B (the line "set my limit to $40 a month") is read on 12-20. OpenAI goes first, cut down to 108 calls under a cap of about $1.30. If B misses that cell, B's Anthropic run is skipped and A lands (01MA8XMGZ8).
  - The fallback is a rule set before the result (01MA8X3SVY, with CXO's yes in 01MA8X0KS7): a target-only OpenAI miss lands with all three phrasings and the cell filed (Production). Any miss in a neighbour, a corpus row, a spending question or the meeting example is NO-GO.
  - In the landing commit:
    - the verb-shim and `router_none_stands` exemptions for curated decline keys, and the `update_status` pin;
    - `chat_invisible` 38 → 39 (HOST reads it);
    - `CATEGORY_TEACHING` with the screen ids;
    - `DECLINES_NOT_IN_FLOOR_LINE`;
    - the 2413 hash pin moved and named;
    - `decline:change_spending_limit` rows in the 1283 corpus, with REVIEW in the router corpus;
    - the milestone row keeping its ruled `action:list_milestones`.
  - The Slack sender-only lines are landed (`c40fe33fb2`, `9d97296398`) and not promoted.
- **Filed today:** 2728, the router on OpenAI sending "when's the milestone deadline" to `get_project_status` 4 of 6, noted on 2567. CXO filed 2727 ("what's due this week?" gets the calendar line on beta; owner:lead).
- **Served reads owed on 12-20 (Web; CXO judges):** 2720, 2722 and 2723 (the rows due 12-19), and 2724's one-overdue case.
- **2726** (an old literal-id row on beta): HOST's, with xian's read through Exec.
- **Docs version-file fix:** my routine read when it arrives.

- **Not public (rule 9), by mail only:** the 2710 fix is served. HOST's served read is pending. Write it up only after HOST says the read is done.
- **2580 step 3 and step 4:** group D's likely-live set waits for xian's served count (on his card). The floor, `_make_error_result` and `_nothing_running_reply` go in step 4, with the pin mapping planned first.
- **2716** (stored key prefixes): owner HOST. It waits on HOST's count and xian's word, then Lead's clearing statement for my read.
- **Carried from 12-17:**
  - 2698: OpenAI residual open;
  - 2691: trigger is the next accepted catalog change (the sample is in; a router-description clause is proposed);
  - 2692: Web's page 200;
  - 2680: the first real smoke-failure capture;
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

## 12-20 12:27 WORK
- **Served on beta `f0aff03cd3`:** 2730, 2582 step 2, 2736, 2734, 2737. CXO passed 2736, 2734 (b) and 2737 served; Lead closes them.
- **2735 delete:** approved through tip `0f2373c0f7`. It lands on a green suite with the trailers Arch-Review 01MAAHCE30 and Custody-Read from HOST 01MAAHEHT2. The complete/clear row comes next, as a new pending kind (my six conditions).
- **2582 step 3:** AST ratchet with ceiling 94; the rename to `session_scope_no_autocommit()` first; pre-serve sites stay fresh and are exempted; first family dependencies.py.
  - No family lands until a longer clean read of the beta counters (first read: 9 sessions, 0 mismatches). HOST reads later.
  - Review the ratchet commit `591c0d7b53` when Lead sends it.
- **2732:** CXO's hold to Thu 12-24.
- **2547:** credits deadline Mon 12-21 18:00, else A under fallback clause 4 on Tue 12-22.

## 12-20 15:27 WORK
- **2735: closed**, served on `5886234f8b`. 2736, 2734 and 2737 are closed too.
- **On main, not served:** 2739, 2740, and 2582 step 3's first family plus the detector gaps (the family is served on `5886234f8b`; the detector is scripts only).
- **Approved, not landed:** 2741/2742 (Arch-Review 01MAAWBVSY).
- **2582:** the step 3 condition is met (HOST's beta reads). The second family is web routes. Rulings: the ratchet counts AST uses (ceiling 82 now); pre-serve sites stay fresh and are exempted.
- **Open follow-ups, owner Lead:** 2738 (a corpus row, paid run, HOST's PLANNED first) and 2743 (named complete dates the copy).
- **2547:** credits deadline Mon 12-21 18:00.
