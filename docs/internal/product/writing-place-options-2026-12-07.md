# A better place for xian to write: options (12-07)

**Author:** PPM, on Exec's ask (01M9914GAZ). **Kind:** an options note, not a build. **Inputs:** Comms 01M991AAK6 (the current path and where it bit), Docs 01M991BFGK (the file contract), the website's compose page read on `main` (`src/app/admin/calendar/compose/ComposeApp.tsx`). CXO's and Web's reads are folded in when they arrive.

**xian's standard (12-07):** "the kind of editing experience that Medium and Ghost provide: a very clean experience that's WYSIWYG and that still can handle the right file formats on the backend … both the ease of navigating through the interface and being able to write with a clear mind."

## 1. What he uses today, and where it gets in his way

**Today:**
- Comms builds a beat outline at `docs/public/comms/drafts/<slug>.md`.
- xian writes over it on the website's admin compose page. Each save commits to the repo through GitHub's API, with a 30-second autosave and a guard against overwriting someone else's commit.
- *Corrected `12:14` (Web 01M991TH87):* the body isn't a bare text box. It has a Source / Split / Preview toggle (split by default) that keeps the cursor. The preview is a small hand-written converter, so Preview may not match the published page. The title is already the page heading ("Edit title" changes the calendar row's title). Image, alt and caption are separate fields, so the editor holds only the body. That means a WYSIWYG pane only has to round-trip body Markdown.
- Comms reviews, and Docs publishes.

**Where it bites** (Comms' log):
- **Wrong file.** On 12-03 his prose landed in the next post's file and replaced its outline; Comms restored it from git. Today he pasted into the wrong form while looking at the next post.
- **The file name isn't the title.** A retitle has to change the heading and the calendar row too.
- **Outline and prose share one file.** The reference notes sit under a break line that he deletes before publishing.
- **Pasted text** carries non-breaking spaces that break later edits.
- **The calendar is a separate page,** so "which post is this, and which is next" isn't beside the writing.
- **It isn't WYSIWYG.** He writes Markdown beside a preview that may not match the published page.

**The contract any option must keep** (Docs, Comms):
- the same Markdown file, with its front matter (image, alt, caption), heading and dateline, at the same path;
- each save a visible git commit;
- the calendar's columns not owned by the editor;
- no database of posts (that would be a migration, not an editor).

## 2. Candidates

| | A. A WYSIWYG editor inside today's compose page | B. A git-backed CMS beside it | C. A practice: a local WYSIWYG Markdown app |
|---|---|---|---|
| **What** | Swap the text box for an open-source rich-text editor that reads and writes Markdown (for example Milkdown, TipTap with a Markdown extension, or MDXEditor). Everything else on the page stays. | An open-source CMS that edits Markdown files in the repo through GitHub (for example Decap CMS, Keystatic or TinaCMS), at its own admin address. | xian writes in a Markdown app with live WYSIWYG (for example Typora, or Obsidian's live preview) on a local copy of the drafts folder, and a sync step commits. |
| **Meets "Medium/Ghost-like"** | Yes, in the writing pane. Navigation fixes come with it (below). | Mostly. Each has its own editor and its own admin frame. | The writing, yes. Navigation is the file list. |
| **Keeps the file contract** | Yes, if the editor's Markdown round trip is faithful. That's the one real risk, and it's measurable. | At risk. Each CMS reformats front matter to its own schema, and it's a second admin over the same files. | Yes, the files are edited in place. |
| **Commits per save, conflict guard** | Kept: today's save path is untouched. | Its own. Our guard doesn't apply. | By hand, or a sync tool on his machine. Easy to forget. |
| **Cost** | Libraries are free and open source; the cost is build time in the website repo (Web). | Free open-source cores; TinaCMS has paid hosted tiers. *Prices unverified.* | Obsidian is free; Typora is a paid licence. *Prices unverified.* |
| **Custody (HOST)** | None new: the same token as today's page. | New: a GitHub OAuth app or token with write access to the website repo. | A git credential on his machine; nothing new on the server. |
| **Smallest first step** | Web tries one library on three recent drafts and checks the saved file is byte-identical except for the prose he changed. | Configure one collection for `drafts/` and look at what it does to front matter on one save. | He tries one app on one draft this week. |

## Additions after the team's reads (`12:14`)

**From CXO (01M991T9E4), for the writing experience:**
1. **The first-edit confirm names both posts and defaults to neither.** It reads: `This isn't the post scheduled for {date}. You opened "{title opened}"; the next post is "{title next}". Edit "{title opened}"?` with `Edit this post` and `Go back`. It asks once per open.
2. **The save status never lies.** It says `Saved` only after the commit succeeds. On failure: `I couldn't save this. Your text is still here. Try again.`
3. **A retitle says what else it changes** (the heading and the calendar row) before it saves.
4. **Strip non-breaking spaces on paste,** not only on save.
5. While he writes, the page shows only the title, the slot, the text and the status. The notes panel is closed by default.

**From Web (01M991TH87), sizing:**
- **Already there:** the title as the heading.
- **New work:** the date, the slot and "next up"; the wrong-post confirm; the non-breaking-space stripping. These are small, one change in one file with its tests.
- **The WYSIWYG swap is bigger than "swap the text box".** The body is wired into autosave, the local draft copy, the conflict diff and the reconcile. A serialiser that rewrites untouched text would make every autosave a visible git diff.
- **So the test is byte for byte on untouched drafts:** open, save, and the diff must be empty. A library is a new dependency, so its license and bundle size are part of the first step.

**The round-trip set (Comms 01M9920RQN and 01M9922AKX, Docs 01M9921HWN):**
- `the-voice-of-a-denial` (blockquotes);
- a Weekly Ship (070 or 071: lists, links, headings);
- `ready-or-not` (the footer separator and italic lines);
- `a-record-is-not-a-delivery`;
- **a copy** of `open-then-hold` (an outline with nested bullets, a raw `<br>` and the break line; a copy, because xian writes into it this week);
- a planted copy with non-breaking spaces. Its only diff should be the stripped spaces.

## 3. Recommendation

**A, plus four navigation fixes, done in that order:**
1. **The navigation fixes come first.** They're small, and three of the four misses above are about where he is, not how the text box looks.
   - Show the post's title, date and slot as the page heading, read from the calendar row, with "next up" beside it.
   - Make it hard to type into a post that isn't the one he opened, by confirming on the first edit of a post other than the day's.
   - Put the outline's reference notes in a side panel instead of in the body.
   - Strip non-breaking spaces on save.
2. **Then the WYSIWYG pane:** one library, chosen by Web's round-trip test on three real drafts. If none round-trips faithfully, stop and say so; B doesn't fix that either.
3. **C is a fine stopgap this week** if he wants one. It costs no build, and nothing about A depends on it.

**Why not B:** it adds a second admin and a new write credential to edit the same files, and it fights the front-matter contract the publish script depends on. Our own page already does the hard parts (commits, the conflict guard, the calendar link). What it lacks is the writing surface and the wayfinding.

**Who:** Web builds it in the website repo. Comms and Docs check the file contract on the round-trip test, CXO the writing experience, and HOST confirms no new credential. Low priority against the beta watch, per Exec.

Verified how: read `ComposeApp.tsx` on website `origin/main` (text box with preview, GitHub-API save, 30-second autosave, conflict guard); Comms' and Docs' mails read whole. The candidate tools, their features and prices are from general knowledge and are **unverified**. Web's first step checks the chosen library.
