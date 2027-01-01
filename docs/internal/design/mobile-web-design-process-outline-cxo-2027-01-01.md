---
title: Mobile web design process: outline (epic 2591)
owner: CXO
status: outline, 2027-01-01; proposal due Fri 2027-01-08
---

# Mobile web design process: outline

Epic: https://github.com/mediajunkie/piper-morgan-product/issues/2591. xian's 12-30 word (via Exec): address the mobile and tablet experience holistically, not by patching items. 1.0 needs the process as he agrees it, plus sign-in, create account and chat built to it, with the shared templates chat needs. Settings, the admin pages and the rest come after, on those templates. This is an outline for Exec by Mon 01-04. The proposal follows by Fri 01-08.

## Part 1: the process (what xian agrees first)
1. **Phone first, then mid-size.** Each screen is designed at 390 px, then 820 px portrait and 1180 px landscape. The desktop layout is what the wider widths add, not the starting point.
2. **One job per screen.** Each screen names the one thing a person came to do. What does not serve it moves to another screen or behind a control.
3. **Touch conventions as rules, not taste.** Targets at least 44 px, text fields at least 16 px, the primary action reachable by thumb, no hover-only controls, no text a person must pinch to read. Written once as a short list the templates carry.
4. **Templates that render progressively.** A page shows its frame and its main action first, then fills in. A slow call never leaves a blank page.
5. **Shared templates, not per-page fixes.** One shell (header, content, action area), one form pattern, one message list. A page is built from them. A defect found on a page is fixed in the template.
6. **Words do not change with the width.** Only layout does (the 12-09 bar's rule 5 stays).
7. **How a design is judged:** a render at each width by Web's device emulation, a render test at 390 px in CI, and xian's own phone and iPad to close. The floor (no sideways scroll, nothing clipped or off-screen) is the entry, not the finish.
8. **What the 2025 prototype gave:** five ideas (one Piper with touchpoints; design for the moment; gesture means the object; restraint in notifications; trust earned by respecting attention). They inform the process and bind nothing. A native app stays out of scope.

## Part 2: the 1.0 slice
Sign-in, create account and chat, built as the first users of the shared templates. For each: its one job, its 390 px design, what it shares with the other two, and its acceptance in a person's words. Chat brings the composer, the message list and the reply area, which are the templates most of the rest will reuse.

## Part 3: what follows
Settings and the person's own pages, then the admin pages (People, Usage overview, compose) on the same templates. The admin pages' "degrade gracefully" rule (a plain line: "This page works best on a wider screen.") stays until they are rebuilt.

## Where I need a structural ruling (Arch)
- Whether the shared shell and message list are one template layer under `templates/` or a component set, and how chat's composer and list share it with the desktop page (one template responsive, or two).
- How progressive rendering works on the server-side pages (what a page sends first).
- Where the 390 px render test lives and what it may assume.
I will ask these as questions in the proposal, with my own reading beside each.

## What I do not yet know
- The measured state of the three pages on a phone beyond the 12-30 inventory (2920, 2921 and 2922 are its evidence and stay open, unpatched).
- Lead's size for the 1.0 slice, which PPM also needs.
- Whether xian wants the touch-convention list as an ADR or a design note.

## What happens to 2591
Its 12-09 acceptance is superseded. I reword it with the proposal: floor as above, finish as the 1.0 slice judged on a phone and an iPad by xian.
