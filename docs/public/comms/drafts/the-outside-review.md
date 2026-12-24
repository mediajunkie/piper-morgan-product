---
image: ''
alt: ''
caption: ''
---

# Second Opinions

*December 4–17, 2026*

Through contacts of one of this project's closest advisors, I was introduced to someone doing impressive work running and testing local models. We met recently to compare out bespoke approaches to deploying multiple agents and the experience was eye-opening. There were many parallels and similarities, some striking, between our approaches and also some wide divergence as well. 

It gave me lots of ideas. We also agreed to each point our own research agents at each other's code repositories. My sense was that it's a good way to analyze anyone else' project and learn what you can adopt from it to approve your own. (My agents frequently evaluate a new capability or concept to advise me on whether to adopt it, adapt it, or ignore it as no improvement over my current operating model.)

# Someone else's eyes

My new acquaintance went me one better and sent over a thorough report, including suggestions about some potential vulnerabilities in my setup.

On December 8, I took a look a this outside reviewer's audit of the code. I passed it along to my chief of staff agent (Exec) to have the team to read it and propose improvements. I emphasized that I only wanted proposals at this point, no actual changes.

By that afternoon I authorized the team to tackle one batch of issues from the report, the security or privacy risks classified as "Major" that the team concurred with. (Note, these were vulnerabilities were primarily in the agentic development process and infrastructure vs. the Piper Morgan software itself.) [Comms: please fact-check that claim and rephrase if needed.]

# Subplot: the imaginary quota

Around this same time Exec made a passing reference to the a procedural budget: the lead developer was being parsimonious with their quota that only allowed two promotions to beta (that is, new builds pushed to beta) in a day. 

The problem for me is that I never made this rule. It was derived or surmised from some other criteria likely trying to minimize API credit expenses (I'm actually not sure). 

I loosened this rule and also made it clear I had never knowingly authorized it. I wrote to Exec "There is no real quota on promotions. That is a hallucinated rule." 

# Fixing the holes

By 3:15 the team had fixed the most serious finding, tested it, and pushed it. By 5:12 four of the Major findings were cleared. landed by 17:12. I had a moment of indulging my own feelings with these mechanical minions, telling Exec "I am so proud of this team" (proud of myself, I guess?) and I called the review "a strong independent validation" because honestly I still sometimes wonder how robust this stuff is, and I'm finding out it's proving pretty solid when subjected to independent scrutiny.

Along the way, I was finally clarifying some ambiguities in Piper's document model:

* An upload gets indexed. 
* Documents relate by associations, not in buckets or via single ownership
* Some documents belong to no project.

I worked with the principal product manager agent (PPM) to coordinate that discussion and to organize the roadmap epics. We agreed Sprint 4 would focus on trust first (the user's ability to see and change what Piper may do for them) and that we can target the Documents epic for sprint 5. I wrote for the logs "The doc work is important but complex and not as fundamental."

# Prep for another set of eyes

As Piper Morgan gets closer to first a public beta and eventually a production release, the commitments made to users must really hold water. Not only does this mean the product needs to be secure and keep data private and so on, but it also needs to say so clearly so that users understand what they are really agreeing to if they are to put their own sensitive content into the software.

Because of this, the team has been clearly defining terms of service, which the Piper Morgan website had lacked until recently. (It's also because providers such as Google will display scary warning messages when connecting to products that haven't submitted their terms of service for review.)

The team target having the terms ready for a legal review by December 17. That is an arbitrary date that I let stand to spur things along, but the truth is that I do not have a lawyer lined up to review the terms yet. (Any volunteers?).

An agent told me that terms as written about deleting conversations were not yet true (until the delete button could actually be clicked on beta), so we pulled that line and published the draft terms December 11.

Deleting was still only partially working when tested. The "ask first" part is operational for six out of six cases (conversations, keys, to-dos, list items, repository links, reminders), but asking to delete a conversation does not yet work. A weird bug with deleting to-do items also cropped up:

* If the user writes "delete to-do 1," Piper confirms this and then deletes it
* If the user writes "delete todo 1," then Piper removes a different (incorrect) items *without* asking first

Weird! But the problem got fixed (at least for numbered to-do items) 


- Filed within minutes. The rule: a numbered delete always asks first.
- Dec 14: reproduced, fixed and on beta by morning. Eight test turns, and no to-do was removed without a yes to its own question.
- The bug had been on beta all through the week the last Ship covered, so "every delete asks first" came out of that newsletter.
- Dec 15: your call, fix it quietly with no notice to beta users, since it was such an edge case.

# Beat 7: What outside readers are for (your call on the throughline)

- A promise is only as wide as what someone has actually read on the real page.
- An outside reader doesn't have to find the bug. A sentence written for a reviewer, or a lawyer, sends you back to check it.

---

*Next on Building Piper Morgan: [TEASE: next non-Ship post. On the calendar today that is Wed 12-30 "Tested on the Boss" (your title, 12-21).]*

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
