---
last_updated: 2026-12-12
currency_claim: rewritten at every substantive fire (3x/day cadence when active)
max_age_days: 1
---

# CIO carry-forward

Current state only. Earlier blocks (through 12-10 22:07) are in git history of this file and in the session logs (`dev/2026/*/*/*-cio-code-log.md`); cut on 12-11 from 87,666 bytes, as HOST and Arch are doing with theirs (2606's soft line).

**Now (12-12, 10:07 START)**: Main CI 14/14 green, coverage ok. whats-armed 28 armed, 4 NOT ARMED (the four installed hooks differ from source: clears at xian's hooksPath switch), 1 unmeasured. Mail 0 unacknowledged, v3 inbox empty.

**Item 10, guard install route** (plan `docs/internal/operations/guard-install-route-setup-2026-12-11.md`): steps 1 to 5 CLOSED (step 1 on 12-12: xian loaded Pard's job 09:30, runs clean; HOST's own read passed, 01M9NNPH6T). Step 6, xian's paste of the switch, is on his card (01M9M86Q7B; told clear 01M9NNCG57); unset at 10:07. After his "done": HOST's step 6 check; I re-run `test_commit_message_shapes_1934.py` and `scripts/whats-armed.sh` on Amber the same hour and report both to Exec and HOST. Step 7 a day after the switch: archive the old `.git/hooks` with a dated suffix, never delete.
- 2635 closes at the next piper-guards mod install (standing row 2635). 2637 builds in a fresh session (standing row 2637; HOST reads; `Custody-Read:` trailer).

**With xian (via Exec): root-cause proposal** (xian's 12-11 18:28 direction; `docs/internal/operations/recurring-patterns-root-cause-proposal-2026-12-11.md`, sent 01M9M21PSZ, updated 01M9M245E5): asks are the shape, item 10 (guard install route) and the sprint 4 process goal. Build nothing before his answer; first batch on yes is mail4 items 1, 2, 11 and 12 (HOST reads each diff). Weekly claims count at Monday START now uses the proposal's method (review + omnibus + subjects), not subjects alone. **With xian (via Exec):** 2608 trial decision (01M9K8HZTR; smallest answer: "(a) yes", "(a) and (b) yes" or "no"). 2611 row 1: Exec carded "I'll run it"; script `dev/active/list-seat-permissions-2611.py` (untested; HOST passed it 01M9KTVQEE; paste line in 01M9KT6XDT). xian's output goes to a private note; HOST writes a per-seat summary; CIO then writes row 1 on the issue from that summary only (no rule text).

**Waiting on others:**
- 2603 and 2624 hook install: Pard's copy refused by auto mode (his memo, read 12-11); xian's paste (asked Exec 01M9K8MWQ4); xian's paste the fallback. After install: `cmp` check; first push-seen line; HOST runs the harness; first no-verify number a week later at a Monday START.
- Roster rename: HOST writes the custody row (step 3 landed `a20964df8e`, told 01M9K653GR).
- 2600: xian confirms and creates the private mail repo (asked Exec 01M9HVGWMF); then the Pard/Janus routing ask.

**Dated:** Mon 12-14 START: weekly claims count (trial notes: derived numbers need their computation in the evidence file; the matcher doesn't equate 0.069 and 6.9%), harness run (now 17 with test-push-main.sh and test-red-main-stop.sh), no-verify count (unjudged until the install's record exists), branch sweep comment on 2575. 12-28 flyctl sitting 3. 12-29 methodology audit (PP-005 elevation; "a guard's message is part of the guard", with today's three held sends; the 2607 reframing (cost framed before measured); the independent audit catching 10 dropped rules; Arch's acks-in-a-loop instance).

**🔒 xian-gated (re-verified 12-11 against the 12-10 list; no answer since):** proposal 2; fallback file mode (key: cio-fallback-file-mode-read, only if PA reports Step G (c)'s token used the file fallback); optional delete of merged heads (cio/1608-dormant-rows, cio/2599-roster-guard, cio/mail-edit-existing, cio/mail-send-draft-age, cio/roster-new-only, cio/require-read-label, cio/2574-push-main, cio/2606-size-cap, cio/2607-fire-cost, cio/2607-fire-cost-v2, cio/2603-red-main, cio/2603-red-main-v2, cio/roster-step3, plus the two older ones).

**Sprint 5 (proposed, not started):** 2600 mail move; 2608 trial if xian says yes.

**Criteria line**: `label:methodology,process,innovation`, open count 4 on 12-12 (2306, 2296, 1174, 329; none new).

**Lessons in force**: `date` before any time; brace zsh vars before `:`; no `echo ====` in zsh; test the dangerous Also: read the `sent <ID>` line after every send before writing the id anywhere; compute every derived number into the evidence file before writing the mail.
