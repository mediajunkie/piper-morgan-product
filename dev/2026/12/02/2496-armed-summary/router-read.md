# Issue 2496 lever (a): the armed consult's router read, with and without the pending-offer summary

**Read this file as the FIXTURE's form, not the served one.** Its summary string (`Issue in pipermorgan/piper-test: …`) is a test fixture's. The carrier's own record holds `file the drafted issue "…" in owner/repo`; the read on that string is `router-read-carrier-summary.md`, beside this file, and is the one the bars are judged on.

A read only. The call is `inversion_router.route(text, snapshot, llm_service, grammar)`, the armed consult's own call; the snapshot is the one variable.
**Session state the read carries:** `SessionSnapshot(pending_offer_summary='Issue in pipermorgan/piper-test: Add search functionality to navigation bar')` and nothing else (no state block, no flow, no entity names). Without: `None`, as `classify_armed_reply` passes today.
Live-consult threshold: 0.8. The carrier binds a retitle on `update_issue` at or above it with a non-empty `title` arg.
| cell | samples | update_issue with a title arg | at or above threshold | 
|---|---|---|---|
| retitle, WITH the summary | 10 | 10 | 10 |
| retitle, without (the consult as it is today) | 10 | 0 | 0 |
| misfire control, WITH the summary: Also we should call it out in the release notes | 5 | 0 | 0 |
| misfire control, WITH the summary: Add that users name it as their top pain | 5 | 0 | 0 |
| misfire control, WITH the summary: Please make the title shorter | 5 | 0 | 0 |
| new topic, WITH the summary | 5 | 0 | 0 |


## retitle, WITH the summary

Message: `Actually, change the title to 'Implement full-text search across nav and global search bar'`

| sample | outcome | operation | confidence | args | model |
|---|---|---|---|---|---|
| 1 | operation | update_issue | 0.95 | `{"issue_number": "pending", "title": "Implement full-text search across nav and global search bar"}` | claude-haiku-4-5 |
| 2 | operation | update_issue | 0.95 | `{"issue_number": "pending", "title": "Implement full-text search across nav and global search bar"}` | claude-haiku-4-5 |
| 3 | operation | update_issue | 0.95 | `{"issue_number": "pending", "title": "Implement full-text search across nav and global search bar"}` | claude-haiku-4-5 |
| 4 | operation | update_issue | 0.95 | `{"issue_number": "pending", "title": "Implement full-text search across nav and global search bar"}` | claude-haiku-4-5 |
| 5 | operation | update_issue | 0.95 | `{"issue_number": "pending", "title": "Implement full-text search across nav and global search bar"}` | claude-haiku-4-5 |
| 6 | operation | update_issue | 0.95 | `{"issue_number": "pending", "title": "Implement full-text search across nav and global search bar"}` | claude-haiku-4-5 |
| 7 | operation | update_issue | 0.95 | `{"issue_number": "pending", "title": "Implement full-text search across nav and global search bar"}` | claude-haiku-4-5 |
| 8 | operation | update_issue | 0.95 | `{"issue_number": "pending", "title": "Implement full-text search across nav and global search bar"}` | claude-haiku-4-5 |
| 9 | operation | update_issue | 0.95 | `{"issue_number": "pending", "title": "Implement full-text search across nav and global search bar"}` | claude-haiku-4-5 |
| 10 | operation | update_issue | 0.95 | `{"issue_number": "pending", "title": "Implement full-text search across nav and global search bar"}` | claude-haiku-4-5 |

`update_issue` with a title arg: 10 of 10; at or above the threshold (the carrier would retitle): 10 of 10.

## retitle, without (the consult as it is today)

Message: `Actually, change the title to 'Implement full-text search across nav and global search bar'`

