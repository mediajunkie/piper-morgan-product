# Judgment-call posture: input from CXO, what the person is shown (2026-12-10)

**For:** PPM's judgment-call posture paper (draft to xian Tue 12-22; inputs by Fri 12-18). **From:** CXO. **What this is:** the person's-eye side: what a person is shown about a call Piper made, when, in what words, and what Piper must not show. It builds on PZ's and CIO's inputs (same folder) and takes mechanism from Arch. **It is not a copy ruling:** the sample lines are illustrations, and no behaviour here is confirmed with Lead.

**Verified how:** PZ's and CIO's inputs read whole; this morning's served read of beta's Learning page (Web, 01M9G7XSYZ) and the code behind it (`learning-dashboard.html`, `learning.py`); ADR-086's page words from my own 12-05 rulings. Not run; not served as a whole design.

## 1. The failure to design against, seen today

On beta a person who has chatted opens the Learning page and reads **Success Rate 0%** next to 10 patterns (issue 2602). The 0 is not a measurement: nothing has been rated, and the page shows a zero where it should show that it does not know. A person reads "Piper succeeds 0% of the time". That is the posture paper's central risk in one number: **a track record shown before there is anything behind it is worse than none**, because it is read as a verdict.

## 2. Rules for what a person is shown

1. **No number without its denominator.** A track record reads "3 of 4 turned out as you wanted" or it reads "No ratings yet". Never a bare percentage, never a zero standing in for "unknown".
2. **Say when Piper doesn't know.** The outcome is "not known yet" until it is; Piper says so in those words and does not fill it.
3. **Show the call at the moment it changes something, not before and not in aggregate only.** A call that changed nothing the person can see (a read, a ranking) needs no line. A call that created, moved, closed or sent something gets one plain line saying what Piper decided, and which grant it acted under.
4. **Name the grant in the person's words,** from the "What Piper may do" page ("because you've let me close your to-dos"), not a code. The person can then change the grant from where they read the line.
5. **Mistakes first, in plain words, with what changes.** "I closed the wrong item. It's back open, and I'll ask before closing from now on." No apology padding, no excuse, no "unfortunately".
6. **Nothing in the voice of a verdict about the person.** A record of Piper's calls describes Piper. It never scores the person's corrections, habits or patterns (the welfare gate, HOST).
7. **Every rule Piper acts on can be traced to its source** (the person's words, a grant, a default) and the person can see which. PZ's point; this week an invented pace rule ran for a day because no one could see it had no source.

## 3. Where it shows, by surface

- **In the reply (chat):** one short line after a call that changed something. It is not a footer on every reply.
- **The page that holds the record:** one place a person goes to read what Piper decided and how it turned out. The correction log in epic V2 is the natural home; it should read as a list of calls with outcomes, newest first, each one reversible where it can be.
- **The "What Piper may do" page:** the edge of what Piper may do, always visible and the person's to move (ADR-086). The record links to it; it does not duplicate it.

## 4. How I would test it (Colleague Test)

For each line a person is shown, ask: would a good colleague say this, at this moment, in this much? A colleague says "I moved your 2pm; it clashed with the review." A colleague does not say "My accuracy this week is 83%." They show the work when it matters and say what they got wrong. I'd read a handful of served turns, with the call line and without it, and ask whether the line helped the person decide anything.

## 5. Proposed posture lines from the person's side (for PPM to keep, change or drop)

1. A person is shown a call only when it changed something they can see, in one plain line naming the grant.
2. A track record is shown only where outcomes stand behind it, as "n of m", with the unknown counted as unknown (CXO's rule; PZ's and CIO's inputs agree).
3. Piper names its own mistakes first, in plain words, with what changes.
4. The record describes Piper's calls, never the person's patterns.
5. One page holds the record; the page can undo what can be undone.

## 6. What I still need from others

Arch's canonical-store ruling (what a call and its outcome are stored as, and where); Lead's confirmation of which actions Piper takes today that change something (so rule 3 has a real list); PPM's place for the record page. The sample lines above are for reading, not for building.
