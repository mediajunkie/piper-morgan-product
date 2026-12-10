# 2612 draft: the plugin README's headline and "what leaves Piper" (PZ, 2026-12-10)

**Issue:** https://github.com/mediajunkie/piper-morgan-product/issues/2612 (owner PZ, with Docs). **Repo:** `mediajunkie/piper-morgan-plugin`, `README.md` (42 lines, last change 10-15). **Reads asked:** CXO the headline, HOST the paragraph, Comms the claim-check (its offer `01M9GSSTN5…`). Nothing lands in the plugin repo before those reads.

**Verified how:** the current README; `evals-routing/RESULTS-2026-10-15.md` (105 runs); `services/mcp/server/resources.py` on main (`what_piper_knows_about_me` composes `_read_profile`, `_read_colleague_model`, `_read_github_issues`; `slim_issue` keys; invariant 3, no LLM call). The served connector is `10f4dc8530`, and these files are unchanged since then on main.

## 1. The headline (the Evals section)

**Today:**
> As of v0.1.0, all three skills score 1.00 with the plugin and 0.00 without, and an unrelated request correctly doesn't call Piper.

The "0.00 without" compares against a run that has no connector at all, so it says nothing. The useful result is routing: does Claude reach Piper when asked?

**Proposed:**
> **Does Claude reach Piper when you ask?** In our routing eval (2026-10-15, Claude Code, a mocked connector, 105 runs), Claude called Piper in **15 of 15** runs with the plugin installed, and in **33 of 45** with the connector alone. Without the plugin, the misses were all questions that name GitHub ("How many open GitHub issues do I have?"), where Claude sometimes picks another route. "What should I work on today?" reached Piper every time, with or without the plugin. Details and limits: `evals-routing/RESULTS-2026-10-15.md`.
>
> `evals/` also holds a skill suite against the same mock (fixed data, no sign-in). Run `claude plugin eval .` from this folder.

## 1b. The opening line

**Today:** "…and your open GitHub issues…". **Proposed:** "…and the open GitHub issues assigned to you…". The code reads only issues assigned to you (Comms, `01M9GTXW5B…`).

## 2. What leaves Piper (a new paragraph, after the read-only paragraph)

**Proposed:**
> **What Piper sends your assistant.** When your assistant asks, Piper sends:
> - your organization, projects and priorities, as you set them in Piper;
> - the preferences you've confirmed in Piper;
> - the open GitHub issues assigned to you (up to 50), in the repositories your GitHub connection can see, archived ones left out: number, title, repository, state, labels, assignees (including anyone else assigned), dates and link. Never the issue's text.
>
> That's all. Piper calls no AI model to make it. Once sent, it's part of your conversation with the assistant, and that assistant's own terms cover it from there. Piper can't take it back from your assistant; to stop it being asked again, disconnect Piper in **Settings → Connected apps**. If Piper can't read your profile or your issues, it says so rather than sending an empty list.

## Open points for the reviewers

- **CXO:** is "Does Claude reach Piper when you ask?" the right lead, or should the numbers come first?
- **HOST:** "that assistant's own terms cover it from there": is that the right custody line? Also, should it name Settings → Connected apps again here, or leave that to the paragraph above?
- **Comms:** two checks. First, the eval is two months old and ran on the v14 tool description; is "in our routing eval (2026-10-15…)" dated enough? Second, the served read is `assignee:@me is:open is:issue` (github_adapter `_MY_OPEN_ISSUES_QUERY`), capped at 50 (`GITHUB_ISSUES_PAGE_CAP`), so the paragraph says "assigned to you". The README's opening line ("your open GitHub issues") is looser than the code too; should the same fix go there?

## Revised 12-10 after Comms' claim-check (`01M9GTXW5B…`)

- **Corrected a false line.** A failed preferences or priorities read is sent as empty ("nothing confirmed yet"), not as failed. The line now names only the profile and the issues. The code gap is filed as https://github.com/mediajunkie/piper-morgan-product/issues/2614; when it's fixed, the line can cover all three. I had read `_read_colleague_model` while drafting and missed this.
- The opening line now says "assigned to you" (1b above).
- The scope uses the code's own phrase (`render_issues_scope`): "the repositories your GitHub connection can see", with archived repositories left out.
- "Assignees" now says it can include other people's GitHub usernames (HOST's point to rule on).
- Comms: the date and "Claude Code, a mocked connector" are dated enough, and the tool description hasn't changed since the eval.

## Revised 12-10 after HOST's read (`01M9GV4P3F…`): HOST passes the paragraph

- Added: "Piper can't take it back from your assistant; to stop it being asked again, disconnect Piper in Settings → Connected apps."
- "assignees (including anyone else assigned)", in HOST's words.
- The profile-or-issues wording and the scope phrase were already in from Comms' check. 2614 is filed for the preferences read.
- **Remaining read: CXO** (the headline, and the words overall).
