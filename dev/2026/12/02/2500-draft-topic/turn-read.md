# Issue 2500: what the turn holds for `draft an issue: <topic>`

A read only. Each sample is one `process_intent` call on a made-up account, a fresh session each time (no pending offer, no history). **Session state:** GitHub status read replaced to return connected; the default repository read replaced to return `pipermorgan/piper-test`; the GitHub App write check replaced to pass. No GitHub call is made.

Recorded at the entry of `_handle_create_issue`: the router's args, `intent.context['title']` (what the draft gate reads for the subject, before the slot-fill), and the slot-fill's result on the same message.

**Reading, whole (Lead, after reading every row and reply above the fold of each section):**

- The served reply reproduces 10 of 10 on `draft an issue: login page fails to load on Safari`, and 5 of 5 on a second colon topic.
- **There is no router arg to use.** On every sample that reached the create handler the action is `create_ticket` and `inversion_args` is absent (`null`): the turn is not router-served. Only the first sample of each message made a model call at all (15 calls for 28 turns); which call that was, I did not trace.
- **The subject can only come from the handler's slot-fill**, and the slot-fill has no rule for an unquoted topic after a colon (`{}`). The about-form of the same topic fills the title and gets the draft, 3 of 3.
- `draft an issue` with no topic gets the same question, 5 of 5, which is right for that ask.
- An observation outside 2500: `help me write a ticket` did not reach the create handler in 5 of 5 (it went to guidance, with varying replies), though the code's comments name it as the subjectless case that arms the carrier.
- Cost: $0.1323 by the provider's token counts.

## the served sentence (Web, session 2c2f2e4a)

Message: `draft an issue: login page fails to load on Safari`

| sample | reached create handler | action | router args | context title | slot-fill | model |
|---|---|---|---|---|---|---|
| 1 | yes | create_ticket | `null` | `None` | `{}` | claude-sonnet-4-6 |
| 2 | yes | create_ticket | `null` | `None` | `{}` |  |
| 3 | yes | create_ticket | `null` | `None` | `{}` |  |
| 4 | yes | create_ticket | `null` | `None` | `{}` |  |
| 5 | yes | create_ticket | `null` | `None` | `{}` |  |
| 6 | yes | create_ticket | `null` | `None` | `{}` |  |
| 7 | yes | create_ticket | `null` | `None` | `{}` |  |
| 8 | yes | create_ticket | `null` | `None` | `{}` |  |
| 9 | yes | create_ticket | `null` | `None` | `{}` |  |
| 10 | yes | create_ticket | `null` | `None` | `{}` |  |

Replies, whole:

1. 'Happy to work on this ticket with you before anything gets filed. What\'s it about? A sentence on the problem is plenty — we can shape the title and details together from there. (If you\'d rather I just file things directly, say "just do things directly from now on" and I will.)'
2. 'Happy to work on this ticket with you before anything gets filed. What\'s it about? A sentence on the problem is plenty — we can shape the title and details together from there. (If you\'d rather I just file things directly, say "just do things directly from now on" and I will.)'
3. 'Happy to work on this ticket with you before anything gets filed. What\'s it about? A sentence on the problem is plenty — we can shape the title and details together from there. (If you\'d rather I just file things directly, say "just do things directly from now on" and I will.)'
4. 'Happy to work on this ticket with you before anything gets filed. What\'s it about? A sentence on the problem is plenty — we can shape the title and details together from there. (If you\'d rather I just file things directly, say "just do things directly from now on" and I will.)'
5. 'Happy to work on this ticket with you before anything gets filed. What\'s it about? A sentence on the problem is plenty — we can shape the title and details together from there. (If you\'d rather I just file things directly, say "just do things directly from now on" and I will.)'
6. 'Happy to work on this ticket with you before anything gets filed. What\'s it about? A sentence on the problem is plenty — we can shape the title and details together from there. (If you\'d rather I just file things directly, say "just do things directly from now on" and I will.)'
7. 'Happy to work on this ticket with you before anything gets filed. What\'s it about? A sentence on the problem is plenty — we can shape the title and details together from there. (If you\'d rather I just file things directly, say "just do things directly from now on" and I will.)'
8. 'Happy to work on this ticket with you before anything gets filed. What\'s it about? A sentence on the problem is plenty — we can shape the title and details together from there. (If you\'d rather I just file things directly, say "just do things directly from now on" and I will.)'
9. 'Happy to work on this ticket with you before anything gets filed. What\'s it about? A sentence on the problem is plenty — we can shape the title and details together from there. (If you\'d rather I just file things directly, say "just do things directly from now on" and I will.)'
10. 'Happy to work on this ticket with you before anything gets filed. What\'s it about? A sentence on the problem is plenty — we can shape the title and details together from there. (If you\'d rather I just file things directly, say "just do things directly from now on" and I will.)'

## the same topic, about-form (slot-fill reads it today)

Message: `draft an issue about the login page failing to load on Safari`

| sample | reached create handler | action | router args | context title | slot-fill | model |
|---|---|---|---|---|---|---|
| 1 | yes | create_ticket | `null` | `None` | `{"title": "the login page failing to load on Safari"}` | claude-sonnet-4-6 |
| 2 | yes | create_ticket | `null` | `None` | `{"title": "the login page failing to load on Safari"}` |  |
| 3 | yes | create_ticket | `null` | `None` | `{"title": "the login page failing to load on Safari"}` |  |

Replies, whole:

