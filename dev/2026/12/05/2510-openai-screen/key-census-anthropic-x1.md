# Key census: arg keys Anthropic returned (one sample), per non-READ op

| op | effect | key sets returned (count) |
|---|---|---|
| add_project | live-write | `[]` x2; `['name', 'repo']` x1; `['description', 'name']` x1 |
| archive_project | live-write | `['project_name']` x12 |
| complete_todo | live-write | `['targets']` x14; `['exclude', 'targets']` x3 |
| create_reminder | live-write | `['task', 'time']` x3; `['task']` x2; `[]` x2; `['message', 'time']` x1; `['text', 'time']` x1; `['text']` x1; `['description']` x1; `['trigger']` x1 |
| create_todo | live-write | `['text']` x3; `['context', 'items']` x1; `['task']` x1 |
| delete_todo | live-write | `['targets']` x3 |
| link_repo | live-write | `['project', 'repo']` x4; `['project']` x1; `['repo']` x1 |
| restore_project | live-write | `['project_name']` x4 |
| set_default_repo | live-write | `['repo']` x6 |
| unlink_repo | live-write | `['project', 'repo']` x1; `[]` x1 |
| update_issue | live-write | `['issue', 'title']` x2; `['issue_number', 'status']` x1; `['issue_number', 'title']` x1; `['issue_number']` x1 |
| close_issue | write | `['issue']` x1; `['issue_number']` x1; `['issue_number', 'repo']` x1 |
| comment_issue | write | `['issue_number']` x2; `['issue']` x2; `['comment', 'issue']` x1 |
| create_issue | write | `['title']` x3; `['repo', 'title']` x1 |
| reopen_issue | write | `['issue_number']` x2 |
| update_document | write | `['content', 'document']` x1; `['document', 'update']` x1; `['document_type']` x1; `['document']` x1; `['name', 'target']` x1 |
