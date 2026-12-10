---
image: ''
alt: ''
caption: ''
---

# Stop the Presses!

*November 4–7, 2026*

In the first week of beta testing, a trusted advisor who had also explored the alpha sent detailed feedback on some challenges they had run into during setup and some observations they had made. This alone was extremely valuable, and when they agreed to hop on a call with a screenshare this became even more useful.

As I walked them through connecting their Piper Morgan account to their GitHub account, I was alarmed to see my GitHub username on the green authentication button and asked that we pause the process there so I could investigate. One of the prerequisites for opening the private hosted beta was ensuring that connect accounts were isolate by tenant (user) and could not leak to others. 

On review, it turned out that I was misreading the screen, and my username appeared where it did because I had set up the GitHub "app" for connecting to Piper Morgan under my personal account there, but the fact that it disconcerted me persuaded me that it might alarm or confuse an ordinary user (who's "mediajunkie"?). 

Along the way we did find a potential edge case that could leak a credential, so I held up further beta invitations until we could be sure things were locked down tight and that a regular person could feel comfortable using Piper.

# Beat 1: Your name on someone else's screen (Nov 4, 12:37)

- On a call with a tester, you saw our GitHub connection showing your own login, as if your credentials were "hard-wired"
- The fear: one user's connection reaching another user's account
- The beta had opened four days earlier

# Beat 2: Contain, then look (Nov 4 afternoon)

- The agents checked whether any page could show another user's name. None could
- Lead put in a fail-closed guard, served on alpha by 13:39
- You read GitHub's own permission page and concluded the name came from there: very likely no crossing
- A 16:06 check of every readable connection found none mapped to your login
- You ruled that the isolation work lands before any new invitation

# Beat 3: The hold (Nov 4, 19:31)

- Your words: "tenancy: 1, 2, and 5 are must-do P0 issues. the other two matter but are P1s and don't jump the line. no more invitations going out till we sort this. no design partners yet. no lawyer lined up yet."
- Exec's record: "No invitations of any kind go out until this is sorted."
- Ten minutes later: "trust me, the alpha is over. the beta has started. the alpha ended when the MVP milestone closed."

# Beat 4: The actual fix for what you saw (Nov 4 evening)

- GitHub's permission page names the app's owner, and the owner was your personal account
- You created a GitHub organization and moved both connection apps into it by 20:49, then tightened the callbacks by 20:56
- Arch then found a real gap in how the callbacks were checked, and it went on the must-fix list

# Beat 5: Writing down what "sorted" means (Nov 5 to 7)

- Nov 5: alpha should redirect to beta ("yes, alpha should now redirect to beta (imho)"), one front door before the first invite
- Nov 6: "lift the hold" became a sprint goal
- Nov 7: the invitation policy was accepted. It names three things that hold invitations: tenancy (whose work is whose), overreach (asking for more access than needed) and the front door
- It treats rough edges as known issues, not reasons to hold
- Its own line: "An invitation is a promise to a stranger that their work stays theirs."
- And its last word: "xian says go. Silence isn't a go."

# Beat 6: Where it stands now (re-check the week you write)

- As of 12-05: all three things that held invitations are done. The narrower GitHub access and the published GitHub App closed by Dec 1. The single front door (one public beta address, the old alpha address forwarding to it) closed Dec 4 at 17:43, after your three setup steps
- Dec 5, 07:43: your own last check passed (a second account of yours was refused a GitHub login your first account already holds)
- Dec 5, 07:52: you lifted the hold ("Yes, lift!"). Next, the invitation note goes out from your own mailbox
- That's your ending: a month of holding the door, then opening it yourself. Re-check before you write whether the first invitations have actually gone out, and say only what has happened

---

*Next on Building Piper Morgan: [TEASE: next non-Ship post. On the calendar today that is Sat 12-12 "A Deletion Can Fail Its Own Gate" (working title). Needs your final title before this goes to Docs.]*

*[Reader question, yours to write. A start: "What would make you stop letting new people in, even when nothing has actually gone wrong?"]*

<br>

=====  REFERENCE NOTES BELOW. For writing only. Delete everything from this line down before publishing.  =====

## About this outline

- Outline, not a draft ("AI prompts human"). Beat headings are working labels: rename, merge or cut freely.
- Slot: Thu 2026-12-10, building, arc 3 (tentative per your 11-18 yes to the sketch). Title is the arc's working title: confirm or retitle before Sat 12-05's footer teases it.
- Dateline: the beats run Nov 4 to 7, and beat 6 now ends on the Dec 5 lift. Either keep "November 4–7" and treat beat 6 as a coda, or widen it to "November 4 – December 5". Your call.
- Correction to the calendar's sketch note: it wasn't a sign-in page, and a tester didn't report it. You saw your own login on GitHub's permission page during a call with a tester.

## Sources by beat (8 of 8 quotes re-opened at source)

"Nov DD lNN" is a line of docs/omnibus-logs/2026-11-DD-omnibus-log.md. "dl NNNN" is a line of decisions.log.

- Beat 1: Nov 4 l46.
- Beat 2: Nov 4 l157 (guard), Nov 4 l46 and dl 3040 (permission page), dl 3072 (16:06 check, isolation first).
- Beat 3: Exec's Nov 4 log l227 (your words, verbatim), dl 3083, dl 3085 (an agent recording your words).
- Beat 4: Nov 4 l46-48, dl 3095.
- Beat 5: dl 3102 (recorded), dl 3135, dl 3175, PDR-008 l16 and l40.
- Beat 6: issues 2342 (GitHub App, CLOSED 12-02), 2261 (narrow scope, CLOSED 11-28), 2282 (one public host, CLOSED 12-04 17:43 PT per GitHub, after xian's three provider steps finished 17:37), read 12-05. Lift recommendation: `docs/internal/planning/invite-lift-memo-2026-12-04.md` (PPM via Exec), whose last condition, 2457's second-account check, passed 12-05 07:43 (2457 CLOSED 12-05 07:47 PT per GitHub). Hold LIFTED 12-05 07:52, decisions.log (Exec relaying xian: "Yes, lift!"). The cohort note is HOST's text, sent by xian (PDR-008 3.3). Not yet confirmed sent as of 12-05 12:19: it is with you to edit and send (HOST's log). Separately, two self-host invitation notes (HOST's draft, CXO passed) are on your card, so the first invitations may include self-hosted ones. Re-check which went out, and to how many people by role, before beat 6 says anything about them. UPDATE 12-07 (Exec's log 11:23 and 12:41): invitations went out Mon Dec 7. xian sent the self-host note to one tester and invitations to all six waitlist people, each with its own code. The waitlist is now empty. Counts are by role only, with no names (rule 8). CONFIRMED 12-09 (Exec 01M9E7JQMQ, from Exec's 12-07 log 10:01 "xian: update sent (14)"): the update to existing testers went first, Mon Dec 7, reported by 10:01 (exact minute not recorded): 14 testers, the cohort note carrying your "What Piper is for" paragraph. So the Dec 7 order was: update to 14 existing testers, the self-host notes, then six waitlist invitations. Counts by role only. Earlier: the callback gap, disconnect-really-revokes and email authentication closed by 11-19.

## Already told elsewhere

- Ship #068 "Whose Connection Is It, Anyway?" told Nov 4 as news.
- Ship #069 "Off-Limits by Default" covered the narrower access.
- "At Long Last, Beta" covered Oct 31.
- This post's untold side is the reasoning: why a scare that turned out small still stopped the door, and what "sorted" has to mean.

## Careful with these (accuracy)

- Not a sign-in page, and not the tester's report. Say "GitHub's permission page".
- No crossing was found. Don't imply a leak happened. The fear was reasonable, and the checks came back clean.
- Don't name the tester or quote the page's title line (it carries your GitHub login).
- The hold is 19:31 (Exec first wrote 19:36, then corrected it).
- "no lawyer lined up yet" is your aside. Keep it or cut it.
- Status will move. Re-check beat 6 the week you write.
- No issue numbers in prose. The policy is PDR-008 internally. In prose, "our invitation policy".

## Possible angles

- An invitation is a promise. The hold covers only what would break that promise.
- Four days after the beta opened, you stopped the invitations, and that was the beta working.
- The scare was smaller than it looked, and the hold stayed anyway. The fix for what you saw took an evening. The hold was about everything that look made you check.
