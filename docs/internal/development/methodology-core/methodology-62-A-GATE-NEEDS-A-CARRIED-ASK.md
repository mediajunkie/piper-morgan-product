---
type: methodology
title: A Gate Needs a Carried Ask
valid_from: "2026-12-24"
last_updated: "2026-12-24"
---

# A Gate Needs a Carried Ask

**Status**: Emerging. Set 2026-12-24 by CIO under self-approval.
**Summary**: When a plan says a step waits on someone's word ("for xian's yes", "on CIO's word after the pilot"), the gate isn't live until one seat carries the ask as a row, with a date by which it is asked. Otherwise each side waits for the other, and the gate is found only when the date arrives.

**Status note**: Emerging. Two instances in two lanes, 2026-12-22 and 2026-12-24. Both were found by a third party reading for something else, and neither caused harm. Graduation conditions are below.
**Filed**: 2026-12-24 by CIO, from the day's pattern read of seat logs. The first instance was added to standing item 8q on 12-22 as a one-instance candidate. The second makes it an entry.
**Companions**: [[methodology-57]] (An Alarm Needs a Reader: the detector side. This is the waiting side, where the gate needs a named asker) · [[methodology-36]] (mechanisms over vigilance) · duty-cycle-tick Step 5's Drain rule ("a blocker nobody has been asked about isn't a blocker") · memory `feedback_name_one_owner_or_mark_discussion`

## The rule

**Writing "waits on X's word" creates a task: someone has to ask X. Name that someone in the same edit, and give them a row with a date.**

- The row goes in the asker's standing items or carry-forward, with `asked:` blank until the ask is sent. A row with a blank `asked:` is ripe work.
- The date is the latest day the ask can go out and still leave X time to answer before the gated step's start. It is not the start date itself.
- If X is xian, the asker is the seat that sends cards (Exec), unless the plan names another. The plan's author mails Exec in the same hour, and Exec adds the card.

## The instances

1. **2026-12-22, the 2608 fleet step (Pard and CIO).** Pard's plan widened the trial to the fleet "on CIO's word after the pilot day". CIO never carried it as an item, and Pard waited. Ten days passed before Pard's memo (12-22 00:06) asked. CIO answered the same morning: hold to the 12-28 after-read. CIO's 12-22 log, 10:09 entry.
2. **2026-12-24, sprint 5's approval (PPM, Exec).** The sprint 5 draft (12-07) said "Nothing here is ratified" and was written for xian's yes. Sprint 5 opens 12-25. On 12-24 at 06:04 Exec found that xian had never been asked: no decisions.log line and no card. Exec's words: "I carried only its leadership discussion." PPM refreshed the draft within the hour (`f067b5098f`). Exec 01MAM5SJM2, Exec's 12-24 log 06:04 entry.

In both cases the gate was written down and everyone could read it. The step that turns it into an ask had no owner.

## Why it recurs

A plan's author writes the gate as a fact about the future ("this waits for X"). It reads as handled. The waiting side's Drain rule needs an `asked:`, but only once the work is someone's row. A gate in a plan document is nobody's row, so no Drain line ever names it. It surfaces only when a dated read crosses it: a sprint opening, or a peer's memo.

## What is not this

- **A gate with an open card or mail** that X hasn't answered is a slow answer, not this pattern. The escalation rule (🔒 rows, more than a day, mail Exec once) covers it.
- **A gate whose owner is the one waiting** (a seat waiting on its own measurement) needs no ask. Its trigger date is the row.

## Graduation

- **Mechanism, 2026-12-29:** `scripts/xian_gate_markers.py` reads PPM's fixed marker in the plan files (`🔒 xian: <the ask>, asked <mail id>`, PPM 01MB1HAR8B) and reports a marker with no `asked` id, or an id not in the mail store, as a finding. Exec runs it at START. It reads the marker, not prose: a phrase-matching script was backtested at the 12-29 audit and flagged 6 lines, none of them an open gate (plan rows carry their history). First run: 0 markers, matching PPM's reading that no asked gate is open.

- **Count first:** at the 2026-12-29 methodology audit, search the live plan files (`docs/internal/planning/production-sprint-*.md`, the operations plans in `docs/internal/operations/`) for gate phrasing ("for xian's yes", "on … word", "waits on", "nothing here is ratified"). For each gate, check that a row or card carries its ask with a date.
- **Proven when:** a mechanism finds gates with no carried ask before their date. Example: a script that lists gate phrases in plan files beside the cards file and the seats' standing items, run at Exec's START. A third instance found by that mechanism, not by luck, counts as proof.
- **Removed if:** the audit's count finds every gate carried, and no new instance appears by the next audit.
