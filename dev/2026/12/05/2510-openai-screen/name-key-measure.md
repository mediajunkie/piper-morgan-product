# create_todo on OpenAI: stored today beside stored with `name` read

title keys on main: ('text', 'task'); second column adds `name` after them.

| phrase | router args | stored today | stored with `name` | samples | same |
|---|---|---|---|---|---|
| `add a todo to web test one` | `{"name": "web test one"}` | `["web test one"]` | `["web test one"]` | 6 | same |
| `add a todo: zz handle the vendor call` | `{"name": "zz handle the vendor call"}` | `["zz handle the vendor call"]` | `["zz handle the vendor call"]` | 6 | same |
| `Add three todos for the launch: draft brief, book venue, send invites` | `{"targets": ["draft brief", "book venue", "send invites"]}` | `[]` | `[]` | 6 | same |
| `add todo buy oat milk` | `{"name": "buy oat milk"}` | `["buy oat milk"]` | `["buy oat milk"]` | 6 | same |
| `add a todo: FY27 review the budget` | `{"name": "FY27 review the budget"}` | `["FY27 review the budget"]` | `["FY27 review the budget"]` | 6 | same |
| `add a todo: Q4 plan the offsite` | `{"name": "Q4 plan the offsite"}` | `["Q4 plan the offsite"]` | `["Q4 plan the offsite"]` | 6 | same |
| `add a todo: 2026 renew the domain` | `{"name": "2026 renew the domain"}` | `["2026 renew the domain"]` | `["2026 renew the domain"]` | 6 | same |
| `add a todo: ASAP email the landlord` | `{"name": "ASAP email the landlord"}` | `["ASAP email the landlord"]` | `["ASAP email the landlord"]` | 6 | same |
| `add a todo: Sam call back about the invoice` | `{"name": "Sam call back about the invoice"}` | `["Sam call back about the invoice"]` | `["Sam call back about the invoice"]` | 6 | same |
| `add a todo: P1 fix the login page` | `{"name": "P1 fix the login page"}` | `["P1 fix the login page"]` | `["P1 fix the login page"]` | 6 | same |
| `add a todo: URGENT pay the invoice` | `{"name": "URGENT pay the invoice"}` | `["URGENT pay the invoice"]` | `["URGENT pay the invoice"]` | 4 | same |
| `add a todo: URGENT pay the invoice` | `{"name": "pay the invoice"}` | `["URGENT pay the invoice"]` | `["URGENT pay the invoice"]` | 2 | same |
| `add a todo: v2 ship the onboarding flow` | `{"name": "v2 ship the onboarding flow"}` | `["v2 ship the onboarding flow"]` | `["v2 ship the onboarding flow"]` | 6 | same |
| `add a todo: re: send the contract` | `{"name": "send the contract"}` | `["re: send the contract"]` | `["send the contract"]` | 6 | **differs** |
| `add a todo: zz buy milk` | `{"name": "buy milk"}` | `["zz buy milk"]` | `["zz buy milk"]` | 6 | same |

84 create_todo landings; 78 store the same title either way; 6 differ.

# Key census: arg keys OpenAI returned, per non-READ op

| op | effect | key sets returned (count) |
|---|---|---|
| add_project | live-write | `[]` x12; `['name', 'repo']` x6; `['description', 'name']` x6 |
| archive_project | live-write | `['name']` x72 |
| complete_todo | live-write | `['targets']` x80; `['exclude', 'targets']` x18 |
| create_reminder | live-write | `['task', 'time']` x27; `['time']` x17; `['text']` x15; `['date', 'task', 'time']` x6; `[]` x5; `['text', 'time']` x2; `['message', 'time']` x1 |
| create_todo | live-write | `['name']` x78; `['targets']` x6 |
| delete_todo | live-write | `['targets']` x34 |
| link_repo | live-write | `['repo']` x24; `[]` x12; `['project', 'repo']` x10; `['owner/repo', 'project_name']` x2 |
| restore_project | live-write | `['name']` x28; `[]` x2 |
| set_default_repo | live-write | `['repo']` x36; `[]` x4 |
| unlink_repo | live-write | `[]` x18; `['project', 'repo']` x6 |
| update_issue | live-write | `['issue_number', 'title']` x21; `['title']` x6; `['issue_number']` x6; `['issue_number', 'status']` x4; `['issue_id', 'title']` x3; `['issue_id', 'status']` x2 |
| close_issue | write | `['issue_number']` x12; `[]` x12 |
| comment_issue | write | `['issue_number']` x24; `['comment', 'issue_number']` x6 |
| create_issue | write | `['repo', 'title']` x12; `['title']` x12 |
| reopen_issue | write | `['issue_number']` x12; `[]` x12 |
| update_document | write | `[]` x32; `['document', 'updates']` x10; `['project_name']` x6; `['action', 'document']` x6; `['deadline', 'project']` x6; `['document', 'modifications']` x5; `['document', 'new_items']` x3; `['content']` x2; `['document']` x1; `['document', 'new_steps']` x1 |
