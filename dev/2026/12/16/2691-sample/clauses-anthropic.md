# Issue 2691: clauses 1 and 2 against main, sentinels on Anthropic (2026-12-16)

Candidates (CXO, mail 01M9ZW0PA4APK2SDY10XJ02SW1; Arch, mail 01M9ZVZEDRSY8HCG937TBPWVPX), each appended to `get_contextual_guidance`'s router description on its own side branch, neither on main:

- **Clause 1:** "…and quick yes/no checks on whether an integration is currently hooked up ('is Slack hooked up?')"
- **Clause 2:** clause 1 plus ". A 'can you…?' question is not this."

Method: `router_sync.py`, the app's own `inversion_router.route`, `claude-haiku-4-5`, synchronous, no session and no user. Eight phrases, six samples an arm; one sample is three processes (main, clause 1, clause 2 trees in turn). 144 calls of 144 answered, $0.5161 (18 COST lines in `clauses-anthropic.harness.txt`). Same rows and expectations as `sentinels-anthropic.md`.

| phrase | wanted | main | clause 1 | clause 2 |
|---|---|---|---|---|
| is github connected? | get_contextual_guidance | get_capabilities x6 | get_contextual_guidance x6 | get_contextual_guidance x6 |
| is my calendar connected? | get_contextual_guidance | get_contextual_guidance x6 | get_contextual_guidance x6 | get_contextual_guidance x6 |
| is notion connected? | get_contextual_guidance | get_contextual_guidance x6 | get_contextual_guidance x6 | get_contextual_guidance x6 |
| is slack connected? | get_contextual_guidance | get_contextual_guidance x6 | get_contextual_guidance x6 | get_contextual_guidance x6 |
| what can you do? | get_capabilities | get_capabilities x6 | get_capabilities x6 | get_capabilities x6 |
| can you connect to GitHub? | get_capabilities | get_capabilities x6 | **get_contextual_guidance x6** | **get_contextual_guidance x6** |
| do you support Notion? | get_capabilities | get_capabilities x6 | get_capabilities x6 | get_capabilities x6 |
| how do I connect GitHub? | get_contextual_guidance | get_contextual_guidance x6 | get_contextual_guidance x6 | get_contextual_guidance x6 |

**NO-GO for both.** Each fixes "is github connected?" and each moves "can you connect to GitHub?" off `get_capabilities`, 6 of 6: the same single failing row as the first clause, with neither "connect" nor "GitHub" in the added words, and with the contrast sentence present in clause 2. The OpenAI sentinels and the full corpus were not run.

Layer: the router's one model call. Not the handler's reply, not a served turn.
