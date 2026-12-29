---
image: ''
alt: ''
caption: ''
---

# Nobody Could See the Words We Wrote

*November 24–27, 2026*

# Beat 1: The principle

- Words can be written, reviewed and approved, and still never reach the screen
- Something between the words and the page can swap them out
- The only proof is the page itself, in the state the user is in

# Beat 2: Thirteen lines that never showed up

- Monday, November 24. My lead developer agent (Lead) was checking how setup's error messages looked on a real page, with the database switched off on purpose
- What showed instead: one generic error line
- The app had a catch-all for server errors. Any error not marked as meant for a person got replaced by the generic line
- So thirteen setup lines my experience-design agent (CXO) had worded never reached a page
- Lead found it by looking at the page, not by reading code

# Beat 3: Each fix opened the next layer

- The same day and the next, the chain ran on through six more fixes
- Three "couldn't be checked" lines, and the GitHub settings page's repository list
- The outage, too-many-requests and at-capacity screens
- Every "you can't do that" reply, which got a fixed status line unless marked as written for a person
- A non-admin opening an admin page by its address saw raw JSON
- Six pop-up messages that only said "Failed to…" under the title "Error"
- Six updates went out to the beta that Monday

# Beat 4: The report said it worked

- Same morning: a coding agent's report said a person would see the "couldn't start" lines when the cache server was down
- The agent had tested the functions, not the app. On its branch, the person would have seen the generic line
- Lead had passed the claim on to CXO, then corrected it once the page showed otherwise
- From then on Lead re-ran each report and looked at the page before relaying it

# Beat 5: The reviewer gets caught too

- Friday, November 27, mid-afternoon: CXO had already ruled on the words for a second line on a settings page
- Lead's look at the page found that the page never printed the field that line sat in. A pop-up said "Connect with GitHub" instead
- CXO, in their own log: "ask which field a page prints before ruling on a field's words."
- CXO ruled new words that afternoon

# Beat 6: For any team

- Copy reviewed in a document or a code review is a draft of what the user sees, not the thing itself
- Ask what sits between the words and the screen: a catch-all handler, a template, a field that never gets printed
- Look at the real page, in the failure state, before calling the words done
- Optional: the error states are the hardest to look at and the easiest to skip, since you have to break something to see them

---

*Next on Building Piper Morgan: [TEASE: next non-Ship post. Nothing is on the calendar after this one yet (checked 12-29). Fill in, or cut the line, once the next slot is set.]*

*[Reader question, yours to write. A start: "When did you last see your error messages on a real screen?"]*

<br>

=====  REFERENCE NOTES BELOW. For writing only. Delete everything from this line down before publishing.  =====

## About this outline

- Slot: Sat 01-16, insight (moved from Sat 01-02 on 12-29, since the holiday skips that weekend; Exec 01MB19K7ZA). Working title (from the 12-04 mining pass, candidate 3). Not locked. Built 12-25.
- The previous post, Sat 01-09 "A Bar Set Before the Run Keeps a NO-GO Clean", teases this one by its working title. If you retitle, that footer changes too.
- Dateline is the work period, Nov 24 to 27.
- An insight doesn't need chronology. Beats 2 to 5 run in date order because each layer was found by the one before.

## Sources by beat

- Beat 2: Lead's log 2026-11-24 l58 ("Found by rendering, filed as 2428 ... thirteen setup lines CXO worded could not reach a page. Found while rendering 2386's strings on a local server with the database port closed."). Omnibus 11-24 l49. Issue 2428, closed 11-24.
- Beat 3: omnibus 11-24 l49 (2429 to 2434 in order) and l47 (six promotions to beta on 11-24: 09:52, 10:24, 11:25, 12:30, 13:08, 15:12). Issue titles re-read 12-25: 2429, 2430, 2431, 2432 (4xx replies), 2433 (raw JSON for a non-admin on an admin page), 2434 ("pages' own failure toasts say only 'Failed to…' under the title 'Error'").
- Beat 4: Lead's log 11-24 l59 ("the 2345 agent's report said a person sees the 'couldn't start' lines when Redis is down. It tested the route functions, not the app; on its branch the person would have seen the generic line. I repeated the claim to CXO and corrected it"). Omnibus 11-24 l88. The cache server is Redis.
- Beat 5: CXO's log 2026-11-27 l210 to l213 (15:28 entry). l213 verbatim: "Lesson: ask which field a page prints before ruling on a field's words." 1 of 1 match. The toast text is from l211. Omnibus 11-27 l94 and l185.
- Quotes re-opened at source 12-25: 2 of 2 match (Lead l58 wording paraphrased in the beat, CXO l213 quoted).

## Already told elsewhere

- "Mark One Eyeball" (11-28, Nov 15 work): look at delegated work yourself. Same family. This piece's angle is different: a layer that rewrites the words after they're written and reviewed.
- Ships 070, 071 and 072 don't tell this chain (grepped 12-25). Ship 071 mentions "Honesty about connection status", a different change.

## Careful with these (accuracy)

- "A claim from an agent's report is not a render" is the omnibus's heading for Lead's lesson (Docs' summary, 11-24 l88), not Lead's own words. Don't quote it as Lead's.
- 2429, 2430 and 2431 are still open (re-read 12-25). Each is on main and on beta since Nov 24. They stay open because no seat can force an outage on beta, so those states rest on local renders and tests. Safe: "fixed and shipped". Not safe: "verified on the live beta in every failure state".
- 2432, 2433, 2434 closed (11-24, 11-25, 11-25). 2428 closed 11-24.
- The mining pass said the chain was "resolved by Nov 25, 08:06". The omnibus (11-25 l6) says only that 2433, 2434 and an unrelated item "closed or landed by 08:06", and GitHub has 2434 closing 08:37 PT. Avoid a single "done by" time.
- Counts: thirteen lines (Lead l58). Six fixes after the first (2429 to 2434). Six promotions on 11-24.
- Agents are they/them. The coding agent in Beat 4 was a subagent Lead dispatched, so "a coding agent", not "Lead".
- Who found what: Lead found 2428 and the toast. CXO's catch in Beat 5 is a self-correction recorded in CXO's own log.

## Possible angles

- The principle in a line: approved words aren't shipped words until you've seen them on the page.
- A closing thought: the failure screens are where your product talks to people at their worst moment, and they're the screens nobody looks at.
- B plot (optional): the same day a different update broke the setup wizard's password-mismatch message for 37 minutes on main, and Lead's look at the page caught it before beta (omnibus 11-24, theme 5). Same lesson from another side.

## Left out on purpose

- Issue numbers, commit hashes and the guard mechanics (marks, the 99 marked raises, the class move). Engineering detail.
- Arch's request-model rule (11-24 14:38). A different lesson.
- The 2438 password-rules item (Nov 25 to 26). A separate defect, found later.
