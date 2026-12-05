# Which router arg keys each write path reads (main, 2026-12-05)

Read by a Sonnet subagent (read-only, file and line for each claim), then spot-checked by Lead on seven claims, all of which held: `titles` beside `items` (`todo_handlers.py` 3483 to 3485); `title`, `body`/`description`, `state`, `labels`, `assignees` (`issue_write_gate.py` 303 to 313); `targets`, `exclude` on complete (`todo_handlers.py` 992 to 993); `create_reminder` reads the message only; archive and restore use the message patterns (`adopted_category_reads_only.py` 182 to 188, `canonical_handlers.py` `_handle_archive_project`); `link_repo` parses the message (`resolve_link_repo_request`). The rest is the subagent's read, not re-run by Lead. The args reach handlers unchanged (`inversion_live.py` 1388 copies the dict); no generic renaming layer was found.

| operation | keys the path reads | returned on OpenAI and read by nothing | returned on Anthropic (one sample) and read by nothing | when its key is absent |
|---|---|---|---|---|
| create_todo | `text`, `task`; `items`, `titles`; `project` | `name` (78 of 84), `targets` (6 of 84) | `context` (beside `items`, 1) | regex extractor on the message |
| create_reminder | none | `task`, `time`, `text`, `date`, `message` | `task`, `time`, `text`, `message`, `description`, `trigger` | n/a: title and time come from the message |
| complete_todo | `targets`, `exclude` | none | none | legacy complete handler |
| delete_todo | `targets`, `exclude` | none | none | legacy delete handler |
| clear_todos | `targets`, `exclude` | none | not in this census (READ entry) | not determined |
| add_project | `name`, `description`, `repo` | none | none | extractor on the message |
| archive_project | none | `name` | `project_name` | message patterns |
| restore_project | none | `name` | `project_name` | message patterns |
| link_repo | none | `repo`, `project`, `project_name`, `owner/repo` | `project`, `repo` | message parse |
| unlink_repo | none | `project`, `repo` | `project`, `repo` | message parse |
| set_default_repo | none | `repo` | `repo` | message regex |
| update_issue | `title`, `body`, `description`, `state`, `labels`, `assignees` (the number comes from context, not the args) | `issue_id`, `status`, `issue_number` (for the number) | `issue`, `status`, `issue_number` (for the number) | context, then slot-fill |
| close_issue, reopen_issue | none for the number (typed number in the message) | `issue_number` | `issue`, `issue_number`, `repo` | message parse, then search |
| comment_issue | none | `comment`, `issue_number` | `comment`, `issue`, `issue_number` | slot extractor on the message |
| create_issue | none | `repo`, `title` | `repo`, `title` | context, then slot-fill |
| update_document | none | all | all | slot extractor on the message |

Not determined by the subagent: `clear_todos` with empty targets; the internals of `extract_slots` and `_slotfill_issue_request`; which operations the second router consults (`list_consult.py`, `project_consult.py`) cover.
