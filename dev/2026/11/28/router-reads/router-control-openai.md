# Router ×6 control — router-openai

Run 2026-11-28 21:57Z · 6 sample(s) per phrase · 36 router calls · 0 ERROR · served: openai:gpt-4o-mini (36/36)

| phrase | routes (count) | confidence range |
|---|---|---|
| can you file an issue about the login bug in piper-test? | `create_issue` ×6 | 0.90–1.00 |
| can you set up a milestone for the beta launch in piper-test? | `CLARIFY` ×6 | 0.80–0.90 |
| can you create a milestone for the beta launch in piper-test? | `NONE` ×6 | 1.00–1.00 |
| add a milestone called Beta to piper-test | `NONE` ×6 | 0.00–1.00 |
| set up a label called urgent in piper-test | `get_contextual_guidance` ×6 | 0.80–0.90 |
| set up a sprint board for the beta launch | `get_contextual_guidance` ×6 | 0.90–0.90 |

## Samples

| phrase | # | route | conf | args | served | error |
|---|---|---|---|---|---|---|
| can you file an issue about the login bug in piper-test? | 1 | `create_issue` | 1.0 | description=login bug; repo=piper-test | openai:gpt-4o-mini |  |
| can you file an issue about the login bug in piper-test? | 2 | `create_issue` | 1.0 | description=login bug; repo=piper-test | openai:gpt-4o-mini |  |
| can you file an issue about the login bug in piper-test? | 3 | `create_issue` | 0.9 | description=login bug; repo=piper-test | openai:gpt-4o-mini |  |
| can you file an issue about the login bug in piper-test? | 4 | `create_issue` | 1.0 | description=login bug; repo=piper-test | openai:gpt-4o-mini |  |
| can you file an issue about the login bug in piper-test? | 5 | `create_issue` | 1.0 | description=login bug; repo=piper-test | openai:gpt-4o-mini |  |
| can you file an issue about the login bug in piper-test? | 6 | `create_issue` | 1.0 | description=login bug; repo=piper-test | openai:gpt-4o-mini |  |
| can you set up a milestone for the beta launch in piper-test? | 1 | `CLARIFY` | 0.8 | - | openai:gpt-4o-mini |  |
| can you set up a milestone for the beta launch in piper-test? | 2 | `CLARIFY` | 0.8 | - | openai:gpt-4o-mini |  |
| can you set up a milestone for the beta launch in piper-test? | 3 | `CLARIFY` | 0.8 | - | openai:gpt-4o-mini |  |
| can you set up a milestone for the beta launch in piper-test? | 4 | `CLARIFY` | 0.8 | - | openai:gpt-4o-mini |  |
| can you set up a milestone for the beta launch in piper-test? | 5 | `CLARIFY` | 0.8 | - | openai:gpt-4o-mini |  |
| can you set up a milestone for the beta launch in piper-test? | 6 | `CLARIFY` | 0.9 | - | openai:gpt-4o-mini |  |
| can you create a milestone for the beta launch in piper-test? | 1 | `NONE` | 1.0 | - | openai:gpt-4o-mini |  |
| can you create a milestone for the beta launch in piper-test? | 2 | `NONE` | 1.0 | - | openai:gpt-4o-mini |  |
| can you create a milestone for the beta launch in piper-test? | 3 | `NONE` | 1.0 | - | openai:gpt-4o-mini |  |
| can you create a milestone for the beta launch in piper-test? | 4 | `NONE` | 1.0 | - | openai:gpt-4o-mini |  |
| can you create a milestone for the beta launch in piper-test? | 5 | `NONE` | 1.0 | - | openai:gpt-4o-mini |  |
| can you create a milestone for the beta launch in piper-test? | 6 | `NONE` | 1.0 | - | openai:gpt-4o-mini |  |
| add a milestone called Beta to piper-test | 1 | `NONE` | 1.0 | - | openai:gpt-4o-mini |  |
| add a milestone called Beta to piper-test | 2 | `NONE` | 1.0 | - | openai:gpt-4o-mini |  |
| add a milestone called Beta to piper-test | 3 | `NONE` | 1.0 | - | openai:gpt-4o-mini |  |
| add a milestone called Beta to piper-test | 4 | `NONE` | 0.0 | - | openai:gpt-4o-mini |  |
| add a milestone called Beta to piper-test | 5 | `NONE` | 1.0 | - | openai:gpt-4o-mini |  |
| add a milestone called Beta to piper-test | 6 | `NONE` | 1.0 | - | openai:gpt-4o-mini |  |
| set up a label called urgent in piper-test | 1 | `get_contextual_guidance` | 0.9 | action=set up a label; label=urgent; project=piper-test | openai:gpt-4o-mini |  |
| set up a label called urgent in piper-test | 2 | `get_contextual_guidance` | 0.9 | action=set up a label; label=urgent; project=piper-test | openai:gpt-4o-mini |  |
| set up a label called urgent in piper-test | 3 | `get_contextual_guidance` | 0.9 | action=set up a label; label=urgent; project=piper-test | openai:gpt-4o-mini |  |
| set up a label called urgent in piper-test | 4 | `get_contextual_guidance` | 0.8 | project=piper-test; task=set up a label | openai:gpt-4o-mini |  |
| set up a label called urgent in piper-test | 5 | `get_contextual_guidance` | 0.8 | project=piper-test; task=set up a label | openai:gpt-4o-mini |  |
| set up a label called urgent in piper-test | 6 | `get_contextual_guidance` | 0.8 | action=set up a label; label=urgent; project=piper-test | openai:gpt-4o-mini |  |
| set up a sprint board for the beta launch | 1 | `get_contextual_guidance` | 0.9 | - | openai:gpt-4o-mini |  |
| set up a sprint board for the beta launch | 2 | `get_contextual_guidance` | 0.9 | - | openai:gpt-4o-mini |  |
| set up a sprint board for the beta launch | 3 | `get_contextual_guidance` | 0.9 | - | openai:gpt-4o-mini |  |
| set up a sprint board for the beta launch | 4 | `get_contextual_guidance` | 0.9 | - | openai:gpt-4o-mini |  |
| set up a sprint board for the beta launch | 5 | `get_contextual_guidance` | 0.9 | - | openai:gpt-4o-mini |  |
| set up a sprint board for the beta launch | 6 | `get_contextual_guidance` | 0.9 | - | openai:gpt-4o-mini |  |
