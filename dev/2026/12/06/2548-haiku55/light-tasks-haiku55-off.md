# Issue 2548: light-tier tasks x6 on `claude-haiku-5-5` (Anthropic)

Rows: todo_selection 13, document_mode 8, milestone_resolution 8. Layer: each resolver's one model call.

## todo_selection

| phrase | outcomes |
|---|---|
| show todos | list x6 |
| list my todos | list x6 |
| what are my todos | list x6 |
| show me completed todos | completed x6 |
| show all todos | list x6 |
| next todo | next x6 |
| what are my tasks | list x6 |
| show me my current tasks | list x6 |
| what are my active tasks | list x6 |
| list today's tasks | list x6 |
| tasks I'm actively working on | list x6 |
| what tasks do I have | list x6 |
| what's my next todo? | next x6 |

## document_mode

| phrase | outcomes |
|---|---|
| analyze the file I uploaded | whole x6 |
| how many bags did section 2 collect in harbor-report.pdf? | fact x6 |
| what does harbor-report.pdf say about section 3? | fact x6 |
| Analyze this document | whole x6 |
| Analyze the document called PRD Writing Guidelines | whole x6 |
| how many bags did section 2 collect in harbor-report.txt? | fact x6 |
| what does harbor-report.txt say about pricing tiers? | fact x6 |
| analyze harbor-report.txt | whole x6 |

## milestone_resolution

| phrase | outcomes |
|---|---|
| what's the progress on the MVP milestone? | named_absent x6 |
| how is the Production milestone going | picked:Production x6 |
| status of the Fast Follow milestone | picked:Fast Follow x6 |
| any update on the next milestone | next x6 |
| what's the next milestone? | next x6 |
| when's the milestone deadline | none x5, tie x1 |
| which milestone is due next? | next x6 |
| what milestone is coming up? | next x6 |

