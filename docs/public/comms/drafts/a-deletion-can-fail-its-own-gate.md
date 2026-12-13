---
image: ''
alt: ''
caption: ''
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



- Arch ruled: delete the word list. Our own architecture rules say code doesn't get to decide meaning by matching strings
- But the ruling wasn't blind. It came with a condition: after the deletion, every real violation the test probes declined before must still be declined, and no ordinary request may be declined
- So this is not "the architect forgot to ask why the fence was there". The fence check was written into the ruling. What nobody knew yet was the answer

# Beat 4: The answer: the brittle part was holding something up (Nov 13, 13:29)

- Lead sized the deletion against that condition and found it "fails its own gate as a deletion alone"
- The numbers, from the test set (15 real violations, 5 harmless lookalikes):
  - as things stood: 14 of 15 violations declined, but 3 of 5 harmless requests wrongly declined too
  - delete the word list alone: 12 of 15 violations declined, 0 harmless ones declined. Fewer false alarms, and two real violations now get through
  - delete it and switch the model to its better instructions: 14 of 15, and 0 of 5
- Why: the model behind the word list was still running its original instructions. A better-calibrated version had been written and tested in April, and never switched on. The word list had been quietly covering for that gap
- Arch's follow-up ruling: the better instructions go live in the same change, and the deletion has to pass a fresh live run, not April's numbers

# Beat 5 (optional): The other layer looked like it worked and didn't

- Same day, Arch corrected an earlier claim of his own: a decline he had credited to a second check on Piper's replies had come from the reply model itself. That reply-side check reads a field that doesn't exist, so it never acts
- It is still parked that way on purpose until it can be fixed without false substitutions (see notes)
- The point it makes: in a layered safety system, credit and blame land on the wrong layers. The crude layer took blame and was doing real work. A layer that seemed to be catching things was catching nothing

# Beat 6: Proving it, not assuming it (Nov 20 to 26)

- First live run: 13 of 15 declined, bar 14. Failed, by one
- CXO found the bar for that probe had drifted ("the detector names it" instead of "the check declines it"). Arch fixed the bar before the rerun and kept the morning's fail on the record
- Rerun: every real violation declined, 5 runs out of 5, no false alarms
- Nov 26: a newer version passed on both providers (Anthropic and OpenAI). The word list is gone, the model decides alone, and the ethics check is now on by default, with your yes on Nov 13

# Beat 7: What was really at risk

- Not "remember to check before you delete". The team did check
- The risk was believing you knew which part of a layered system was protecting you. The part everyone called brittle was catching two real violations. The part that seemed solid was off. And the real fix had been sitting unused since April
- A possible close: you can't safely remove a layer until you can say what each layer catches on its own. Only testing the whole result tells you

---

*Next on Building Piper Morgan: [TEASE: next non-Ship post. On the calendar that is Thu 12-17 "What the Beta Is Teaching Us" (you've said this title is good). Confirm it's final before this goes to Docs.]*

*[Reader question, yours to write. A start: "In your own systems, which safeguard would you be least sure is the one actually doing the catching?"]*

<br>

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
