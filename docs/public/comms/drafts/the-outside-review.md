---
image: ''
alt: ''
caption: ''
---

# Second Opinions

*December 4–17, 2026*

# Beat 1: Someone else's eyes

- Dec 8, morning: an outside reviewer's audit of the code arrives. You ask the team to read it and propose improvements, and to propose only.
- 14:03, one batch from you: go on the most serious finding, fix the Major findings "we concur with".
- In the same batch: "There is no real quota on promotions. That is a hallucinated rule."

# Beat 2: The rule nobody gave

- "One promotion a day" came from Exec's own pace word (Exec, the chief-of-staff agent), not from you. Every agent obeyed it for about a day.
- Exec retracted it to the whole team two minutes after your batch, and owned it.
- Optional: a relayed word can grow a clause the speaker never said, and that's a second outside read finding something.

# Beat 3: Fixed by that afternoon

- The most serious finding was fixed, tested and on beta by about 3:15 that afternoon (go at 14:03, landed 14:44, promoted 15:08 to 15:13).
- Four of the Major findings landed by 17:12.
- Dec 9, evening: "I am so proud of this team." You called the review a strong independent validation.

# Beat 4: Meanwhile, the map (optional B plot)

- Dec 5: you settled the document model. An upload gets indexed. Documents relate by associations, not buckets or single ownership, and some belong to no project.
- Same day: the roadmap epics were ratified, with sprint 4 putting trust first (seeing and changing what Piper may do for you). Documents waited for sprint 5: "The doc work is important but complex and not as fundamental."
- Dec 10: sprint 4's ten decisions were ratified as proposed.

# Beat 5: Writing promises a lawyer will read

- The second outside read: the Terms of Service were made ready for legal review by Thu 12-17.
- Dec 11: the Terms and Privacy pages were to say a deleted conversation is deleted. The website agent held those words until the delete button could actually be clicked on beta, and published them that evening.
- Dec 12: you answered the Terms questions. Testing on beta found every kind of delete asking first, 6 kinds of 6 (conversations, keys, to-dos, list items, repository links, reminders).
- The same day: asking in chat to "delete this conversation" deleted nothing (50 conversations before, 50 after).

# Beat 6: The promise was narrower than the sentence

- Dec 13, 20:37: on beta, "delete to-do 1" asked first, but "delete todo 1" removed a *different* to-do with no question.
- Filed within minutes. The rule: a numbered delete always asks first.
- Dec 14: reproduced, fixed and on beta by morning. Eight test turns, and no to-do was removed without a yes to its own question.
- The bug had been on beta all through the week the last Ship covered, so "every delete asks first" came out of that newsletter.
- Dec 15: your call, fix it quietly with no notice to beta users, since it was such an edge case.

# Beat 7: What outside readers are for (your call on the throughline)

- A promise is only as wide as what someone has actually read on the real page.
- An outside reader doesn't have to find the bug. A sentence written for a reviewer, or a lawyer, sends you back to check it.

---

*Next on Building Piper Morgan: [TEASE: next non-Ship post. On the calendar today that is Wed 12-30 "Measure the Prompt Your Users Get" (working title).]*

*[Reader question, yours to write. A start: "Who reads your product from the outside, and what did the last read send you back to check?"]*

<br>

=====  REFERENCE NOTES BELOW. For writing only. Delete everything from this line down before publishing.  =====

## About this outline (Comms, 2026-12-18)

- Slot: Wed 2026-12-23, building. Window Dec 4 to 17, picking up right after "What the Beta Is Teaching Us" (Nov 17 to Dec 3).
- From the mining pass: `docs/internal/planning/comms/mining-pass-2026-12-04-to-12-17.md` (ledger in the 12-18 Comms log, 14 of 14 days).
- **Scope correction.** The calendar note tied the delete confirmations to the outside review. In the sources they come from the Terms legal-review packet (2063), a separate outside read. So the proposed A plot is two outside reads, both of which sent the team back to what's served. If you'd rather keep it to the audit alone, Beats 5 and 6 can be cut, and Beats 1 to 3 stand on their own.
- **Scope settled 12-19 by your own tease** in "It's Not a Plan If You Don't Read It First": the fellow experimenter's review of the repos (with their own agent) is the main story, and readying the Terms for legal review is the parenthetical. So Beats 1 to 3 lead, and Beats 5 and 6 can run short.
- **Promised in that tease, so readers will expect it:** "a bunch of useful feedback, including some security risks in our process". Any security detail stays general unless the fix is served (the Dec 8 top finding was served at 15:13 that day, the others are "detail withheld" in the mining pass). Check the decisions log the week you write.
- **Title: "Second Opinions"**, your pick 12-18 (via Janus and Exec 01MA51KHWB). The other options were:
  - "Second Opinions"
  - "The Fine Print"
  - "Outside In"

