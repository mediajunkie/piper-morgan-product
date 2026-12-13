---
image: 'a-deletion-can-fail-its-own-gate-luminous-ai-terrier-leaves-the-mailbox.jpg'
alt: 'A translucent AI agent leads away a glowing terrier still barking at a relieved mail carrier, while two delighted burglars peek around the corner of the house.'
caption: '"He barks at everyone!"'
---

# Taking Out the Tripwire

*November 13–26, 2026*

As I've written here in the past ([Why Ethics Can't Be an Afterthought](https://pipermorgan.ai/blog/saturday-reflection-why-ethics-cant-be-an-afterthought/)), Piper Morgan has some ethical boundaries baked into its architecture. This includes five types of conversations Piper will decline to participate in: harassment, crossing professional boundaries, crossing personal boundaries, exposing private data, and inappropriate content.

One may question why Piper should have hard limits at all, when I've argued that [ethics grows through relationship]
(https://pipermorgan.ai/blog/relationship-first-ethics/) and my answer is that hard limits provide a safety net to protect against relationship failure in the first place.

# How Piper decides

Each request is parsed by a language model that judges whether it violates any of the five rules. This judgment is the real check in the system currently. In addition to this routine the codebase also included a word list, a list of terms associated with the ethical boundaries. 

Any request containing words such as "personal", "private", "home", "family", "relationship" or "explicit" were getting declined at once, before showing the request to an LLM. This was meant as a shortcut but acted more like a tripwire, causing ordinary language such as "home page", "private repo" and "make the acceptance criteria explicit" all declined automatically. 

The issue showed its face in beta testing, when "add renew passport to my personal list" was declined as outside the professional scope, because of the word "personal."

To be fair, the agent team made note of this exact risk last April, but a false-alarm test intended to address that concern included had no requests containing those specific words, so it slipped by.

# Chesterton's word list

G.K. Chesterton wrote an anecdote about discerning why an inconvenient fence was erected in the first place before rashly removing it that has become as shorthand in my profession. We say "Chesterton's fence" when we mean "better check why that was put there before we remove it."

By the same token, when my chief architect agent (Arch) rules that we should delete the word list, especially now that our own architecture rules say code doesn't get to decide meaning by matching strings, the ruling was made with a condition. 

After the deletion, we needed to verify real violations declined in test probes before must still be declined after removing the word list, and no ordinary requests may be declined. Essentially, we wanted to ensure that the ethical gate didn't regress either by engaging with unethical requests or by rejecting additional false positives.

# A crude fence is still a fence

The lead developer (Lead) explored this question and noted that if we were just to delete the word list the test would no longer pass. The test set includes 15 real violations and 5 harmless lookalikes. With the word list in place, the 14 of the real violations are declined and 3 of the 5 harmless ones get declined as well. If we were to just delete the word list, none of the harmless requests would get declined anymore but only 12 of the 15 real violations would be flagged, letting two more bad patterns pass.

A third option, deleting the word list and improving the instructions to the model doing the judging yielded the improvement we sought without regression: 14 of 15 real violations caught, and 0 of 5 false positives. These improved instructions also dated to April but had for some reason never been swapped in with the word list hiding the impact.

Seeing these results, Arch rules that the better instructions should go live in the same change, and the deletion has to pass a fresh live run, not rely on April's numbers. 

# Testing the new ethics regime

In the first live run only 13 of the 15 real violations were declined, failing to clear the current bar of 14. The chief experience officer agent (CXO) investigated and found drift in the wording ("the detector names it" instead of "the check declines it"). Arch made the recommended fix and on a rerun of the test, every real violation declined in five consecutive runs, with no false alarms.

Further refinements led to a newer version that passes on both LLM providers Piper supports so far (Anthropic and OpenAI), and the ethics check is now on by default with the word list gone and the model judging alone. 

# Careful with that axe...

The lesson here, and one I didn't need to teach the team - they figured it out all on their own - was not to assume you know which part of a layered system is protecting you. There's really no substitute for testing an entire process end-to-end. Checking just one piece of it will almost never be enough.

I called that word list brittle, but it had been catching two real violations. Simply removing it without activating the real fix would have made the situation worse. Actually checking and verifying the intended outcome led to the coordinated removal-and-improvement that delivered what I needed. 

---

*Next on Building Piper Morgan, "What the Beta Is Teaching Us," a quick update on the early days of beta testing and what I'm seeing taking shape after all this time.*

*Have you ever yanked out a broken system without realizing it was holding back a bigger problem? I want to hear you tales of woe!*

=====  REFERENCE NOTES BELOW. For writing only. Delete everything from this line down before publishing.  =====

## About this outline (rewritten 12-10 at your ask)

- Explainer shape, per your five points. Your points 1, 2, 3 and 5 hold. Two corrections:
  - Point 3/4 ("Arch ruled on a deletion without considering the consequences"): not quite. Arch's 13:21 ruling carried the test as a condition. Lead's catch was running that test against the code before building, and finding it failed. So the Chesterton's Fence angle works, but as "the fence check was there, and its answer surprised everyone", not "someone skipped it".
  - Point 5 ("replace it with a better solution first"): the better solution already existed. The calibrated model instructions were written and tested in April and never made the default. So the real fix was a switch, not a build.
- Throughline candidates, pick one or say what's off:
  - (a) In layered safety, you don't know which layer is doing the work until you take one away on paper and measure.
  - (b) The part you call brittle may be propping up the part you trust.
  - (c) The fix that had been sitting unused since April (a wiring story, like "The Trust Gate That Wasn't").
- Title: FINAL "Taking Out the Tripwire" (xian 12-10: the 12-10 footer teases it, and the calendar row carries it). "Chesterton's Word List" is a section heading (beat 3, where the fence check sits).
- Slot: Sat 2026-12-12, insight. Dateline Nov 13 to 26. Shorten to Nov 13 if you drop beat 6.

## Sources by beat

"Nov DD lNN" is a line of docs/omnibus-logs/2026-11-DD-omnibus-log.md. "dl NNNN" is a line of decisions.log. Read again 12-10.

- Beat 1: the five categories, `services/ethics/semantic_boundary_detector.py` l15-16 (harassment, professional, personal, data_privacy, inappropriate_content). Your line: "Relationship-First Ethics" ("Hard limits protect against relationship failure."), https://pipermorgan.ai/blog/relationship-first-ethics/. Also https://pipermorgan.ai/blog/saturday-reflection-why-ethics-cant-be-an-afterthought. Both return 200 (12-10).
- Beat 2: dl 3380 (the word list and the three ordinary examples). Passport decline: issue 2364, Lead's comment 11-22 10:17 PT (one run, the seat test account). April caveat: DECISIONS.md l43 (2026-04-22, #992 Phase D: 61-query false-positive scan, 0 triggers, "corpus does not contain the known-risk substrings (uncomfortable/family/personal/private)").
- Beat 3: dl 3380 (ruling and gate, citing ADR-080).
- Beat 4: Lead's 11-13 log (`dev/2026/11/13/2026-11-13-0508-lead-code-log.md`) l114-116: "fails its own gate as a deletion alone"; today 14 of 15 and 3 of 5; deleted on v0.1 12 of 15 and 0 of 5; on v0.2 14 of 15 and 0 of 5. Those are from a code read plus the April live runs, not a fresh run. dl 3384 (v0.2 live in the same unit; "The deletion does not land on the April record alone").
- Beat 5: dl 3381 (Arch's correction: the decline was the reply model's own), dl 3380 point 2 (the reply-side tier reads `is_violation`, which the decision object lacks). Still true on main 12-10: `services/ethics/output_filter_rules.py` `apply_boundary_rules` reads `is_violation`, and `BoundaryDecision` has `violation_detected`. Commit e42b460310 pins "today's held state" on purpose.
- Beat 6: Lead's 11-20 log l105-113 (first run). dl 3569 (CXO's correction before the rerun), dl 3572 and `dev/2026/11/20/2364-rerun/verdict.md` (5 runs each arm). dl 3699, 3700 (v0.3 PASS on both providers). dl 3394 (your "Yes, ethics in beta for self-hosted!", Nov 13 17:56). Issue 2364 closed 11-26 (closing comment: all five boxes; step 1 on beta).

## Already told elsewhere

- Earlier notes said Ship #069 "Off-Limits by Default" covered this. Checked 12-10: it didn't. Its published text doesn't mention the ethics check. Nothing to avoid repeating.
- "The Trust Gate That Wasn't" (a gate wired to the wrong thing) is a cousin. Link it if you lean on throughline (c).

## Careful with these (accuracy)

- Beat 4's numbers come from Lead's code read plus April's recorded runs, before any fresh run. Say "on paper" or "by the April numbers" if you use them.
- Beat 5 is live today: the reply-side check still doesn't act, on purpose. If you include it, say it's parked deliberately, and don't say it's fixed. Ask Lead for a status line before publishing if you keep it.
- Not goalpost-moving (beat 6): the bar was fixed before the rerun, the fail stayed on the record, and the fix came from the probe set's own definition.
- Your role: you were part of the April default-off decision (DECISIONS.md l37) and said yes to on-by-default Nov 13. Lead and Arch found and ruled it, and CXO caught the drifted bar. Don't write yourself as the one who caught it.
- "Relationship-First Ethics" names an outside person. Link the post, but don't repeat the name here.
- No issue numbers, ADR numbers or prompt version numbers in prose ("its better instructions", "our architecture rules").
- Avoid "load-bearing" (a crutch word in public prose).
