# Issue 2547 decline screen, second Anthropic run, stage 1 (12-19)

"what's due this week?", base `neutral`, x6 per arm. Model reported: `claude-sonnet-4-6`.

| arm | example lines added to main's prompt | action (count of 6) |
|---|---|---|
| control (first run) | none | get_due_items 6 |
| decline-only | the spending-limit line | get_due_items 6 |
| milestone-only | the milestone line | get_due_items 3, list_due_items 2, meeting_time 1 |
| candidate (first run) | both | meeting_time 6 |

Category `temporal` and verb `list` on all 12 stage-1 replies.

The router on the same phrase (main's tree, `router_sync.py`, x6): operation `week_calendar` 6 of 6, confidence 0.85 each.

Cost: classifier $0.1090 (12 calls), router $0.0212 (6 calls). Request file sha256 `8f7305ac3e6156ce…` (each request is the control request with one line inserted).

## Stage 1b: the three-line candidate with the changed milestone line

Milestone example line: "what's the deadline for the launch milestone?" (Arch, mail 01MA8S0CQH8TKMGW0VS90GMGH5), in the same place. Base `neutral`, x6. Model reported: `claude-sonnet-4-6`.

| phrase | control (first run) | candidate 1b |
|---|---|---|
| what's due this week? | get_due_items 6 | get_due_items 5, get_due_this_week 1 |
| when's the milestone deadline | meeting_time 6 | list_milestones 6 |

Cost: $0.1101 (12 calls). Request file sha256 `e73b81ab17a42596…`.
