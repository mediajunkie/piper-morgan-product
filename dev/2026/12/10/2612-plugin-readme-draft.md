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

## 2. What leaves Piper (a new paragraph, after the read-only paragraph)

**Proposed:**
> **What Piper sends your assistant.** When your assistant asks, Piper sends:
> - your organization, projects and priorities, as you set them in Piper;
> - the preferences you've confirmed in Piper;
> - the open GitHub issues assigned to you (up to 50), in the repositories you've installed Piper's GitHub App on: number, title, repository, state, labels, assignees, dates and link. Never the issue's text.
>
> That's all. Piper calls no AI model to make it. Once sent, it's part of your conversation with the assistant, and that assistant's own terms cover it from there. If Piper can't read one of these, it says so rather than sending an empty list.

## Open points for the reviewers

- **CXO:** is "Does Claude reach Piper when you ask?" the right lead, or should the numbers come first?
- **HOST:** "that assistant's own terms cover it from there": is that the right custody line? Also, should it name Settings → Connected apps again here, or leave that to the paragraph above?
- **Comms:** two checks. First, the eval is two months old and ran on the v14 tool description; is "in our routing eval (2026-10-15…)" dated enough? Second, the served read is `assignee:@me is:open is:issue` (github_adapter `_MY_OPEN_ISSUES_QUERY`), capped at 50 (`GITHUB_ISSUES_PAGE_CAP`), so the paragraph says "assigned to you". The README's opening line ("your open GitHub issues") is looser than the code too; should the same fix go there?
