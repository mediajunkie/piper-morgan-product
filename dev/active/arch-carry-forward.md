---
last_updated: 2026-12-22 15:28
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
**12-22 WORK fire (15:27 slot). Full record in the 12-22 session log.**
- **2768 CLOSED** (12-22 by Lead/PPM; served re-read on `c32775dc02` PASS). Beta serves `c32775dc02` (promotion 82).
- **2770:** end state `2d981ec213` met bars A-F (0 wrong saves 24/24). Lead lands it as one squash with `Arch-Review: 01MAFBBHE01E8BRABVBW3WKEQF`. Landed as `c67eaadeac`, VALIDATED (01MAFDR4T6), served on `3c852ec504` (promotion 83), Web's read PASS 5/5 (01MAFGJ5JP). The close is Lead's with CXO's word; the close names the meetings and to-do rows as re-asked.
- **2771:** build `5edd7378f5` conforms. Required: reuse the consult's reading at the drop (one read per turn), pinned. Tip `76e97381da` met bars A-G (01MAFGV4TT); accepted (01MAFGXW7T). Landed `6f19575589`, VALIDATED. The one-sentence fix landed `eaa8ea219d`, VALIDATED. 2779 landed `8b46e70d87`, VALIDATED. Next: one promotion carrying all three, then Web's served reads. 2773 step 2 reuses the turn's reading (01MAFG70M1). 2771 CLOSED (Lead, on CXO's PASS 01MAG1KQJT). **2773:** armed question NO-GO (01MAFYBACM; `hmm` stored 6/6); narrow step (arm nothing, CXO statement) landed `85b4c8091a`, VALIDATED; served read after promotion (Lead/Web); full question waits on D4a. **Carrier 1 PLANNED** (Lead 01MAGNBTG5R26QG4K430WTJRWE, tree `3d131e8dcb`): bars confirmed; waits on HOST's GO; judge the ACTUAL. **2776**: its own PLANNED after carrier 1 lands. **2786** served PASS (the floor road); row 1 waits on the 2750 rerun. **D4a ACCEPTED** (xian 12-22 17:26; ADR-078 updated). Carriers: (1) reminder task question (2782+2780, 2776 re-measure), (2) to-do title question (2773 full). Each its own PLANNED; I set bars. **2785** landed `168293f268` VALIDATED, served at promotion 85 (`71f3b29ec1`); Read B must rerun with non-date titles. **2787** landed `7dc3a2b311` VALIDATED; promotion and served read next (no `mark them done` on beta until 2790). **2790** (the first verb answer completes more than one row with no confirm): mechanism ruled (wants_complete mirrors delete's confirm offer); Lead builds; review it. **2786** landed `03ea70f4b9` VALIDATED; the served read waits on the next promotion, and row 1 on the 2750 rerun. **2788** ruled (key alias; no reading of the message for dates); its measured read goes in Lead's next PLANNED. **2786** mechanism ruled (answer_leads_to + second mark); build pending. Explainer for xian owed at sprint 5 (standing item). **2750:** no build; bars set (01MAFZ7EGY, 01MAG29KE1: bar 4 counts any copy; reminder row added); awaiting HOST GO and the ACTUAL.
- **2776:** candidates `7d4a7fccdd`/`b6c8763987` (example) and `80c5bd9b28` (description) NO-GO. The description fixed `25:99` 6/6 but the task-answer row was 5/6. Path: ADR-078 D4a (PROPOSED, 🔒 xian via Exec 01MAFAHPV0, filed 12-22, escalate once after 12-23 if unanswered), then 2780 (the task-question summary, its own PLANNED), then `80c5bd9b28` re-measured with the same bars. If xian says no, rule a lever that doesn't move the catalog line.
- **2778** (router drops a qualifier into `all`): filed by Lead; the lever is a router reading, never code inferring the qualifier; HOST reads any confirm-scope change.
- **2773, 2774, 2777, 2779, 2780:** Lead's. 2759 candidate A not yet planned today. 2763 CXO. Roster `--add` (HOST) validate on landing. 2746 p2 / 2732 after 12-24.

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

