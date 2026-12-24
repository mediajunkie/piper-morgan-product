---
image: 'docs/public/comms/drafts/the-outside-review-ai-dolphin-dental-checkup.jpg'
alt: 'A dentist examines a translucent, dolphin-like Piper''s teeth while an AI agent dutifully takes notes.'
caption: '"Pretty good for a first set of teeth!"'
---

# Second Opinions

*December 4–17, 2026*

Through contacts of one of this project's closest advisors, I was introduced to someone doing impressive work running and testing local models. We met recently to compare our bespoke approaches to deploying multiple agents and the experience was eye-opening. There were many parallels and similarities, some striking, between our approaches and also some wide divergence as well.

It gave me lots of ideas. We also agreed to each point our own research agents at each other's code repositories. My sense was that it's a good way to analyze anyone else's project and learn what you can adopt from it to improve your own. (My agents frequently evaluate a new capability or concept to advise me on whether to adopt it, adapt it, or ignore it as no improvement over my current operating model.)

# Someone else's eyes

My new acquaintance went me one better and sent over a thorough report, including suggestions about some potential vulnerabilities in my setup.

On December 8, I took a look at this outside reviewer's audit of the code. I passed it along to my chief of staff agent (Exec) to have the team read it and propose improvements. I emphasized that I only wanted proposals at this point, no actual changes.

By that afternoon I authorized the team to tackle one batch of issues from the report, the findings classified as "Major" that the team concurred with. (Note, most of these were about how the code is organized, built and checked, not holes in the software. The most serious one, though, was a security hole in Piper Morgan itself, and it was fixed that same afternoon.)

# Subplot: the imaginary quota

Around this same time Exec made a passing reference to a procedural budget: the lead developer was being parsimonious with their quota that only allowed one promotion to beta (that is, a new build pushed to beta) a day.

The problem for me is that I never made this rule. It turned out Exec had added it to a slowdown meant to stretch the team's weekly usage allowance until it reset that Thursday.

I dropped this rule and also made it clear I had never knowingly authorized it. I wrote to Exec "There is no real quota on promotions. That is a hallucinated rule."

# Fixing the holes

By 3:15 the team had fixed the most serious finding, tested it, and pushed it. By 5:12 fixes for four more of the Major findings had landed. The next evening I had a moment of indulging my own feelings with these mechanical minions, telling Exec "I am so proud of this team" (proud of myself, I guess?) and I called the review "a strong independent validation" because honestly I still sometimes wonder how robust this stuff is, and I'm finding out it's proving pretty solid when subjected to independent scrutiny.

Along the way, I was finally clarifying some ambiguities in Piper's document model:

* An upload gets indexed.
* Documents relate by associations, not in buckets or via single ownership.
* Some documents belong to no project.

I worked with the principal product manager agent (PPM) to coordinate that discussion and to organize the roadmap epics. We agreed sprint 4 would focus on trust first (the user's ability to see and change what Piper may do for them) and that we can target the Documents epic for sprint 5. I wrote for the logs "The doc work is important but complex and not as fundamental."

# Prep for another set of eyes

As Piper Morgan gets closer to first a public beta and eventually a production release, the commitments made to users must really hold water. Not only does this mean the product needs to be secure and keep data private and so on, but it also needs to say so clearly so that users understand what they are really agreeing to if they are to put their own sensitive content into the software.

Because of this, the team has been clearly defining terms of service, which the Piper Morgan website had lacked until recently. (It's also because Google shows a scary warning when connecting a product it hasn't verified, and its verification asks for the product's published policies.)

The team targeted having the terms ready for a legal review by December 17. That is an arbitrary date that I let stand to spur things along, but the truth is that I do not have a lawyer lined up to review the terms yet. (Any volunteers?)

An agent told me that the line in the terms about deleting conversations wasn't true yet (the delete button couldn't actually be clicked on beta), so we held that line until it could, and it went up the evening of December 11.

# Fixing more holes

Deleting was still only partially working when tested. The "ask first" part is operational for six out of six cases (conversations, keys, to-dos, list items, repository links, reminders), but asking Piper in chat to delete a conversation did nothing, and the reply pointed to the wrong places. Now Piper says it can't do that from chat and points you to the × beside the conversation in the list. A weird bug with deleting to-do items also cropped up:

* If the user writes "delete to-do 1," Piper confirms this and then deletes it
* If the user writes "delete todo 1," then Piper removes a different (incorrect) item *without* asking first

Weird! But the problem got fixed (at least for numbered to-do items).


# Ready for my closeup

As this all gets more and more real, the opportunity for (or even the prospect of) outside scrutiny really sharpens the mind. The security- and process-review our new contact provided gave the whole setup a valuable shakedown, and the prep for a legal review of the terms of service drove some really careful investigation into how to make sure Piper actually does what's promised with the user's own work.

The incoming beta testers will, I hope, help us dial it all in.

---

*Next on Building Piper Morgan: "Tested on the Boss," in which a whole day of testing turns out to have run on the one setup no tester has: mine.*

*When's the last time you asked for a pair of eyes from outside your team to review your own setup?*

