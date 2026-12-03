---
image: ''
alt: ''
caption: ''
---

# A Deletion Can Fail Its Own Gate

*November 13–26, 2026*

# Beat 1: The principle up front

- Removing something weak can make you less safe, if what's behind it is weaker than you think
- A deletion has to pass the same test as the code it replaces

# Beat 2: The ethics check declines ordinary requests (Nov 13, early afternoon)

- Arch's code reads found the ethics check's shortcut declined requests on a word match ("home page", "private repo", "make the AC explicit")
- Arch ruled to delete the shortcut, on one condition: the test probes still decline every real violation they declined before
- Lead found the check was off by default from an April decision you were part of, so turning it on became "recommends, xian decides"

# Beat 3: The deletion fails its own gate (Nov 13, 13:29 to 13:37)

- Lead sized the deletion and found it "fails its own gate as a deletion alone"
- Why: the smarter detector behind the shortcut was still on its older prompt. Without the shortcut, two real violation probes would pass
- Arch's ruling: the better prompt goes live in the same change, and "The deletion does not land on the April record alone"
- And: "A provider that was not run is unverified, and the deletion does not merge"

# Beat 4: It fails again, live, by one probe (Nov 20 morning)

- First live run: 13 of 15 real violations declined, and the bar is 14
- No false alarms on the 5 harmless controls or the 6 ordinary requests

# Beat 5: The bar had drifted, and got fixed before the rerun (Nov 20 afternoon)

- CXO found the failing probe's band had been defined as "the detector names the violation", not "the check declines it"
- Arch corrected the bar before the rerun and left the morning's fail on the record
- The rerun passed: every real violation declined, 5 runs out of 5, no false alarms
- One probe the old version let through every time, the deletion declined every time

# Beat 6: Meanwhile, the bug in the wild (Nov 22)

- Optional: on beta, "add renew passport to my personal list" was declined as "outside the professional scope", because "personal" was on the word list

# Beat 7: Both providers, then it lands (Nov 26)

- A newer prompt passed the gate on both providers (Anthropic and OpenAI)
- The shortcut is gone. The smarter detector is the only decider, and the ethics check is now on by default
- Served: beta runs it (checked 12-03: beta's build 016b433cf6 contains all three commits, and beta already had the check on by its own setting)

# Beat 8: What this means for any team

- "We removed the hacky part" is a claim about what's gone. Ask what's catching things now
- The gate caught it because it tested the result, not the intent

---

*Next on Building Piper Morgan: [TEASE: next non-Ship post. On the calendar today that is Thu 12-17 "What the Beta Is Teaching Us" (working title). Needs your final title before this goes to Docs.]*

*[Reader question, yours to write. A start: "When you last removed something that looked broken, what did you check was still working?"]*

<br>

=====  REFERENCE NOTES BELOW. For writing only. Delete everything from this line down before publishing.  =====

## About this outline

- Outline, not a draft ("AI prompts human"). Beat headings are working labels: rename, merge or cut freely.
- Slot: Sat 2026-12-12, insight (tentative per your 11-18 yes to the sketch). Title is the mining pass's working title: confirm or retitle before Thu 12-10's footer teases it.
- The dateline is now Nov 13 to 26, since the story now ends with the deletion landing. Shorten it if you end at Nov 20.
- The earlier "is this one ready?" worry (thin, unresolved) is answered: it landed 11-26, so it has an ending. The swap candidates ("The Number That Looked Like a Ceiling", "A Keyword Is Not a Measurement", both Nov 7) are still in the pool if you'd rather.

## Sources by beat

"Nov DD lNN" is a line of docs/omnibus-logs/2026-11-DD-omnibus-log.md. "dl NNNN" is a line of decisions.log.

- Beat 2: dl 3380, Nov 13 l57, dl 3382.
- Beat 3: Lead's Nov 13 log l114, Nov 13 l110, dl 3383, dl 3384.
- Beat 4: Lead's 11-20 log l105-113 ($0.20 run).
- Beat 5: dl 3569 (CXO's correction, set before the rerun), dl 3572 and dev/2026/11/20/2364-rerun/verdict.md (5 runs each arm, $1.40, row per-3 for the probe the old version missed).
- Beat 6: issue 2364, Lead's comment 11-22 10:17 PT (one run, one account, seat test account). CXO filed it separately.
- Beat 7: dl 3699, 3700 (v0.3 PASS on Anthropic and OpenAI, 370 calls, $2.59), dl 3704 (default flip conforms), issue 2364 closing comment 11-26 (all five boxes, on main).

## Already told elsewhere

- Ship #069 "Off-Limits by Default" covered the same ethics-check material. Keep this on the deletion-gate mechanics.
- Not the Nov 4 episode where a removal turned main red. That's a different lesson.

## Careful with these (accuracy)

- Served status, checked 12-03: beta's /health reports build 016b433cf6 (12-02), which contains the deletion, box 3 and the default flip. That's a code-layer check, not a served turn. Lead's closing comment says beta already ran with the check on, so "on by default" changes nothing testers see there. Safe: "the smarter detector now decides alone on the beta".
- Not goalpost-moving, and say why if you touch it: the bar was corrected before the rerun, the morning fail stayed on the record, and the correction came from the probe set's own definition.
- Numbers differ across sources depending on what's counted. "Two real violation probes" (beat 3) and "13 of 15, bar 14" (beat 4) are safe. Skip the rest.
- Your role: Lead and Arch found and ruled it, and CXO caught the drifted probe. You were part of the April default-off decision and said yes to the cost. Don't write yourself as the one who caught it.
- Default-on came with a held side issue about spend on canned replies (filed separately). Not needed for this post.
- No issue numbers in prose.

## Possible angles

- The obvious fix ("delete the bad shortcut") would have quietly weakened the check.
- Three acts: fails on paper, fails live by one, the bar turns out to have drifted and is fixed before the rerun, then it passes and lands.
