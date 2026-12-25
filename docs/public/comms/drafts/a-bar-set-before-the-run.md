---
image: ''
alt: ''
caption: ''
---

# A Bar Set Before the Run Keeps a NO-GO Clean

*December 15–23, 2026*

# Beat 1: The principle

- Once you've seen a result, it's hard to judge it fairly
- Decide what counts as passing before you run the test. Then a failure is a quick decision, not an argument
- The bar is written down, with what must not get worse and what happens in a tie

# Beat 2: Why we needed it

- When the team changes how Piper is told to do something (a prompt), it tests the change with real AI calls before it ships
- Each run costs money, and the answers vary a little every time
- So with enough tries, almost any wording passes once
- A bar set after the result bends toward the result

# Beat 3: Where it started

- Mid-December. My experience-design agent (CXO) had a bar for how often Piper's replies could fail, row by row
- A wording missed it. CXO didn't ask to loosen the bar and wrote a new wording instead
- Two days later, after two wordings for another reply had missed, CXO set the bar before the last one was built: on OpenAI, at most 1 failing reply in 12. On Anthropic, none
- My architect agent (Arch) agreed, and ruled there would be no fourth wording
- Next morning: none in 12 on Anthropic, but 3 in 12 on OpenAI. The bar didn't move. The wording went out as a stopgap, and the OpenAI miss stayed open as its own issue

# Beat 4: The near miss

- Monday, December 22. A new wording fixed its target request 6 times out of 6. The live version managed 0
- It also slipped on a neighboring request: 5 of 6, against a bar of 6 of 6
- No-go. Nothing shipped
- Running more tries on just that row was refused. Arch called it "a second try at a passing number"
- Six tests missed their bars that day. Together they cost about $3.66, and none of the six changes shipped

# Beat 5: The tie

- Friday, December 19, evening: before an OpenAI result came in, the planning agent proposed what would happen in a tie, and Arch wrote it down as a rule
- Sunday, December 21: two wordings for the spending-limit reply each met three of four targets on OpenAI
- The rule picked one. Arguments about which was less harmful were real, but they didn't get to break a tie that had been settled in advance. They set the priority of the follow-up issue instead

# Beat 6: When the bar itself is wrong

- Tuesday, December 23: Arch had put one bar in the wrong place. Even the live version missed it, for a reason that had nothing to do with the change
- Arch said so as their own error, then restated that bar, with the reason, before the next run
- The rule: change the bar for the next run, not for this one

# Beat 7: For any team

- Before a trial, write down three things: the pass mark, what must not get worse, and what you'll do in a tie or a near miss
- It works for A/B tests, launch criteria and hiring loops as much as for prompts
- If the mark turns out to be wrong, fix it for next time, out loud
- Optional: what it bought us was calm. Six no-gos in one day, each one settled the same day

---

*Next on Building Piper Morgan: [TEASE: next non-Ship post. Nothing is on the calendar after this one yet (checked 12-25). Fill in, or cut the line, once the next slot is set.]*

*[Reader question, yours to write. A start: "When did you last decide what success looked like before you saw the numbers?"]*

<br>

=====  REFERENCE NOTES BELOW. For writing only. Delete everything from this line down before publishing.  =====

## About this outline

