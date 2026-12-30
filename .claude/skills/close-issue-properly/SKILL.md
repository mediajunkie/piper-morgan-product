---
name: close-issue-properly
description: Close GitHub issues with proper evidence and audit-ready records. Use when completing work on a tracked issue, when PM says "close the issue", "mark complete", "wrap up #N" or "done with #N", or before ending a session with completed work. Updates description checkboxes and adds closing comment.
scope: cross-role
version: 1.5
created: 2026-01-21
updated: 2026-12-29
concept: "Concept: docs/agent-protocols/issue-closure-protocol.md (added 2026-10-14, sunset-or-renew inventory; CIO)"
---

# close-issue-properly

Ensure GitHub issues are closed with proper evidence, updated descriptions, and audit-ready records.

## When to Use

Use this skill when:
- You've completed work on a tracked GitHub issue
- PM asks you to "close the issue" or "mark complete"
- You're wrapping up a session with open issues
- A recurring auto-generated audit issue (e.g., FLY-AUDIT weekly docs audit) needs to be closed — walked, or closed after Exec answers on what was not walked (see Example 5)

## Pre-Flight Checklist (VERIFY BEFORE STARTING)

> **CRITICAL**: The #1 failure mode is skipping the description update and only adding a comment. This leaves unchecked boxes that make the issue look incomplete forever.

Before closing ANY issue, confirm:
- [ ] I have read the full issue description (`gh issue view <id>`)
- [ ] I have identified ALL checkboxes that need updating
- [ ] I will update the description FIRST, comment SECOND

**Key Principle**: The description is the permanent record. Comments are supplementary. An issue with unchecked boxes looks incomplete regardless of comments.

## Procedure

### Step 1: Pre-Close Validation

**For epics** (check children first):
```bash
gh issue view <issue-id>   # read its task list / sub-issues
# ALL children must be closed before closing epic
```

**For all issues** (verify completion):
- All acceptance criteria from gameplan met?
- Tests passing?
- No discovered work left unfiled?

**Stop if**: Tests failing, criteria unmet, or open children exist.

### Step 2: Analyze the Description (MANDATORY)

> **DO NOT SKIP THIS STEP.** This is where most closure failures happen.

```bash
# Get the full issue body
gh issue view <id> --json body -q '.body' > /tmp/issue-body.md

# Review the body and identify:
# 1. Every [ ] checkbox
# 2. Any status fields
# 3. Any completion matrices
```

For each checkbox, determine its status (the one convention; `close-issue` was merged into this skill 2026-10-12):

| Situation | Checkbox becomes | Note |
|---|---|---|
| Done, verified | `[x]` | none |
| Done, verified another way than the box implies | `[x]` | `[x] Item - *Verified: [how]*` |
| Deferred to a follow-up issue | `[ ]` | `[ ] Item - *Deferred → #N: [reason]*` |
| Not applicable / out of scope | `[ ]` | `[ ] Item - *N/A: [reason]*` |
| Won't do | `[ ]` | `[ ] Item - *Won't do: [reason]*` |
| Superseded: the whole issue is replaced by another issue that carries the same work | `[x]` | `[x] Item - *N/A:superseded by #N*` |
| A recurring audit box that was not walked (its window passed) | **stays `[ ]`** | `[ ] Item - *Not walked, owed: OWED[key]*`. A ticked box means the check ran or someone with the authority decided. Never tick to make an issue look done (see Example 5) |

**Every unchecked box must have an explanation.** No unexplained unchecked boxes.

### Step 3: Update Issue Description (BEFORE COMMENTING)

> **WARNING**: If you skip to Step 4 without doing this, you've created a Comment-Only Close anti-pattern.

Update the issue description with all checkbox changes:

**For simple issues** (few checkboxes):
```bash
gh issue edit <id> --body "$(cat <<'EOF'
[Full updated body with [x] checkboxes and status changes]
EOF
)"
```

**For complex issues** (many checkboxes):
```bash
# Save updated body to file
gh issue view <id> --json body -q '.body' > /tmp/issue-body.md
# Edit /tmp/issue-body.md with all updates
gh issue edit <id> --body-file /tmp/issue-body.md
```

**What to update**:
1. All completed checkboxes: `[ ]` → `[x]`
2. Add status banner at the top if not present: `**Status**: ✅ COMPLETE — [one-line summary]`, or for a
   superseded / won't-fix issue `**Status**: ⚫ CLOSED — [superseded by #N / won't fix: reason]`
3. Add deferred items table if any items were skipped
4. Update any completion matrices with evidence links

### Step 4: Add Closing Comment

**Only after Step 3 is complete**, add a comment with implementation evidence. Post comments and closes through `scripts/issue-say.py`: it refuses a body with a hash or branch that isn't so, an elided mail id or an estimated minute, then calls `gh` (root-cause proposal item 8). A raw `gh issue comment` or `gh issue close` is refused by the `guard-issue-say` hook.

```bash
cat > /tmp/comment.md <<'EOF'
## Implementation Complete

