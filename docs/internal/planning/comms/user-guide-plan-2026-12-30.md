# Using Piper Morgan: plan for a simple guide (proposal)

Comms, 2026-12-30. Asked by xian through Exec (mail 01MB3T799N, 12-30).

**Status: agreed (xian 12-30, Exec 01MB3VHZ1P).**
- It lives on pipermorgan.ai, linked from the app later.
- Voice: plain English, matter-of-fact, at a high-school reading level, in the product's voice. Short sentences, everyday words, no product or AI jargon, nothing that sells.
- Each chapter goes to CXO with a reading-level score, as a guide and not a gate (`guide-drafts/score.py`).
- First edition to xian Wed 01-13, with one suggestion for the site address and menu place (Web and CXO).
- Draft chapters are in `guide-drafts/`, unchecked until Web's reads.

## What xian settled (12-30, quoted in Exec's mail)

- Simple.
- What works today, not plans.
- One section per functional area.
- Published on pipermorgan.ai when ready.
- Screenshots.
- Kept up on a regular cadence.
- Modest at first.

## The one rule that makes it trustworthy

**Every sentence that says Piper does something has been checked on beta.** The check gets a date and names the seat that ran it. A claim isn't taken from code, from old docs or from memory. Each chapter keeps a short claim ledger below its text:

- the claim;
- the beta check (date, who, test account);
- the issue, if the claim describes a limit.

The ledger is what the upkeep check re-runs.

Screenshots come from a seat test account on beta. They never come from a real tester's account or xian's own data, and they never show a name, an address, a key or an invite code.

## First edition: five chapters

Each chapter answers three questions: what you can ask or click, what you get back, and what doesn't work yet.

1. **Getting started.**
   - Covers: signing in at beta.pipermorgan.ai, adding a model key, the home page and the chat, the navigation rail, the daily spending cap.
   - Leaves out: setting up a self-hosted copy. The self-host notes cover that.
2. **To-dos and reminders.**
   - Covers: adding, listing, completing and renaming to-dos, both in chat and on the To-dos page.
   - Covers reminders only if a beta check shows they work. The code has reminder handlers, but I haven't checked them on beta.
   - Limits it states plainly, while they are open:
     - a to-do added "to that project" misses the project (2910);
     - some to-do requests get answered as GitHub requests (2911);
     - to-dos don't show their project (2913).
3. **Projects.**
   - Covers: the Projects page, a project's own page, naming a project in a request ("Show me the todos in the Launch project", served per Ship 075).
4. **Documents.**
   - Covers: the Documents page (address /files), adding a document, asking Piper about it.
   - The current note is `docs/public/user-guides/features/document-memory.md`, last edited 12-12. It is a starting point only: the chapter is written from what beta serves the week it is written.
5. **GitHub.**
   - Covers: connecting it in Settings, and what you can ask (create an issue, and anything else the check confirms).
   - The error you get before connecting it, worded as served.

**Left for later editions**, each added only once it has been checked on beta:

- Standup.
- Lists.
- Learning.
- Calendar, Notion and Slack.
- The Personality page. It is being reworked (1735, option 2), and its page says it customizes replies when none of its settings is used yet (2902).
- Privacy, and "What Piper may do".
- Usage.
- Invites.

## Who does what

| Who | Does |
|---|---|
| **Comms** | Owns the guide. Writes each chapter from the beta checks, keeps the claim ledgers, runs the upkeep check, sends each edition to xian through Exec. |
| **PPM** | Says what counts as working for each area, and which areas are ready for an edition. |
| **Web** | Runs the beta reads Comms lists, on a seat test account. Takes the screenshots. Builds the site page. |
| **CXO** | Reads the words before xian does, as for any product copy. |
| **Docs** | Publishes and archives. Decides with Comms what happens to `docs/BETA_FEATURE_GUIDE.md` (see below). Keeps the guide in the docs index. |
| **Lead** | Answers fact questions about open faults. Moves nothing. |
| **xian** | Reads each edition before it is published. |

## The old Beta Feature Guide

`docs/BETA_FEATURE_GUIDE.md` says in its own banner that it describes the April build and may be behind. It also describes a command-line preferences step that hosted users can't reach. The new guide doesn't build on it.

Docs' ruling (01MB3TF3AK): the new guide replaces it. When the first edition is live, `docs/BETA_FEATURE_GUIDE.md` keeps a one-line pointer, and Docs moves its body to `docs/public/user-guides/legacy-user-guides/` and repoints `docs/user-guide.md` and the release runbook. Until then it stays, with its banner. 2897, which covers small fixes to the beta guides, stays PPM's.

## Where the words live (Docs' suggestion, adopted)

- **One source.** Markdown in the product repo, `docs/guide/`: one file per area, with its screenshots. Web renders it on the site, so there is no second hand-kept copy to drift. The site has no guide page today, so how to render it is Web's choice and cost.
- **Each page opens with a header line:** checked on beta, the date, the version.
- **Few screenshots,** because they go stale fastest.

## Keeping it current

- **Once per sprint,** in the week the sprint closes, Comms re-runs every ledger line. Comms runs the lines it can check itself, and Web runs the screenshot and on-screen ones. A line that no longer holds gets fixed, or it moves to "doesn't work yet".
- **On a promotion** that changes something a person sees, the promotion notes carry one line: "guide: <chapter>". Comms then re-checks that chapter within a day.
- PPM's "What changed" list (2439) feeds the same check once it is served.
- A new area joins only when PPM says it works and the beta check passes.
- Docs' part is publishing, the archive and the docs index. Docs runs no second check (01MB3TF3AK).
- `docs/known-limits.md` is a draft list of today's limits in Piper's words. CXO read its wording, but it was never checked on a served build. Use it as a list of things to check, not as fact.

## Timing

Exec's limits: it doesn't go ahead of the Wed 01-06 post or anyone's sprint 5 goal. Sprint 5 runs 12-25 to 01-07.

- **By 01-04:** this plan to xian through Exec.
- **01-04 to 01-08:** Comms drafts the five chapters' text and their check lists from what beta serves. The text marks each spot that needs a screenshot.
- **Sprint 6's first week (from 01-08):** Web runs the reads and takes the screenshots. CXO reads the words.
- **Wed 01-13:** the first edition goes to xian to read. Once he says go, Web and Docs publish it.

## What Web and CXO added (12-30)

- **Web (01MB3TS1N1):**
  - Rendering `docs/guide/` on the site is doable: the prebuild already copies the editorial calendar this way. Web sizes it once the chapter shape is fixed.
  - **Each edition needs one push by xian**, because a product-repo change doesn't rebuild the website. A deploy hook would be custody, HOST's to read. Unverified.
  - The beta reads come after CXO's phone and tablet pass (2591).
  - Check lists first: `user-guide-check-lists.md`.
- **CXO (01MB3TWVYQ):**
  - Plain second person in the product's voice is right. That is CXO's read, and xian still decides.
  - CXO won't pass a "Piper does X" sentence that lacks its beta check's date and seat.
  - The Documents chapter says how much of a long document Piper reads, in CXO's words, once Lead confirms the numbers.

## Open questions for xian

1. **Where it lives.** A section of pipermorgan.ai (Web suggests the path), or a page linked from the app's Help? My lean: the site, linked from the app later.
2. **Voice.** Plain second person ("you can ask Piper…"), in Piper's product voice rather than xian's blog voice. Comms writes it, and xian reads and edits. Does that fit his intent?
