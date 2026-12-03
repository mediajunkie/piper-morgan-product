---
name: review-pm-draft
description: Review PM's finished prose for a blog post (narrative or insight), from handover to distributed. Fact-check every claim against its source, flag or apply copy edits (apply only with PM's OK), run template-audit, send PUBLISH-READY to Docs, then check the served page and relay crosspost URLs. Use when PM says a draft is written ("review and edit my draft"), when admin-UI commits land on a scaffold, or when PM's prose arrives for the day's post. Not for building scaffolds (draft-blog-post) or for the Weekly Ship (Exec drafts it, and Comms fact-checks it).
scope: role-specific
version: 1.0
created: 2026-12-03
updated: 2026-12-03
concept: "Concept: docs/internal/planning/comms/blog-post-template.md (review side of the AI-prompts-human flow; added 2026-12-03, CIO consult 01M8YXYD1C)"
---

# review-pm-draft

Comms' procedure from "PM wrote it" to "it's distributed". It was written down after running it by hand twice in one week: Ship #071 on 12-01 and "Ready or Not" on 12-03 (CIO consult 01M8YXYD1C).

**Formatting rules live in `template-audit`.** This skill cites check numbers instead of restating rules.

**PM's voice is PM's.** Comms fixes facts and mechanics, and flags style. Apply edits only with PM's OK. "Please review and edit my draft" is that OK for the whole pass, and "please make your recommended changes" covers the edits already proposed. Without an OK, propose the edits as exact replacement text.

## When to Use

- PM says the draft is written, in session or via Exec
- Admin-UI commits (`content(<slug>): edit via admin UI`) land on a scaffold's file
- The day's post is due and PM's prose has arrived

The rule on PM's deadlines (xian 12-03, decisions.log): assume PM meets his own publishing deadlines unless he says otherwise. A scaffold at its pubDate means a writing day. Don't flag it as a slip or offer to move the date.

## Step 1 — Find the prose, and check nothing else moved

```bash
git fetch -q && git merge -q origin/main
git log origin/main --since="<today> 00:00" --format='%h %ad %an %s' --date=format-local:'%H:%M' --name-only -- docs/public/comms/drafts/
git -C <shared checkout> status --short docs/public/comms/drafts/
```

- Read every admin-UI commit's file, not only the one you expect. On 12-03, PM first pasted the prose into the next post's file, which replaced that scaffold. Restore a replaced scaffold from git (`git show <last Comms commit>:<path>`), keep PM's new title, and tell PM what you did and where their copy sits in git.
- Note any retitle of the next post. The calendar row may already be updated via the admin UI, so check before editing it.
- Read the whole draft once before judging any part of it.

## Step 2 — Fact-check every claim

Use the scaffold's **Sources by beat** (git history if PM deleted it) as the map, but re-open sources this turn:

- Each date, time, count and quote against its source line (decisions.log, omnibus, session log, issue). For an issue: `gh issue view N --json state,closedAt,title`.
- Each sequence claim ("the team closed that on X", "the next day", "that afternoon") against the timestamps. 12-03: an issue drafted as closed Oct 30 had closed Oct 20.
- Each attribution: who decided, who found, who asked. A rule PM confirmed isn't "the team's unasked decision" (12-03, the deploy cap). An agent's act isn't PM's, and the reverse holds too.
- Each paraphrase of a source: does it still say what the source said? 12-03: a list summary folded a database outage into "the product telling users something false".
- Background claims (versions, durations, birthdays) against earlier published posts or the repo (tags, logs).
- Anything the product does today, against what's served (PDR-102 and the "claim only what the product does today" rule). That includes Comms' own suggested wording (memory feedback_check_your_own_suggested_wording_like_a_claim).

Record each check with its source in the log. A fact you couldn't check is "unverified", not dropped silently.

## Step 3 — Edits

