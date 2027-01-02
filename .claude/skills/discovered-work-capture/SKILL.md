---
name: discovered-work-capture
description: Capture discovered work as tracking issues immediately. Use when you notice test failures, bugs, missing features, or technical debt during development. Prevents invisible work and ensures PM can prioritize appropriately.
scope: cross-role
version: 1.3
updated: 2027-01-01
created: 2026-01-26
concept: "Concept: docs/agent-protocols/completion-discipline.md (added 2026-10-14, sunset-or-renew inventory; Docs)"
---

# discovered-work-capture

> **Tracker: GitHub issues** (`gh issue create`). This skill used to say `bd create`, but the beads CLI isn't installed on Amber; every seat already files via `gh` (CIO ruling 2026-10-05, from Docs's finding). Note that all seats share one GitHub author, so `--author @me` doesn't isolate your own filings; search by title prefix instead.

**Purpose**: Ensure all discovered work is captured as tracking issues immediately, preventing invisible work and enabling proper prioritization.

---

## Core Principle

**"Not my problem" is NEVER valid reasoning.**

When you discover an issue during development, you don't decide whether it matters—you file it, and PM decides priority. Untracked work is invisible work. Invisible work accumulates into technical debt, surprise failures, and broken user experiences.

---

## Trigger Conditions (When to Use)

**You MUST use this skill when you encounter:**

1. **Test failures not caused by your current changes**
   - You're working on feature X, but test Y fails
   - The failure predates your work
   - File it: `gh issue create --title "TEST-FAILURE: [describe]" --body "<what, where, evidence>"`

2. **Bugs noticed during development**
   - You observe incorrect behavior while testing your work
   - It's not directly related to your current task
   - File it: `gh issue create --title "BUG: [describe]" --body "<what, where, evidence>"`

3. **Missing features that should exist**
   - You expected capability X but it's not implemented
   - You had to work around a gap
   - File it: `gh issue create --title "MISSING: [describe]" --body "<what, where, evidence>"`

4. **Technical debt observations**
   - Code that should be refactored
   - Patterns that don't match conventions
   - Performance concerns
   - File it: `gh issue create --title "TECH-DEBT: [describe]" --body "<what, where, evidence>"`

5. **Documentation gaps**
   - Missing or outdated docs that caused confusion
   - File it: `gh issue create --title "DOCS: [describe]" --body "<what, where, evidence>"`

---

## Workflow

### Step 1: Notice the Issue

During your work, you observe something that isn't right but isn't your current task.

**Wrong response**: "That's not related to my work, I'll ignore it."
**Correct response**: "I need to file this before continuing."

### Step 2: Search for an existing issue, then create it immediately

First look for one already filed, open or closed, with two or three words from the problem (not the category prefix):

```bash
gh issue list --repo mediajunkie/piper-morgan-product --state all --search "<key words> in:title,body" --limit 10
```

If one matches, comment your evidence on it (and reopen it if the problem is back) instead of filing a second. Two
duplicate filings in 13 days (11-16, 11-29) led xian to add this step on 12-01 (skill review, issue 2486). The search
and the `create` go in separate calls, so you read the search before you file.

```bash
gh issue create --title "CATEGORY: Brief description of the issue" --body "<what, where, evidence>"

# Example:
gh issue create --title "TEST-FAILURE: test_user_preferences fails with KeyError on empty config" --body "<what, where, evidence>"
```

### Step 3: Add Context

The issue should include:
- What you observed
- Where you observed it (file, line, test name)
- How you encountered it (what were you doing?)
- Any error messages or output
- **How it was found: seen on a turn, or found by reading code.** A fault found only by reading code says so in the
  body's first line, in the words PPM's plan row uses: "found by reading, not yet tried on a turn". To try it, ask HOST
  for a yes first (name the sentences, the account and any writes): each try needs its own yes. Then try the exact
  sentence on beta and write what came back. Until someone has, the fault does not go ahead of planned work, however
  bad the reading looks. When it has been tried, replace the line with what the turn showed.
  - **Say which code answered.** Trace the reply's words to the function that writes them, or write "path not known".
    A safe reply from another path means that sentence doesn't reach the fault. It doesn't mean the fault is fixed or
    absent.
  - **Not for a security or custody fault.** Those go to HOST and Arch under CLAUDE.md hard rule 9 and are ranked
    there. Trying one on beta can itself be the harm.

  Why (Exec, 2027-01-01, issue 2951): a code-read fault was moved to the front of sprint 6 as "a quick yes can delete
  the wrong to-do". Its own body said "Not reproduced through a chat turn", and that line was dropped on the way up.
  Two chat turns showed the sentences people are most likely to type were already safe, and neither reached the
  code the fault was about; Lead and Arch traced the words to another function (Arch, 01MBADCFH9). Test the exact
  case, and know which code answered, before ranking it.

### Step 4: Link if Relevant

```bash
# If discovered while working on another issue:
bd dep add <new-issue> <parent-issue> --type discovered-from
```

### Step 5: Continue Your Work

After filing, return to your assigned task. PM will triage and prioritize the new issue.

### Step 6: Session Wrap-up

Before ending your session, your log MUST include:

```markdown
### Discovered Issues Filed
- #XXX: TEST-FAILURE: [description]
- #YYY: BUG: [description]
- (or "None" if no discoveries)
```

---

## Anti-Patterns

| Anti-Pattern | Why It's Wrong | Correction |
|--------------|----------------|------------|
| "I'll file it later" | Later never comes; context is lost | File NOW, takes 30 seconds |
| "It's not blocking me" | Blocking YOU isn't the criteria | PM decides priority |
| "Someone else will notice" | They might not; you noticed NOW | You file it NOW |
| "It's too small to track" | Small issues compound | File it; PM can close as won't-fix |
| "I'll just fix it quickly" | Scope creep; unplanned work | File first, then ask PM if you should fix |
| "Not my area" | Ownership doesn't matter for filing | File it; correct owner will be assigned |

---

## Why This Matters

### The Invisible Work Problem

Work that isn't tracked:
- Doesn't get prioritized
- Doesn't get resources
- Doesn't get credit when fixed
- Compounds until it causes an outage or user complaint

### The Discovery Advantage

You noticed something *because* you were in the code. That context is valuable:
- You know what you were doing when you found it
- You can describe the symptoms accurately
- You have the error messages fresh

If you don't file it now, that context evaporates.

### The Priority Fallacy

"I shouldn't file this because it's not important" is a priority decision. **You don't make priority decisions.** PM does. Your job is to surface the work. PM decides when (or if) it gets done.

---

## Session Wrap-up Checklist

Before marking your session complete:

- [ ] Review work done for any discovered issues
- [ ] All discoveries filed with `gh issue create`
- [ ] Session log includes "Discovered Issues Filed" section
- [ ] If no discoveries: explicitly state "None" (proves you checked)

---

## Quick Reference

```bash
# Search first (open and closed), then create
gh issue list --state all --search "<key words> in:title,body" --limit 10
gh issue create --title "CATEGORY: Description" --body "<what, where, evidence>"

# Categories
TEST-FAILURE:  # Test that fails unexpectedly
BUG:           # Incorrect behavior observed
MISSING:       # Expected capability not present
TECH-DEBT:     # Code that needs improvement
DOCS:          # Documentation gap or error

# Link to parent work
bd dep add <new> <parent> --type discovered-from

# List your filed issues
gh issue list --search "in:title CATEGORY:" --state open
```

---

*Skill created: January 26, 2026*
*Per CIO approval of Simple Trigger Architecture*
