---
currency_claim: none
currency_claim_reason: "Rewritten at the end of every substantive fire (multiple times/day) — a
  max_age_days check would either be trivially satisfied or would need an implausibly short
  window. Declared honest per check-refresh-promises.py's --state-files mode (found ungapped/
  undeclared 2026-09-12, PPM's own seat, same self-audit pattern CXO/CIO/Exec ran this week) —
  see the prose 'Last rewritten' timestamp at the top of this file for the actual live claim."
---

# PPM Carry-Forward

**Role**: Principal Product Manager (PPM)

**Last rewritten**: 2026-12-22 08:49 PT (after the 08:46 wake). Older blocks (10-07 through 12-20) were trimmed at this STOP; the session logs and this file's git history hold them.

**Criteria line (every fire):** `gh issue list --state open --limit 4 --json number` for the newest issues (each one opened and placed: milestone Production, a plan-section row, board Status Product Backlog plus an Epic); then `gh issue view N --json state` over the marks owed below. Automated issues (ROLE-HEALTH-CHECK, FLY-AUDIT; github-actions author) are not placed in Production.

**Mechanism**: LaunchAgent cadence (`:33` past 6, 9, 12, 15, 18, 21). An empty `CronList` is normal; never arm a session cron. No pytest or venv on this seat.

**Routing**: never mail PM. Anything for xian goes to `exec`, naming which of the three kinds. Never pair close/fix/resolve with `#N`.

**Placing**: `gh issue edit N --milestone Production`; `gh project item-add 1 --owner mediajunkie --url … --format json --jq .id`; `gh project item-edit` for Status (`PVTSSF_lAHOADE-8s4A-JwAzgxpGyU`, Product Backlog `e7d1c990`) and Epic (`PVTSSF_lAHOADE-8s4A-JwAzg2hWcg`: PROD-CONVO `3675e4c4`, PROD-DATA `c773445b`, PROD-INFRA `d10beb01`); graphql readback. Then the plan row, the heading count, the Total prefix, heading sum = gh, snapshot, generate the map, update the artifact.

## Now (12-22 morning; carry through the day). The log `dev/2026/12/22/2026-12-22-0633-ppm-code-log.md` holds it.