### Summary
[1-2 sentence summary of what was done]

### Changes Made
- [File]: [What changed]
- [File]: [What changed]

### Verification
- **Verified how**: [REQUIRED — the method actually run this time (command/probe), the layer it
  measured (m-43: curl 200 ≠ render test), and the denominator (m-44: covered X of Y). A closure
  without this line is an unverified claim — per CLAUDE.md §Evidence Required, 2026-08-29.]
- Evidence doc: [path if applicable]
- Tests: [count] passing (if applicable)
- Files modified: [list]

### Deferred Items (if any)
| Item | Reason |
|------|--------|
| [Item] | [Why deferred] |
EOF
python3 scripts/issue-say.py comment <id> --body-file /tmp/comment.md
```

### Step 5: Close the Issue

```bash
python3 scripts/issue-say.py close <id>
# superseded, won't-do or window-passed:
python3 scripts/issue-say.py close <id> --reason "not planned"
```

### Step 6: Tell the parent epic (if any)

```bash
printf '%s\n' "Child closed: #<id> ([title]) ✅" > /tmp/comment.md
python3 scripts/issue-say.py comment <epic-id> --body-file /tmp/comment.md
```

## Pattern Families

This skill applies patterns from the **Completion Theater Family** (045/046/047/049):

- **Pattern-045**: Diagnoses gap between "tests pass" and "users succeed" — verify real completion
- **Pattern-046**: Enforces 100% completion criteria — no rationalizing gaps as "minor"
- **Pattern-049**: Audit at phase boundaries — closing an issue is a phase boundary

If issue closure involved bug investigation, also consider the **Investigation Family** (006/041-043/060).

See [PATTERN-FAMILIES.md](../../../docs/internal/architecture/patterns/PATTERN-FAMILIES.md) for full family index.

---

## Anti-Patterns to Avoid

| Anti-Pattern | Why It's Bad | Correct Approach |
|--------------|--------------|------------------|
| **Comment-Only Close** | Description still shows unchecked boxes; looks incomplete forever | Update description FIRST, then comment |
| Close with failing tests | Incomplete work marked done | File P0 blocker, keep open |
| Close epic with open children | Work disappears from tracking | Complete children or get PM approval |
| Skip the evidence | Can't verify later | Include test output, commits |
| Rationalize gaps as "minor" | Expedience over discipline | Complete all criteria or escalate |
| Unexplained unchecked boxes | Future readers can't tell if skipped or forgotten | Add note to every unchecked box |

## Stop Conditions

**DO NOT close the issue if**:
1. Tests are failing
2. Epic has open children without PM approval
3. Acceptance criteria are not met
4. You cannot provide verification evidence
5. You're rationalizing incomplete work as "good enough"
6. **You haven't updated the description checkboxes**

Instead: File remaining work as issues, get PM guidance, or complete the work.

## Quality Checklist (Final Verification)

Before closing, verify:
- [ ] **Description updated** with all checkboxes marked appropriately
- [ ] **No unexplained unchecked boxes** - every `[ ]` has a note
- [ ] **Status banner** shows COMPLETE
- [ ] **Closing comment** added with evidence template
- [ ] Tests passing (if applicable)
- [ ] If epic: all children closed
- [ ] If a child: parent epic told

## Examples

### Example 1: Standard Task Closure (Full Flow)

```bash
# Step 1: Verify work complete
pytest tests/unit/test_feature.py -v  # 5 passed

# Step 2: Analyze description
gh issue view 543 --json body -q '.body' > /tmp/issue-543.md
cat /tmp/issue-543.md  # Review all checkboxes

# Step 3: Update description (the critical step!)
# Edit /tmp/issue-543.md:
#   - Change [ ] to [x] for completed items
#   - Add "**Status**: ✅ COMPLETE" at top
#   - Add notes to any unchecked items
gh issue edit 543 --body-file /tmp/issue-543.md

# Step 4: Add closing comment
cat > /tmp/comment.md <<'EOF'
## Implementation Complete

### Summary
Added input validation to user handler.

### Verification
- Commit: a1b2c3d
- Tests: 5 passing
- Files: services/handlers/input.py, tests/unit/test_input.py
EOF
python3 scripts/issue-say.py comment 543 --body-file /tmp/comment.md

# Step 5: Close
python3 scripts/issue-say.py close 543
```

### Example 2: Issue with Deferred Items

```bash
# After updating description with:
#   [x] Implement core feature
#   [x] Add unit tests
#   [ ] Update documentation - *Deferred: will address in #567*
#   [ ] Performance optimization - *N/A: not needed for MVP*

cat > /tmp/comment.md <<'EOF'
## Implementation Complete

### Summary
Core feature implemented with tests. Documentation deferred to #567.

### Verification
- Commit: a1b2c3d
- Tests: 8 passing

### Deferred Items
| Item | Reason |
|------|--------|
| Update documentation | Separate issue #567 |
| Performance optimization | Not needed for MVP scope |
EOF
python3 scripts/issue-say.py comment 543 --body-file /tmp/comment.md

