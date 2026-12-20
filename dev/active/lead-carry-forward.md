# Lead carry-forward

Times, hashes and mail ids are from tool output in the session log `dev/2026/12/19/2026-12-19-0647-lead-code-log.md`.

## State at 12-19 18:10 PST

**Served on beta: `5d92eb1766`** since 16:47 PT 12-19. **No promotion before the 06:46 fire on 12-20**: the second `/health` read for 2582 (uptime under `services.uptime_seconds`, at least 8 hours after the first at 16:47:48 PST) comes first.

**On main, not promoted:** `0a4e809f8a` (degradation tests post in one fixed session; test-only). Read its CI at the next wake.

**In my hands, in order:**
- **Slack sender-only lines (2547).** Branch `lead/2547-slack-sender-only`, tip `d8255994f2`, in `../lead-2696`. All reads in: Arch PASS 01MA8K70ACQMX7265ZDRBV6H6E (the `Arch-Review:` id), HOST custody PASS 01MA8K97FBDG87F7MX62MGRTDH (the `Custody-Read:` id), CXO keeps the two phrases 01MA8K5XZK1T69RDC3DFA076MT. **Condition: the full run on the tip is green** (task b7oc3vyq4, output `slack_full3.out` in the scratch folder, ends with `exit=N`). Then one squash on a branch from origin/main, `check_custody_trailer.py`, push, landing mail quoting the verdict line and naming the DM pin (`test_only_a_direct_message_is_treated_as_private`).
- **Follow-up right after that landing:** remove the unused `is_dm is True` branch from `_is_direct_message` (nothing in `services/` or `web/` writes `is_dm` into the Slack context; a wrong True would post lines publicly). Handler change, so HOST and Arch read it.
- **Decline screen (2547 with 2567's example).** Candidate `a64feb2cc6` on `lead/2547-decline-screen` in `../lead-spend` (wip; its tests not run). PLANNED for the Anthropic half is with HOST: 01MA8KB8THV6RTQBCNYTGWHG50 (456 calls, cap $5.00). **No call before HOST's GO.** Request files are in the scratch folder `decline-screen/`; if the scratch folder is gone, re-render (commands in the log; hashes in `dev/2026/12/19/2547-decline-screen/request-files.sha256.txt`). After the Anthropic ACTUAL: OpenAI's own PLANNED (240 calls, cap $3.20, `neutral` base only, fresh ledger read).
- Still to build for the decline: three corpus rows and the 2567 row (ask Arch which corpus and what expectation, in the ACTUAL), the row-count pins, the `CATEGORY_TEACHING` line with the ACTUAL id, the floor-prompt equality test run, the landing squash with `Arch-Review:` and `Custody-Read:` (ceiling 38 to 39; the subject names the raise).
- **Monday 12-21 evening:** tell PPM whether the decline lands by 12-24 (PPM moves it out of 2547 otherwise).

**12-20 06:46 fire, first:** second `/health` read (2582), then the rollback dry run and the run-steps card to Exec (2577, recipe 17). A real rollback needs xian's word each time.

**Waiting on others:**
- Beta's Slack transport, HTTP events or Socket Mode: xian through Exec (01MA8K4RZWFDADVRQ9X8VZD5P6). CXO's served read of the Slack lines waits on it.
- 2724, 2723, 2722, 2720 closes: Web's 12-20 reads and CXO's judgement. Reconcile 2720's Wanted list before closing it.
- 2572: xian's one served read (asked through Exec). 2159: tell Exec Tuesday 12-22 evening if xian's export counts are not in.
- Unchanged: group D count (xian via Exec); 2580 step 4; 2710, 2716, 2704 (12-24), 2703, 2683, 2676 (12-21); closes deferred on HOST's served reads (2653, 2640, 2643, 2661, 2647, 2610 item 1); 2139 is PPM's call.

**Rules learned today:**
- A test that mocks a function which validates against a registry hides the error that function exists to catch. Run the real function over a stand-in session.
- A census or count change: search all of `tests/` for the old number and the set's members before the full run, not after it.
- A status line about an item untouched for a week: open the issue, its last comments and the tool before the first sentence (three wrong statements today came from memory).
- Run the mypy gate before the review mail, not after.
