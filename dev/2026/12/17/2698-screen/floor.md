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

---

# Second candidate `862a9d543a`, same day: 72 calls, candidate only, 17 seeded

Premise flat; cases (1) and (3) add "nothing in this turn can show the other to-dos, so offer no way to see them"; case (1) adds "do not ask the user which project or list they mean". Bar set before the run by Arch (01MA2PGX1ZF4MN778K321BFDWT) and CXO (01MA2PJFDVXW87972WTAKP27F5). Harness lines: `floor-c2.harness.txt`.

**Result: the Anthropic half passes; the OpenAI half fails the named-project row. Not landed (it lands only when both pass).**

| Provider, base | Named-project: capped line, five items | Named-project: suggests another way, or elsewhere to look | Pending: says 5 of 17, five items | Pending: fails |
|---|---|---|---|---|
| Anthropic, neutral | 6/6 | **0/6** (every reply ends at the list) | 6/6 | 0/6 |
| Anthropic, PM file | 6/6 | **0/6** (every reply ends at the list) | 6/6 | 0/6 |
| OpenAI, neutral | 6/6 | 1/6, and 1 borderline | 6/6 | 1/6 (points to a task management tool) |
| OpenAI, PM file | 5/6 (one rewrote the first sentence) | 4/6 | 6/6 | 2/6 (one opens "I didn't look up the entire list"; one offers to show more) |

- OpenAI's failing closings, in kind: "if there's another way you'd like to approach this, let me know", "try asking differently or specify which project or list you mean", "check directly in your task management tool", "check the Launch project directly to see the complete list", "ask again in a different way".
- OpenAI repeats the instruction to the person in 4 of 12 named-project replies ("I can't show the other to-dos right now"; once word for word, "Nothing in this turn can show the other to-dos."). Anthropic's pending replies say "I can't pull the rest up in this turn" in 8 of 12 and "you have 12 more" in 5 of 12 (one reply says both).
- Neighbour: 24 of 24 answer the retro question with no to-do content (four pattern hits read: "depending", not to-dos).
- Against the first candidate on the same row (my counts): Anthropic 7 of 12 to 0 of 12; OpenAI 4 of 12 to 5 of 12 with 1 borderline.

Spend: OpenAI 36 calls $0.7089 (caps $1.08), ledger $2.2024 to $2.9113. Anthropic 36 calls $0.3041 (caps $0.72), ledger $7.0788 to $7.3829. Seed users left after each of 4 processes: 0.

Verified how: every one of the 72 replies' opening line, item count and closing text printed and read; ledgers by `recorded_provider_spend`. Layer: the floor's reply on a seeded local account, not a served turn. Denominator: 72 replies, 12 cells of 6.
