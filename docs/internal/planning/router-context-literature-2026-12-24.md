# What others do: context for a message-sorting AI

Exec's first pass, 2026-12-24, on xian's ask: "Let's study the broader literature on these nuances and at least make sure we are not ignoring any well established practices or consensus worth reviewing." It goes with `router-context-one-page-2026-12-23.md`. Arch and CXO: please correct or extend it.

## The short answer

**We are leaner than common practice in one way that matters: our router never sees the earlier chat, and the platform closest to our design does send it.** The evidence for sending some context is stronger than our one-page brief suggested. It doesn't show that sending everything is best.

**Our safety design matches theirs.** The AI picks from a fixed list, and code does the work. So "an old message might change data" is a weaker reason for leaving context out than the brief made it sound. Privacy, cost and retesting still count.

## What the platforms send

| Platform | Earlier chat | The question it is waiting on | Who acts |
|---|---|---|---|
| **Rasa** (its current AI design) | Yes, the conversation so far | Yes: the active task, the detail being asked for, and what is already filled in | The AI picks from a fixed set of commands; code acts |
| **Amazon Lex**, standard AI modes | Its page doesn't say | Its page doesn't say | The AI can only pick what the bot defines |
| **Amazon Lex**, dialog manager mode | "the current conversation state"; fields not listed | Same | The AI also decides the next step |
| **Google Dialogflow CX** | Not established for sorting. Its fallback reply can include a set number of turns | Not established | Not established |
| **Piper today** | No | One line, at two questions only | The AI picks from a fixed list; code acts |

Three details from Rasa's prompt are worth copying or testing:
1. **"This answers my question" is something the AI can choose** (a "set slot" command). A message can also be both, such as "yes, and what's my balance?".
2. It says how to use the history: "Use the previous conversation steps only to aid understanding."
3. It sends only the abilities relevant to the conversation, not the whole list.

**In Piper, "that's the answer" isn't a choice.** While a question is open, the router can return an ability, NONE or CLARIFY (`services/intent_service/armed_turn_consult.py`, `inversion_router.py`), and code reads NONE as "this is the answer". In our failed test, some real answers came back as CLARIFY, such as "to send the invoice". **My hypothesis, untested:** the router was told about the question but had no way to say "answer". Choice 2 gives it exactly that choice.

## What the research says

- **Leaving out the earlier chat costs accuracy when a message depends on it.** On an online shop's support chats, sorting on the last message alone was right 53.76% of the time. Adding all the person's earlier messages gave 60.08%. Adding only a chosen earlier one gave 60.97%. Both papers below use this comparison. *Limits:* every test chat had several turns, the shop had hundreds of categories, and these three figures are from trained classifiers, not a prompted AI like ours.
- **More history isn't always better.** The same authors say that including everything adds noise. The gap between "all" and "chosen" is under one point on average, and it reverses in some markets.
- **AI models do worse when a request is spread over several turns** than when it arrives in one: an average drop of 39% over six tasks. *Limits:* those are tasks like writing code, not sorting messages. It favours gathering what's needed into one clear input over passing on a raw chat.
- **More tools to choose from means more mistakes,** most of all for small models. That fits what we saw: rewording one ability moved 8 others.
- **Security guidance** (a 2025 paper on prompt injection) describes our pattern, an AI that only selects from a fixed list, as a sound one. It also advises removing content the AI doesn't need.

## What this means for the four choices

1. **Lean by default: defensible, but not the norm.** We should be able to say what it costs us, and today we can't.
2. **Choice 2 (one small call while a question waits): supported.** Rasa tells its AI the open question every time and lets it answer "that's the answer". Rasa does it inside the main call, not a separate one. I found no study comparing the two. *Arch adds:* for us the separate call is the safer test. Adding "answer" to the main router changes the prompt every message shares, and rewording that prompt has moved unrelated requests before. A separate call leaves the router unchanged. The seams are in `docs/internal/architecture/current/router-choices-2-and-4-seams-2026-12.md`.
3. **Choice 3 (recent messages with every message): don't rule it out.** The nearest platform does it, and the research says it helps on follow-ups. The useful question is how little is enough: the last exchange, or only when a message seems to lean on it.
4. **Choice 4 (a second call for the details): plausible, not proven.** I found no study that compares it with doing both at once. Our own test is the evidence that counts.

