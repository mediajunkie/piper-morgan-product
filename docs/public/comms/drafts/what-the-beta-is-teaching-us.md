---
image: ''
alt: ''
caption: ''
---

# What the Beta Is Teaching Us

*November 17 – December 3, 2026*



After a long, strange winding road, the beta opened Oct 31. Then new invitations were on hold from Nov 4 and it was another month before I lifted that hold. Most of the active testers on the beta, even now, are me and agent team (not to take away from any of the beta testers who have ventured a toe in the water so far!).

But even without too many outside human eyes on the experience yet, I am already learning a lot.

# Unblocking the stream

I've known I was the bottleneck for some time now, so we've put processes in place so that the web-testing agent (Web) can check routine things without waiting for me. But for a few days starting on November 17, after two updates to the beta, no agent read a signed-in page and no tests that would require using API credits ran. 

A setup step that was "lined up" finally happened on Friday, after which the paid-for tests began, but still it was another two days before Web finally signed in after a restart that no agent had thus far realized was needed. [Comms: my language in this paragraph is cumbersome. Can you help rephrase is shorter sentence using more plain English?]

After that the beta was updated (or a build was "promoted" to beta, as the team likes to say) five times in one day, and the testing yielded ten new issues opened and six properly closed. 

Enabling the agent to work with real pages moves much faster than trying to verify things by reading the code.

For example, the user experience agent (CXO) had proposed thirteen error messages for the setup flow, but the app instead delivered a single generic line intended for "unmarked" server errors. Seeing this happen on the real page made the error plain to the testing agent and led to a series of deeper investigations as each fix exposed the next layer of the problem (a sort of "ad hoc" application of the Five Whys ethos our process favors).

# Oddly productive on a holiday.

The morning of Thanksgiving (November 26 this year) I found myself suddenly free of a lot of other busy work and priorities and was able to dedicate a few hours, on and off, to clearing a backlog of items on this project that had been waiting for my attention, the things that really only I can do with my own two hands.

At the end of this sitting the newly rebuilt GitHub connection successfully connected and passed a verification check, the first real end-to-end connect with this architecture.

I also locked down the cadence for our two-week sprints (based on our existing Friday-to-Thursday weeks), and decreed that Piper Morgan passwords would have only a length requirement (a 15-character minimum).

I clarified upcoming priorities (invitations first, then finish the GitHub move) and by that evening we had closed the first of three key items keeping the beta-invitation on hold (narrower GitHub access).

