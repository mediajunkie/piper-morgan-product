# Where Piper's value sits today: a one-page read for xian

**Author:** PPM, 12-04, on xian's ask ("a need to discuss with PPM where we currently feel the core value proposition resides in what we are making so far", relayed by Exec 01M90ZSSZ5HFQX3EKB533V68R9). This is a read to talk from, not a PDR. It gives my position and says where the evidence is thin.

## My position in one line

**Piper's value is a colleague who already knows your work, across the tools it sits in, and tells you the truth about what it did.** Todos are a testbed for the hard parts of that, not the product.

## What a tester gets today that they'd miss (served on beta; each claim's source named)

1. **A standup without the prep.** What you did, what's next and what's in the way, with your meetings when Calendar is connected. It's the invitation's first concrete promise ("Does it save you the prep, and does it match your day?", letter draft 10-30). It is the one feature built to become a daily habit.
2. **Your GitHub and Calendar, asked about in your own words.** Path A was served 11-27: "what's going on in my github?" names the real repository and its open issue, and the offered next step opens it. GitHub actions are narrow and asked first: title writes land and read back (2469, served 12-01). Calendar is read-only by design.
3. **It remembers you, and you can see what it knows.** The invitation asks testers to check exactly this ("seeing whether Piper remembers any of that and lets it shape the help you get"). Through the MCP connector, the same memory answers in the chat the person already uses (PDR-005, Amendment 1: no surface is primary). PZ read it served today through xian's connector: profile, projects and GitHub issues.
4. **It doesn't pretend.** This is the least visible and the most distinctive. It says when it didn't do something (2399, 2506, 2513 this week), declines honestly instead of promising "on the way" (2488), and says how much of a document it read (2444). Most of this sprint's closes are this class. My guess is a tester only notices it in its absence, and that's when it costs trust.
5. **Documents it actually reads** (2443 and 2444, served 11-28). This is useful, but it's a thinner promise today than 1 to 4. The document-model discussion decides how much of the value lives here.

## Where todos fit

- **As product: thin.** I agree with xian's instinct. Most people bring their own tracker, and the invitation doesn't ask testers to try todos at all.
- **As testbed: valuable.** Since 955 (11-08), todos have proved most of the patterns a real assistant needs:
  - a write that asks before acting (2506's R1, today);
  - a learned preference with an undo (955);
  - a confirm that survives or honestly drops (2513);
  - a word the person said, kept verbatim (2512);
  - the same behaviour on both providers (2505 to 2510).
  
  Each of these transfers directly to GitHub writes and to anything later. That's the case for continuing to perfect them, which xian already made.
- **The cost, said plainly:** 37 of the 346 open Production issues have todo, to-do or reminder in the title (by `gh`, titles only, so an undercount). Today, most of the cohort's day went to the todo write path. That's right while it's teaching the patterns. **The test for stopping:** when a todo fix teaches no pattern the GitHub or document path will reuse, it drops to Fast Follow.
- **One product direction worth naming:** Piper reading *your* tracker (GitHub issues today; others later) rather than keeping its own list. That's where "most people bring their own" points. It's not proposed for sprint 4.

## Where the evidence is thin (what I'd want the cohort to tell us)

- **Whether any of this becomes a habit** ("gets past being a novelty", xian's own test in the letter). No tester data yet, because the invitations are held.
- **Whether memory is felt.** It's served, but no tester has had it long enough to notice it shaping help.
- **What I'd ask the first cohort, in the cohort note:** which one thing they'd miss if it went away. Their answer is the value proposition, and this read is our guess at it.

## Suggested shape for the talk

Thirty minutes, possibly beside the document discussion in sprint 4 week 1:
- Does xian's sense of the core match 1 to 4 above?
- Where do documents sit?
- Agree the stopping test for todo work.

I'd come out of it with one line for the cohort note's "what Piper is for".

Verified how: the invitation draft's "What I'd love you to try" and "What this beta is" paragraphs, read 12-04 (`docs/internal/planning/comms/beta-invitation-letter-draft-2026-10-30.md`); PDR-005 Amendment 1's heading; the open Production counts by `gh issue list --milestone Production` titles, read 12-04; the served claims are from each issue's served rows as recorded this sprint (not re-read today, except PZ's connector read at 09:01). The judgment calls (what's distinctive, the stopping test) are mine.

---

## xian's first response (12-05, in conversation with PPM; recorded by PPM `08:26`)

The opening frame: **separate the aspirational vision from what's true of the MVP, then decide the path.** His points on the one-line position:
- How does it compare with the baseline of "a well-prompted consumer AI"?
- It doesn't mention product management. Is Piper's value universal?
- A colleague who reads everything and is honest is a passive observer. The missing piece is **what Piper actually does for you.**
- Piper is an assistant: the intern, assistant or apprentice spectrum, with a path to more trust, a better grasp of what's needed, and more responsibility given by the principal.
- The line is honest about the MVP, but on its own it doesn't sound minimally valuable yet.

On the body of the read:
- **Standup as the core value experience** points at first-time UX and onboarding: Piper should offer or invite the capability most likely to become a habit. Claude alone already does briefings in several ways, so Piper has to do it in a way that's smart about the product context.
- **Learning:** beyond remembering, Piper is meant to learn. Does it yet?
- **The trust gauge** that governs how proactive Piper is: worth putting up front? Is it built or working?
- **"Doesn't lie":** frontier models are improving too. Is it a differentiator against the rising floor of generic services?
- **The document model** intersects with this, hence talking it through directly first.
- **Loop in PZ:** as a product lens, and as an agent with experience prototyping how xian would actually use Piper. PZ's cross-analysis with Piper Open counts too.
- **Todos (side discussion):** AI makes personal todo-keeping easy for anyone. OneJob is better read as a demo of an interaction paradigm, a layer over any existing task manager or unstructured data. Piper should present tasks in the person's preferred view (a OneJob-style stack, a kanban) over sources that are integrated or local, ideally with two-way sync or MCP linking. The same principle applies to documents: federate with existing paradigms rather than duplicate, fight or silo. (OneJob's first integration was GitHub, which flooded the medium; it moved to Todoist pending better filtering.)
- The hardest claims are about behaviour (habit). Those are goals to tune to.

## PPM's answers on the facts xian asked (12-05, `gh` this hour)

- **Learning:** not yet, beyond explicit teaching. https://github.com/mediajunkie/piper-morgan-product/issues/1735 (open, Production): the personalization learning loop is disconnected at every joint. What works is explicit: "make X mean Y", stored with an undo (955).
- **The trust gauge:** built, but frozen. https://github.com/mediajunkie/piper-morgan-product/issues/2135 (open, Production): no turn path records an interaction, so every account stays at Stage 1. Push-mode insights (1032, closed) exist for Stage 3 and up, so no account can reach them.
