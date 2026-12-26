# Lead carry-forward

Hashes, run numbers and mail ids are from tool output in the session log `dev/2026/12/25/2026-12-25-0417-lead-code-log.md`. Older blocks were dropped at this rewrite; they are in the session logs of 12-21 to 12-25.

## State at 2026-12-25 16:03 PST (written during the 15:46 fire's drain)

- **Beta serves `b08a72ade0`** (Web's reads today). Issues 2821, 2830, 2829, 2836, 2828 are closed on served rows. 2827 is closed as not planned (Arch, `decisions.log` 2026-12-25 13:40); its follow-up is issue 2845 (does `docs/` need to be in the image), owner:lead, not started.
- **Arch's `mail4.py send` is refused in Arch's session** (the auto-mode classifier; since before 12:02 PST on 12-25). Exec is asking xian; only xian's word in Arch's session clears it. Escalation: 01MAQRAX1EC16VRH90MAS0BAAC. **No `decisions.log` line stands in for an Arch-Review mail id, and no seat sends as Arch** (Exec, HOST). Rulings Arch writes to `decisions.log` are rulings and can be built from.
- **Six branches wait for Arch's review mail id. Land each as ONE SQUASH with its trailers; HOST runs a landing check on each.**
  - 2816 `lead/2816-document-delete`, tip `4a8d43ba70`. Custody-Read 01MAQFVV5V4F7FKV7CW1MKZG2G.
  - 2839 with 2840 `lead/2839-document-name`, tip `4693491705`. CXO-Review 01MAQC7909BGYG97SR3M2306YZ.
  - 2837 `lead/2837-todo-not-found`, tip `40c1d59d21`. CXO-Review 01MAQGBPKMMNMKJ8VZ5J5AXXGN.
  - 2842 `lead/2842-named-clear`, tip `8ca51e100d`. Custody-Read 01MAQK4W0A8Z8P8F0NXD9WYTE5. No CXO line owed.
  - 2835 and 2841 floor guard `lead/2835-write-verb-guard`, tip `92a2c7359e`. CXO-Review 01MAQSNG2QT5CFF8ZFJFMM4D6F, Custody-Read 01MAQT74KC5FP513B5Q4FD6QWS. CXO ruled the clear verb question counts (01MAQV4SH6Q0S1C8PPHSXMZZM6): the line stands as built; only Arch's mail id is missing.
  - 2844 `lead/2844-remove-names-todo`, tip `6184f728a4`. CXO-Review 01MAQTE1G15ABNCNHGHM1BRM93, Custody-Read 01MAQT99MYBCJ07C88JYRBX238.
- **After the landings:** one promotion (precheck read whole, inbox re-read, dispatch in its own call, tell HOST at dispatch and when served), then Web's served reads as CXO and PPM wrote them in those mails, then the closes. 2835 closes on the guard (PPM); 2841 stays open for the router fix; 2818 closes after 2839 is served and re-read.
- **Router fix for 2841** (after the guard, rule 7, bars in its PLANNED: a x6 sentinel table plus the full corpus x1, no row moving). Measured 12-25: `remove <title>` with no noun is routed to the delete confirm 6 of 6, while `delete <title>` and `clear <title>` are "clarify" 6 of 6. Table on issue 2841.
- **2843** on `lead/2843-written-dates`, tip `3460270c3b` (three commits), pushed. Month-and-day (with or without an ordinal ending) and ISO read; Arch's placement built (decisions.log 12-25 16:11); no bare weekday (PPM, issue comment 8080363367). CXO-Review 01MAQWKWW4546YNJY5G6PNB6PQ (couldn't-read line) and 01MAQY4J8VNZHJYS846W1TKZ1C (weekday line). Served-read list in 01MAR0PT97N4HCMK0KJWNDR1CX. Waits on Arch's mail id. HOST Custody-Read 01MAR4V3D9W1AZ1763KR7TD4NQ (all three commits). Arch has reviewed it PASS in their log; the mail id is still owed.
- **2812** on `lead/2812-delete-todo-knowledge-service`, tip `b8a22528e1`, pushed. Review asked 01MAQZW9N4VXWVPR9WXKQJTCRT. Needs Arch's mail id AND HOST's Custody-Read (ceilings file and architecture file change). The full unit run was before the two knock-on fixes; enforcement was re-run whole after. HOST Custody-Read 01MAR4S4QB0ZEP0E78SHHM6D1N in hand. Arch has reviewed it PASS in their log (and filed issue 2846); the mail id is still owed.
- **2845** (does `docs/` need to be in the image): rows 1 and 2 done on the issue (comment 8083249161): 0 touches under `docs/` from app code in the unit set, the smoke set and a boot. Mail 01MAR5F3Z426F244GKZ1F76S3B asked; HOST named three gaps (01MAR5N1T3HSVVV6H46GBS5Q19), answered in comment 8083444953 and mail 01MAR63CNGFQSJ5H738G5DPFNS (signed-in traced run, alembic traced, build files read: still 0). Waits on Arch for the ruling and HOST for a view. Nothing built; any image change needs the ruling, HOST and xian through Exec.
- **Paid runs:** none pending. The guard's example read cost $0.2445 of a $0.90 cap and HOST matched it to the ledger (01MAQTY1RYC83XNQQXGA13AAAA). Any run needs PLANNED, HOST's GO, then COST in its own mail.
- **2806 row 4:** build after sprint 5 work (learn-a-pattern lead line from CXO 01MAQ4G3WCYJDN48235F9MB04F; a draft ask reaches a draft).
- **The v0.9.0.1 tag push is xian's own hand.** Nothing for Lead.
- **2764 local Slack read:** blocked, no seat has a test Slack workspace; clears: xian through Exec.
- **Counts from xian's beta runs stay in private mail only** (HOST's rule): no number in a log, issue, comment or commit.

