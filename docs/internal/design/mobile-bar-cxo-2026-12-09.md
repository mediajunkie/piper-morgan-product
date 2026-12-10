---
title: The mobile and tablet bar (epic 2591)
owner: CXO
status: proposed, 2026-12-09
last_updated: 2026-12-09
---

# The mobile and tablet bar

Epic: https://github.com/mediajunkie/piper-morgan-product/issues/2591. Goal, in a person's words: "A person can sign in, chat with Piper, and change their settings on a phone or a tablet, with nothing off-screen, clipped or hidden behind scrolling."

## Widths
- Phone: 390 px wide (portrait). Also read at 360 px, the narrow end.
- Tablet: 820 px portrait and 1180 px landscape.

## What "usable" means (every page named below, each width)
1. The page has a viewport tag, so the phone lays it out at its own width.
2. The page never scrolls sideways. A wide table may scroll sideways inside its own box; nothing else.
3. Nothing is clipped or sits off-screen: every field, button and line a person needs is reachable by scrolling down.
4. Text fields and buttons are big enough to touch (at least 44 px tall), and a field's text is at least 16 px so the phone does not zoom in on focus.
5. The words don't change with the width. Only the layout does.

## Pages in the bar
1. Sign-in, create account, reset password (2590 first).
2. Chat: composer visible, Send reachable, replies readable (2278).
3. Tablet layouts (1564, 1907).
4. Settings, What Piper may do, Spending limit, Usage (the person's own).

## "Degrade gracefully" for the admin pages (People, Usage overview, compose)
Desktop-first is accepted (xian, 12-09). On a phone or a tablet each of these holds:
- Rules 1 to 3 above: viewport tag, no sideways scroll except inside a table, nothing clipped.
- The page can be read, and a person can still do the one thing it is for (for People: add one person; for Usage: read the numbers). Dense multi-field editing may be awkward; it must not be impossible or lose what was typed.
- At phone width, one plain line at the top: "This page works best on a wider screen." No other word changes.

## How it is checked
- A served read of each page at each width, by a seat for the signed-out pages and by Web with the seat browser's device emulation for the rest.
- A render test at 390 px for the pages in the bar, so a later change cannot quietly break them.
- xian's read on his own phone and iPad closes the epic.