- **Plan:** Total 415 = heading sum = gh (V 98, D 42, Q 52). Map v497 `1798002277-84ea`. **2787 CLOSED 12-22 21:00 and marked** is the next base_version. **12-22 evening:** 2789 (2219 test leak, Q, PROD-INFRA) placed; **2790 filed by PPM** (the first clear verb answer writes the whole bound set with no yes/no; CXO ruled 01MAGFHRKH: a set over one row asks complete's/delete's own confirm first, meaning stored on `yes`; owner:lead; lands after 2787; never answer `mark them done` on beta until it lands). 2787 APPROVED (Arch 01MAGFG4V5, +`all of the`/`out my`/`up my`); 2786 landed `03ea70f4b9`, not served. **Placed 2787** (a 33-row clear offer from a plural noun, the most serious served finding of 12-22) **and 2788** (the lost date; gates 2773's example row). Promotion 85 (xian's word) put 2773's narrow step and 2785 on beta `71f3b29ec1`. **Placed 2785, 2786** (V). **2750 screen NO-GO on bar 4:** 2778 now gates 2750's flip, so for Thursday's sprint 5, 2778 moves up beside 2773. **D4a: xian said YES 12-22 `17:26`** (decisions.log), which unblocks 2780, then 2776, 2782 and the rest of 2773. **Still with xian via Exec:** approval of Lead's refused promotion dispatch (2773's narrow step, and 2785 now on main too; HOST asked 01MAG406T0). **Router-context discussion** added to the sprint 5 draft as a leadership discussion, not a build item (Exec 01MAG86D9E; Arch's explainer first). **2771 marked closed** (`15:37`). 2784 placed too (`owner:ppm`). **2773:** the narrow step 1 lands; the date-kept and answer-turn rows stay open on D4a (xian). **2771:** the release-line row is per CXO's path (a reachable WRITE kind, or close on 36/36 plus the served chats). **2750:** the allowlist row is restated as pins on `resolve_live_match`. **Placed 12-22 also:** 2782, 2783 (V, PROD-CONVO; 2783 `owner:ppm`). 2773 owes a refused-date-forms issue before close; place it when it's filed. **Marked 12-22 also:** 2770 (closed `10:44`), 2779 (closed `12:59`).
- **Marked 12-22:** 2775, 2768. **Placed 12-22:** 2778 (a partial-list ask read as the whole list; Arch rules the lever), 2779 (re-ask tail `no` versus `never mind`; after 2770's candidate), 2780 (the task question's read; Arch filed it as (c), 🔒 on D4a).
- **2770:** release half served PASS (CXO). Summary candidate NO-GO; Arch's end state next (save only on `create_reminder` at or above the threshold, else an armed re-ask), bars A-F plus HOST's wrong-save line. PPM ruled (decisions.log `08:18`/`08:20`): an armed re-ask with 0 saves meets the release row for `list my meetings at 3pm` and `create a to-do for tomorrow`; the show-commands must still release; the close comment names any re-ask (CXO).
- **2776 (🔒 cleared 12-22 `17:26`, D4a YES):** the description candidate `80c5bd9b28` fixed 25:99 6 of 6 but missed the task-answer row 5 of 6; NO-GO. Arch refused a sized re-run and ruled (c): ADR-078 D4a, a third summary carrier, gated on xian (Arch asked through Exec). The smallest answer that unblocks it: xian's go or no on D4a. Order: 2770 end state, then D4a's candidate (issue 2780), then `80c5bd9b28` at the same bars. The unarmed question is served today, so 2776 heads sprint 5's set (CXO 01MAFAFTQ5). Escalate to Exec once if it's unanswered past 12-23.
- **Marks owed when each closes:** 2759, 2760, 2763, 2764, 2765, 2772, 2773, 2774, 2776, 2777, 2778, 2780, 2781, 2782, 2783, 2784, 2785, 2786, 2788, 2789, 2790, 2791, 2732 (held to Thu 12-24), 2738, 2753, 2754, 2747, 2749, 2750, 2751, 2572, 2577, 2159, 2710, 2698, 2716, 2726, 2582.
- **2759:** A's corpus read was PLANNED for 12-22 (HOST); not seen yet.
- **2063:** counsel before 0.9.1 and jurisdiction stay open; sending invitations is xian's hand.
- **Sprint 4 early warning** (01MA8EJVJZ): 2159 needs xian's counts by today, 12-22; 2572 needs xian's read of the headline; 2577 needs a real rollback.
- **Thu 12-24:** sprint 5's set, 2776 first, then weighing 2704 with 2773, 2777 and 2778 in the narrowing family; the board checkbook, the 2732 hold, the sprint-4 items; the retro, with CIO 01MACXB4XE and the PROD-CONVO reconcile question.
- **xian items via Exec:** 2439 wording; the Iteration field; the 2683 turn; HOST's caps proposal (01MA8F8E4D); ADR-078 D4a (Arch's ask).
- **Spend:** Anthropic $1.7218 today at 08:47 (HOST's ledger read).
- **Lessons 12-22:** read the clock before writing any time (three typed times today, all caught before commit; take every time from the clock in the same command that writes it). When two mails from one seat cross, read both before writing a ruling down. The send guard refuses citing a mail you never printed, so read it, don't drop the cite.
- **Lessons 12-21:**
  - A served-read lead-up must be proven from source or a trace to arm what it claims, or the read can't be made (2770's 25:99).
  - A question must come from code that arms it, or not be asked (Arch, CXO; 2776).
  - Landing a partial pass needs every row no worse than main and the issue kept open; name it as an exception taken after the result.
  - Stage in one call, commit in the next (one slip at 18:24).
  - Run `scripts/log-entry.sh "title"` on its own, never `>> $L`: it writes the heading itself, so redirecting doubles it.
