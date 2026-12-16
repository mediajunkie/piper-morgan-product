# Issue 2683: third wording, pass 2 (x6 on the corpus rows that differed in pass 1)

Base A (`piper_md`). Main sha256 `d4f08cdc…54cbe`, candidate `f5f4c5ef…9aedf`. Model `claude-sonnet-4-6`, synchronous, main and candidate interleaved. Bar (Arch, set before the run): a row fails if the candidate is 2 or more below main, or gives an unregistered action 2 or more times of 6.

| phrase | expected | main | candidate | main actions | candidate actions | verdict |
|---|---|---|---|---|---|---|
| show my open issues | list_issues_query | 6 of 6 | 0 of 6 | list_issues [visible] x6 | list_github_issues [unregistered] x6 | FAILS |
| add label bug to issue owner/repo#107 | update_issue | 0 of 6 | 6 of 6 | add_label [unregistered] x6 | update_issue [visible] x6 | passes |

Verdict: NO-GO. "show my open issues" fails both tests of the bar.
