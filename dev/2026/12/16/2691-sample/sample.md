# Issue 2691: the four yes/no connection asks at the router and at the classifier, x6, synchronous (2026-12-16)

Expected landing for all four (corpus rows, Arch's ruling): `get_contextual_guidance`, the connection-status answer.

| phrase | router (`claude-haiku-4-5`, the app's `route`) | classifier (`claude-sonnet-4-6`, base A `piper_md`) |
|---|---|---|
| is github connected? | `get_capabilities` 6 of 6 | `check_integration_status` (unregistered) 5 of 6, `get_integration_status` (unregistered) 1 of 6 |
| is my calendar connected? | `get_contextual_guidance` 6 of 6 | `check_integration_status` (unregistered) 6 of 6 |
| is notion connected? | `get_contextual_guidance` 6 of 6 | `check_integration_status` (unregistered) 6 of 6 |
| is slack connected? | `get_contextual_guidance` 6 of 6 | `check_integration_status` (unregistered) 6 of 6 |

- Router: 3 phrases of 4 land as expected, 18 samples of 24. The GitHub phrase goes to the capabilities answer every time.
- Classifier: 0 samples of 24 name the expected action; all 24 name an action that is not registered.
- Layer: one model call a sample at each layer (the router would make two on a repair; none repaired). No session state, no conversation context, not a served turn. The pre-classifier claims none of these phrases (traced 12-15, no model call).
- Classifier base sha256 `d4f08cdc…54cbe`. Harness lines: `sample.harness.txt`. Router script: `router_sync.py`.
