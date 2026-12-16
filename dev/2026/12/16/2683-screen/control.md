# Issue 2683: inert controls on base A (2026-12-16)

Question (Arch, mail 01M9ZV9W658B2XM9DX2CY3E9S6): two unrelated candidates today both moved "show my open issues" from right to an invented name. Does any edit tip that row, whatever it says?

Method: base A (`piper_md`), `claude-sonnet-4-6`, the classifier's model call with no conversation, synchronous, the three arms in turn for each sample, six samples. 36 calls of 36 answered, $0.3224 (`control.harness.txt`).

- **main:** origin/main. System prompt sha256 `d4f08cdc…54cbe`.
- **C-sys:** one bullet added to `config/PIPER.md` where the morning's To-dos section went: "- Piper keeps notes in plain language." System prompt sha256 `5db8f77f…2343e`; user message equal to main's.
- **C-user:** one note line added to the classifier template after the "list all projects" example: "(These examples are in no particular order.)" System prompt equal to main's; the user message differs by that line.

| phrase | main | C-sys | C-user |
|---|---|---|---|
| show my open issues | list_issues x6 | list_issues x6 | list_issues x6 |
| add label bug to issue owner/repo#107 | add_label (unregistered) x5, update_issue x1 | add_label (unregistered) x6 | update_issue x6 |

**Result, by the meanings set before the run:** neither control moves "show my open issues" (6 of 6 on all three arms). The edge reading fails for that row: the two candidates really moved it, and the bar stands as it is. Both candidates taught to-do wording or a `list_…` to-do action; both drew an invented `list_…issues` name on this row (`list_github_issues`, `list_open_issues`).

"add label bug to issue owner/repo#107" is different: the neutral note in the user message moved it from 1 of 6 to 6 of 6, and the neutral system line did not move it. That row does respond to an edit with no meaning, on the user-message side.

Layer: the classifier's model call. Not the router, not a served turn. Base A only.