1. 'Happy to shape this with you before anything gets filed. Here\'s a draft to start from:\n\n**Title**: the login page failing to load on Safari\n\nWhat should the body say — the problem, steps to reproduce, impact? Tell me what to add or change. If this draft works as-is, say "file it as is" and I\'ll create it right now. (If you\'d rather I just file things directly, say "just do things directly from now on" and I will.)'
2. 'Happy to shape this with you before anything gets filed. Here\'s a draft to start from:\n\n**Title**: the login page failing to load on Safari\n\nWhat should the body say — the problem, steps to reproduce, impact? Tell me what to add or change. If this draft works as-is, say "file it as is" and I\'ll create it right now. (If you\'d rather I just file things directly, say "just do things directly from now on" and I will.)'
3. 'Happy to shape this with you before anything gets filed. Here\'s a draft to start from:\n\n**Title**: the login page failing to load on Safari\n\nWhat should the body say — the problem, steps to reproduce, impact? Tell me what to add or change. If this draft works as-is, say "file it as is" and I\'ll create it right now. (If you\'d rather I just file things directly, say "just do things directly from now on" and I will.)'

## no topic at all

Message: `draft an issue`

| sample | reached create handler | action | router args | context title | slot-fill | model |
|---|---|---|---|---|---|---|
| 1 | yes | create_ticket | `null` | `None` | `{}` | claude-sonnet-4-6 |
| 2 | yes | create_ticket | `null` | `None` | `{}` |  |
| 3 | yes | create_ticket | `null` | `None` | `{}` |  |
| 4 | yes | create_ticket | `null` | `None` | `{}` |  |
| 5 | yes | create_ticket | `null` | `None` | `{}` |  |

Replies, whole:

1. 'Happy to work on this ticket with you before anything gets filed. What\'s it about? A sentence on the problem is plenty — we can shape the title and details together from there. (If you\'d rather I just file things directly, say "just do things directly from now on" and I will.)'
2. 'Happy to work on this ticket with you before anything gets filed. What\'s it about? A sentence on the problem is plenty — we can shape the title and details together from there. (If you\'d rather I just file things directly, say "just do things directly from now on" and I will.)'
3. 'Happy to work on this ticket with you before anything gets filed. What\'s it about? A sentence on the problem is plenty — we can shape the title and details together from there. (If you\'d rather I just file things directly, say "just do things directly from now on" and I will.)'
4. 'Happy to work on this ticket with you before anything gets filed. What\'s it about? A sentence on the problem is plenty — we can shape the title and details together from there. (If you\'d rather I just file things directly, say "just do things directly from now on" and I will.)'
5. 'Happy to work on this ticket with you before anything gets filed. What\'s it about? A sentence on the problem is plenty — we can shape the title and details together from there. (If you\'d rather I just file things directly, say "just do things directly from now on" and I will.)'

## no topic, help form

Message: `help me write a ticket`

| sample | reached create handler | action | router args | context title | slot-fill | model |
|---|---|---|---|---|---|---|
| 1 | NO (category GUIDANCE, action provide_guidance) | | | | | claude-sonnet-4-6 |
| 2 | NO (category GUIDANCE, action provide_guidance) | | | | | claude-sonnet-4-6 |
| 3 | NO (category GUIDANCE, action provide_guidance) | | | | | claude-sonnet-4-6 |
| 4 | NO (category GUIDANCE, action provide_guidance) | | | | | claude-sonnet-4-6 |
| 5 | NO (category GUIDANCE, action provide_guidance) | | | | | claude-sonnet-4-6 |

Replies, whole:

1. "What's the issue you want to capture?"
2. "What's the ticket about?"
3. "What's the issue you want to capture? Give me a quick description — what's broken or needed, and which repo it should go into — and I'll draft it up for you."
4. "What's the issue you want to capture? Give me a quick description — what it is, what's broken or needed — and I'll shape it into a solid ticket."
5. "What's the ticket about?"

## another colon topic

Message: `draft a ticket: export button does nothing`

| sample | reached create handler | action | router args | context title | slot-fill | model |
|---|---|---|---|---|---|---|
| 1 | yes | create_ticket | `null` | `None` | `{}` | claude-sonnet-4-6 |
| 2 | yes | create_ticket | `null` | `None` | `{}` |  |
| 3 | yes | create_ticket | `null` | `None` | `{}` |  |
| 4 | yes | create_ticket | `null` | `None` | `{}` |  |
| 5 | yes | create_ticket | `null` | `None` | `{}` |  |

Replies, whole:

1. 'Happy to work on this ticket with you before anything gets filed. What\'s it about? A sentence on the problem is plenty — we can shape the title and details together from there. (If you\'d rather I just file things directly, say "just do things directly from now on" and I will.)'
2. 'Happy to work on this ticket with you before anything gets filed. What\'s it about? A sentence on the problem is plenty — we can shape the title and details together from there. (If you\'d rather I just file things directly, say "just do things directly from now on" and I will.)'
3. 'Happy to work on this ticket with you before anything gets filed. What\'s it about? A sentence on the problem is plenty — we can shape the title and details together from there. (If you\'d rather I just file things directly, say "just do things directly from now on" and I will.)'
4. 'Happy to work on this ticket with you before anything gets filed. What\'s it about? A sentence on the problem is plenty — we can shape the title and details together from there. (If you\'d rather I just file things directly, say "just do things directly from now on" and I will.)'
5. 'Happy to work on this ticket with you before anything gets filed. What\'s it about? A sentence on the problem is plenty — we can shape the title and details together from there. (If you\'d rather I just file things directly, say "just do things directly from now on" and I will.)'

