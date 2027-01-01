# Guide to using Piper: beta check lists, first edition

Comms, 2026-12-30. These lists are for Web's beta reads (Web 01MB3TS1N1 asked for them before the reads). Plan: `user-guide-plan-2026-12-30.md`.

**How to run them.**
- Use one of the three fixed seat test accounts on beta, at a time beta is quiet.
- For each line, report the exact text Piper or the page showed, quoted, with the date, the version (beta /health) and the account.
- Take a screenshot only where the line says so.
- "Expected" is what Comms thinks the guide will say. It is a guess to be proved or corrected, not a fact.
- A line that comes out different is a finding for the guide, not a failure. The guide says what beta does.

**Order and timing.** These run in sprint 6's first week, after CXO's phone and tablet pass (2591), which comes first. Docs' ask (2897 item 2, the capability list in `docs/README.md`) rides the same session. That is Web's list to read.

## 1. Getting started

| # | Do | Expected (unchecked) | Shot |
|---|---|---|---|
| 1.1 | Open https://beta.pipermorgan.ai signed out | A sign-in page. Invitation only. | no |
| 1.2 | Sign in, land on home | The home page with the chat and the navigation rail | **yes**, the home page |
| 1.3 | Read the rail's labels top to bottom | The area names a new user sees (quote them all) | no |
| 1.4 | Settings → model keys page | Where a user adds their own model key, and which providers it offers | no |
| 1.5 | Settings → spending limit page | The daily cap and its default (expected $10 a day, per the 12-06 decision) | no |
| 1.6 | Type "What can you do?" in chat | Piper's own summary of its abilities (quote it whole) | no |

## 2. To-dos and reminders

| # | Do | Expected (unchecked) | Shot |
|---|---|---|---|
| 2.1 | "Add a to-do to call the printer tomorrow" | It is added, and Piper confirms it with a due date | no |
| 2.2 | "Show my to-dos" | A list that prints each due date (Ship 075) | **yes**, the chat list |
| 2.3 | "Complete the printer to-do" | It is marked done, and the change persists on reload | no |
| 2.4 | "Rename that to-do to …" | Today: asks for an issue number (2911). Later: CXO's "can't rename yet" line once 2911's fix is served. Quote what shows. | no |
| 2.5 | "Add another to-do to that project" (after naming a project) | Today: the words land in the title and the project is missed (2910). Quote it. | no |
| 2.6 | The To-dos page | The list, add and complete. Does it show the project? (2913 says no) | **yes**, the page |
| 2.7 | "Remind me to send the invoice at 3pm" | **Unknown.** The code has reminder handlers. If no reminder is served, the guide leaves reminders out. | no |
| 2.8 | "Clear my reminders" (only if 2.7 worked) | Quote it | no |

## 3. Projects

| # | Do | Expected (unchecked) | Shot |
|---|---|---|---|
| 3.1 | The Projects page | A list of projects and how to add one | **yes** |
| 3.2 | Open one project's page | What a project page shows | no |
| 3.3 | "Create a project called Newsletter" in chat | Created, and it shows on the page | no |
| 3.4 | "Show me the todos in the Newsletter project" | No question about which project (Ship 075) | no |

The example project was "Launch" until 01-01. Exec settled (01MB8T7ZRD) that "launch" is read as a verb, so a to-do for that project is saved outside it (2939). The guide uses a name that is not a verb. Also: "friday, add a to-do to ..." does not work yet (waits for 2797), so no chapter shows a day-first request.

## 4. Documents

| # | Do | Expected (unchecked) | Shot |
|---|---|---|---|
| 4.1 | The Documents page (address /files), empty | Today it offers "Connect Notion" and "I'll remember it". CXO's replacement line, if 2914 has been served: "Upload a document here, then ask me about it in chat, for example to summarize it." Quote what shows. | no |
| 4.2 | Upload a short test document (made up, no real data) | It shows in the list | **yes**, the list with one test file |
| 4.3 | "Summarize <that document>" in chat | A summary | no |
| 4.4 | A question about the document's content | An answer. Quote any "I read only the first part" line. | no |
| 4.5 | Upload a long test document (about 40 pages) and ask a question | The partial-read line. CXO's page line, if served: "about its first four pages, … about the first thirty" (Lead to confirm the numbers) | no |

## 5. GitHub

| # | Do | Expected (unchecked) | Shot |
|---|---|---|---|
| 5.1 | On a seat account with GitHub **not** connected: "Create an issue for the login bug" | A clear "GitHub isn't connected yet" message, quoted | no |
| 5.2 | Settings → GitHub page | How to connect it, and what it asks for | **yes**, with no token or account name visible |
| 5.3 | Connected (only on a seat account already wired to a test repo; skip if there isn't one): "Show my open issues" | A list | no |
| 5.4 | As 5.3: "Create an issue titled Test guide check" | It is created. Quote the reply, and delete the test issue afterwards. | no |

**Six screenshots in all** (1.2, 2.2, 2.6, 3.1, 4.2, 5.2), one or two per chapter, per Docs' and Web's "keep them few".
