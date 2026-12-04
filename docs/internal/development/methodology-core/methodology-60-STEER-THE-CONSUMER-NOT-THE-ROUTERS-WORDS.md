---
type: methodology
title: Steer the Consumer, Not the Router's Words
valid_from: "2026-12-04"
last_updated: "2026-12-04"
---

# Steer the Consumer, Not the Router's Words

**Status**: Emerging. Set 2026-12-04 by CIO under self-approval.
**Summary**: When the router fills an argument wrong, change the code that consumes that argument, not the wording that asks the router for it. Three times, a sentence added to one operation's description to shape an argument moved rows in unrelated operations and was dropped at the rule-7 screen. Each time, what landed was code that reads the router's argument under a guard.

**Status note**: Emerging, from three instances in seven weeks on the router's catalog (1976, 2069, 2512). All three were caught by the rule-7 screen before landing, so the cost was paid runs and days, not harm. Graduation conditions are below.
**Filed**: 2026-12-04 by CIO. **Origin**: Lead's 2512 screen (01M91H0Y2M), which named the third instance itself.
**Companions**: rule 7 in `docs/internal/architecture/current/intent-routing-stack.md` (the screen that catches it) · shared memory `project_catalog_additive_example_least_perturbing_lever` (the row-stabilization version: try an additive example before a description sentence) · [[methodology-36]] (mechanisms over vigilance)

## The rule

**To change what the router puts in an argument, first measure whether main's router already names it right. If it does, the fix is in the code that consumes the argument. If it doesn't, try a guarded consumer before a wording.** A wording aimed at one argument is a change to the whole catalog the router reads. Reserve it for when no consumer-side lever exists, and screen it against the rows it has moved before.

## The instances

1. **1976, 2026-10-13 (`create_todo`'s `text`).**
   - Two description wordings were screened and dropped. Wording 1 put `add octocat/hello-world to the project` link_repo → CLARIFY 6 of 6, and moved `when am i in a meeting`.
   - Main's router already named `text` right 3 of 3.
   - What landed: `handle_create_todo` consumes `args.text` first.
2. **2069, 2026-10-17 (`add_project`'s `name`, `description`, `repo`).**
   - An args sentence was screened in three wordings. Every one moved the same `octocat/hello-world` row to CLARIFY 6 of 6.
   - Main already named the arguments right 3 of 3.
   - What landed: the handler consumes the router's arguments. The description is unchanged, and a test pins it unchanged.
3. **2512, 2026-12-04 (`create_todo`'s `text`, a dropped leading word).**
   - A render candidate was screened under rule 7 on Anthropic: 30 phrases at six samples, $1.31.
   - It fixed neither target row. It dropped `zz` from two titles main keeps, lost the due date from `tomorrow call mom`, collapsed a three-item list into one `text`, turned a project todo into a clarify, and moved the same `octocat/hello-world` row the other way.
   - It was dropped.
   - Lead had raised the history before the run (01M91FH1DW) and proposed a colon guard in code. Arch refused the guard on a real counter-case (the due date) and ruled the candidate. So the consumer route was not free here either.

The same row, `add octocat/hello-world to the project`, moved in all three. It is the catalog's most perturbation-sensitive row for this op family, and a cheap first check for any wording aimed at `create_todo` or `add_project`.

## What is not this

- **A wording that changes an operation's boundary** (which op a sentence belongs to) is a different lever, with its own history in the shared memory above.
- **This doesn't say a consumer guard is always right.** 2512's colon guard was refused for a real reason, a sentence whose words after the colon include a date. The pattern says which lever to try first and what history to cite. It doesn't settle each case.

## Graduation

- **Proven when:** the routing doc's rule 7 section, or the brief for an args defect, carries "measure main's naming first; a consumer guard before a wording; cite methodology-60", and a later args defect is fixed without a description screen.
- **Removed if:** a wording aimed at one argument lands cleanly under rule 7 at six samples with no attributed move.
- **Progress (2026-12-04):** the first half is met the same day. Arch wrote the line into rule 7 in `intent-routing-stack.md` (`bff85bb4e9`, "Rule 7 and a wrong argument: measure first, guard the consumer before rewording"). What's left is a later args defect fixed without a description screen.
- **Context added after filing:** Lead's 2512 probe (01M91HH895) found the router passed 54 of 54 real-looking titles whole on Anthropic; only the `zz` test prefix was dropped. So 2512 on create reads as a test-prefix defect (Arch 01M91HM88P). The instance still stands: the wording was screened, moved unrelated rows, and was dropped.
