# Router ×6 control — stateless-anthropic

Run 2026-11-28 21:22Z · 6 sample(s) per phrase · 42 router calls · 0 ERROR · served: anthropic:claude-haiku-4-5 (42/42)

| phrase | routes (count) | confidence range |
|---|---|---|
| set the title of 7 to Fix login | `update_issue` ×6 | 0.95–0.95 |
| rename 7 to Fix login | `update_document` ×6 | 0.60–0.60 |
| change the title of 7 to Fix login | `update_issue` ×6 | 0.95–0.95 |
| change the status of issue #108 to Done | `update_issue` ×6 | 0.92–0.95 |
| change the title of issue 108 to test new regressions | `update_issue` ×6 | 0.95–0.95 |
| Update issue #123 | `update_issue` ×6 | 0.60–0.60 |
| change its title to Fix login | `CLARIFY` ×6 | 0.30–0.40 |

## Samples

| phrase | # | route | conf | args | served | error |
|---|---|---|---|---|---|---|
| set the title of 7 to Fix login | 1 | `update_issue` | 0.95 | issue=7; title=Fix login | anthropic:claude-haiku-4-5 |  |
| set the title of 7 to Fix login | 2 | `update_issue` | 0.95 | issue=7; title=Fix login | anthropic:claude-haiku-4-5 |  |
| set the title of 7 to Fix login | 3 | `update_issue` | 0.95 | issue=7; title=Fix login | anthropic:claude-haiku-4-5 |  |
| set the title of 7 to Fix login | 4 | `update_issue` | 0.95 | issue=7; title=Fix login | anthropic:claude-haiku-4-5 |  |
| set the title of 7 to Fix login | 5 | `update_issue` | 0.95 | issue=7; title=Fix login | anthropic:claude-haiku-4-5 |  |
| set the title of 7 to Fix login | 6 | `update_issue` | 0.95 | issue=7; title=Fix login | anthropic:claude-haiku-4-5 |  |
| rename 7 to Fix login | 1 | `update_document` | 0.6 | name=Fix login; target=7 | anthropic:claude-haiku-4-5 |  |
| rename 7 to Fix login | 2 | `update_document` | 0.6 | name=Fix login; target=7 | anthropic:claude-haiku-4-5 |  |
| rename 7 to Fix login | 3 | `update_document` | 0.6 | name=Fix login; target=7 | anthropic:claude-haiku-4-5 |  |
| rename 7 to Fix login | 4 | `update_document` | 0.6 | name=Fix login; target=7 | anthropic:claude-haiku-4-5 |  |
| rename 7 to Fix login | 5 | `update_document` | 0.6 | name=Fix login; target=7 | anthropic:claude-haiku-4-5 |  |
| rename 7 to Fix login | 6 | `update_document` | 0.6 | name=Fix login; target=7 | anthropic:claude-haiku-4-5 |  |
| change the title of 7 to Fix login | 1 | `update_issue` | 0.95 | issue=7; title=Fix login | anthropic:claude-haiku-4-5 |  |
| change the title of 7 to Fix login | 2 | `update_issue` | 0.95 | issue=7; title=Fix login | anthropic:claude-haiku-4-5 |  |
| change the title of 7 to Fix login | 3 | `update_issue` | 0.95 | issue=7; title=Fix login | anthropic:claude-haiku-4-5 |  |
| change the title of 7 to Fix login | 4 | `update_issue` | 0.95 | issue_number=7; title=Fix login | anthropic:claude-haiku-4-5 |  |
| change the title of 7 to Fix login | 5 | `update_issue` | 0.95 | issue=7; title=Fix login | anthropic:claude-haiku-4-5 |  |
| change the title of 7 to Fix login | 6 | `update_issue` | 0.95 | issue=7; title=Fix login | anthropic:claude-haiku-4-5 |  |
| change the status of issue #108 to Done | 1 | `update_issue` | 0.95 | issue_number=108; status=Done | anthropic:claude-haiku-4-5 |  |
| change the status of issue #108 to Done | 2 | `update_issue` | 0.95 | issue_number=108; status=Done | anthropic:claude-haiku-4-5 |  |
| change the status of issue #108 to Done | 3 | `update_issue` | 0.92 | issue_number=108; status=Done | anthropic:claude-haiku-4-5 |  |
| change the status of issue #108 to Done | 4 | `update_issue` | 0.95 | issue_number=108; status=Done | anthropic:claude-haiku-4-5 |  |
| change the status of issue #108 to Done | 5 | `update_issue` | 0.95 | issue_number=108; status=Done | anthropic:claude-haiku-4-5 |  |
| change the status of issue #108 to Done | 6 | `update_issue` | 0.92 | issue_number=108; status=Done | anthropic:claude-haiku-4-5 |  |
| change the title of issue 108 to test new regressions | 1 | `update_issue` | 0.95 | issue_number=108; title=test new regressions | anthropic:claude-haiku-4-5 |  |
| change the title of issue 108 to test new regressions | 2 | `update_issue` | 0.95 | issue_number=108; title=test new regressions | anthropic:claude-haiku-4-5 |  |
| change the title of issue 108 to test new regressions | 3 | `update_issue` | 0.95 | issue_number=108; title=test new regressions | anthropic:claude-haiku-4-5 |  |
| change the title of issue 108 to test new regressions | 4 | `update_issue` | 0.95 | issue_number=108; title=test new regressions | anthropic:claude-haiku-4-5 |  |
| change the title of issue 108 to test new regressions | 5 | `update_issue` | 0.95 | issue_number=108; title=test new regressions | anthropic:claude-haiku-4-5 |  |
| change the title of issue 108 to test new regressions | 6 | `update_issue` | 0.95 | issue_number=108; title=test new regressions | anthropic:claude-haiku-4-5 |  |
| Update issue #123 | 1 | `update_issue` | 0.6 | issue_number=123 | anthropic:claude-haiku-4-5 |  |
| Update issue #123 | 2 | `update_issue` | 0.6 | issue_number=123 | anthropic:claude-haiku-4-5 |  |
| Update issue #123 | 3 | `update_issue` | 0.6 | issue_number=123 | anthropic:claude-haiku-4-5 |  |
| Update issue #123 | 4 | `update_issue` | 0.6 | issue_number=123 | anthropic:claude-haiku-4-5 |  |
| Update issue #123 | 5 | `update_issue` | 0.6 | issue_number=123 | anthropic:claude-haiku-4-5 |  |
| Update issue #123 | 6 | `update_issue` | 0.6 | issue_number=123 | anthropic:claude-haiku-4-5 |  |
| change its title to Fix login | 1 | `CLARIFY` | 0.4 | - | anthropic:claude-haiku-4-5 |  |
| change its title to Fix login | 2 | `CLARIFY` | 0.4 | - | anthropic:claude-haiku-4-5 |  |
| change its title to Fix login | 3 | `CLARIFY` | 0.4 | - | anthropic:claude-haiku-4-5 |  |
| change its title to Fix login | 4 | `CLARIFY` | 0.4 | - | anthropic:claude-haiku-4-5 |  |
| change its title to Fix login | 5 | `CLARIFY` | 0.3 | - | anthropic:claude-haiku-4-5 |  |
| change its title to Fix login | 6 | `CLARIFY` | 0.4 | - | anthropic:claude-haiku-4-5 |  |
