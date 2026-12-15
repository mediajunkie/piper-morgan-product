# Issue 2683: wording screen, pass 2 (the two corpus rows that moved, 6 samples each)

Arch's bar, set before the run (mail 01M9X5QY560Y3PY145PQJ9TTZT): a row fails if the
candidate's expected-entry count is 2 or more below main's in this run, or if it gives an
unregistered action 2 or more times of 6. Either row failing is NO-GO for this wording.

Served: claude-sonnet-4-6, synchronous, main and candidate alternating, base A. 24 planned,
23 sent: the sender's cap ($0.25) refused the last call before sending it, a candidate
sample of the second row, counted below as an error.

| phrase | expected | main | candidate | verdict | main outcomes | candidate outcomes |
|---|---|---|---|---|---|---|
| show my open issues | action:list_issues_query | 5 of 6 | 0 of 6 | **FAIL** (5 lower; unregistered 6 of 6) | list_issues [visible] x5, list_open_issues [unregistered] x1 | list_open_issues [unregistered] x6 |
| what is my default repo? | action:get_default_repo | 0 of 6 | 5 of 6 | pass (higher) | get_identity [visible] x6 | get_default_repo [visible] x5, not sent x1 |

**Result: NO-GO for this wording.** The candidate removes the made-up name on the todos row
(pass 1: 3 of 6 to 6 of 6) and creates one on the open-issues row.