[Comms: let's save this for an insight story: The prompt testers actually get (Nov 28 to 29) - A day of prompt tuning had measured your own long setup (7,671 characters), not the short neutral one a tester gets (830) - On the tester's version, the problem turn failed every time. Two lines describing what Piper can do with GitHub fixed it - Arch's rule: name the account and the setup length before quoting any result]

# Battening down the hatches

Testing found some more issues (a test connector inheriting access from my own account, for example) and it took a few more days to close the second of those three blockers and the GitHub App issue as a whole, and until December 3 before we had address a fix lfor two Piper accounts sharing one GitHub login.

At the end of this period, that just left consolidating on the beta address (beta.pipermorgan.ai) and ensuring that the legacy alpha address forwards to it. After we got that done, I would feel comfortable inviting the folks on the waiting list and updating the existing beta testers as to what we had learned so far.

# What we're learning so far

1. There is no substitute for looking at what the user is going to get: the real page, a real account, the actual prompt
2. My hands sets the pace for this project, so the team queues the work up for me to expedite when I have time to sit still.
3. Hosting a multi-tenant site requires a real commitment to data isolation, privacy, and security, and this matters more than any short-term deadline or goal.

In our next installment we'll get that beta open again and I hope start learning a lot more. We have beta testers interested in evaluating Piper Morgan for team adoption and I don't know if I'm more overwhelmed by the fear of letting folks down or by my budding suspicion that what I've been working on here for the past year and a half might be getting closer to ready for prime time (seaworthy? street legal?) than I had allowed myself to believe.

More to come!

---

*Next on Building Piper Morgan: [TEASE: next non-Ship post. On the calendar today that is Sat 12-19, an insight from the Nov 17 to Dec 3 mining pass, no title yet. Needs your pick and title before this goes to Docs.]*

*[Reader question, yours to write. A start: "Before you let real users in, who stands in for them, and what can't those stand-ins tell you?"]*

<br>

=====  REFERENCE NOTES BELOW. For writing only. Delete everything from this line down before publishing.  =====

## About this outline

- Outline, not a draft ("AI prompts human"). Beat headings are working labels: rename, merge or cut freely.
- Slot: Thu 2026-12-17, building, arc 4 ("now, ongoing; the first narrative near the present"), tentative per your 11-18 yes to the sketch. The title is the arc's working title.
- Dateline Nov 17 to Dec 3 picks up after the 12-12 post's material and ends at the mining pass's end. The calendar's start date was 11-06; Nov 8 to 16 is already told across Ships #069 and #070 and three insights. Move the start if you'd rather.
- Built 12-04 from the mining pass (`docs/internal/planning/comms/mining-pass-2026-11-17-to-12-03.md`).

## Sources by beat

"Nov DD lNN" is a line of docs/omnibus-logs/2026-MM-DD-omnibus-log.md. These are omnibus summaries: open the source session log before quoting anyone.

- Beat 1: Oct 31 beta (published "At Long Last, Beta"); hold Nov 4 (12-10 scaffold). Test accounts as testers: mining pass caution, Nov 25 l80, Dec 3 l167.
- Beat 2: Nov 17 l6, l52 and Nov 20 l44 (read this time); Nov 20 l46; Nov 22 l43 (restart, 07:06), l45 (five promotions, ten filed, six closed). Read this time: Nov 22 l43, l45.
- Beat 3: Nov 24 l49, l88; issue 2428 CLOSED 11-24.
- Beat 4: Nov 26 l40, l158, l41 (rulings 09:18 to 09:30, before the sitting), l63; all read this time.
- Beat 5: Nov 27 l43, l45 (read this time), l44, l186. Issue 2261 CLOSED 11-27 16:56 PT per GitHub (the omnibus says 17:05). Issue 2468 (the defect) still OPEN 12-04.
- Beat 6: Nov 28 l42, l88; Nov 29 l67. Issue 2476 CLOSED 12-02.
- Beat 7: Dec 1 l47 (read this time); issue 2342 CLOSED 12-01 23:04 PT; issue 2282 CLOSED 12-04 17:43 PT (after the dateline); Dec 3 l46, l167 (read this time). Issue 2457 is still OPEN: landed, not closed.

## Already told elsewhere

- Ship #070 "No Workarounds" and #071 "Signed In" told Nov 13 to 26 as news. Use them as context, not as the story.
- "A Deletion Can Fail Its Own Gate" (12-12) covers the ethics-check deletion, Nov 13 to 26. Leave it out here.
- Beats 3 and 6 are also insight candidates. If one runs as the 12-19 insight, cut it to a sentence here.

## Careful with these (accuracy)

- No outside tester in this window. Don't write "testers told us". Write test accounts, or the team's checks.
- The Nov 26 sitting included a password typed into the wrong place, refused and rotated. It's a custody matter, so leave it out.
- Test account names and handles stay out.
- Prompt numbers (beat 6) were measured at one layer, not served to real testers. Don't write that Piper "now declines correctly".
- The Dec 3 fix landed, but its issue is still open and it wasn't promoted until after your 22:02 yes. Re-check served status the week you write.
- Invitations went out Mon Dec 7 (Exec's log): six waitlist invitations plus the self-host note. The 12-10 post can end on that, so this one points back and may open on what the first invited testers teach.
- Status moved after the dateline (read 12-05): 2282, the front door, CLOSED Dec 4 17:43 PT, so beat 7's "what's left" is true as of Dec 3 only. Then 2457 CLOSED Dec 5 07:47 PT after your second-account check, and you LIFTED the hold Dec 5 07:52 (decisions.log, "Yes, lift!"). The 12-10 post (Open, Then Hold) now ends on the lift, a week before this one. So here, a sentence pointing back to it is enough, or end on what the first invited testers teach, if any have arrived by the time you write. Don't retell the lift.
- No issue numbers in prose.

## Status re-read 2026-12-13 (Comms, GitHub read this time)

- 2468 (the defect filed within the hour, beat 5) is still OPEN. Write "an agent filed a defect", not that it was fixed.
- 2457 CLOSED Dec 5 07:47 PT, 2282 CLOSED Dec 4 17:43 PT and 2476 CLOSED Dec 2. These match the notes above.
- The 12-12 post ("Taking Out the Tripwire") had not published as of the 12-12 STOP. Its tease points here. If it runs later than 12-17, the "already told elsewhere" line about it still holds, but check the order of the two posts.
- Invited testers since Dec 7: no count in the repo yet. No seat can read the count: it lives in the beta database, and live reads are yours (HOST, 12-13). It's on Exec's card: of the six invited, how many created an account, and did any send a chat turn, read on a stated date. Your own look at the admin Usage page answers it too. Until then, don't write that a tester has arrived.
- **Answered 12-13 (xian's read of the admin Usage page, in session with Comms):** no new invited-tester signups yet. None of the six invited on Dec 7 has made an account; every counted human account dates from Nov 5 or earlier. One test account was being counted as a person; Lead is fixing that (mail 01M9R8H3MP). So the honest line is "none of the new invitations has turned into an account yet", if you want it public. The 12-13 Tripwire post published before this one, so the order holds.
- Since the dateline, Dec 12: the Terms now name exactly what Piper asks before deleting, and every kind was checked on beta. That belongs to the Ship, not here.

## Status re-read 2026-12-16 (Comms, GitHub and logs read this time)

- Issue states unchanged since 12-13: 2468 OPEN; 2457, 2282, 2476, 2428, 2261 and 2342 CLOSED, with the dates above.
- No tester count newer than your 12-13 read is in the repo (logs and omnibus 12-14 and 12-15 searched for signup and waiting-list mentions). If you write about the invitations, read the admin Usage page on the day you write and give its date.
- The Dec 12 Terms line above needs a footnote: one case, deleting a to-do by its number, could skip the question until a fix on 12-14. Ship 073 already said so publicly. It's still the Ship's story, not this post's.

## Possible angles

- A beta with the door held is still a beta: the team used stand-in accounts to find what a stranger would have hit first.
- Measure what the user gets. Most of the weeks' surprises were the team measuring the wrong layer.
- The pace was set by your hands, and the team learned to batch for your sittings.
