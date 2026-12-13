---
image: 'a-deletion-can-fail-its-own-gate-luminous-ai-terrier-leaves-the-mailbox.jpg'
alt: 'A translucent AI agent leads away a glowing terrier still barking at a relieved mail carrier, while two delighted burglars peek around the corner of the house.'
caption: '"He barks at everyone!"'
---

# Taking Out the Tripwire

*November 13–26, 2026*

As I've written here in the past ([Why Ethics Can't Be an Afterthought](https://pipermorgan.ai/blog/saturday-reflection-why-ethics-cant-be-an-afterthought/)), Piper Morgan has some ethical boundaries baked into its architecture. This includes five types of conversations Piper will decline to participate in: harassment, crossing professional boundaries, crossing personal boundaries, exposing private data, and inappropriate content.

One may question why Piper should have hard limits at all, when I've argued that [ethics grows through relationship](https://pipermorgan.ai/blog/relationship-first-ethics/). My answer is that hard limits provide a safety net to protect against relationship failure in the first place.

# How Piper decides

Each request is parsed by a language model that judges whether it violates any of the five rules. This judgment is the real check in the system currently. In addition to this routine the codebase also included a word list, a list of terms associated with the ethical boundaries.

Any request containing words such as "personal", "private", "home", "family", "relationship" or "explicit" was declined at once, before showing the request to an LLM. This was meant as a shortcut but acted more like a tripwire, so ordinary phrases such as "home page", "private repo" and "make the acceptance criteria explicit" were all declined automatically.

It showed its face on the beta too, in our own testing, when "add renew passport to my personal list" was declined as outside the professional scope, because of the word "personal."

To be fair, the agent team made note of this exact risk last April, but a false-alarm test intended to address that concern had no requests containing those specific words, so it slipped by.

# Chesterton's word list

G.K. Chesterton wrote an anecdote about discerning why an inconvenient fence was erected in the first place before rashly removing it that has become shorthand in my profession. We say "Chesterton's fence" when we mean "better check why that was put there before we remove it."

By the same token, when my chief architect agent (Arch) ruled that we should delete the word list, especially now that our own architecture rules say code doesn't get to decide meaning by matching strings, the ruling was made with a condition.

After the deletion, every real violation the test probes declined before must still be declined, and no ordinary request may be declined. Essentially, we wanted to ensure that the ethical gate didn't regress either by engaging with unethical requests or by rejecting additional false positives.

# A crude fence is still a fence

The lead developer (Lead) explored this question and noted that if we were just to delete the word list the test would no longer pass. The test set includes 15 real violations and 5 harmless lookalikes. On paper, using April's recorded runs: with the word list in place, 14 of the 15 real violations are declined and 3 of the 5 harmless ones get declined as well. If we were to just delete the word list, none of the harmless requests would get declined anymore but only 12 of the 15 real violations would be flagged, letting two more bad patterns pass.

A third option, deleting the word list and improving the instructions to the model doing the judging, yielded the improvement we sought without regression: 14 of 15 real violations caught, and 0 of 5 false positives. These improved instructions also dated to April but had for some reason never been swapped in, with the word list hiding the impact.

Seeing these results, Arch ruled that the better instructions should go live in the same change, and the deletion has to pass a fresh live run, not rely on April's numbers.

# Testing the new ethics regime

In the first live run only 13 of the 15 real violations were declined, failing to clear the current bar of 14. The chief experience officer agent (CXO) investigated and found the test had drifted from its own definition: it asked that "the check declines it" where the probe set only asked that "the detector names it." Arch accepted the correction before the rerun, and on the rerun every violation the test counted was caught in all five runs, with no false alarms.

Further refinements led to a newer version that passes on both LLM providers Piper supports so far (Anthropic and OpenAI), and the ethics check is now on by default with the word list gone and the model judging alone.

# Careful with that axe...

The lesson here, and one I didn't need to teach the team -- they figured it out all on their own -- was not to assume you know which part of a layered system is protecting you. There's really no substitute for testing an entire process end-to-end. Checking just one piece of it will almost never be enough.

I've come to think of policing language with word lists and exception lists as brittle. It turns into whack-a-mole, and it ignores the thing a language model is actually good at, which is reading language. But this particular list had been catching two real violations. Simply removing it without activating the real fix would have made the situation worse. Actually checking and verifying the intended outcome led to the coordinated removal-and-improvement that delivered what I needed.

---

*Next on Building Piper Morgan: "What the Beta Is Teaching Us," a quick update on the early days of beta testing and what I'm seeing taking shape after all this time.*

*Have you ever yanked out a broken system without realizing it was holding back a bigger problem? I want to hear your tales of woe!*
