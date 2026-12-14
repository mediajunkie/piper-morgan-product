# What changed in Piper: first entry (scaffold)

**Status:** scaffold for xian's words ("AI prompts human"). Comms built it; it isn't prose to publish. Issue: https://github.com/mediajunkie/piper-morgan-product/issues/2439 (owner:ppm, Production, plan section Dist).
**Covers:** what a signed-in beta user can see or feel, from the private beta's opening (10-31) to the date xian writes it.
**Not yet decided:** where it lives and how users reach it (Web with CXO), and whether the first entry goes to current beta users before the public beta (xian).

## How this was built

- **Source:** Weekly Ships 067 to 072 as published, plus the unpublished 073 outline. A Sonnet subagent extracted the rows. Comms spot-checked three quotes against the files (071 "GitHub stays connected past 8 hours", 072 "draft an issue: login page fails on Safari", 068 "Settings shows the email"), and all three matched.
- **Gap against 2439's acceptance:** each line must trace to an issue and the beta build that served it. Ships 067 to 072 cite no issue numbers. So every row below carries its Ship as its source, and the issue and build are still owed (see "Before it publishes").
- **Left out:**
  - Internal, agent and CI work.
  - Self-host changes (a different reader; they'd go in their own section if xian wants one).
  - Anything a Ship calls built but not served.
  - Account deletion and export (2158, 2159: not served).
  - The phone sign-in page (2590 is still open).
- **Copy holds (2439 acceptance):** no data-ownership claim (PDR-102), and no backup or data-safety claim (2157 open). Nothing below makes either claim.

## Approved (xian, 12-13): nine lines

xian approved these nine for the first entry, to go to current beta users first. The issue and beta build for each are on the issue: https://github.com/mediajunkie/piper-morgan-product/issues/2439#issuecomment-7678794162

1. "What changed?" answers truthfully, in your time zone.
2. Ordinary words no longer trip a refusal.
3. Errors and refusals are in plain language.
4. Act on the list Piper just showed you.
5. Piper shows the exact GitHub change before writing it; a no changes nothing.
6. Upload a Word file and have Piper read it.
7. GitHub through Piper's own App, and it stays connected.
8. Every delete asks first. **State (12-14 09:30):** 2675 is closed. Its fix is served on beta `f0563860c5`: in Web's eight served turns, no to-do was removed without a yes to its own question (CXO 01M9TQY0B9, HOST 01M9TRMF9Q). What served reads now cover: to-do deletes by number in chat (2675) and the conversation delete dialog (2622, 2674). Not read served: the clear-reminders delete and the "delete all" batch (HOST: source read only). So the line as approved, "every delete", claims more than has been read. Either word it to what is served (for example "Deleting a to-do or a conversation asks you first"), or Web runs one served turn each on a reminder clear and a delete-all first. Wording is xian's. Don't claim that no account lost a to-do; nobody can read production (HOST). **Open decision for xian (PPM 01M9TFPQ4E, to Exec; on his card):** "say it" or "fix quietly". If "say it", CXO's paragraph is 01M9TJECGD (undated, "could", a different to-do from the one meant). Issue 2677 (open) covers three reply-wording gaps; it touches no delete.
9. A daily spending limit on your own key. **Hold:** served on an Anthropic key only, and 2547 is open. It goes in after the OpenAI turn reads the limit message, or worded to what's served.

Dropped: the 067 pre-beta row, sign in with any case ("usually"), the password rule, the persona edit. The rows below are the full candidate list, kept for reference.

## Suggested shape

A short lead line, then four groups of one-line, plain-language entries, newest first within each group. No dates on individual lines unless xian wants them; the entry's own date covers it.

### 1. Piper tells you what it actually knows

- When a read from GitHub, your calendar or your documents fails, Piper says it couldn't check, instead of reporting an empty day. *(067; this landed on alpha just before the beta opened, so xian decides whether it counts)*
- "What changed?" answers truthfully, in your own time zone, and says what a "nothing new" is based on. *(068)*
- Repository questions get real answers. Piper asks which repository when you have several, and calls a past-due milestone overdue. *(069)*
- Status replies read like answers. Errors and refusals are in plain language, and you get a clean page instead of raw JSON. *(071)*
- Ordinary words like "Home page", "private repo" or "explicit" no longer trip a refusal. *(071, 0 of 6 ordinary requests declined on beta)*

### 2. Doing things in chat

- Act on the list Piper just showed you ("complete the second one", "delete the first two"). Piper asks when it isn't sure which. *(069)*
- Change or forget a preference Piper learned. It asks before forgetting. *(069)*
- Make a project and add tasks to it, and tasks go to the project you name. *(071, 072)*
- Rename a GitHub issue from chat and see the new title read back. Start a draft issue with its topic in the same sentence. *(068, 072)*
- Before Piper writes to GitHub, it shows the repository and the exact change. If you say no, nothing changes. *(072)*
- Upload a Word file and have Piper read it. Piper says when it covered only part of a file. *(072)*
- Edit your Piper persona. *(072)*

### 3. Connections

- Connect GitHub through Piper's own published App and choose which repositories Piper can see. The connection now stays up past 8 hours. *(069, 071, 072)*
- The GitHub card says "Connected as {login}". A dead connection tells you to reconnect, and you can repair it from Settings. *(067, 068)*
- Disconnecting GitHub also revokes Piper's access at GitHub. *(068)*
- The Claude connector works on the first try after a restart. *(071)*

### 4. Your account and settings

- Settings is reorganized, Integrations is easier to find, and Settings shows your email. *(068, 069)*
- Sign in with your email in any case, usually. *(069; xian decides whether "usually" belongs in a user note)*
- The password rule is length only: 15 characters up to 72 bytes. *(071)*
- Set a daily spending limit on your own key, and get a clear message when you reach it. *(073 outline, 2547)*
- Piper runs only on your own key. *(073 outline, 2519)*
- Every delete asks first: conversations, keys, to-dos, list items, repository links and reminders. *(Terms, website 5e5422a; served 6 of 6 kinds on beta on 12-12 by Web)*

## Needs a served read before it can go in

These rows come from Ships that frame them as untested by xian, or from the unpublished 073 outline:
- Ship 070: the plain-language Integrations page; a plain answer about an ungranted repository; the Claude connector limited to the repositories you installed it on; the disconnect notes on what stays valid at GitHub or Notion; and the "Disconnect All" closing note.
- 073 outline: long files read in pieces with a coverage line, and "Still working" after 8 seconds; linking and unlinking a repository in chat; a partial to-do match asking before it writes; the visible grants page; and the admin-only pages hidden for non-admins (that last one is admin-facing and probably stays out).

## Before it publishes (owed, not done)

1. **Issue and build per line** (2439 acceptance). For each kept row, the issue that closed it and the beta build that served it. Lead's promotion build lines are the source. Comms fills this once xian has picked the rows, so no time goes into rows he cuts.
2. **xian:** which rows, the wording, and the 067 call (the alpha-before-beta rows).
3. **Web with CXO:** placement and the reach path, checked in a browser, not with curl.
4. **The upkeep rule:** who adds an entry and when. Likely at each promotion, from Lead's build line.
5. **Comms:** a fact-check of xian's wording against the issue and build, then the served check.
