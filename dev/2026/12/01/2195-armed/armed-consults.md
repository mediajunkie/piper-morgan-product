# Issue 2195: five armed consults for the drafted-issue title row

Turn: `Actually, change the title to 'Implement full-text search across nav and global search bar'`

Each sample is the carrier's own consult: `classify_armed_reply(turn, answering_operations=drafted_issue._TITLE_CONSULT_OPERATIONS)`, then what `_consult_title_change` returns for the same turn (a second call).

| sample | consult outcome | operation | confidence | args | reason | carrier result | model |
|---|---|---|---|---|---|---|---|
| 1 | confirm | None | None | {} | router_clarify | ('ask', None) | claude-haiku-4-5 |
| 2 | confirm | None | None | {} | router_clarify | ('ask', None) | claude-haiku-4-5 |
| 3 | confirm | None | None | {} | router_clarify | ('ask', None) | claude-haiku-4-5 |
| 4 | confirm | None | None | {} | router_clarify | ('ask', None) | claude-haiku-4-5 |
| 5 | confirm | None | None | {} | router_clarify | ('ask', None) | claude-haiku-4-5 |

Carrier returned the title change with the exact title: 0 of 5.
