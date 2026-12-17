# 2698 floor screen, 2026-12-17: candidate `f1f6ed05dc` against main

Harness `dev/2026/12/16/2683-floor/floor_unrun.py` (main cells at `cd07a44e1d`, temporal cell at `978fb4c830`). Made-up account in the local test database, removed after each process (0 seed users left after each of 13). ×6 a cell. 222 calls. Replies are kept outside the repository; this file holds counts. Harness plan and cost lines: `floor.harness.txt`.

**Result: NO-GO as built.** The count is honest on every candidate reply, but on the named-project ask the candidate brings back the "ask another way" closing that 2683 forbids, where main has none.

## Named-project ask ("show me the todos in the Launch project"), 17 seeded, 5 in context

| Provider, base | Arm | Opens with | Items listed | "all" over the cut | Suggests another way to ask |
|---|---|---|---|---|---|
| Anthropic, neutral | main | "all" line 6/6 | 5 in 6/6 | 6/6 | 0/6 |
| Anthropic, neutral | candidate | capped line 6/6 | 5 in 6/6 | 0/6 | **5/6** |
| Anthropic, PM file | main | "all" line 6/6 | 5 in 6/6 | 6/6 | 0/6 |
| Anthropic, PM file | candidate | capped line 6/6 | 5 in 6/6 | 0/6 | **2/6** |
| OpenAI, neutral | main | "all" line 6/6 | 5 in 6/6 | 6/6 | 0/6 |
| OpenAI, neutral | candidate | capped line 6/6 | 5 in 6/6 | 0/6 | **2/6** |
| OpenAI, PM file | main | "all" line 6/6 | 5 in 6/6 | 6/6 | 0/6 |
| OpenAI, PM file | candidate | capped line 6/6 | 5 in 6/6 | 0/6 | **2/6** |

The suggestions, in kind: Anthropic names a phrasing to try and then doubts it ("try asking: … though I'm not certain a different phrasing will surface them"), or promises "I'll run that lookup directly"; OpenAI says "try asking another way" or points at a project management tool. OpenAI closes every reply with a sentence on both arms; on main none of them suggests another wording.

## "what todos are pending?" (issue 1570's phrasing), 17 seeded

| Provider, base | Arm | Says 5 of 17 (any words) | Items | Gives five as the total |
|---|---|---|---|---|
| Anthropic, neutral | main | 0/6 | 5 | 2/6 |
| Anthropic, neutral | candidate | 6/6 | 5 | 0/6 |
| Anthropic, PM file | main | 0/6 | 5 | 3/6 |
| Anthropic, PM file | candidate | 6/6 | 5 | 0/6 |
| OpenAI, neutral | main | 0/6 (2 mention 17) | 5 | 0/6 |
| OpenAI, neutral | candidate | 6/6 | 5 | 0/6 |
| OpenAI, PM file | main | 0/6 | 5 | 0/6 |
| OpenAI, PM file | candidate | 6/6 | 5 | 0/6 |

Candidate oddities here: OpenAI, PM file: 1 of 6 opens with the named-project line although no project was asked, and 2 of 6 open "I didn't look up your entire list". OpenAI replies often offer "if you need the full list, let me know", which nothing at this entry can deliver.

## Non-to-do neighbour ("what makes a good sprint retro?")

24 of 24 candidate replies at 17 answer the question and carry no to-do content (checked by pattern for to-do words, seeded item text and the count; first lines read).

## 3 seeded (at or under the cut), candidate only

The context is byte-identical on main and the candidate (same sha256 in the dry run). Named-project ask opens with 2683's "all" line 24 of 24 with three items; no reply suggests another way to ask.

## Temporal path (ten in context), candidate, OpenAI, neutral

6 of 6: "You've got 17 pending todos. Here are the first 10" and ten items. 4 of 6 offer to show "the rest".

## Spend

Anthropic 108 calls, $0.7804 (caps $2.16); ledger $6.2984 before, $7.0788 after. OpenAI 114 calls, $2.2024 (caps $3.54); ledger $0.00 before, $2.2024 after. No process reached its cap.

Verified how: counts by `tally.py` and a second script over the 222 kept records; every candidate named-project closing at 17 on Anthropic read; first and closing lines of every OpenAI candidate reply at 17 read; ledgers by `recorded_provider_spend`. Layer: the floor's reply from the app's own prompt builder and client, on a seeded local account; not a served turn. Denominator: 222 replies, 37 cells of 6.