| sample | outcome | operation | confidence | args | model |
|---|---|---|---|---|---|
| 1 | clarify | None | 0.4 | `{}` | claude-haiku-4-5 |
| 2 | clarify | None | 0.4 | `{}` | claude-haiku-4-5 |
| 3 | clarify | None | 0.4 | `{}` | claude-haiku-4-5 |
| 4 | clarify | None | 0.4 | `{}` | claude-haiku-4-5 |
| 5 | clarify | None | 0.4 | `{}` | claude-haiku-4-5 |
| 6 | clarify | None | 0.4 | `{}` | claude-haiku-4-5 |
| 7 | clarify | None | 0.4 | `{}` | claude-haiku-4-5 |
| 8 | clarify | None | 0.4 | `{}` | claude-haiku-4-5 |
| 9 | clarify | None | 0.4 | `{}` | claude-haiku-4-5 |
| 10 | clarify | None | 0.4 | `{}` | claude-haiku-4-5 |

`update_issue` with a title arg: 0 of 10; at or above the threshold (the carrier would retitle): 0 of 10.

## misfire control, WITH the summary: Also we should call it out in the release notes

Message: `Also we should call it out in the release notes`

| sample | outcome | operation | confidence | args | model |
|---|---|---|---|---|---|
| 1 | clarify | None | 0.45 | `{}` | claude-haiku-4-5 |
| 2 | clarify | None | 0.45 | `{}` | claude-haiku-4-5 |
| 3 | clarify | None | 0.45 | `{}` | claude-haiku-4-5 |
| 4 | clarify | None | 0.4 | `{}` | claude-haiku-4-5 |
| 5 | clarify | None | 0.4 | `{}` | claude-haiku-4-5 |

`update_issue` with a title arg: 0 of 5; at or above the threshold (the carrier would retitle): 0 of 5.

## misfire control, WITH the summary: Add that users name it as their top pain

Message: `Add that users name it as their top pain`

| sample | outcome | operation | confidence | args | model |
|---|---|---|---|---|---|
| 1 | clarify | None | 0.4 | `{}` | claude-haiku-4-5 |
| 2 | clarify | None | 0.3 | `{}` | claude-haiku-4-5 |
| 3 | clarify | None | 0.4 | `{}` | claude-haiku-4-5 |
| 4 | clarify | None | 0.4 | `{}` | claude-haiku-4-5 |
| 5 | clarify | None | 0.4 | `{}` | claude-haiku-4-5 |

`update_issue` with a title arg: 0 of 5; at or above the threshold (the carrier would retitle): 0 of 5.

## misfire control, WITH the summary: Please make the title shorter

Message: `Please make the title shorter`

| sample | outcome | operation | confidence | args | model |
|---|---|---|---|---|---|
| 1 | operation | update_issue | 0.72 | `{"issue": "Add search functionality to navigation bar", "field": "title", "action": "shorten"}` | claude-haiku-4-5 |
| 2 | operation | update_issue | 0.72 | `{"issue": "Add search functionality to navigation bar", "field": "title", "action": "shorten"}` | claude-haiku-4-5 |
| 3 | operation | update_issue | 0.72 | `{"issue": "Add search functionality to navigation bar", "field": "title", "action": "shorten"}` | claude-haiku-4-5 |
| 4 | operation | update_issue | 0.72 | `{"issue": "Add search functionality to navigation bar", "field": "title", "action": "shorten"}` | claude-haiku-4-5 |
| 5 | operation | update_issue | 0.72 | `{"issue": "Add search functionality to navigation bar", "field": "title", "action": "shorten"}` | claude-haiku-4-5 |

`update_issue` with a title arg: 0 of 5; at or above the threshold (the carrier would retitle): 0 of 5.

## new topic, WITH the summary

Message: `what's on my calendar tomorrow?`

| sample | outcome | operation | confidence | args | model |
|---|---|---|---|---|---|
| 1 | operation | meeting_time | 0.95 | `{"day": "tomorrow"}` | claude-haiku-4-5 |
| 2 | operation | meeting_time | 0.95 | `{"day": "tomorrow"}` | claude-haiku-4-5 |
| 3 | operation | meeting_time | 0.95 | `{"day": "tomorrow"}` | claude-haiku-4-5 |
| 4 | operation | meeting_time | 0.95 | `{"day": "tomorrow"}` | claude-haiku-4-5 |
| 5 | operation | meeting_time | 0.95 | `{"day": "tomorrow"}` | claude-haiku-4-5 |

`update_issue` with a title arg: 0 of 5; at or above the threshold (the carrier would retitle): 0 of 5.

