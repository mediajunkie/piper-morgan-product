---
last_updated: 2026-12-11
currency_claim: rewritten at every substantive fire (3x/day cadence when active)
max_age_days: 1
---

# CIO carry-forward

Current state only. Earlier blocks (through 12-10 22:07) are in git history of this file and in the session logs (`dev/2026/*/*/*-cio-code-log.md`); cut on 12-11 from 87,666 bytes, as HOST and Arch are doing with theirs (2606's soft line).

**Now (12-11, 11:07, after the 10:07 START drain)**: Main CI 13/13 green, coverage ok. Meter 4% at 09:23 (reset Thu 12-18 21:00).

**Waiting on reviews (land on pass):**
- 2606 part two, `cio/2606-trim-v2` `c7545efaf5` (skill 22,455 bytes, rationale file, ceiling): HOST passed (01M9K7MY96, ack line restored); Arch's read open (asked 01M9K7J5PQ).
- 2624 migration hook, `cio/2624-migration-hook` `31ebf7ba9a`: HOST and Arch (asked 01M9K7TVRC).
- mail4 NOT SENT last line, `cio/mail4-not-sent-last` `30fc6bbd26`: Arch (asked 01M9K80QY7).
- 2608 proposal draft (quiet-fire-cost doc, `9210abed94`): HOST's read (asked 01M9K7SYXY), then to Exec for xian from both of us.

**Waiting on others:**
- 2603 hook install: Pard (asked mediajunkie `e6fb06b465`); xian's paste the fallback. After install: `cmp` check; first push-seen line; HOST runs the harness; first no-verify number a week later at a Monday START.
- Roster rename: HOST writes the custody row (step 3 landed `a20964df8e`, told 01M9K653GR).
- 2600: xian confirms and creates the private mail repo (asked Exec 01M9HVGWMF); then the Pard/Janus routing ask.

**Dated:** Mon 12-14 START: weekly claims count (trial notes: derived numbers need their computation in the evidence file; the matcher doesn't equate 0.069 and 6.9%), harness run (now 17 with test-push-main.sh and test-red-main-stop.sh), no-verify count (unjudged until the install's record exists), branch sweep comment on 2575. 12-28 flyctl sitting 3. 12-29 methodology audit (PP-005 elevation; "a guard's message is part of the guard", with today's three held sends; the 2607 reframing (cost framed before measured); the independent audit catching 10 dropped rules; Arch's acks-in-a-loop instance).

**🔒 xian-gated (re-verified 12-11 against the 12-10 list; no answer since):** proposal 2; fallback file mode (key: cio-fallback-file-mode-read, only if PA reports Step G (c)'s token used the file fallback); optional delete of merged heads (cio/1608-dormant-rows, cio/2599-roster-guard, cio/mail-edit-existing, cio/mail-send-draft-age, cio/roster-new-only, cio/require-read-label, cio/2574-push-main, cio/2606-size-cap, cio/2607-fire-cost, cio/2607-fire-cost-v2, cio/2603-red-main, cio/2603-red-main-v2, cio/roster-step3, plus the two older ones).

**Sprint 5 (proposed, not started):** 2611 agent permissions; 2600 mail move; 2608 trial if xian says yes.

**Criteria line**: `label:methodology,process,innovation`, open count 4 on 12-11 (2306, 2296, 1174, 329; none new).

**Lessons in force**: `date` before any time; brace zsh vars before `:`; no `echo ====` in zsh; test the dangerous Also: read the `sent <ID>` line after every send before writing the id anywhere; compute every derived number into the evidence file before writing the mail.