- **Fact fixes**: the smallest true wording that keeps PM's sentence. If PM's memory might know something the record doesn't, apply it and name it as the one to check ("change it back if your memory differs").
- **Mechanics**: typos, missing words, commas, garbled sentences, paragraph breaks, trailing or non-breaking spaces, numerals vs words in one sentence, the footer separator `---`, and the tease line form `*Next on Building Piper Morgan: "Title," in which ...*`.
- **House terms**: `blog-style-guide.md` before "fixing" any term (e.g. "Minimum Valuable Product" is deliberate). Gloss an acronym at first use (template-audit #14).
- **Flag only, don't apply**: voice and style choices (`xian-voice-tone-guide.md`). Comma splices and asyndetic adjectives are PM's style.
- **Sweeps, as flags in PM's draft** (moved here from draft-blog-post v1.x):
  - Opacity: the five categories in `blog-post-template.md` § Before you start (role names, acronyms, issue or commit numbers, in-jokes, agents as people). Checks #11, #14 and #15 in template-audit cover the mechanical part.
  - Verifiable claims: superlatives and counts need a source.
  - Pattern, PDR and ADR names checked against the document.
  - Length: template-audit #13 is a question for PM, not a defect.

Apply edits with exact-match replacements (assert each matches once), never a whole-file rewrite of PM's text. Strip trailing whitespace including U+00A0 first, or exact matches fail on admin-UI text.

## Step 4 — template-audit

Run `template-audit` on the edited file and report every check with a verdict, including N/A. A FAIL blocks PUBLISH-READY. If the fix needs PM's wording, ask. The check includes the scaffold's leftover reference notes and footer placeholders (#5).

## Step 5 — Commit, then PUBLISH-READY

1. Commit the draft (and any restored scaffold, calendar fix) with the log entry. Push, and confirm `git log origin/main..HEAD` is empty.
2. Mail Docs, cc Exec, `--type task`, subject `PUBLISH-READY: <title> (<Day MM-DD>)`. Body: path and commit, image path, the tease target and its title status, the audit result, anything Docs should know (a restored file, an odd commit). Add `Verified how:`.
3. Send Exec a one-line done-note in the same turn when PM finished something with you, such as prose, a title or an OK (xian 11-23).
4. Tell PM what changed: fact fixes first, each with its source, then the copy edits in one list, and the one edit PM should check.

## Step 6 — After Docs publishes

- **Served check** when Docs reports it live: `curl` the URL (save it in the scratchpad), unescape the HTML, and count the edited phrases present and the replaced phrases gone ("15 of 15 new, 0 of 7 old"). Say it's a text check, not a render check.
- **Calendar columns Docs asks for** (altText, caption): backfill from the draft's front matter by column name, then run `validate-editorial-calendar.py` and `build-editorial-calendar-view.py`.
- **Crosspost URLs** PM gives you: relay them to Docs, cc Exec (Docs owns the distributed row). `curl -sIL` each one first. Medium returns 403 to automated fetches, which is not a sign the post is missing. Note any platform outside the category's usual targets.

## Examples

- **Ship #071, 12-01** (Exec's draft, PM's prose via the admin UI): review sent as suggested wordings. "Please make your recommended changes" applied all seven in one commit. PUBLISH-READY 23:28, live the same night, served check 8 of 8. Miss: the review said "no semicolons" and one was there, now template-audit #8 by grep, never by eye.
- **"Ready or Not", 12-03**: "Please review and edit my draft". Prose first landed in the wrong file (scaffold restored). Five fact fixes (a close date, the deploy cap's origin, an outage mislabelled, the restarter's wording, the release date) plus copy edits. Audit 15 of 15, PUBLISH-READY 12:45, live 12:50, served check 15 of 15 new and 0 of 7 old, distributed 13:27.

## Cross-references

- Upstream: `draft-blog-post` (the scaffold). Gate: `template-audit`. Downstream: `publish-to-blog` (Docs).
- Voice: `docs/internal/planning/comms/xian-voice-tone-guide.md`. House terms: `docs/internal/planning/comms/blog-style-guide.md`.
- Syndication targets by category: `BRIEFING-ESSENTIAL-DOCS.md` table.