python3 scripts/issue-say.py close 543
```

### Example 3: Epic Closure

```bash
# Step 1: Check all children closed
gh issue view 42   # read the epic's task list / sub-issues
# Shows: 3/3 children closed

# Step 2-3: Update epic description with summary of children
gh issue view epic-42 --json body -q '.body' > /tmp/epic-42.md
# Edit to mark all child references as [x] complete
gh issue edit epic-42 --body-file /tmp/epic-42.md

# Step 4: Add closing comment summarizing children
cat > /tmp/comment.md <<'EOF'
## Epic Complete

### Children Completed
- #43: Feature A ✅
- #44: Feature B ✅
- #45: Feature C ✅

### Verification
All 3 child issues closed with evidence.
EOF
python3 scripts/issue-say.py comment 42 --body-file /tmp/comment.md

# Step 5: Close epic
python3 scripts/issue-say.py close 42
```

### Example 4: Blocked - Cannot Close

```bash
# Tests failing - DO NOT CLOSE
pytest tests/  # 2 failed

# Instead:
# 1. File P0 blocker issue for failing tests
gh issue create --title "P0: Fix failing tests in feature X" --label blocker --body "<details> Blocks #<original-issue>."

# 2. Keep original issue open
# 3. Report to PM
```

### Example 5: Recurring auto-generated audit that was not fully walked

Some issues are filed automatically each week or month by github-actions (e.g., FLY-AUDIT weekly docs audit). They land with 50 to 100 boxes across many areas, and a week can pass without every box being walked.

**The rule: a ticked box means the check ran, or a person with the authority decided it. Never tick a box you did not walk.** Until 2026-12-29 this example told agents to close an unwalked audit with every box ticked `N/A:superseded`. That made a lapse look like a finished audit and hid skipped checks for weeks. Docs' homepage README review sat unwalked through several audits that way, and it surfaced only when the unchecked boxes were counted on a closed issue.

What to do instead:

1. **Walk it.** Run the boxes and tick each with the evidence (Examples 1 to 3).
2. **If boxes are left, the close waits for an answer.** Send Exec a decision-request that names each unchecked box, why it was not walked, and your proposal for it (do, drop, move to another role). Close after the reply. The audit workflow's own "Closing a partly done audit" section says the same.
3. **Record each answer on the box.** Dropped by decision: `[x] Item - *N/A (xian, date): reason*`. Moved to another role: `[x] Item - *Moved to <role> (date): where it lives now*`. Carried: it stays `[ ]` with `*Not walked, owed: OWED[key]*` and the closing role's carry-forward holds the OWED row.
4. **Don't backfill a window that has passed.** Walking an old week's boxes late is sunk cost. If the same box is in the next audit, say so on the box (`*Carried to #N*`) and leave it unchecked.
5. **Description first, then comment, then close**, as always. Reason `not planned` is right only when the whole audit window is abandoned by that decision.

A box that is only a note (it has nothing to run) should not be a box. Fix the template so it is a plain bullet.

**Evidence**: 2026-12-29, issue 2767 (the 12-21 weekly audit) closed with 17 boxes unchecked and unexplained. Counting them led to xian's per-box answers the same day. Earlier audits (2571, 2686) had been closed with the README line ticked N/A, not walked.

---

## Changelog

- **v1.5** (2026-12-29): Closed a loophole in Example 5 and the checkbox table. They told agents to tick every box `N/A:superseded` on an unwalked recurring audit, which made lapses look like completed audits. A ticked box now means walked or decided. An unwalked audit's close waits for Exec's reply on each box, and carried boxes stay unchecked with an OWED row. Raised by xian, 12-29, after the 2767 count showed the README review unwalked across audits.

- **v1.3** (2026-10-12): Merged `close-issue` (v1.0, the generalized copy) into this skill on xian's D-D "yes" (R6 defect C17, relayed by Exec 10-12). Brought over its checkbox-status table (Won't do, Verified-another-way, Deferred → #N), the ⚫ CLOSED banner for superseded/won't-fix issues, the parent-epic step and its trigger phrases. Removed the Beads (`bd`, `bd-safe`, `bd sync`) steps: Beads isn't installed on Amber and GitHub is the tracker (CIO ruling 2026-10-05). `close-issue` deleted; its references now point here.
- **v1.2** (2026-05-17): Added Example 5 (Recurring auto-generated audit — close-as-superseded). Codifies the close-as-superseded pattern for FLY-AUDIT-style recurring issues so they don't accumulate as orphans with 95 unchecked boxes. May 17 trigger: #1049 sat 13 days post-creation; #1076 was previously closed with all-unchecked. Optional Monday-morning sweep noted as preventive practice.
- **v1.1** (2026-02-09): Added Pre-Flight Checklist, expanded Step 2 with mandatory analysis, added warnings about Comment-Only Close anti-pattern, improved examples with full flow
- **v1.0** (2026-01-21): Initial version
