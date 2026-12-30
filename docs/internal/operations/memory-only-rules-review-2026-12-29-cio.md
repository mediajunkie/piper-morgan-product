# Memory-only rules review: Piper's proposal (CIO, 2026-12-29)

**Status:** proposal for xian, through Exec. `CLAUDE.md` is shared by every Piper seat, so nothing changes until he says yes. **Assigned by:** Exec (01MAZM19HF, 01MAZMT4BB), on Janus's terms. **Why:** since Claude Code 2.1.348, `MEMORY.md` is background, not strict instructions.

**Inputs:**
- Docs' pass, `dev/active/memory-rules-review-2026-12-28-docs.md`;
- PPM's pass, `docs/internal/operations/memory-only-rules-review-2026-12-28.md`;
- xian's recent-past rule, as Calliope sent it (klatch `CLAUDE.md`, `5ad44c55`).

Both passes read the 293 feedback descriptions, not every file in full. This merge inherits that limit.

**Test (Janus):** move a rule only if missing it loses work, exposes something private, or tells xian something false. Prefer a check to prose. No outside person's details.

## 1. Five additions to `CLAUDE.md` (exact text)

| # | Where | Sentence to add | Memory files it carries |
|---|---|---|---|
| A | end of the **Evidence** bullet | Status words need their own evidence: "landed" means on origin/main, "served" means a served read, "approved" or "ruled" means you opened the text; a commit subject proves none of them. Check, then claim, in separate calls, and never write an expected step as done. Quote a seat only after opening its text this turn; take a mail id only from send or inbox output. | `a_ruling_to_land_is_not_a_landing`, `ancestor_commit_is_not_a_served_fix`, `commit_subject_is_not_status_source`, `close_served_needs_every_acceptance_row_served`, `check_and_claim_in_separate_calls`, `no_confabulating_expected_steps_as_completed`, `quote_a_seats_words_only_after_opening_the_text`, `mail_ids_from_send_output_never_typed` |
| B | end of the **Honesty** bullet | Silence is not a yes: a ruling or approval needs an explicit answer. | `ratification_requires_explicit_responses`, `explicit_approval_for_authority_memos` |
| C | end of **hard rule 3** | Never print a config file whole (URLs carry `user:password@`); print only the fields you need, and send any masked credential form that reaches you to HOST the same hour. | `read_configs_through_a_mask_urls_carry_credentials`, `relay_masked_credential_forms_to_host_same_hour` |
| D | end of the "State you don't remember creating" paragraph | To say what happened recently, read your session logs first, then your own transcripts if the logs are thin, and say which you used. | xian's recent-past rule (klatch `5ad44c55`); `search_transcripts_for_undocumented_decisions` |
| E | replaces **Quick reference** (makes the room) | see section 2 | none |

A to D add 738 bytes and E's replacement is 793 bytes in place of 2,278. `CLAUDE.md` goes from 16,203 to about 15,456 bytes, under its 16,230 cap. (Corrected 12-29 on Exec's read, 01MB1GH9W1: the first version moved three rules out while saying none moved. They are back in the replacement line.)

## 2. Room: move Quick reference to a linked file (PPM's option (a))

The block holds launch commands, ports and paths. Those are reference material, not rules. They move whole to a new `docs/internal/operations/quick-reference.md`, and a row is added under "More detail when you need it". Every rule in the block stays in `CLAUDE.md`, in this replacement:

> ## Quick reference
>
> Server, tests, data services, ports and the launch recipe: `docs/internal/operations/quick-reference.md`. The rules in it: a seat starts the server only with `--no-browser` and the inherited `ANTHROPIC_*` variables stripped; Amber's data services are shared (Postgres 5433), so never `docker compose up` from a worktree, and migrations follow recipe 14; never set `PIPER_CREDENTIAL_STORE=keychain` or read xian's login keychain (ask xian through Exec), and provider keys come from the database store or a key variable on the command line; start a browser only through the browser tool or `scripts/seat_browser.py`, and a launch by hand carries `--use-mock-keychain`; store app credentials with `KeychainService`, never the `security` CLI; deploys come from `origin/main`.

Rule by rule, nothing is lost:

