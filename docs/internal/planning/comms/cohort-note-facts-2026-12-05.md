# Cohort note: facts list for CXO's known-issues lines (12-05)

**Author:** PPM, 12-05, ahead of xian's lift word so CXO isn't waiting on it. **Kind:** facts, not wording. CXO writes the lines a tester reads. xian reviews them (his 10-19 rule: "list both. if we fix then we can delist").
**Starting point:** the 10-19 list (`design-partner-known-issues-and-calendar-lines-2026-10-19.md`, section 1) and the lift memo's "Known issues" section (`invite-lift-memo-2026-12-04.md`).
**At send time:** PPM re-reads every issue below and strikes any line whose issue has closed *and* whose fix is served (the 10-19 criterion 6; a closed issue with an unserved fix keeps its line).

## A. The 10-19 lines, re-checked (`gh issue view`, read in the 12-05 06:33 START fire)

| 10-19 line | Issue | State 12-05 | PPM's read |
|---|---|---|---|
| Piper sometimes misreads what you ask | 2195 | open | **Keep.** |
| An answer about your own data can be wrong | 2042 | open (class tracker) | **Keep.** Last served instance 11-08. |
| No undo for deleted to-dos; "delete all" goes one at a time | 2019 closed (the one-at-a-time cap); 2021 open (soft delete and undo) | **Keep.** Both halves are still true: the cap is the shipped behaviour, and there's no undo. |
| Searching your documents from chat doesn't work yet | 2226 | open; gated behind 2465's fix | **Keep, reworded.** On beta, chat now says it can't search documents yet, and names Notion as the only search source (2517, served 12-04). Notion isn't offered on beta. *Corrected `13:03` (CXO 01M9403941, Arch 01M93ZWNWT; Web's served read on `310178415b`):* the workaround is **summarize by name**, not ask. Chat has no path to a document question yet (https://github.com/mediajunkie/piper-morgan-product/issues/2541), so "ask about it by name" over-promised. |
| Answering "which repository?" adds the answer to the draft | 2225 | closed | **Strike** (*corrected `06:52`*). Served on 0.9.0.0 `5f0112c00c` on 10-31: PA's quotes, CXO PASS (issue comment 11-01). CXO's 10-31 note: strike except one sentence, because the re-ask on a reply that isn't `owner/name` wasn't served (it needs an account with no default repo). |
| Can't change your default repository from chat | 2230 | closed | **Strike** (*corrected `06:52`*). Served on the promoted build `3297ea797b` on 11-02: PA, "Done — your default repo is now **dinp-machine/piper-test-activity**…" (the issue's status banner). Asking to set it right after a draft is armed gets an honest decline, by design. |
| "What can you do?" may promise more than is there | 2236 | open | **Keep.** Arch's 10-30 correction stands: nothing starts a turn, and a new account gets no pushed insight. |
| Milestone issues asked in two steps can be wrong | 2184 | open | **Keep.** Arch's 11-01 shape (op-local resolution) isn't built. |
| Piper can state a record detail it didn't look up | 2042 class | open | **Keep**, or merge with the 2042 line above (CXO's call). |

## B. New since 10-19 (from the lift memo, each re-read 12-05)

1. **Two-word dates in a to-do are lost** (2524, open). `add a todo: tomorrow call mom` keeps "tomorrow" in the title (served on `58cc5e7f9d`, CXO passed). `next friday call mom` stores `call mom` and the reply says nothing. CXO recorded this as a defect, not a design (01M91WYXFD). The real fix is sprint 4 goal 1.
2. **OpenAI (2507 to 2510, open).** At least three accounts hold an OpenAI key. Whether their chats run on OpenAI isn't read (Arch's wording; nothing more about who). On OpenAI, three router-hidden replies miss and give a wrong reply. Any write they'd trigger asks first (2506's fix), so nothing changes without the person's yes. The invitation names Anthropic only. **PPM's read:** a line only if the note mentions OpenAI at all; otherwise the invitation's Anthropic-only wording carries it.
3. **Project status with no repository** (2467). *Updated `07:24`: closed and served on `73262b1c54`, CXO PASS. **Strike.*** A project with no repository gets a GitHub refusal first and an offer to connect GitHub, which wouldn't help. **Strike at send** if Web's served read and CXO's pass land first; otherwise keep.
5. *Struck `19:04`: 2526 is closed and served (unlink works from chat, CXO PASS).* ~~**Unlinking a repository from chat doesn't work** (2526, open;~~ added by PPM `07:24`). Since 2467 (closed 12-05, served) the status reply invites a link, which writes at once. CXO's interim line, revised `07:25` (01M93CWP0C) after Web found the Unlink button on the project page's Config tab (served on `73262b1c54`): "You can link a repository to a project from chat, but you can't unlink it from chat. To unlink one, open the project and use the Config tab." Not verified: that "Config" is the tab's label on a tester's screen (Web read `?tab=settings`). Strike it when the flip serves the link-then-unlink round trip.
4. **macOS self-hosting isn't claimed.** The self-host guide ran clean on Linux (sprint 3 item 4b, 12-04). Only for testers who self-host.

## C. Not known issues (don't list)

- The invite-hold P0s (2261, 2342, 2282): closed and served.
- 2513 (a dropped confirm can't end in a false claim): closed and served; its bracketed variant passed the five-try check on `58cc5e7f9d`.
- 2457 (a second account can't take a GitHub login): its served refusal is the lift's last condition, so it's served before any invitation goes out.

## D. Beside the list (from the value-proposition read)

- "What Piper is for": one line, from xian's value-proposition talk (sprint 4 goal 4). Until he's had that talk, the invitation letter's own words stand.
- One question for the cohort: which one thing they'd miss if it went away.

Verified how: each issue's state by `gh issue view`, run 12-05 at the 06:33 START fire, 18 issues. The served claims (2524, 2513, 2517) are from those issues' served rows and the lift memo, which name Web's reads and CXO's passes; not re-served today. *Corrected `06:52`:* the first version called 2225's and 2230's served state unverified. I had read only their state, not their bodies. Both were served (2225 on 10-31, 2230 on 11-02), read from each issue's served comment or status banner.
