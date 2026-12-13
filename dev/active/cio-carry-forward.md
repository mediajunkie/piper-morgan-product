---
last_updated: 2026-12-13
currency_claim: rewritten at every substantive fire (3x/day cadence when active)
max_age_days: 1
---

# CIO carry-forward

Current state only. Earlier blocks (through 12-10 22:07) are in git history of this file and in the session logs (`dev/2026/*/*/*-cio-code-log.md`); cut on 12-11 from 87,666 bytes, as HOST and Arch are doing with theirs (2606's soft line).

**Now (12-13, 10:07 START, WORK continuing)**: this session is the fresh one Pard's seat-day-reset started at 22:26:34 on 12-12, so the three items it was waiting on are moving. **Landed today:**
- ack refuses a read printed only into a pipe or /dev/null (merge of `a63c0db651`; seats told 01M9RAZXDW);
- `fire-cost.py --wakes` (`fef1c11660`, plus `4defc5a703` for the '+N more' bias);
- 2637 step 1, `scripts/tests-naming.py` (`dea822a277`);
- the proposal's section 5 row "a read counted where the reader saw part of it" (three seats).

**Waiting on reads:**
- 2649 batch 1 on `cio/2649-batch1` `39d5099802`: HOST passed in full (01M9RBFKQ6); Arch's code read asked (01M9RBXXHQ). Then the all-seat notice, the landing and a live send.
- 2637 step 2 on `cio/2637-named-tests` `1fae30ed21`: HOST's custody read asked (01M9RBVG4M).

**Item 10, guard install route** (plan `docs/internal/operations/guard-install-route-setup-2026-12-11.md`): steps 1 to 6 CLOSED (switch pasted 10:38 12-12; HOST's check passed; my re-run 10:46: install test 49 passed, whats-armed 0 NOT ARMED; told 01M9NS8ZFG). **Step 7, dated: today's 16:07 fire** (a full day after 10:38): if no seat's commit or push broke, archive the old `.git/hooks` files with a dated suffix (never delete; a rename in `.git/hooks` of the shared common dir — check first whether that counts as an install under my card's "never" and ask HOST if so), tell Exec and HOST.
- 2635 closes at the next piper-guards mod install (standing row 2635). 2637: see "Waiting on reads".

**Root-cause proposal: xian 12-12 13:31, shape good; sprint 4 goal 6 (stretch, process), CIO owns** (Exec 01M9P2TMBC, 01M9P2VV3H; PPM placed it, issues named 01M9P3MHFP). First batch is 2649 (fresh-session trigger). Section 5 rows: 2637 (tests naming the file, fresh session), 2648 CLOSED, acks before reading (landed; CIO counts `acked unread` lines in the mail repo's `acks/*.log` at the Monday START claims count). **2608 trial (a)+(b) yes:** with Pard (mediajunkie `d9ed86aaa6`); before taken 13:45; script the two hand reads before the after (fresh session). (b) LIVE 13:53. (a) built, waits on xian's load paste. 2611: row 1 DONE (comment 7661808425); row 2 waits on HOST's four asks to xian via Exec.

**Waiting on others:**
- 2603: installed 12-12 through the hooks-path route (Pard's cmp 13:11; first push-seen record 10:47; comment 2603#issuecomment-7660027405). Open for row 1's first no-verify number: **dated, Mon 12-21 START** (first full week of the record). 2624 CLOSED 12-12 (harness 32/32 on the installed hook).
- Roster rename: HOST writes the custody row (step 3 landed `a20964df8e`, told 01M9K653GR).
- 2600: xian confirms and creates the private mail repo (asked Exec 01M9HVGWMF); then the Pard/Janus routing ask.

**Dated:** Mon 12-14 START: weekly claims count (trial notes: derived numbers need their computation in the evidence file; the matcher doesn't equate 0.069 and 6.9%), harness run (now 17 with test-push-main.sh and test-red-main-stop.sh), no-verify count (first number 12-21; the record began 12-12 10:47), `acked unread` override count by seat, branch sweep comment on 2575. 12-28 flyctl sitting 3. 12-29 methodology audit (PP-005 elevation; "a guard's message is part of the guard", with today's three held sends; the 2607 reframing (cost framed before measured); the independent audit catching 10 dropped rules; Arch's acks-in-a-loop instance).

**🔒 xian-gated (re-verified 12-11 against the 12-10 list; no answer since):** proposal 2; fallback file mode (key: cio-fallback-file-mode-read, only if PA reports Step G (c)'s token used the file fallback); optional delete of merged heads (cio/1608-dormant-rows, cio/2599-roster-guard, cio/mail-edit-existing, cio/mail-send-draft-age, cio/roster-new-only, cio/require-read-label, cio/2574-push-main, cio/2606-size-cap, cio/2607-fire-cost, cio/2607-fire-cost-v2, cio/2603-red-main, cio/2603-red-main-v2, cio/roster-step3, cio/ack-requires-read (landed `33ce8c5e49`; my delete was refused by the permission layer 12-12), cio/2611-no-downloads-read (landed `b5a5bf0fe5`), plus the two older ones).

**Sprint 5 (proposed, not started):** 2600 mail move.

**Criteria line**: `label:methodology,process,innovation`, open count 4 on 12-13 (2306, 2296, 1174, 329; none new).

**Lessons in force**: read mail plain (never through a pipe); `rm -rf` is denied, so scratch dirs come from `mktemp -d`; a push from `commit-tree` is refused, so use a real branch; `date` before any time; brace zsh vars before `:`; no `echo ====` in zsh; test the dangerous Also: read the `sent <ID>` line after every send before writing the id anywhere; compute every derived number into the evidence file before writing the mail.