## Next, in PPM's order

The six landings above; the router fix for 2841; 2843 once ruled; D2 (2554); 2819 (the six documents routes, after 2816 lands; skill `delete-module-safely`); 2807; 2808; 2812; 2810; 2809; 2811 arms (rule 7); 2838; 2845; 2806 row 4.

## Criteria line (step 2b)

`gh issue list -R mediajunkie/piper-morgan-product --label owner:lead --state open --limit 200 --json number,title,updatedAt`, newest update first; open each one not already in this file.

## Trees

- `../lead-2730`: on `lead/2827-precheck-deploy-row` (issue closed, branch held, one local-only commit). Free to reuse; the branch can be left.
- `../lead-2732`: on `lead/2812-delete-todo-knowledge-service` at `b8a22528e1`, clean, pushed. Free to reuse.
- `../lead-2696`: on `lead/2843-written-dates` at `3460270c3b`, clean, pushed. (`lead/2816-document-delete` is at `4a8d43ba70` on origin.)
- Scratch (not in the repo, may be cleared): `/private/tmp/claude-501/s/864106691684/scratchpad/`.

## Rules I slipped on (re-read before acting)

- Mail reads are never piped, and the inbox listing is never cut (`guard-inbox-cut` refuses `| tail`).
- A pre-push in a side tree with no mypy venv leaves the mypy gate UNCHECKED: run `../lead-spend/venv-mypy-gate/bin/python scripts/check_mypy_gate.py` by hand there before landing, with the lead venv first on the path.
- A branch push is refused unless that branch is checked out (the checks read the worktree).
- A stacked branch conflicts when its base lands as a squash: cherry-pick the top commit onto main's tip instead of merging.
- A first census with a loose pattern missed strings ending in a full stop; the pin's stricter scan found them. Run the pin's own scan as the census.
- No realistic made-up full name in a test (Arch, 12-25): use a plain stand-in.
- Before naming test directories in a pytest call, check each exists: a missing one makes pytest exit 4 with nothing run (twice on 12-25).
- A new call added to `services/intent/intent_service.py` fails the line-count ratchet (issue 2580): put the code in its own module and call it from a module that is not ratcheted. Run both enforcement files before the wide run.
