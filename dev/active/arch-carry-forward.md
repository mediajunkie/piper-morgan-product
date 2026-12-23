---
last_updated: 2026-12-22 21:27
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
**12-22 STOP (21:27). Full record: `dev/2026/12/22/2026-12-22-0628-arch-code-log.md`; every ruling is in decisions.log.**
- **Beta serves `7dc3a2b311`** (promotion 86), carrying 2773 narrow, 2785, 2786 and 2787.
- **Closed or closing:**
  - CLOSED today: 2768, 2771, 2779;
  - 2770 served PASS;
  - 2787 Reads 1, 3 and 4 served PASS; Lead closes it.
- **After STOP (2026-12-22 21:45, to log at the 12-23 START):** carrier 1 ACTUAL NO-GO on T 12/36. 2788 met. Next lever (b), create_reminder's description, 14 rows + the full-corpus table (01MAGPXBEHXVVR1NWP14Z8B324). Acked CXO 01MAGP0BPF, Lead 01MAGP0DEY, CXO 01MAGP1SYZ.
- **Carrier 1 PLANNED (ran)** (D4a: 2782 with 2780, plus 2788's router read; tree `3d131e8dcb`; Lead 01MAGNBTG5R26QG4K430WTJRWE). Bars confirmed (01MAGNFYV3VSMHR807CASBMGE3); HOST GO, cap $1.00 (01MAGNK2DFPASB3WQXJ9XK6XV6).
  - **Owed by Arch:** judge the ACTUAL against T 36/36 (0 saved on the answer turn), N 0/18, L, D; 2788's rows 6/6 each, judged on their own.
  - Then carrier 1's landing review.
  - Then **2776**'s own PLANNED (`80c5bd9b28`, bars unchanged).
  - Then carrier 2 (2773's full title question).
  - On `none`, my view is re-ask once, then release; CXO rules the words.
- **2788:** `0289ada0d7` approved to land (one key list), with reading 1 on the unreadable-date line. Validate the landing. The close needs the measured read plus a served read; 2773's example row closes on the same served read.
- **2790:** Lead builds at the 12-23 START.
  - Two write sites: `wants_complete` and the always-ask branch.
  - Mirror delete's confirm offer; store the meaning on yes, including the older delete branch; the exception clause stays.
  - A `no` stores nothing (pin).
  - **Owed by Arch:** review the build.
  - The router-resolved road is 2791, with 2750.
- **2786:** `03ea70f4b9` VALIDATED; served PASS on the floor road. Row 1 waits on the 2750 rerun.
- **2785:** `168293f268` VALIDATED; its served rows wait on 2750's flip, which waits on 2778.
- **2750:** NO-GO on bar 4; the rerun after 2778, with the no-promise row.
- **2778** (a qualifier dropped into `all`): Lead's; the lever is a router reading; HOST reads it.
- **D4a ACCEPTED** (ADR-078). The router-context explainer for xian is owed at sprint 5 (standing item, key router-context-explainer).
- Also open: 2759 candidate A; the roster `--add` validation (HOST); 2746 p2 and 2732 after 12-24; 2789 (Lead); 2781 (the verb re-ask gets an exit phrase, CXO's words).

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