## Sources by beat (re-opened 12-18)

"Dec DD lNNN" is a line of docs/omnibus-logs/2026-12-DD-omnibus-log.md. 14 of 14 quotes and lines below were re-opened today and match.

- Beat 1: the audit read, propose-only, Dec 8 l235 (09:43). The 14:03 batch, Dec 8 l124. "There is no real quota on promotions. That is a hallucinated rule.": Exec's log dev/2026/12/08/2026-12-08-0602-exec-code-log.md l102.
- Beat 2: the clause came from Exec's own pace word 01M99FY4HJ, and was retracted fleet-wide (01M9BTYM96) and owned, per the Exec log l102 and Dec 8 l258 (14:05). "Every seat obeyed it for about a day" is omnibus text, Dec 8 l144.
- Beat 3: landed at 14:44, Dec 8 l268. Promotion 15:08 to 15:13, l269. decisions.log 2026-12-08 15:15 (Lead): "served on beta". Four Majors at 17:12, l283. "I am so proud of this team": Exec's log dev/2026/12/09/2026-12-09-0602-exec-code-log.md l176 and Dec 9 l118 (18:00, Exec's relay).
- Beat 4: decisions.log 2026-12-05 09:45 (PPM recording you: indexed, associations not buckets, some belong to no project). decisions.log 2026-12-05 16:48 (epics ratified; sprint 4 is V1 first; "The doc work is important but complex and not as fundamental"). Dec 10 l117 (09:45, all ten sprint 4 decisions).
- Beat 5: the Terms ready for legal review by Thursday, Ship 073 (published copy l81). Web held the delete words, Dec 11 l281 (17:35), and published them at 19:00, l294 (website c412ced). Your nine answers, Dec 12 l143 (13:31). "Delete this conversation" did nothing (50 before, 50 after), l152. Four more chat turns, nothing deleted, l189. 6 of 6 kinds, l183.
- Beat 6: Web's read at 20:37, Dec 13 l163. Filed 20:44 and PPM's rule, l164. 8 turns with no removal without a yes, Dec 14 l112 (08:57). Closed 09:09, l114. Ancestry across Ship 073's window, l117 (Comms 09:21). Your call: decisions.log 2026-12-15 09:27, which is my paraphrase of your words in session, so quote only if your memory matches.

## Already told elsewhere

- Ship 073 "Doors Open" (12-15) told the review as news: "a review of the project's repos from an outside expert that included a few security holes... addressed all its Major findings within two days". It also carried the to-do delete note ("fixed on 12-14"). This post is the story behind those two lines, not a repeat.
- The 12-17 post ended at Dec 3, and "Stop the Presses!" (12-10) is Nov 4 to 7. No overlap.

## Careful with these (accuracy)

- **The reviewer:** "an outside reviewer" only. No name, no firm, and no words from the report. The report lives in a private repo.
- **The serious finding:** Ship 073 already called it a security hole, now closed. decisions.log 2026-12-08 15:15 describes it, and it is served, so it may be written up. Still, check with HOST (the custody agent) before giving any mechanism. "The most serious finding" is enough.
- **"Ten Majors" vs seven filed** (Dec 8 gap 8). Say "the Major findings" and "four landed by 17:12", not a total.
- **The client company in the repo:** not part of this story. Leave it out.
- **Delete confirmations:** true only as read. HOST limited the public line to numbered to-do deletes on beta (Dec 14 l115). A second gap on the complete verb was found the same morning and filed as 2678, low priority, so don't write "every delete now asks first".
- **Agents are "they".** Gloss each role name at first use (Exec, Lead, PPM, Web, HOST).

## Possible angles

- One image for the whole post: a second opinion, where the value is that someone reads it at all.
- A comic note: the "hallucinated rule" was a human-ish failure, a rumour that grew in the retelling.

## Left out on purpose

- The Dec 4 promotions and the Dec 7 tester updates and waitlist invitations (whether the invitations were sent is unverified).
- The Dec 17 gate miss (2682). It's an insight candidate, not this beat.
- The security items of Dec 9 and Dec 12 (detail withheld).