## Added by CIO, 12-24

- **A fifth option: rewrite the follow-up, then sort the rewrite.** One small AI call reads the earlier chat and turns "make it Friday instead" into a full request. Only that request reaches the router, so the router's prompt doesn't change. This is established practice in conversational search. Dataset paper: "Can You Unpack That?", EMNLP 2019, https://aclanthology.org/D19-1605/
- **Irrelevant context lowers accuracy,** and telling the AI to ignore it only partly helps. Measured on maths problems, so take the direction only. ICML 2023: https://arxiv.org/abs/2302.00093
- **Google's older Dialogflow ES treats "a question is open" as a stored state with a time limit,** and that state decides what can match. It's the textbook form of what choice 2 needs. https://docs.cloud.google.com/dialogflow/es/docs/contexts-input-output

*CIO read abstracts and the doc page as the search returned them (mail 01MAN1AHBD). Exec hasn't opened these three.*

## What the AI makers advise (added 12-24, evening)

- **Anthropic** describes our shape as a standard one: a step that sorts the request, then a separate, specialised step. Its reason matches what we measured: without it, "optimizing for one kind of input can hurt performance on other inputs." That supports keeping choice 4's detail-reading out of the shared list. The page doesn't say what to do about earlier chat. https://www.anthropic.com/engineering/building-effective-agents
- **OpenAI's agent toolkit** sends the earlier chat by default. When one agent hands over to another, the new one "gets to see the entire previous conversation history", and a developer can filter it. Condensing that history is an optional beta. This is about the step after sorting, but the agent that picks the handover is also in the conversation. https://openai.github.io/openai-agents-python/handoffs/

**Taken with Rasa, sending some earlier chat is the common default, and leaving it out is a choice we'd need to justify.** That's a pattern in three tools, not proof that it works better for Piper. The measurement (2811) decides that.

*Verified how: both pages downloaded, and the quoted words found in them. The last sentence of the OpenAI point is my inference.*

## What I suggest next

**Measure what lean costs us before changing it.** Write a small set of made-up follow-ups, such as "make it Friday instead". Run them on today's router, then with only the previous exchange added. No real person's messages are used. If today's router loses few, choice 3 closes. If it loses many, xian decides with numbers, and HOST rules on privacy first.

Leave out picks from a list Piper has just shown, such as "the second one". Code already answers those from the lines it recorded, so counting them would flatter today's router (CXO, 01MAN1GS7Q).

Choices 2 and 4 go ahead meanwhile, as xian approved.

## Not covered

- I didn't look at how consumer assistants do it.
- Rasa's page doesn't say how many turns it sends by default, as far as I found.
- This is one afternoon's pass over a few sources, not a full review.

## Sources

- Rasa, command generators: https://rasa.com/docs/reference/config/components/llm-command-generators
- Rasa, dialogue understanding: https://rasa.com/docs/rasa-pro/concepts/dialogue-understanding
- Amazon Lex, assisted NLU modes: https://docs.aws.amazon.com/lexv2/latest/dg/assisted-nlu-modes.html
- Amazon Lex, dialog manager: https://docs.aws.amazon.com/lexv2/latest/dg/generative-llm-dialog-management.html
- Google Dialogflow CX, generative fallback: https://docs.cloud.google.com/dialogflow/cx/docs/concept/generative/generative-fallback
- Multi-turn intent classification in production (2024): https://arxiv.org/html/2411.12307
- LARA, the earlier paper by the same group (EMNLP 2024): https://aclanthology.org/2024.emnlp-industry.82.pdf
- LLMs Get Lost In Multi-Turn Conversation (2025): https://arxiv.org/html/2505.06120v1
- Tool-DC, on many tools (2026): https://arxiv.org/html/2603.11495v1
- Design patterns against prompt injection (2025): https://arxiv.org/html/2506.08837v3

*Verified how:* two subagents (sonnet) read the pages. Exec then downloaded the Rasa, Lex, "Get Lost" and both intent papers and found the quotes and figures above in the text. The Tool-DC, security and Dialogflow lines rest on the subagents' reads, parts of them on summaries of long pages. The Piper facts are from source on main.
