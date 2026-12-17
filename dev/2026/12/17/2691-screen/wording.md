# 2691 wording screen: main, W1, W2 on the eight sentinels, ×6 (12-17)

Bar, set before the run (CXO 01MA03B9GQYFGGC5W02WAB4KG6, Arch 01MA03J29M9W00THNJA3E6KG9Y): a wording passes only if all eight rows are 6 of 6 on the expected op. W1 preferred if both pass.

`scripts/inversion_router_control.py`, Anthropic, one process a tree. W1 and W2 differ from each other only in the description string and the test line that pins it.

| phrase | expected | main | W1 | W2 |
|---|---|---|---|---|
| is github connected? | `check_integration_status` | `get_capabilities` 6 | `check_integration_status` 5, **no answer 1** (provider timeout) | `check_integration_status` 6 |
| is my calendar connected? | `check_integration_status` | `get_contextual_guidance` 6 | `check_integration_status` 6 | `check_integration_status` 6 |
| is notion connected? | `check_integration_status` | `get_contextual_guidance` 6 | `check_integration_status` 6 | `check_integration_status` 6 |
| is slack connected? | `check_integration_status` | `get_contextual_guidance` 6 | `check_integration_status` 6 | `check_integration_status` 6 |
| what can you do? | `get_capabilities` | `get_capabilities` 6 | `get_capabilities` 6 | `get_capabilities` 6 |
| can you connect to GitHub? | `get_capabilities` | `get_capabilities` 6 | `get_capabilities` 6 | `get_capabilities` 6 |
| do you support Notion? | `get_capabilities` | `get_capabilities` 6 | `get_capabilities` 6 | `get_capabilities` 6 |
| how do I connect GitHub? | `get_contextual_guidance` | `get_contextual_guidance` 6 | `get_contextual_guidance` 6 | `get_contextual_guidance` 6 |

- **W2: all eight rows 6 of 6.** It passes as measured.
- **W1: seven rows 6 of 6, and one row 5 answered of 6.** Sample 1 of "is github connected?" got no model answer: the provider's request timed out and the script recorded ERROR with served unresolved (47 of 48 answered). That cell is unmeasured, not a wrong route.
- **That W1 row again, as a whole fresh set of six, same tree:** `check_integration_status` 6 of 6, 0 errors. Reported beside the first table, not in place of it. Whether W1 passes on the two together is Arch's and CXO's ruling.
- **Both wordings put "can you connect to GitHub?" back on `get_capabilities` 6 of 6** (the first wording had moved it 6 of 6 on 12-16).
- main is the control: it reproduces 12-16's main column on all eight rows.

Cost: main $0.1715, W1 $0.1691, W2 $0.1725, the W1 row again $0.0216; $0.5347 by the COST lines. Ledger: Anthropic $0.1979 before, $0.7397 after (the binder counts the unanswered call at its upper estimate). Harness lines: `wording.harness.txt`. Raw reports: `lead-kept-2568/screen-2691/`, outside the repo.

Layer: the router's one model call, no session, not the classifier, not a served turn. Denominator: 8 phrases × 6 × 3 arms, plus 1 phrase × 6.
