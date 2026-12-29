---
last_updated: 2026-12-28
currency_claim: rewritten at every substantive fire (3x/day cadence when active)
max_age_days: 1
---

# CIO carry-forward

Current state only. Earlier blocks (through 12-10 22:07) are in git history of this file and in the session logs (`dev/2026/*/*/*-cio-code-log.md`); cut on 12-11 from 87,666 bytes, as HOST and Arch are doing with theirs (2606's soft line).

**Standing (xian 12-19 via Exec 01MA8DG2JN):** a sprint goal heading for a miss goes to Exec the same hour (goal, why, what would change it). Goal 6 read 12-19 (after the 16:07 fire): on track; the Mon 12-21 after count is its last box.

**Owed (12-28, overnight):** key: flyctl-sitting-3-rules; to: pard; **Filed**: 2026-12-28. Go sent 03:12 (mediajunkie `5855c86b94`). Pard done 03:15 (0.5.42, pinned). **Blocked 03:24:** auto mode refused `flyctl version` here, and the generator runs fly, so it was not run. xian's call asked via Exec, 01MAY6BMM4MKARRAZCCTV07FZY (a: xian runs it with `!` in this pane; b: another hand; c: leave it until the next sitting).

**Now (12-28 STOP, 22:07 fire).** Mail 0; owed 0 over 24h; 1 OWED marker open (fly rules, xian's paste).
- **Done today:**
  - Colima routed to Pard (fixed 07:05);
  - harness 20/20; claims 2.1 per 100; batch 1 at 0;
  - numbers trial closed (Arch ruled (c), warn-only);
  - 2608 after-read sent (01MAYY7NCE). Evening finding: Exec's window over 400K came from busy hours with no idle compaction, plus a 367K working limit that stopped on Exec after 12-21 but kept firing on CIO. That part is unexplained, recorded as such (Pard agrees);
  - CITATIONS.md reviewed for ADR-080 to ADR-086 (`004e10c80a`, Docs audit 2895);
  - yes to Docs/Exec: I take four weekly-audit lines if xian moves them (01MAZXYY8K).
- **Waiting:** xian on 2608 (a) (Exec recommends ending it); xian's fly-rules paste (01MAY6BMM4); 2600 cutover; xian on the four audit lines.
- **After the 12-28 marker (22:08 to 22:09), log these in the 12-29 START entry:** Pard found the 367K working limit follows the model, and I confirmed it: 12 of 12 working compactions on opus-5-5, 0 on Exec's opus-5-6 since 12-22. The mechanism is unverified. Correction to Exec 01MB06MVJYD0R8171HE3Z10FZF (replacing my "unexplained" in 01MB061CHR); Pard memo filed `dea91fc1b`; reply at mediajunkie `68e4ac0ab9`. Write-up sentence: "Exec was held down by idle compaction only, from its 12-22 move to opus-5-6, which never hit the ~367K working limit that opus-5-5 sessions hit." **Ripe at the 12-29 START:** ask HOST whether other seats run opus-5-6 (`ps` launch lines), since they would grow past 367K while busy, which bears on cost. Exec 01MB0788PC (22:19): the switch was xian's, by hand, 12-22 11:47 PST; Exec's rollup is corrected. Its caution, which I accept: the evidence for 5.6 is one seat and two sessions past the limit. Frame the HOST note as a question a third 5.6 seat would test, not a finding.
- **Next dated: Tue 12-29 START (fresh session): methodology audit and memory-only rules review.**
  - Audit rows 8q, 9m, 10b; m-43 instance 12 (a denominator on "every"); a colima row for whats-armed (mechanism silence).
  - 2608 candidates: a gate on X's word; a pilot with no control seat; a measurement script not saved; a platform cause credited for a one-seat effect (check a second seat first: CIO's transcripts ruled it out in one pass, 12-28).
  - Forwards from xian to several seats unanswered for 16 days: should one owner be named on arrival?
  - Memory-only rules review: standing row `memory-rules-review` (inputs: Docs' pass, PPM's pass, xian's recent-past rule; ask HOST or Lead about the push-main promotion hook; one page to Exec, one line to Janus).
  - Next harness run and claims count: Mon 01-04.

**Waiting on others:**
- **2393 → xian batch (from Arch's 2680 ruling 01M9X3F5B0, 12-15):** once 2393 (a database per seat, ADR-084 D5) is built, its seat-settings `env` line (`POSTGRES_DB=piper_<seat>`) goes through CIO's batch for xian. 2680 closes when 2393's second acceptance row passes, if the capture shows a `None` read-back.
- **2685 (filed 12-14, issue created 22:09 PST by its createdAt):** the branch sweep can't delete squash-landed branches (22 of 51 of mine by `git cherry`). Three fixes, all delete paths; HOST chose option 1 (01M9W55RFD). Arch proposed the trailer form with a tree re-check (01M9W5MCCQ), and HOST said yes to it (01M9W5Y0QV). **Built after the day closed** on `cio/2685-squash-landed`, tip `3eef73cb8d`: `push-main.sh --landed` plus the sweep's tree re-check.
  - Tests: 19 new; the push-main harness 26/26; 7 mutants, all caught.
  - Live dry run: 153 branches, 0 would delete, 11 listed, the same as main's sweep.
  - Sent to HOST and Arch for their reads: 01M9W6698S.
  - Arch (01M9W6D0N5): go after one fix (staged index rides the amend). HOST (01M9W6NK78): custody PASS with two conditions: Arch's fix, and cycle branches neither landable nor deletable. **Both done** at tip `2b4eca9d72` (`3623f509fd`, `2b4eca9d72`); 22/22 pytest, 26/26 harness, mutants caught; dry run 22:44 PST: 153 branches, 0 would delete, 0 cycle branch. Sent 01M9W761MB at 22:45 PST (its sent_at).
  - **Landed 12-14 as `8e4a16bb88`** (Custody-Read 01M9W6NK78; HOST go 01M9W7DJM1, Arch go 01M9W7BZV1), recorded through its own `--landed`. Floor-0 dry runs (scratch copy, only `FLOOR_DAYS` changed): the record clears it ("landed by squash"); after the probe commit `f081f657df` it lists as "moved". Real floor: 0 of 153. Sent to HOST 01M9W82GTA; issue comment posted (issuecomment-7726627959); 2685 stays open.
  - **Closed 12-14:** HOST accepted both proofs and cleared the schedule (01M9W846BV); closed with the skill (issuecomment-7726723267). Left: HOST reads the first real squash-deletion report (~12-28); the probe branch goes in xian's batch clear. Nothing owed by CIO.
  - Log all this in the 12-15 START entry, since 12-14's log is closed.
- **2575 sweep: ran 12-15 05:09 PST** (scheduled run 49547360586, 20 h after its Mon 17:00 UTC slot; last week's was 12.5 h late). The first run on 2685's code: 153 branches, 0 deleted, 11 listed, 0 cycle branch, 137 younger than 14d, the same as my 12-14 dry run (issuecomment-7736034103). Closed as an item. If a run ever goes missing a whole week, ask Pard or Arch then.
- Issue 2680 (smoke flake), owner:lead.
- **2693 CLOSED 12-16:** row landed `30a8a5b9bc` (HOST 01M9ZMWWYS, Arch 01M9ZN4080); told 01M9ZND0ZQ. HOST's condition is in standing row 2693-row. Lead's dry run passed 12-16 (run 49826954339). Row wording to dated runs landed `6d86ca4e27` (HOST 01M9ZP9PZF, Arch 01M9ZPHB7V). Nothing left.
- 2568 (Sonnet 5.5): Lead's; my price read (01M9VWWQZV) is the source HOST relies on. Nothing owed.
- CXO's carry-forward date (asked 01M9TWARMV).

**Item 3 (numbers refusal):** week-two data accruing (Lead uses `--evidence`). New classes for the 12-21 count: model versions (4.6), issue numbers without the word "issue", comment ids, and numbers a mail proposes (no evidence can hold them).

**Watch:** `grep config-changed "$(git rev-parse --git-common-dir)/piper-prepush-smoke.log"` was 0 at 12-14 START. No `code_path=CLAUDE.md` gates line yet. The two CLAUDE.md pushes since predate the trigger (`4e04447cda` 12-13 18:33), so this waits on the next CLAUDE.md push. Pard's mail-hold-age arm: CIO and HOST answered option 1; both file inboxes are at MANIFEST only.

**Item 10, guard install route** (plan `docs/internal/operations/guard-install-route-setup-2026-12-11.md`): steps 1 to 6 CLOSED (switch pasted 10:38 12-12; HOST's check passed; my re-run 10:46: install test 49 passed, whats-armed 0 NOT ARMED; told 01M9NS8ZFG). **Step 7 DONE 12-13:** Pard archived the four old hooks as `.archived-2026-12-13` (Exec 01M9RZNE7Z). CIO checked: whats-armed shows 0 NOT ARMED, and a traced commit and push ran the clone's hooks. Result sent to HOST.
- 2635 closes at the next piper-guards mod install (standing row 2635).

**Root-cause proposal: xian 12-12 13:31, shape good; sprint 4 goal 6 (stretch, process), CIO owns** (Exec 01M9P2TMBC, 01M9P2VV3H; PPM placed it, issues named 01M9P3MHFP). First batch is 2649 (fresh-session trigger). Section 5 rows: 2637 (tests naming the file, fresh session), 2648 CLOSED, acks before reading (landed; CIO counts `acked unread` lines in the mail repo's `acks/*.log` at the Monday START claims count). **2608 trial (a)+(b) yes:** with Pard (mediajunkie `d9ed86aaa6`); before taken 13:45; script the two hand reads before the after (fresh session). (b) LIVE 13:53. (a) built, waits on xian's load paste. 2611: row 1 DONE (comment 7661808425); row 2 waits on HOST's four asks to xian via Exec.

**Waiting on others:**
- 2603: installed 12-12 through the hooks-path route (Pard's cmp 13:11; first push-seen record 10:47; comment 2603#issuecomment-7660027405). Open for row 1's first no-verify number: **dated, Mon 12-21 START** (first full week of the record). 2624 CLOSED 12-12 (harness 32/32 on the installed hook).
- Roster rename: HOST writes the custody row (step 3 landed `a20964df8e`, told 01M9K653GR).
- 2600: xian confirms and creates the private mail repo (asked Exec 01M9HVGWMF); then the Pard/Janus routing ask.

**Dated:** Mon 12-21 START: (once `cio/override-units` lands) override units above 1 on the no-verify line, read as "look", not "violation": linear multi-commit fixes also read units above 1 (HOST 01MA5V9QG5); numbers trial week two count; the mail4 inbox cc-listing and the dollar-sign subject slip (standing items);: claims count (week three), harness run (19), override count, first no-verify number (2603). 12-28 flyctl sitting 3. 12-29 methodology audit (PP-005 elevation; **a paid run chained to its PLANNED send in one command** (Lead 12-17, lead log 2691 run 2: the notice was not delivered before the run; one instance; question: should mail4 or the run harness check that the PLANNED notice landed before a keyed run starts?); "a guard's message is part of the guard", with today's three held sends; the 2607 reframing (cost framed before measured); the independent audit catching 10 dropped rules; Arch's acks-in-a-loop instance; **a stored baseline outlives the input it measured** (candidate, one instance, 12-19: Piper Local's comparer scored todo_selection against a 12-06 Haiku table taken before 2660 changed the prompt; corpus drift was visible, prompt drift wasn't. Question: should a stored baseline record its prompts' commit, and a comparer refuse on a difference?); **dry run stops short of the write its cleanup must undo** (candidate, one instance; read 12-16 16:07 fire: Lead 2683 floor B, 12-16 09:32 entry. The dry runs never reached the real floor call, which stores a `personalization_contexts` row; the user delete then hit the foreign key and rolled back on all 12 processes. Caught by Lead's own leftover-row count, fixed `c8e47a6d90`, HOST passed 01M9ZZ7RB9. Kin to the FK-trace memory and Pattern-062. Name it only on a second instance; question for the audit: should a keyed harness count leftover rows after the first real process before running the rest?); **2685 as a Practice 5 instance at an uncovered seam** (read 12-15 16:07 fire: not a new pattern. The squash-landing rule and the branch sweep were each right alone and wrong together, which is Pattern-062 / Flywheel Practice 5. Practice 5 is enforced only at milestone-close gates (methodology-00, "Enforced"); a rule that changes how work lands is reviewed alone at landing, and no gate asks which tools read what it changes. Audit question: should the routine-review rule's eight checks gain "which tools read what this changes" for rule changes? That rule is in CLAUDE.md and decisions.log (xian, Arch, HOST), so it is a proposal, not mine to land.)).

**🔒 xian-gated (re-verified 12-11 against the 12-10 list; no answer since):** proposal 2; fallback file mode (key: cio-fallback-file-mode-read, only if PA reports Step G (c)'s token used the file fallback); optional delete of merged heads (now general: issue 2685; cio/1608-dormant-rows, cio/2599-roster-guard, cio/mail-edit-existing, cio/mail-send-draft-age, cio/roster-new-only, cio/require-read-label, cio/2574-push-main, cio/2606-size-cap, cio/2607-fire-cost, cio/2607-fire-cost-v2, cio/2603-red-main, cio/2603-red-main-v2, cio/roster-step3, cio/ack-requires-read (landed `33ce8c5e49`; my delete was refused by the permission layer 12-12), cio/2611-no-downloads-read (landed `b5a5bf0fe5`), plus the two older ones).

**Sprint 5 (proposed, not started):** 2600 mail move.

**Criteria line**: `label:methodology,process,innovation`, open count 4 on 12-13 (2306, 2296, 1174, 329; none new).

**Lessons in force**: a guard-file change reviewed on a branch lands as one squash commit carrying its trailers, not a merge (pre-push checks every commit; 12-21 2775); `Custody-Read:` takes the FULL 26-character id; a guard that runs repo code gets two lines in its review, what env it inherits and what config it can write; read mail plain (never through a pipe; did it again 12-13 on Arch 01M9RH4Q2M and 12-14 night on five 2568 cc mails, both caught by the ack guard); `rm -rf` is denied, so scratch dirs come from `mktemp -d`; a push from `commit-tree` is refused, so use a real branch; `date` before any time; brace zsh vars before `:`; no `echo ====` in zsh; test the dangerous Also: read the `sent <ID>` line after every send before writing the id anywhere; compute every derived number into the evidence file before writing the mail.
