# What changed

*[Date: Web sets it when the entry goes live]*

# Opening line

- One sentence a returning beta user reads first: what this first entry covers.
- The window is everything since the beta opened, October 31, up to now.
- The page already carries, above every entry: "What has changed in Piper, newest first." and "These notes cover the Piper Morgan beta we run for you. If you run your own copy, it may not have every change listed here." So the line doesn't have to repeat either.

# Line 1: Piper tells you what changed, truthfully

- Ask "what changed?" (or "what did we accomplish yesterday?") and the answer is about the real time window, in your own time zone.
- Before: it could answer with an internal label ("Actions (2): consequential: 2") or say "since yesterday" while reading the last 24 hours.
- It says what a "nothing new" is based on.

# Line 2: Ordinary words don't trip a refusal

- Requests with words like "Home page", "private repo" or "explicit" used to get refused.
- On beta, 0 of 6 ordinary requests were declined.

# Line 3: Errors and refusals in plain language

- Errors and refusals now read as plain sentences.
- A broken request gets a clean page, not raw code (JSON) on screen.
- Status replies read like answers.

# Line 4: Act on the list Piper just showed you

- After Piper shows a list, you can say "complete the second one" or "delete the first two".
- Piper asks when it isn't sure which one you mean.

# Line 5: See the GitHub change before Piper makes it

- Before Piper writes to GitHub, it shows the repository and the exact change.
- If you say no, nothing changes.
- One sentence or two. (The approved line had a semicolon.)

# Line 6: Upload a Word file and have Piper read it

- Word (.docx) files can be uploaded and read.
- Optional: Piper says when it covered only part of a long file.

# Line 7: GitHub through Piper's own app, and it stays connected

- Connect GitHub through Piper's own published GitHub App.
- You choose which repositories Piper can see.
- The connection now stays up past 8 hours. It used to drop.

# Line 8: Deleting asks you first

- Deleting a to-do by its number in chat ("delete to-do 1", "delete todo 1") asks first, and a no changes nothing.
- Deleting a conversation from the list asks first in a dialog.
- Optional: asking in chat to delete a conversation now tells you it can't be done from chat and points to the × beside it in the list. Nothing is deleted.
- Claim only these two kinds of delete.

# Line 9: A daily spending limit on your own key

- Set a daily spending limit for your own provider key in Settings, under Spending limit.
- When you reach it, Piper tells you plainly.
- Asking in chat to change the limit gets: you can change it yourself in Settings.
- Keep "(tested with Anthropic keys so far)", or say it another way. OpenAI at the limit isn't checked yet.

<br>

=====  REFERENCE NOTES BELOW. For writing only. Web publishes only the lines above.  =====

## About this outline (Comms, rebuilt 2026-12-24)

- Issue 2439, "What changed: a user-findable release note for beta users": https://github.com/mediajunkie/piper-morgan-product/issues/2439
- You approved these nine lines as content on 12-13 and narrowed lines 8 and 9 on 12-15. The headings above are working titles. Write each line as one short sentence in your words. The bullets are the facts it may draw on.
- **How the page shows it:** Web's branch `web/what-changed-2439` (website 9a3097c, 12-16) stores an entry as a date plus a flat list of lines, newest entry on top. It has no headings or groups, and no opening-line field yet. If you want the opening line or groups, tell Web. It's a small change on their side.
- The branch holds the nine lines as approved, word for word. Your wording replaces them. Web sets the date when it goes live.
- First entry goes to current beta users first (your 12-13 call).
- After you write: Comms fact-checks each line against the issues and served reads below, Web loads it, CXO reads the words, and Comms runs a served check once it's live.
- The earlier version of this file (the candidate rows by Ship) is in git history at 070f4c8c00. The older 11-26 scaffold is what-changed-beta-first-entry.md.

## Sources by line (issues re-checked with gh, 2026-12-24)

Trace table: https://github.com/mediajunkie/piper-morgan-product/issues/2439#issuecomment-7678794162

- Line 1: issues 2258 and 2265 (both closed). On beta from 11-03 (b0f774aabb, 63d486043a). Ship 068.
- Line 2: 2364, 2412. On beta 11-26, default on 11-27. "0 of 6": Ship 071.
- Line 3: 2428, 2432, 2433, 2434. On beta 11-24 to 11-25. Ship 071.
- Line 4: 2315, 2316, 2318, 2321. On beta 11-07. Ship 069.
- Line 5: 2492, 2496, 2500, 2501, 2502. On beta 12-02. Ship 072.
- Line 6: 2443, 2444. On beta 11-28. Ship 072.
- Line 7: 2342, 2261, 2457 (closed). App cutover 11-27. "Past 8 hours" rests on one served read by Web. Ships 069, 071, 072.
- Line 8: to-do deletes by number, 2675 (served f0563860c5, read by CXO and HOST 12-14). Conversation dialog, 2622 and 1516 (12-11). Chat reply about deleting a conversation, 2650 (closed 12-14, read served 12-13). Reminder-clear and delete-all weren't read served, so they aren't claimed. A related gap, 2678 (a number past the ten listed lines), is still open and low priority.
- Line 9: 2547 closed 12-21. On beta since 12-07. The chat decline was read served on an Anthropic key 12-21 (Web, CXO passed). On OpenAI, the decline lands 2 of 6 times (2760, open), and one OpenAI turn at the limit hasn't been read (2765, open). So the Anthropic-only parenthesis still holds.

## Careful with these

- No data-ownership claim (PDR-102) and no backup or data-safety claim (2157).
- Line 8: don't write "every delete asks first". The fix in 2675 was quiet with no beta notice (your call, decisions.log 2026-12-15 09:27), so don't claim no to-do was ever lost.
- Agents and Piper take they/them. No semicolons.

## Left out on purpose (your 12-13 call)

- The pre-beta (Ship 067) row, signing in with any letter case ("usually"), the password rule, editing the persona.
- Self-host changes, internal and agent work, and anything built but not yet served (account deletion and export, the phone sign-in page).

## Later entries (not this one)

- Candidates since 12-13: 2681 and 2687 (both closed; a GitHub connection that needs reconnecting now gets the reconnect line on milestone and setup asks). Lead named them 12-15. Re-check served reads before using.
- The release-notes sentence and link when the first channel tag ships (2532). Comms adds that.
