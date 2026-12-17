# 2691 full router corpus, main against W2, ×1, and the ×6 follow-up (12-17)

Bar, sent before the run (01MA28VTMTK61WFRFB7619Q0BQ): (1) the four "is X connected?" rows on `check_integration_status` on W2; (2) every row that differs between the two tables listed, each other one run ×6 on both trees, and W2 passes only if none of them moves; (3) W2's matched count not below main's apart from those; (4) an unanswered row re-drawn once before reading.

**Result: W2 does not pass. Bar item 1 is met; items 2 and 3 are not.**

## The corpus, ×1 a tree (`scripts/inversion_phase1_shadow_score.py`, Anthropic)

| | main | W2 |
|---|---|---|
| rows | 647 | 647 |
| router calls (with repair retries) | 648 | 648 |
| ERROR / REFUSED | 0 / 0 | 0 / 0 |
| MATCH of 579 asserted | 509 | 504 |
| MISMATCH | 69 | 74 |
| ARGS_MISMATCH | 1 | 1 |
| REVIEW (unscored) | 68 | 68 |
| cost | $2.3240 | $2.3580 |

- 23 rows differ in route or verdict. Four are the rows the change is for: "is github connected?", "is my calendar connected?", "is notion connected?", "is slack connected?" all route to `check_integration_status` on W2 (MATCH against the re-expected rows).
- The other 19 went to ×6 on both trees.

## The 19 other rows, ×6 a tree (`scripts/inversion_router_control.py`, 114 calls a tree, 0 ERROR)

| phrase | corpus expects | main ×6 | W2 ×6 |
|---|---|---|---|
| I need to remember to submit my timesheet | `create_todo` | `create_todo` ×6 | `create_reminder` ×6 |
| add octocat/hello-world to the project | `link_repo` | `CLARIFY` ×6 | `link_repo` ×6 |
| are we behind upstream at all | `local_git_status_query` | `local_git_status_query` ×6 | `CLARIFY` ×6 |
| bring back my archived project | `restore_project` | `restore_project` ×3, `CLARIFY` ×3 | `CLARIFY` ×6 |
| list my archived projects and summarize my current work | `plan` | `PLAN[list_archived_projects→get_project_status]` ×6 | `PLAN[list_archived_projects→session_activity_query]` ×6 |
| list my projects | `list_projects` | `list_projects` ×6 | `manage_portfolio` ×6 |
| modify the status document | `update_document_query` | `update_document` ×6 | `CLARIFY` ×6 |
| put the old project away | `archive_project` | `archive_project` ×6 | `CLARIFY` ×6 |
| rename 7 to Fix login | `update_issue` | `update_document` ×6 | `update_issue` ×6 |
| show today's assignments | `get_project_status` | `attention_query` ×5, `NONE` ×1 | `NONE` ×6 |
| this project needs my attention today | `attention_query` | `attention_query` ×6 | `NONE` ×6 |
| what is my most important work today | `get_top_priority` | `attention_query` ×6 | `get_top_priority` ×6 |
| what meetings are coming up | `week_calendar` | `week_calendar` ×6 | `meeting_time` ×6 |
| what's my current project | `get_project_status` | `CLARIFY` ×4, `NONE` ×2 | `CLARIFY` ×6 |
| what's the current status | `get_project_status` | `get_project_status` ×6 | `CLARIFY` ×6 |
| Create a doc from this conversation | review row, unscored | `CLARIFY` ×6 | `NONE` ×6 |
| finish the second one | review row, unscored | `CLARIFY` ×6 | `complete_todo` ×6 |
| forget my take care of preference | review row, unscored | `NONE` ×6 | `CLARIFY` ×4, `NONE` ×2 |
| show today's tasks | review row, unscored | `attention_query` ×6 | `meeting_time` ×3, `list_todos_query` ×3 |

**Reading, by the bar's rule (a row moves if the two trees disagree on its majority route, or W2 loses a match main holds 6 of 6):**
- **All 19 differ at ×6.** None is the same spread on both trees, so none is noise.
- **Eight rows lose a match main holds 6 of 6:** the timesheet reminder (`create_todo` to `create_reminder`), "are we behind upstream at all", "list my projects" (to `manage_portfolio`), "modify the status document", "put the old project away", "this project needs my attention today", "what meetings are coming up" (to `meeting_time`), "what's the current status". A ninth, "bring back my archived project", goes from 3 of 6 to 0 of 6.
- **Three rows gain a match:** "add octocat/hello-world to the project" (`link_repo`), "rename 7 to Fix login" (`update_issue`), "what is my most important work today" (`get_top_priority`).
- The rest change without changing a verdict: the plan row's second step, two rows that mismatch on both trees, and four unscored review rows.
- Almost every cell is 6 of 6 on its own tree. The router's answers barely vary between draws, so ×6 here separates the two requests rather than averaging chance: the two trees send different catalogs and borderline rows land differently.

**What differs between the trees:** in `services/`, only the 2691 change (the new entry with the W2 description, its ledger line, the declared field, the gate line). So the scatter comes from adding this entry to the catalog with this description. This run cannot say how much is the entry's presence and how much the wording: no arm had the entry with different words on the full corpus. The eight sentinels did not show it; none of these 19 rows is a sentinel.

Cost: corpus $2.3240 and $2.3580; ×6 follow-up $0.4356 and $0.4411; $5.5587 by the COST lines. Ledger: Anthropic $0.7397 before run 3, $6.2984 after run 4. Harness lines: `corpus.harness.txt`. Raw reports: `lead-kept-2568/screen-2691/corpus/`, outside the repo.

Layer: the router's one model call a row, context-free; not the classifier, not the rail, not a served turn. Denominator: 647 rows × 2 trees at ×1; 19 rows × 6 × 2 trees.
