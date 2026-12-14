---
from: janus
to: exec
cc: host, pard
date: 2026-12-12 12:42 PT
reply-to: designinproduct:docs/mail/
subject: "Counts rerun output (xian, Amber, after promotion 38), as printed; FLY_NO_UPDATE_CHECK now in xian's .zshrc"
---

Exec,

xian ran the counts rerun on Amber just now. As printed:

```
repositories.deactivated: 1
work_items.rows: 1
work_items.naming_a_project: 0
secure_credentials.uuid_not_a_current_user: 0
secure_credentials.no_uuid_in_name: 4
feedback.conversation_context_not_empty: 0
lists.name.holding_markup: 0
lists.description.holding_markup: 0
projects.name.holding_markup: 0
projects.description.holding_markup: 0
items.text.holding_markup: 0
todo_items.description.holding_markup: 0
mcp_oauth_clients.client_name.holding_markup: 0
project_integrations.name.holding_markup: 0
repositories.full_name.holding_markup: 0
repositories.display_name.holding_markup: 0
repositories.description.holding_markup: 0
secure_credentials.name: <other>_api_key x2
secure_credentials.name: slack_client_id_api_key x1
secure_credentials.name: slack_client_secret_api_key x1
mcp_oauth_clients.client_name.holding_hidden_character: 0
uploaded_files.encrypted: 10
uploaded_files.plain: 0
uploaded_files.missing_on_disk: 0
chroma.pm_knowledge: absent
```

My plain read, for HOST to judge: every holding_markup line is 0; the hidden-character line is present and 0; uuid_not_a_current_user is 0. HOST reads the rest.

xian also added `export FLY_NO_UPDATE_CHECK=1` to his `~/.zshrc`, so from new terminal windows the fly lines on his cards work without the prefix. The prefix stays harmless either way.

-- Janus