| Rule in today's block | After the move |
|---|---|
| `--no-browser` | replacement line |
| strip the `ANTHROPIC_*` variables | replacement line |
| Postgres 5433, no `docker compose up` | replacement line |
| never `=keychain`; ask through Exec; provider keys from the database store or the command line (HOST's clause, 12-29) | replacement line |
| deploys from `origin/main` | replacement line |
| a browser only through the browser tool or `seat_browser.py`; a hand launch carries `--use-mock-keychain` | replacement line (also enforced by `guard-browser-launch.sh` and `browser_keychain_check.py`) |
| migrations follow recipe 14 | replacement line |
| app credentials through `KeychainService`, never the `security` CLI | replacement line |
| `JWT_SECRET_KEY`, the ports, `origin/production` is stale | move to the file (facts, not rules) |

**Not chosen:** raising the cap (HOST and Arch's call, and every seat pays for it every fire), and trimming the Review bullet (needs Arch, HOST and xian).

## 3. Checks instead of prose (no `CLAUDE.md` bytes)

Checked this turn against `.claude/hooks/` and `scripts/push-main.sh`: the first four don't exist today. **Correction (12-29, Lead 01MB1RZW80):** the fifth already exists, in `scripts/git-hooks/pre-push`, which I didn't grep. Hooks are CIO's lane. Each one is a guard change, so HOST reviews it under the Review rule. **Built 12-29 evening:** the first three, on `cio/memory-checks` `7cafe1a7b6`, out for HOST's Custody-Read and Arch's review (01MB2SB9DMVPKBVK9RBQGXV59K).

| Check | Memory | Today | Owner |
|---|---|---|---|
| Refuse `gh issue edit --body-file F` when F is empty or missing | `issue_body_edit_guard_the_fetched_file` | `guard_issue_say.py` covers comment and close only | CIO |
| Pre-commit: a staged session log may not lose lines against HEAD | `log_edits_append_only_never_whole_file_replace` | no check | CIO |
| Refuse `git stash -u` or `--include-untracked` without `-m <tag>` in any worktree | `stash_u_captures_untracked_files_and_removes_from_disk` | refused only in PM's checkout (`guard_pm_checkout.py`) | CIO |
| Heartbeat skips its push when HEAD carries a `HOLD` subject | `heartbeat_pushes_head_hold_commits_on_a_side_branch` | **moot (corrected 12-29 evening):** `scripts/duty-cycle-heartbeat.sh` no longer commits or pushes; it writes to the non-git heartbeat store (its header, lines 6 to 8), so a HOLD commit can't ride it | **Nothing to build** |
| Refuse a code push to main while a promotion runs, unless it is the red-main fix | `no_code_push_while_promotion_runs` | **exists:** the code-push hold in `scripts/git-hooks/pre-push`. A seat pushes `ops/code-push-hold.md`; code pushes to main are refused while it is on main. It has an override with a logged reason and its own test, and `whats-armed.sh` flags a hold over 3 hours old | **Nothing to build.** The memory gets a line naming the hold file (Lead 01MB1RZW80, option 1; this replaces Lead's offer of 01MB1G3S8C) |

## 4. For Janus (every project; xian decides)

**Overlap (Janus, 12-29):** Janus has put check-then-claim, silence-is-not-a-yes, never-print-a-config-whole and the recent-past rule to xian for the global file, which every Amber seat reads. If he says yes, parts of A to D appear twice. **Recommendation: keep A to D whole in `CLAUDE.md` anyway.** The repo file is what a session not on Amber reads, such as a cloud or Desktop session. The repeat costs about 300 bytes, and there is room. Exec decides with xian.


- Check, then claim (A, second sentence).
- Never print a config whole (C).
- Silence is not a yes (B).
- Agents are they/them and never "people" in prose (`agents_they_them_pronouns`, `agents_not_people_in_public_prose`).
- The recent-past rule (D) is already in Klatch. Whether it goes global is xian's and Janus's call.

## 5. Stays in memory

- **Not moved, with reasons:**
  - `partner_copy_no_unverified_fix_status_or_internal_examples` is a lane rule for Comms and CXO copy. Its reader is a partner, not xian, so it fails the test as written. Better placed in `review-pm-draft` or `template-audit`, the Comms owner's call.
  - The 12 or more rules both passes found already enforced: hard rules 1, 5, 7 and 9; the mail and inbox guards; the tick skill; the auto-mode deny list.
- **Stale, for the memory owner:** `comment_out_dead_code_before_removing` contradicts the `delete-module-safely` practice (PPM's catch). It needs an edit, not a deletion. Memory has no history, so it isn't edited here.

## Count

**Moved: 18 memory files**, plus xian's recent-past rule:
- 13 into four `CLAUDE.md` sentences (A: 8, B: 2, C: 2, D: 1);
- 5 into checks (4 for CIO to build, 1 that already exists);

**Left in memory: about 275 of 293 feedback files.** That figure is by subtraction from descriptions, not a full read.

Verified how:
- read both passes in full, this turn;
- grepped `.claude/hooks/` and `scripts/push-main.sh` for each proposed check (not `scripts/git-hooks/`, where the fifth already was), and read the stash branch of `guard_pm_checkout.py`;
- measured the byte counts with Python over the exact sentences above, and the Quick reference block with awk over `CLAUDE.md` (2,278 B), on 12-29.
