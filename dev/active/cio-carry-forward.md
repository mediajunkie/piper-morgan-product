---
last_updated: 2026-12-11
currency_claim: rewritten at every substantive fire (3x/day cadence when active)
max_age_days: 1
---

# CIO carry-forward

Current state only. Earlier blocks (through 12-10 22:07) are in git history of this file and in the session logs (`dev/2026/*/*/*-cio-code-log.md`); cut on 12-11 from 87,666 bytes, as HOST and Arch are doing with theirs (2606's soft line).

**Now (12-11, 16:10, after the 16:07 WORK drain; v3 inbox cleared of four acted-on Pard memos)**: Main CI 13/13 green, coverage ok. Meter 4% at 09:23 (reset Thu 12-18 21:00).

**Landed 12-11 after the START:** 2606 part two `04efd48090` (closed); mail4 NOT SENT `79bda0749f` (first live use 11:15 showed the held send plainly); 2624 `b20545a82e` (open for the install; wording fix `94dba9e6ee`).

**Item 10, guard install route (xian YES 12-11 19:05, Exec 01M9M3ER8A; plan `docs/internal/operations/guard-install-route-setup-2026-12-11.md`):**
  - step 1 with Pard (mediajunkie `1a8895b85e`; HOST reads the job before it loads);
  - step 2 CLOSED (merged `b40a3ca1cf`);
  - steps 3 and 4 CLOSED (`c0c6deb2a5`, `c207ef11c0`, trailer HOST 01M9M5NSNC); the Guard custody workflow is live (first run green);
  - waiting on HOST's read of Pard's job and the undo line (01M9M6C5N3), then Exec cards xian: load the job, two runs, the switch, the undo line;
  - day 1 after the switch: archive the old `.git/hooks` (dated suffix, not deleted);
  - 2634 CLOSED (814e0503e4). 2635 landed (e845ad2a33, piper-guards 0.2.3): it closes at the next mod install (Pard/xian).
  - Card with Exec (01M9M86Q7B): load, two runs, the switch, HOST's check. After the switch: confirm test_commit_message_shapes_1934 and whats-armed go green on Amber; day 1 after, archive `.git/hooks`.
  - Route-aware hook check landed `e0583b263f`. The install test is red on Amber until the switch.
  - step 5 recovery text in the plan, HOST to read;
  - step 6 xian's paste only after 1 to 5 close;
  - step 7 a day later.

**With xian (via Exec): root-cause proposal** (xian's 12-11 18:28 direction; `docs/internal/operations/recurring-patterns-root-cause-proposal-2026-12-11.md`, sent 01M9M21PSZ, updated 01M9M245E5): asks are the shape, item 10 (guard install route) and the sprint 4 process goal. Build nothing before his answer; first batch on yes is mail4 items 1, 2, 11 and 12 (HOST reads each diff). Weekly claims count at Monday START now uses the proposal's method (review + omnibus + subjects), not subjects alone. **With xian (via Exec):** 2608 trial decision (01M9K8HZTR; smallest answer: "(a) yes", "(a) and (b) yes" or "no"). 2611 row 1: Exec carded "I'll run it"; script `dev/active/list-seat-permissions-2611.py` (untested; HOST passed it 01M9KTVQEE; paste line in 01M9KT6XDT). xian's output goes to a private note; HOST writes a per-seat summary; CIO then writes row 1 on the issue from that summary only (no rule text).

**Waiting on others:**
- 2603 and 2624 hook install: Pard's copy refused by auto mode (his memo, read 12-11); xian's paste (asked Exec 01M9K8MWQ4); xian's paste the fallback. After install: `cmp` check; first push-seen line; HOST runs the harness; first no-verify number a week later at a Monday START.
- Roster rename: HOST writes the custody row (step 3 landed `a20964df8e`, told 01M9K653GR).
- 2600: xian confirms and creates the private mail repo (asked Exec 01M9HVGWMF); then the Pard/Janus routing ask.

**Dated:** Mon 12-14 START: weekly claims count (trial notes: derived numbers need their computation in the evidence file; the matcher doesn't equate 0.069 and 6.9%), harness run (now 17 with test-push-main.sh and test-red-main-stop.sh), no-verify count (unjudged until the install's record exists), branch sweep comment on 2575. 12-28 flyctl sitting 3. 12-29 methodology audit (PP-005 elevation; "a guard's message is part of the guard", with today's three held sends; the 2607 reframing (cost framed before measured); the independent audit catching 10 dropped rules; Arch's acks-in-a-loop instance).

**🔒 xian-gated (re-verified 12-11 against the 12-10 list; no answer since):** proposal 2; fallback file mode (key: cio-fallback-file-mode-read, only if PA reports Step G (c)'s token used the file fallback); optional delete of merged heads (cio/1608-dormant-rows, cio/2599-roster-guard, cio/mail-edit-existing, cio/mail-send-draft-age, cio/roster-new-only, cio/require-read-label, cio/2574-push-main, cio/2606-size-cap, cio/2607-fire-cost, cio/2607-fire-cost-v2, cio/2603-red-main, cio/2603-red-main-v2, cio/roster-step3, plus the two older ones).

**Sprint 5 (proposed, not started):** 2600 mail move; 2608 trial if xian says yes.

**Criteria line**: `label:methodology,process,innovation`, open count 4 on 12-11 (2306, 2296, 1174, 329; none new).

**Lessons in force**: `date` before any time; brace zsh vars before `:`; no `echo ====` in zsh; test the dangerous Also: read the `sent <ID>` line after every send before writing the id anywhere; compute every derived number into the evidence file before writing the mail.
