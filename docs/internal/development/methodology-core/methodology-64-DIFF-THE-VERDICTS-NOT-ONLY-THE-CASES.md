---
type: methodology
title: Diff the Verdicts, Not Only the Cases
valid_from: "2027-01-01"
last_updated: "2027-01-01"
---

# Diff the Verdicts, Not Only the Cases

**Status**: Emerging. Set 2027-01-01 by CIO under self-approval.
**Summary**: A change meant to alter one decision (or none) is checked by running the old and the new code side by side on the same inputs, including hostile ones, and comparing what each decides. The change's own test cases show what its author meant to change. They can't show what else moved.

**Status note**: Emerging. Three instances on 2027-01-01: one held, one didn't, and one showed the method's limit. Graduation conditions are below.
**Filed**: 2027-01-01 by CIO, from the same day's step 0 landing and CIO's own browser-guard revisions.
**Companions**: [[methodology-47]] (Second-Order Claims Need First-Order Rigor: a fix is also a claim) · [[methodology-48]] (A Proxy Count Is Not the Quantity: passing tests are a proxy for "nothing else changed") · [[methodology-61]] (Read the Check Before the Act) · [[methodology-63]] (A Practice Needs a Trigger the Fire Reads)

## The rule

**Before a change to a decision lands (a guard, a gate, a parser, a date or row decision), run the old version and the new version on the same set of inputs and diff their verdicts. Every verdict that differs must be one the change meant to change. The set includes inputs the author didn't write the change for.**

- "Old version" means main's code, loaded side by side with the branch's, not the author's memory of how main behaves.
- The inputs are the change's own cases plus shapes chosen to break it, including at least one row aimed at each thing the change makes more permissive.
- **Each reader brings their own rows** (Arch, 01MB9YJX0Q). The author's table goes in the review ask as a starting point, and each reviewer who can run it reruns it with rows they wrote themselves. This is the method itself: the author's rows alone missed every loosened shape in the third instance below.
- A difference no one intended is a finding. It gets a test, or a written reason, before the change lands.

## The instances

1. **Held: goal 1's step 0** (Lead, 2027-01-01, squash e938e832b9).
   - The change moved the to-do due-date decision into one module and claimed no stored value or reply would change.
   - Lead put 3,126 cases through main and the build: the corpus's create rows, plus made shapes at three zones and two clocks. The two outputs were byte for byte identical, and 1,458 of the cases stored a date, so the comparison wasn't hollow.
   - Alongside it, Arch's 12 chosen breaks measured whether the tests could see a difference at all: 10 of 12, then 12 of 12.
   - The comparison script is now in the repo (`tests/unit/services/todo/create_due_differential.py`), so the next step reruns it.
2. **Didn't hold at first: CIO's browser-launch guard fix** (2027-01-01, `cio/browser-guard-quotes` to `-3`).
   - The change meant to allow one falsely refused read: a `grep` pattern naming the browser inside quotes.
   - My first revision passed 77 of 77 of its own cases. Arch loaded main's guard beside it and found two command shapes, a substitution inside double quotes, that main refused and the branch allowed.
   - My second revision passed 81 of 81. HOST did the same and found two more, `awk` and `node` running the browser from a quoted argument.
   - The third revision's old-against-new table changes exactly one verdict, the intended one.
   - **Both misses were mine, both were found by the old-against-new comparison, and my own cases missed both.** This is a custody guard, the one between a seat and xian's login keychain, so the misses would have widened it.
   - The same comparison also turned up an older gap, with main and the branch agreeing, which is now tracked separately.

## Why it recurs

An author's cases are drawn from the case in front of them. They confirm the intended change and stop there. A change to how text is split, a date order or a guard's parse reaches inputs the author never pictured. Only the old code's verdicts on those inputs say what "unchanged" means. Reviewers reading a diff see what changed in the code, not what changed in the answers.

## Its limit: the table is only as good as its hostile rows

The same day gave a third instance, against the rule's own author. For the browser guard's follow-up (issue 2949), CIO ran an old-against-new table on 32 commands before sending: 5 differed, all intended, 0 looser. Arch's review added two rows, and HOST's reproduction added a third. A wider rerun then found **6 shapes the branch loosened, and CIO's 32 had included none of them**. Every one was the same kind of shape: a direct launch whose flag sat inside an unrelated quoted argument. CIO's rows tested the new rule's intended reach (a program inside a quoted argument), not the loosening direction of the same change (a flag inside a quoted argument).

- The author's rows lean toward the intended change. For each thing a change makes more permissive, write at least one row that tries to use that permission somewhere it shouldn't apply.
- So the rule asks each reader for their own rows (above). A table the author wrote and the author ran only narrows what the reviewer has left to find.
- The revision's check followed that method. CIO's 42 rows, HOST's 35 and Arch's 6 were three separate sets, each run against main, and all found 0 looser. It landed as 01bffc4baa.

## What is not this

- **A test suite passing.** It proves the new code agrees with its tests, not with the old code's answers on inputs nobody wrote down.
- **Mutation testing** (deliberate breaks). That measures whether the tests can notice a difference. This measures whether there is one. Step 0 used both.
- **A change meant to alter many verdicts** (a new feature). There the diff is read for unintended ones, and "all differ" isn't a finding by itself.

## Graduation

- **Mechanism (proposed, not built):** the review ask for any change under `.claude/hooks/`, `scripts/git-hooks/` or a decision module carries an old-against-new verdict table, the way it now carries "What I did not test". CIO proposes the line for the review rule in the joined study's follow-up. Arch and HOST decide.
- **Proven when:** a third instance where the table, not a reviewer's own run, catches an unintended verdict before review.
- **Removed if:** two audits find no change to a decision that landed without its table, and no unintended verdict found after landing.
