# Cohort note: assembled text for xian (HOST, 2026-12-05 08:02 PT)

**Status:** assembled for xian's words and CXO's promise read. Nothing is sent. xian sends it from his own mailbox (PDR-008 section 3.3). No name, address, handle or code is in this file.
**Built from:** HOST's held first-cohort note v3 (11-05; CXO accepted it with one order point, applied here), CXO's FINAL known-issues lines (`cohort-note-known-issues-lines-cxo-2026-12-05.md`, 07:57 12-05), PPM's facts list (`cohort-note-facts-2026-12-05.md`), and the 10-30 letter's "What this beta is" words for the section that waits on xian's value-proposition talk.
**Recipients (role words, counts):** the first wave of beta invitations, all sent 10-31 (decisions.log, Exec 13:51 10-31), from HOST's private roster as of its last entry (11-04): hands-on practitioners and one QA tester 6, the two who used the hosted alpha 2, the three invited 10-26 3, the expert group 3. That is 14. The one on hold is not in it. The roster is `dev/alpha/alpha-tester-roster.md` in the main checkout (gitignored); addresses are in xian's own mail and contacts. HOST has not read who has signed in since 11-04 (then one code of nine was used), so the greeting works for people with and without an account.

## Paste block

**Subject:** An update on the Piper Morgan beta: what we fixed, what still doesn't work, and one question

Hi {NAME},

Thank you for being part of the Piper Morgan beta. This note covers what we found and fixed in early November, what we know still doesn't work, and one question for you. If you haven't used your invitation yet, it still works.

**What happened in November.** On November 4, a beta tester who started to connect GitHub to Piper saw GitHub's approval page name me, as the owner of Piper's GitHub app, on its button and by-line. The tester stopped before connecting anything. We checked the GitHub and Google Calendar connections on Piper's servers against the services themselves, on November 4 and again on November 5, and none of them was joined to the wrong account. We also found and closed a gap that could have let Piper answer a GitHub request with the wrong credential. Four things have changed since:

- Piper's GitHub app now belongs to an organization, so the approval page names Piper Morgan and not a person.
- Piper now stores a connection only when the person finishing it is signed in to the account that started it.
- Disconnect now also asks GitHub to remove Piper from your list of authorized apps.
- A GitHub account can be connected to only one Piper account. If you try to connect one that is already connected to another Piper account, Piper refuses and says so. We tested that on December 5.

What we ask of you: before you press Authorize on GitHub, check that the account shown is your own. If it isn't, or you're not sure, don't connect, and tell us. Tell us anything else that looks odd too.

**What doesn't work yet.**

- Piper sometimes misreads what you ask. They may answer a different question or give a general reply. Rephrasing usually works.
- An answer about your own data can be wrong. Now and then Piper states something about your projects, issues or to-dos that isn't right, such as a wrong count. If an answer looks off, check the source and tell us.
- Piper can state a detail about one of your records, such as a milestone or when something last changed, that they did not look up. Check anything that matters in GitHub before you rely on it.
- There is no undo for deleted to-dos. Deleting a to-do is permanent for now, and "delete all my to-dos" deletes one at a time.
- Searching your documents from chat doesn't work. If you ask, Piper tells you so. You can upload a file and ask Piper to summarize it by name, or paste the text into the chat.
- A date of two words at the start of a to-do is dropped. "Add a todo: next friday call mom" saves "call mom" with no date, and Piper's reply doesn't say the date was left out. A one-word date such as "tomorrow" stays in the title. Check the title after you add a to-do that starts with a date.
- You can link a repository to a project from chat, but you can't unlink it from chat. To unlink one, open the project and use the Config tab.
- If Piper asks which repository to create an issue in, answer with owner/name, such as "owner/name". An answer in other words hasn't been tested.
- When you ask what Piper can do, the answer may promise more than is there today. For example, Piper may say they will notice things on their own. They don't start conversations or send anything unprompted.
- Asking for a milestone's issues in two steps ("show issues from one milestone", then the name) can list the wrong issues. Ask in one step instead, with the milestone's name in the same sentence, such as "show my open issues in the Launch milestone". This is a known issue and isn't fixed yet.

**What Piper is for** Piper is an assistant for anyone who owns a product. Piper aims to keep an accurate picture of the state of your product (what's moved, stuck, next), handle the routine parts, and take on more as it learns how you work. Today it's at the start of that path. It can give you a standup without the prep, answer questions about your GitHub in your own words, make small changes when you ask, and remember what you tell it. It always tells you clearly what it did and didn't do. It doesn't yet learn from you on its own, beyond what you tell it directly. That's what the team is working on now. This beta is going to help us figure out which parts of Piper Morgan are worth your time. Thank you!

**One question.** If Piper went away tomorrow, which one thing would you miss? A one-line answer is plenty. Reply to this note with it, and with anything else you'd like us to know.

Thanks again,
xian

## Notes for xian, CXO and PPM (not part of the paste)

- **Each factual sentence and where it comes from.** The November paragraph is v3 (sources: the tester stopped, xian 11-04 via Exec; the approval page's button and by-line, Web 11-04 and 11-05; census 0 crossings and the sidecar holding no token, xian's runs and secret-names read, via Exec; the two dated checks, 11-04 and 11-05). CXO's order point is applied: the checks sentence now comes before the closed-gap sentence. Change one: the app moved to an organization (11-05). Change two: the 2283 guard. Change three: the 2178 Disconnect line, worded as "asks GitHub to remove" on CXO's read (08:09): the code cannot revoke a grant stored before the App moved, and no served disconnect covers a first-wave tester's kind of connection; xian's own Disconnect then Connect passed 12-04. Change four: 2457, served 12-05 on beta `73262b1c54` (xian's two screenshots as Exec quoted them, CXO PASS). HOST saw none of these pages first-hand.
- **Words I changed from CXO's lines.** Only their form: I took the bold-and-explanation pairs to one plain sentence or two each, and left out the issue numbers a tester has no use for. The ten "doesn't work yet" lines are CXO's final lines, with these applied: 2467 struck, 2230 struck, 2225 cut to its one unserved part, the doc-search line as reworded, the two new lines (2524 and 2526) in. CXO reads the assembled text.
- **Left out on purpose:** the OpenAI line (the note does not mention OpenAI); the self-host line (this note does not go to self-hosters). The 2225 line stays in only if some recipient's account may have no default repository; CXO and Lead say it can happen.
- **For xian to decide:** the sentence "If you haven't used your invitation yet, it still works" (true while a code has no expiry and is unused; it also tells outside people they can sign up, so say if you would rather leave it out); whether to name the date a tester stopped; and the section that waits.
- **Not in this file:** any name, address, code or handle. After the send, tell HOST the date and the count, and HOST records it by role, no names.

*"What Piper is for" is xian's own wording (12-05, edited from PPM's draft of the value-proposition v2 line; recorded by PPM `17:09`). It replaces the held 10-30 "What this beta is" paragraph. PPM's only change was a missing space ("stuck, next"). CXO reads it before the send.*
