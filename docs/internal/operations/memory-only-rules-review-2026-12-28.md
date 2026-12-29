# Piper's rules that live only in memory: first review

**By:** PPM, 2026-12-28, on Exec's assignment (mail 01MAZM19HF, passing on Janus' ask). **Status:** proposal. `CLAUDE.md` is shared by every Piper seat, so nothing changes there until Exec has put this to xian and he has said yes.

**Why now.** Since Claude Code 2.1.348, `MEMORY.md` is no longer presented as instructions that must be followed exactly. Strict rules belong in `CLAUDE.md`, or in a check that enforces them.

**What was read.** The memory folder holds 293 files marked feedback. I read the one-line description of each, not the full text. Each likely strict rule was checked against:
- the repo `CLAUDE.md` and xian's global `CLAUDE.md`;
- the hooks in `.claude/hooks/`;
- the guards in the mail and issue tools (`mail4.py`, `issue-say.py`, `mail-send.sh`);
- the `duty-cycle-tick` skill.

**The test (Janus' terms).** A rule moves only if missing it loses work, exposes something private, or tells xian something false. Preferences, facts, lessons and lane conventions stay in memory. A check or hook is preferred to prose for a rule that must never break. No outside person's name or detail appears in any rule below.

**Room.** `fire-read-size-cap.py --report` reads `CLAUDE.md` at 16203 of 16230 bytes, so 27 bytes are free. No line can be added without making room. Room must never come from cutting a hard rule. See "Making room".

## Proposed: enforce with a check (no `CLAUDE.md` bytes)

| Memory | Rule | Proposed check | Why strict |
|---|---|---|---|
| `issue_body_edit_guard_the_fetched_file` | Never `gh issue edit --body-file` an empty file | a PreToolUse refusal when the named body file is empty or missing, beside `guard_issue_say.py` | a failed fetch blanks the issue (loses work) |
| `log_edits_append_only_never_whole_file_replace` | Never rewrite a session log whole; append, or insert above the marker | a pre-commit check: a staged session log may not lose lines against HEAD | doubled or lost a day's log once |
| `no_code_push_while_promotion_runs` | No code push to main while a promotion run is in progress | `push-main.sh` and the pre-push gate refuse while a `promote_to_alpha` run is in progress (`gh run list`), unless the push is the red-main fix | the run fetches main at deploy time, so it can serve untested code |
| `stash_u_captures_untracked_files_and_removes_from_disk` | Never `git stash -u` before reading `git status` | widen the stash refusal in `guard_pm_checkout.py` to `stash -u`/`--include-untracked` in any worktree, unless `-m` names a tag | removes untracked files from disk; the stack is shared |
| `heartbeat_pushes_head_hold_commits_on_a_side_branch` | A commit meant to be held must not sit on `claude/<role>-cycle` | the heartbeat script prints a warning and skips its push when HEAD carries a commit subject marked `HOLD` | the heartbeat ships held work |

## Proposed: `CLAUDE.md` lines (need room)

Each line is short. Together they are about 760 bytes, written as one new bullet group under "Working rules".

1. **Status words need their own evidence.** "Landed" needs the landing commit to be an ancestor of origin/main, not a ruling or an approval. "Served" needs a served read on beta, not an ancestor commit. "Settled" needs the artifact, not a commit subject. (`a_ruling_to_land_is_not_a_landing`, `ancestor_commit_is_not_a_served_fix`, `commit_subject_is_not_status_source`, `close_served_needs_every_acceptance_row_served`)
2. **Check, then claim, in separate calls.** Write "Verified how" only after reading the check's output, and never write an expected next step as if it had happened. (`check_and_claim_in_separate_calls`, `no_confabulating_expected_steps_as_completed`)
3. **Quote a seat only after opening its text this turn.** Otherwise write a labelled paraphrase. (`quote_a_seats_words_only_after_opening_the_text`)
4. **Silence is not a yes.** A ruling, ratification or approval needs an explicit answer. A draft offered for review stays uncommitted until it gets one. (`ratification_requires_explicit_responses`, `explicit_approval_for_authority_memos`)
5. **Never print a config file whole.** URLs can carry credentials; read through a mask. (`read_configs_through_a_mask_urls_carry_credentials`)
6. **Partner-facing copy states only what is true today.** No "we're working on a fix" without a confirmed fix path. (`partner_copy_no_unverified_fix_status_or_internal_examples`)

## Better in xian's global `CLAUDE.md` (xian decides; for Janus)

- Line 2 (check, then claim) and line 5 (never print a config whole) apply in every project.
- Line 4 (silence is not a yes) also applies in every project.

## Making room (choose one)

- **(a) Move the Quick reference block to a linked file.** The server start lines, ports and the `env -u` recipe are 2,278 bytes (measured with `awk` over the section). They are reference, not rules, so a pointer row in "More detail when you need it" replaces them. The two rules inside the block stay in `CLAUDE.md` as one line: never set `PIPER_CREDENTIAL_STORE=keychain`, and a seat-started server passes `--no-browser`. This frees enough for all six lines. **I recommend (a).**
- **(b) Raise the cap.** The cap exists to keep every fire's read small (2606, HOST and Arch). Raising it is their call, and it costs every seat every fire.

## Already covered (leave in memory as the lesson; the rule lives elsewhere)

| Memory | Where the rule already is |
|---|---|
| `never_touch_pm_main_checkout_working_tree`, `careful_git_sync_on_shared_main` | `CLAUDE.md` hard rule 1; `guard_pm_checkout.py` |
| `pause_before_irrevocable_actions` | `CLAUDE.md` hard rule 7; auto-mode deny list |
| `open_security_finding_stays_out_of_public_until_served` | `CLAUDE.md` hard rule 9 |
| `local_runs_never_read_xians_keychain`, `local_main_py_start_passes_no_browser` | `CLAUDE.md` Quick reference (kept as one line under (a)); browser hook |
| `live_fly_reads_and_secret_changes_route_to_xian` | auto-mode deny list (`fly`, `flyctl`) |
| `own_commit_subjects_can_auto_close` | `CLAUDE.md` hard rule 5; `autoclose-guard.sh` |
| `verify_timestamps_never_guess`, `mail_ids_from_send_output_never_typed` | global `CLAUDE.md` ("every timestamp comes from the clock"); `log-entry.sh` writes headings from the clock |
| `push_loop_verify_landed_with_rev_list_not_grep` | `CLAUDE.md` sign-off |
| `mail4_read_plain_never_through_a_pipe`, `never_ack_mail_in_a_loop_before_reading`, `read_folder_is_a_claim_never_bulk_move`, `never_tail_the_inbox_listing` | `mail4.py` read and send guards; `guard_inbox_cut.py` |
| `commit_only_own_files`, `no_directory_level_git_add_for_mail`, `clear_index_before_staging_on_shared_main` | `CLAUDE.md` Mail and Git sections; `pre-commit-broad-staging-warn.sh` |
| `guard_empty_hashes_before_commit_tree_push`, `never_reuse_stale_tree_object_on_push_retry` | `mail-send.sh` and `mail-send-external.sh` |
| `deletion_needs_the_full_ci_suite_and_read_the_verdict_line` | `delete-module-safely` skill |
| `emit_heartbeat_every_fire_before_finishing`, `day_closed_marker_exact_string` | `duty-cycle-tick` skill; the freeze check |

## Leave in memory

Everything else: about 270 files of preference, voice, lane conventions, lessons and facts. Examples are the blog voice rules, the Ship layout, the role-naming conventions, and the measurement traps.

**One stale memory, for the memory owner:** `comment_out_dead_code_before_removing` says never delete dead code outright. Practice since the `delete-module-safely` skill (and today's deletions under Arch's Rule 0) is to delete with a sweep and a record. The memory should say so, or point to the skill. I haven't edited it, because memory has no history and is shared.

## Count for Janus

Proposed: 5 checks and 6 `CLAUDE.md` lines, covering 16 memory files. Left in memory: 277 of 293 feedback files (about 20 of them as lessons behind a rule that already lives elsewhere).