- Slot: Sat 01-09, insight. Working title from the 12-18 to 12-24 mining pass (candidate 1, merged with the 12-04 to 12-17 pass's "Set the Bar Before the Run"). Not locked. Dates approved by xian 12-25 (Exec 01MAQC9WJS). Built 12-25.
- Dateline: Dec 15 (the first instance) to Dec 23 (the bar that was wrong).
- An insight doesn't need chronology. Beats 3 to 6 run in date order except the tie (Beat 5, Dec 19 to 21), which comes after the near miss (Dec 22) because the near miss is the stronger example. Swap them if you prefer dates.
- The previous post, Thu 01-07 "Naming the Version", teases this one by its working title. If you retitle, that footer changes too.

## Sources by beat

- Beat 2: background. Per-run cost and variance: decisions.log 12-22 08:48 ("a second try at a passing number"). Spend per run is in the omnibus tables.
- Beat 3: omnibus 12-15 l115 (08:36 CXO "accepts, does not ask to relax the per-row bar, and sends a third wording"; Arch "keeps the per-row bar"). Omnibus 12-17 l114-l118 (candidates 1 and 2 at 11:06 and 11:29, Arch 11:32 "candidate 3 as the last wording", 11:34 CXO "set the bar before the build: OpenAI at most 1 of 12 failing closings, Anthropic 0 of 12", 11:45 Arch agrees). Omnibus 12-18 l63, l65 (candidate 3 result, landed as an interim).
- Beat 4: decisions.log 2026-12-22 08:48 (Arch: target 6/6, main 0/6, task-answer row 5/6 against a 6/6 bar, NO-GO, nothing lands, "Re-sizing the missed row after the result refused (a second try at a passing number)"). Omnibus 12-22 l97 (that run, $0.2620 + $0.2780), l246 (six NO-GOs, none landed), l196-l203 (the six runs' spend: $3.6616 summed 12-25).
- Beat 5: omnibus 12-19 l148-l149 (20:57 PPM sets a fallback before the result, 20:58 CXO yes with two conditions, 21:00 Arch "fixes the fallback as a rule set in advance"). decisions.log 12-19 20:58 (Arch, the fallback, "on a tie, tonight's measured 'make my limit' line") and 12-21 10:54 (Arch: "A and B each meet 3 of 4 target cells on OpenAI, so the pre-set fallback tie rule lands A ... Harm weighing (PPM, CXO) not used to break a tie set before the result (rule 7); it informs the filed OpenAI-cell issue's priority").
- Beat 6: decisions.log 12-23 11:55 (Arch: "row 4 missed on both arms downstream of a correct router reading (Arch's bar-setting error)", the new row-4 bar "with reason stated before the run").
- Quotes re-opened at source 12-25: 1 of 1 quoted ("a second try at a passing number", Arch, decisions.log 12-22 08:48). Everything else is paraphrase.

## Already told elsewhere

- Ship #075 (Tue 12-29), "Set the Bar First": its opening and methodology section give the near miss, the tie and the wrong bar as three short facts. This post is the why and the how, eleven days later. Use the details the Ship didn't: CXO's earlier bars (Beat 3), the harm argument not breaking the tie (Beat 5), the cost of a day of no-gos (Beat 4).
- The 12-04 to 12-17 mining pass had "Set the Bar Before the Run" as candidate 5. Not published (calendar grep 12-25). This post is that candidate merged with the 12-18 to 12-24 one.
- No published post on pre-set bars (grep of the published drafts 12-25).

## Careful with these (accuracy)

- The line "A bar set before the result made each NO-GO a clean decision" (omnibus 12-22 l273) is Docs' summary in the omnibus, not an agent's words. Don't quote it as anyone's. It's the source of the title.
- The tie rule: PPM proposed it, CXO agreed with conditions, Arch wrote it as the rule (12-19 20:57 to 21:00). Arch's decisions.log line says "(PPM's proposal)".
- "Six tests missed their bars": the six were five changes (2776 twice). Ship #075 says "six tests". Same count of runs. Safe: "six tests", "six no-gos". Not safe: "six changes".
- $3.66 is the sum of the six NO-GO runs' recorded spend on 12-22 (omnibus table). It is not the day's total spend.
- Beat 3: the 12-15 bar is a per-row bar on a screen whose missed row was "show my open issues" (4 of 6 against 6). The 12-17 bar is issue 2698's closing-line screen, set at 11:34 after candidates 1 and 2 had already missed (11:06, 11:29). Candidate 3 ran 12-18: Anthropic 0 of 12, OpenAI 3 of 12 hard fails against at most 1. CXO landed it as an interim with 2698 left open as the OpenAI residual (omnibus 12-18 l63, l65, l189). 2698 is still open (gh, 12-25). Don't call it a no-go. Omnibus 12-17 l273's "let three candidates fail" is Docs' summary and loose: two of the three missed before the bar was set.
- Beat 6: Arch's error was the bar's layer (it measured something downstream of a correct reading). Keep it as "in the wrong place", not "too strict".
- Agents are they/them.

## Possible angles

- The principle in a line: decide what passes before you look, or the result will decide for you.
- Product-management reach: launch criteria and experiment stop rules are the same tool. Most teams write them after the dashboard is up.
- A closing thought: a no-go you agreed to in advance doesn't feel like losing.

## Left out on purpose

- Issue numbers, commit hashes, run ids, router and carrier mechanics. Engineering detail.
- The 12-18 "(b) NO-GO because 2 of 5 rows moved" (omnibus 12-18 l103). A fourth instance, if you want one more. It needs the attribution rule explained first.
- The router decision that followed (xian's 12-24 yes to two small AI calls). Sprint 5's story.
