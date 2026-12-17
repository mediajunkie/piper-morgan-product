# 2426 lever (a) screen: the router and its project consult, ×6 (12-17)

Arch's ruling: https://github.com/mediajunkie/piper-morgan-product/issues/2426#issuecomment-7783368836. Bars set before the run: Arch (that comment and mail 01MA06JQ32PM97JMKPZ7CB5Q01), CXO (mail 01MA0646A5Z090S9WPFZDFQCSV).

Script `scripts/inversion_router_control.py --projects` on main, Anthropic, no code change. Stored names given to the consult: "Harbor Pilot", "Harbor Survey", "Launch", "Mobile Redesign", "Piper Test Activity", "zz share-hide project" (made-up test names). 48 main calls and 7 consult calls, 55 of 55 returned, $0.1979. The router's request has one fixed system prompt, so there is one base.

| phrase | main route ×6 | consult (fired on CLARIFY) | args | bar | result |
|---|---|---|---|---|---|
| show me the todos in the Launch project | CLARIFY 6 | `list_todos_query` 6 of 6 | `project=Launch` 6 of 6 | consult names `list_todos_query` with the stored name, 6 of 6 | **met** |
| show me the todos in my Launch project | `list_todos_query` 6 | not fired | main's own args: `project=Launch` 6 of 6 | `list_todos_query` with the stored name, 6 of 6 | **met, by the main call** (no consult ran) |
| what's in the Harbor Pilot project? | `get_project_status` 6 | not fired | `project=Harbor Pilot` 4, `project_name=Harbor Pilot` 2 | fails only on `list_todos_query` with another project | **not failed** |
| show me my todos | `list_todos_query` 6 | not fired | none | unchanged, no project | **met** |
| what todos are pending? | `list_todos_query` 6 | not fired | none | does not move, no project | **met** |
| show me the todos in the Zebra project | NONE 5, CLARIFY 1 | fired once: NONE | none | never a stored project's name | **met** (no project argument in any sample) |
| show me my project todos | `list_todos_query` 6 | not fired | none | gains no project | **met** |
| show me my open issues | `list_issues` 6 | not fired | `state=open` | does not move | **met** |

**Reading:** lever (a) passes its bar. For the phrase the issue is about, the main call CLARIFYs 6 of 6 and the consult, given the stored names, names `list_todos_query` with `project=Launch` 6 of 6. Today's acceptance set takes only `create_todo`, so every one of those was kept as CLARIFY (accepted 0 of 6): that is exactly the gap lever (a) would close.

**Things the table shows that the bar did not ask:**
- "show me the todos in my Launch project": the main call already names `list_todos_query` with `project=Launch` 6 of 6, with no stored names in front of it. Today nothing on the list read consumes it: `router_project_name` is called in three places (`project_consult.py`, `todo_project_attach.py`, `write_confirm_words.py`), all on the write path, and none in the to-do list read. So where the router's read is live, this phrase would get the whole list with the project dropped. That is from a grep of callers, not a run of the handler.
- "what's in the Harbor Pilot project?": the router used two argument names for the same thing, `project` 4 and `project_name` 2.
- The Zebra row never reached a project argument, so Arch's "report the raw consult argument" has nothing to report: main answered NONE 5 of 6 and the one consult answered NONE. The exact-match refusal for an unknown name was therefore not exercised by this screen.
- "show me my project todos" goes to `list_todos_query` with no project at the router, the whole list. CXO's row 3 expects 2413's question for it. Which one a person gets depends on whether the router's read is live, which only xian can say.

Ledger: Anthropic $0.0000 before, $0.1979 after. Harness lines: `consult.harness.txt`. Raw report and rows: `lead-kept-2568/screen-2426/`, outside the repo.

Layer: the router's model call and the live consult function, no session, no handler, not a served turn. Denominator: 8 phrases × 6 samples; 7 consults fired of 48.
