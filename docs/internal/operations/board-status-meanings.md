# The board's Status: what each value means, who moves it, and the weekly check

**Author:** PPM, 12-10, on xian's word (via Exec 01M9GJZ49C and 01M9GK7FWT): "my goal for the sprint board … is that I should be able to view the current sprint and get a kanban sense of its progress, what is currently being worked on, what is pending review, etc." and "what I want works naturally if we clean up the metadata and agents update the issue status fields correctly." This is hygiene, not new machinery: "like balancing a checkbook."

**Board:** project 1, "Building Piper Morgan", view 1 ("Sprint", a board). Two fields matter:
- **Epic:** the field still named "Sprint" until xian renames it. Every open Production issue carries its plan section.
- **Sprint:** a two-week Iteration field, which xian adds. PPM fills it for each sprint's set at the sprint's start.

## What each Status means here

| Status | Means | Who moves it there |
|---|---|---|
| **Product Backlog** | Placed (milestone, plan row, owner) but not in the current sprint. | PPM, at placement |
| **Sprint Backlog** | In the current sprint's set, not started. | PPM, at the sprint's start or when a sprint row is added |
| **In Progress** | Someone is building or writing it now: a branch, a draft, or a build exists. | **The owner**, when they start |
| **In Review** | Built and waiting on a read: a reviewer's read (Arch, HOST, CXO), a served read on beta, or xian's check. The issue says whose. | **The owner**, when they hand it over |
| **Blocked** | Can't move until a named thing happens (xian's hand, another issue, the meter). The issue says what. | **The owner** |
| **Done** | Closed with evidence (skill close-issue-properly). Closing moves it automatically. | Closing |

**The rule:** each owner moves their own issue's Status as the work moves, in the same unit as the commit or mail that moved it. Nobody moves another seat's issue except PPM in the weekly check, and then only with a comment saying why.

## The weekly check (the checkbook)

**Who and when:** PPM, every Thursday at the last fire before the sprint week turns, and at each sprint's start. Logged with its counts.

**What it flags:**
1. **Open issues with no Status**, or closed issues not at Done. Fixed on the spot.
2. **In Progress or In Review with no commit, comment or mail for 3 working days.** The owner is asked once by mail to move it or say why. PPM changes nothing.
3. **The current sprint's set against the sprint field:** each named issue in the sprint draft has the iteration set and is past Product Backlog, and no issue carries the iteration without being named.
4. **The plan against the board:** the plan's section sums equal open Production in `gh`; every open Production issue's Epic value matches its plan section; nothing is unmilestoned.

**The count it reports:** open issues by Status; the flags under 1 to 4 with their numbers.

## Baseline, 12-10 (before the first check)

- Open issues by Status: Product Backlog 440, Sprint Backlog 10, In Progress 6, In Review 3, **no Status 57**. Closed: Done 1,894, **In Review 1** (1107).
- **Fixed 12-10:** the 57 set to Product Backlog (the issues xian added to the project on 12-09 had none) and 1107 to Done. After: no open issue lacks a Status, and every closed issue is Done.
- **Stale (flag 2), handled 12-10:**
  - PPM-labelled and untouched for weeks, so moved to Product Backlog with a comment on each: 1625 (last touched 08-22), 1632 (09-25), 2184 (11-01), 2266 (11-05), 2328 (11-11).
  - **1551** (epic, per-user isolation): read 12-10, **not closable** (the 11-04 comment closed one slice; the two cross-account fixes this week and 2601 show the scope is live). Moved to Product Backlog with a comment.
  - **1391** (Web, 11-02), **1436** (Lead, 10-29) and **2264** (Lead, 11-24) are Ongoing items with no owner label. Their owners were asked by mail to move them or say why.
- **A finding for the next checks:** 324 open issues carry `owner:ppm`. Most are builds placed by PPM before 12-04, not PPM's work. Each is re-labelled to its real owner when it's next touched or named in a sprint. This isn't a bulk change.
- The 10 Sprint Backlog items predate sprint 4's set; they're re-read when the sprint field exists.
