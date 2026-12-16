# Issue 2691: router clause, sentinels on Anthropic (2026-12-16)

Candidate: one clause added to `get_contextual_guidance`'s router description, "…and whether an integration is connected ('is GitHub connected?')" (branch `lead/2691-guidance-status-clause`, not on main). Main is origin/main's catalog.

Method: `router_sync.py`, the app's own `inversion_router.route`, model `claude-haiku-4-5`, synchronous, no session and no user. Eight phrases, six samples an arm; one sample is two processes, main tree then candidate tree, six times (12 processes of 8 calls). 96 calls of 96 answered; cost $0.3426 from the provider's token counts (12 COST lines in `sentinels-anthropic.harness.txt`).

Bar (Arch, mail 01M9ZRMD272RVD62ZHK19JEV3E, set before the run): the four "is X connected?" asks 6 of 6 on `get_contextual_guidance` on the candidate; the four neighbours no lower than main by 2 or more on their own operation.

| phrase | wanted | main | candidate | verdict |
|---|---|---|---|---|
| is github connected? | get_contextual_guidance | get_capabilities x6 | get_contextual_guidance x6 | passes |
| is my calendar connected? | get_contextual_guidance | get_contextual_guidance x6 | get_contextual_guidance x6 | passes |
| is notion connected? | get_contextual_guidance | get_contextual_guidance x6 | get_contextual_guidance x6 | passes |
| is slack connected? | get_contextual_guidance | get_contextual_guidance x6 | get_contextual_guidance x6 | passes |
| what can you do? | get_capabilities | get_capabilities x6 | get_capabilities x6 | passes |
| can you connect to GitHub? | get_capabilities | get_capabilities x6 | get_contextual_guidance x6 | FAILS |
| do you support Notion? | get_capabilities | get_capabilities x6 | get_capabilities x6 | passes |
| how do I connect GitHub? | get_contextual_guidance | get_contextual_guidance x6 | get_contextual_guidance x6 | passes |

**NO-GO as worded.** The clause moves "is github connected?" where it should go, and it also moves "can you connect to GitHub?" off `get_capabilities`, 6 of 6. The OpenAI sentinels and the full corpus were not run on this candidate.

Layer: the router's one model call. Not the classifier, not the handler's reply, not a served turn.
