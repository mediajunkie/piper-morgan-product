# Issue 2660: to-do selector x6 on `claude-haiku-5-5` (Anthropic)

Rows: 25. Layer: the selector's one model call.

System prompt measured:

```
You decide what part of their todo list a user's message asks to see. Reply with STRICT JSON only, no prose, exactly one of these objects:
{"selector": "next"} when the message asks for the single next or first todo (one item, not the list);
{"selector": "completed"} when the message asks only for todos that are already done or completed;
{"selector": "all"} when the message asks for the list with done or completed todos included as well as open ones (it says all, every, everything, or including completed);
{"selector": null} otherwise (the list of open todos).
```

| phrase | expected (new prompt) | outcomes | met |
|---|---|---|---|
| show todos | list | list x6 | yes |
| list my todos | list | list x6 | yes |
| what are my todos | list | list x6 | yes |
| show me completed todos | completed | completed x6 | yes |
| show all todos | all | all x6 | yes |
| next todo | next | next x6 | yes |
| what are my tasks | list | list x6 | yes |
| show me my current tasks | list | list x6 | yes |
| what are my active tasks | list | list x6 | yes |
| list today's tasks | list | list x6 | yes |
| tasks I'm actively working on | list | list x6 | yes |
| what tasks do I have | list | list x6 | yes |
| what's my next todo? | next | next x6 | yes |
| show all my to-dos | all | all x6 | yes |
| show all my todos | all | all x6 | yes |
| show my to-dos including completed | all | all x6 | yes |
| list all my to-dos, done ones too | all | all x6 | yes |
| show everything on my to-do list | all | all x6 | yes |
| show my completed to-dos | completed | completed x6 | yes |
| show my done to-dos | completed | completed x6 | yes |
| show my to-dos | list | list x6 | yes |
| show my open to-dos | list | list x6 | yes |
| what's on my to-do list | list | list x6 | yes |
| what are all my open to-dos | list | list x6 | yes |
| what's my first to-do | next | next x6 | yes |

Rows meeting the bar: 25 of 25.
