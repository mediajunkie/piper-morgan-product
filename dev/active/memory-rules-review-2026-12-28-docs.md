# Memory-only rules review: proposal for Piper (Docs, 2026-12-28)

**Status:** proposal. `CLAUDE.md` is shared, so nothing changes there until Exec has put it to xian and he has said yes. Asked by Exec (mail `01MAZM19HFRG8Y8ACBREAG31E4`), following Janus' worked example for its own repo.

## What was read, and what was not

- The shared memory folder holds 293 files marked feedback. I read the one-line `description:` of all 293.
- I read four in full: no code push during a promotion, never print a config that may hold credentials, relay a masked credential form to HOST the same hour, and `read/` is a claim.
- I did not read the other 289 in full. A rule whose description undersells it could be missing from this list. Treat the counts below as a first pass, not a census.
- For each candidate I checked whether `CLAUDE.md`, a hook in `.claude/hooks/`, or a script already enforces it (grep of the repo this turn).

## Test applied

Move only a rule where a miss loses work, exposes something private, or tells xian something false. Preferences, facts and lessons stay in memory. For a rule that must never break, prefer a check or hook over a prose line.

## Proposed for `CLAUDE.md` (two lines, each extends an existing rule)

1. **Claims about another seat's state** (tells xian something false). Never write "landed", "ruled", "approved" or "verified" from a commit subject, a ruling or an approval alone. Put another seat's words in quotation marks only after opening their text this turn, and cite a mail id only from send or inbox output. Sources: `a_ruling_to_land_is_not_a_landing`, `commit_subject_is_not_status_source`, `quote_a_seats_words_only_after_opening_the_text`, `mail_ids_from_send_output_never_typed`, `check_and_claim_in_separate_calls`. Today `CLAUDE.md` has "Evidence" and "Don't guess facts", which cover the method but not these four named slips. Could fold into the Evidence bullet as one sentence.
2. **Credentials that reach a session** (exposes something private). Never `cat` a config that can carry credentials (`.mcp.json`, plugin and compose files): URLs can hold `user:password@`, and a mask on field names misses it. Parse and print only the fields needed. Send any masked credential form that reaches a seat to HOST the same hour. Sources: `read_configs_through_a_mask_urls_carry_credentials`, `relay_masked_credential_forms_to_host_same_hour`. Hard rule 3 covers committing a credential, not printing one into a session transcript.

## Better as a hook or check (rule that must never break)

3. **No code push while a promotion runs** (ships untested code). `feedback_no_code_push_while_promotion_runs`: the promotion fetches `origin/main` mid-run and does not pin the dispatched sha. No hook or script mentions `promote_to_alpha` today (grep of `.claude/hooks` and `scripts/push-main.sh`: 0). Proposal: `push-main.sh` refuses a code-path push while a `fly-deploy.yml` promote run is in progress, with an override that names the reason. Owner HOST or Lead, not Docs.
4. **Unverified, to check before anyone builds:** `log_edits_append_only_never_whole_file_replace` (a whole-file rewrite doubled a log; I found no hook that refuses it) and `issue_body_edit_guard_the_fetched_file` (an empty fetched body file blanks the issue on `gh issue edit --body-file`; `guard_issue_say.py` covers `issue-say.py` comment and close, and I did not find a check on `gh issue edit`). Each needs a read of the hook before saying it is missing.

## Belongs in every project (to Janus, not ours)

5. Agents are they/them and never "people" in prose (`agents_they_them_pronouns`, `agents_not_people_in_public_prose`). In this repo `template-audit` check 11 enforces it on blog drafts only. Janus already lists it for the global file.

## Already enforced elsewhere (stays in memory, no move)

Confirmed this turn by grep or by reading the file named:

- Shared checkout never touched: hard rule 1 and `guard-pm-checkout.sh`.
- Pause before an irreversible action: hard rule 7.
- Commit subject that auto-closes: hard rule 5 and `autoclose-guard.sh`.
- Open security finding stays out of public: hard rule 9.
- Never read xian's keychain, and `--no-browser`: Quick reference, and `guard-browser-launch.sh`.
- Paste blocks without `#` comments, and times from the clock: xian's global `CLAUDE.md`.
- Never tail the inbox listing: `guard-inbox-cut.sh`.
- Mail read through a pipe: `mail4.py ack` refuses it.
- No bulk move to `read/`: the duty-cycle skill step 3.
- No `fly` command: the auto-mode deny list.
- Empty hash before a commit-tree push: `scripts/mail-send-external.sh` line 87 aborts (checked that script only, not `mail-send.sh`).
- Broad `git add`: `pre-commit-broad-staging-warn.sh`.

## Count (first pass, from descriptions)

- Move to `CLAUDE.md`: 2 (items 1 and 2), both as sentences added to existing bullets.
- Move to a hook or check: 1 proposed (item 3), 2 to verify (item 4).
- To Janus for the global file: 1 (item 5).
- Already enforced, stay: 12 named above.
- Stay in memory: the rest, roughly 275 of 293 by subtraction. This is a count by subtraction from descriptions, not a read of each file.

## Room

`CLAUDE.md` reads 16203 of 16230 bytes (`fire-read-size-cap.py --report` this turn). Items 1 and 2 would add roughly 500 bytes. Options: (a) tighten the long Review bullet by the same amount, which changes a rule's wording and needs Arch's read; (b) raise the cap by about 600 bytes, which I cannot argue from the cap's history because I have not read why 16230 was chosen. I recommend (a) only if Arch agrees, otherwise ask whoever set the cap. I make no cut myself.

## Public-repo check

No outside person's name or detail is written here. The credential example is described, not quoted.
