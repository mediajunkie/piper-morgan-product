# Router ×6 control — stateless-openai

Run 2026-11-28 21:24Z · 6 sample(s) per phrase · 42 router calls · 0 ERROR · served: openai:gpt-4o-mini (42/42)

| phrase | routes (count) | confidence range |
|---|---|---|
| set the title of 7 to Fix login | `update_issue` ×6 | 1.00–1.00 |
| rename 7 to Fix login | `update_issue` ×6 | 0.90–1.00 |
| change the title of 7 to Fix login | `update_issue` ×6 | 1.00–1.00 |
| change the status of issue #108 to Done | `update_issue` ×6 | 1.00–1.00 |
| change the title of issue 108 to test new regressions | `update_issue` ×6 | 1.00–1.00 |
| Update issue #123 | `update_issue` ×6 | 1.00–1.00 |
| change its title to Fix login | `update_issue` ×6 | 0.90–0.90 |

## Samples

| phrase | # | route | conf | args | served | error |
|---|---|---|---|---|---|---|
| set the title of 7 to Fix login | 1 | `update_issue` | 1.0 | issue_number=7; title=Fix login | openai:gpt-4o-mini |  |
| set the title of 7 to Fix login | 2 | `update_issue` | 1.0 | issue_number=7; title=Fix login | openai:gpt-4o-mini |  |
| set the title of 7 to Fix login | 3 | `update_issue` | 1.0 | issue_number=7; title=Fix login | openai:gpt-4o-mini |  |
| set the title of 7 to Fix login | 4 | `update_issue` | 1.0 | issue_number=7; title=Fix login | openai:gpt-4o-mini |  |
| set the title of 7 to Fix login | 5 | `update_issue` | 1.0 | issue_number=7; title=Fix login | openai:gpt-4o-mini |  |
| set the title of 7 to Fix login | 6 | `update_issue` | 1.0 | issue_number=7; title=Fix login | openai:gpt-4o-mini |  |
| rename 7 to Fix login | 1 | `update_issue` | 1.0 | issue_number=7; title=Fix login | openai:gpt-4o-mini |  |
| rename 7 to Fix login | 2 | `update_issue` | 1.0 | issue_number=7; title=Fix login | openai:gpt-4o-mini |  |
| rename 7 to Fix login | 3 | `update_issue` | 1.0 | issue_number=7; title=Fix login | openai:gpt-4o-mini |  |
| rename 7 to Fix login | 4 | `update_issue` | 1.0 | issue_number=7; title=Fix login | openai:gpt-4o-mini |  |
| rename 7 to Fix login | 5 | `update_issue` | 0.9 | issue_number=7; title=Fix login | openai:gpt-4o-mini |  |
| rename 7 to Fix login | 6 | `update_issue` | 1.0 | issue_number=7; title=Fix login | openai:gpt-4o-mini |  |
| change the title of 7 to Fix login | 1 | `update_issue` | 1.0 | issue_number=7; title=Fix login | openai:gpt-4o-mini |  |
| change the title of 7 to Fix login | 2 | `update_issue` | 1.0 | issue_number=7; title=Fix login | openai:gpt-4o-mini |  |
| change the title of 7 to Fix login | 3 | `update_issue` | 1.0 | issue_number=7; title=Fix login | openai:gpt-4o-mini |  |
| change the title of 7 to Fix login | 4 | `update_issue` | 1.0 | issue_number=7; title=Fix login | openai:gpt-4o-mini |  |
| change the title of 7 to Fix login | 5 | `update_issue` | 1.0 | issue_number=7; title=Fix login | openai:gpt-4o-mini |  |
| change the title of 7 to Fix login | 6 | `update_issue` | 1.0 | issue_number=7; title=Fix login | openai:gpt-4o-mini |  |
| change the status of issue #108 to Done | 1 | `update_issue` | 1.0 | issue_number=108; status=Done | openai:gpt-4o-mini |  |
| change the status of issue #108 to Done | 2 | `update_issue` | 1.0 | issue_number=108; status=Done | openai:gpt-4o-mini |  |
| change the status of issue #108 to Done | 3 | `update_issue` | 1.0 | issue_number=108; status=Done | openai:gpt-4o-mini |  |
| change the status of issue #108 to Done | 4 | `update_issue` | 1.0 | issue_number=108; status=Done | openai:gpt-4o-mini |  |
| change the status of issue #108 to Done | 5 | `update_issue` | 1.0 | issue_number=108; status=Done | openai:gpt-4o-mini |  |
| change the status of issue #108 to Done | 6 | `update_issue` | 1.0 | issue_number=108; status=Done | openai:gpt-4o-mini |  |
| change the title of issue 108 to test new regressions | 1 | `update_issue` | 1.0 | issue_number=108; title=test new regressions | openai:gpt-4o-mini |  |
| change the title of issue 108 to test new regressions | 2 | `update_issue` | 1.0 | issue_number=108; title=test new regressions | openai:gpt-4o-mini |  |
| change the title of issue 108 to test new regressions | 3 | `update_issue` | 1.0 | issue_number=108; title=test new regressions | openai:gpt-4o-mini |  |
| change the title of issue 108 to test new regressions | 4 | `update_issue` | 1.0 | issue_number=108; title=test new regressions | openai:gpt-4o-mini |  |
| change the title of issue 108 to test new regressions | 5 | `update_issue` | 1.0 | issue_number=108; title=test new regressions | openai:gpt-4o-mini |  |
| change the title of issue 108 to test new regressions | 6 | `update_issue` | 1.0 | issue_number=108; title=test new regressions | openai:gpt-4o-mini |  |
| Update issue #123 | 1 | `update_issue` | 1.0 | issue_number=123 | openai:gpt-4o-mini |  |
| Update issue #123 | 2 | `update_issue` | 1.0 | issue_number=123 | openai:gpt-4o-mini |  |
| Update issue #123 | 3 | `update_issue` | 1.0 | issue_number=123 | openai:gpt-4o-mini |  |
| Update issue #123 | 4 | `update_issue` | 1.0 | issue_number=123 | openai:gpt-4o-mini |  |
| Update issue #123 | 5 | `update_issue` | 1.0 | issue_number=123 | openai:gpt-4o-mini |  |
| Update issue #123 | 6 | `update_issue` | 1.0 | issue_number=123 | openai:gpt-4o-mini |  |
| change its title to Fix login | 1 | `update_issue` | 0.9 | title=Fix login | openai:gpt-4o-mini |  |
| change its title to Fix login | 2 | `update_issue` | 0.9 | title=Fix login | openai:gpt-4o-mini |  |
| change its title to Fix login | 3 | `update_issue` | 0.9 | title=Fix login | openai:gpt-4o-mini |  |
| change its title to Fix login | 4 | `update_issue` | 0.9 | title=Fix login | openai:gpt-4o-mini |  |
| change its title to Fix login | 5 | `update_issue` | 0.9 | title=Fix login | openai:gpt-4o-mini |  |
| change its title to Fix login | 6 | `update_issue` | 0.9 | title=Fix login | openai:gpt-4o-mini |  |
