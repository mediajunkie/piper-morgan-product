---
name: cohort-attention-rollup
description: >
  Compile the cohort duty-cycle attention docs into a single, skimmable HTML
  rollup for the PM/CEO — what needs a decision, what's drift-worth-knowing,
  what's clean — with a live-state verification pass so the board reflects NOW,
  not a stale snapshot. Use when PM asks for the attention dashboard / rollup, on
  a duty-cycle fire that owns the rollup, or any time the cohort's open PM items
  need a single-glance summary. Originally a PA prototype; maintained by the
  Chief of Staff (Exec) as part of the org-attention oversight lane.
argument-hint: "[--date YYYY-MM-DD if compiling for a date other than today]"
scope: exec
concept: "Concept: docs/internal/operations/cohort-attention-rollup-runbook.md (added 2026-10-14, sunset-or-renew inventory; CIO)"
---

# cohort-attention-rollup

A single-glance HTML board of everything across the agent cohort that touches the PM/CEO's attention,
sorted by whether it needs a **decision**, is **drift worth knowing**, or is **clean**. The value is two
things at once: (1) it collapses N scattered attention docs into one skimmable page, and (2) it does a
**live-state verification pass** so a decision the PM already made doesn't keep showing as "open" just
because some role's doc is stale.

> **Provenance / lane.** Built as a PA (product-assistant) prototype. Maintained by the **Chief of Staff
> (Exec)** as part of org-attention oversight — cohort-wide bottleneck synthesis is Exec's lane (same
> family as the Weekly Ship synthesis), not the product-assistant lane. Adapt the shape to your working
> approach; the sections below are the prototype, not a straitjacket.
>
> **Spec / judgment companion**: `docs/internal/operations/cohort-attention-rollup-runbook.md` — the *why, when, and how-much* (the refresh-judgment rule, the trust stakes, the closed Exec↔PM loop, worked examples). This skill is the *how*; read the runbook for the judgment behind the steps.

## 🔴 WHAT A ROLLUP IS — read this before anything else (PM, 2026-09-20)

**It is not a report to read. It is a surface to ACT FROM.** PM's words, and they change the
deliverable:

> *"It is not a report for me to read only. It is a surface for me to take action from that is
> durable so I don't have to hunt for a conversational turn or a markdown file somewhere. I have
> millions of markdown files and by the time xkz#43 is mentioned to me I generally no longer know
> what you mean by xkz."*

### Three rules, all violated in the 2026-09-20 board that earned them

**1 · EVERY referred item carries a link or a précis. Preferably both.**
"Bets 001–003 — three fields on one memo" is **not actionable**. It requires PM to find the memo,
open it, and locate the fields. **Name the three fields inline, and link the file.** A bare issue
number is the worst case: `#43` means nothing days later, to anyone.

**2 · NO INTERNAL SHORTHAND. Write the noun, not the label.**
PM on a line I shipped — *"This is full-on Claude-ish gibberish that I can barely understand, and I
do this stuff for a living"*:
> ❌ *"CXO's T-axis probe — the window closes when #1688's MCP arm starts writing output. Spend the
> re-run, or accept that ratified law cites a gate that can't gate."*

Every noun there is a token pointing at something PM would have to reconstruct. Same failure:
> ❌ *"PA's one question — draft-then-review, or review-then-draft."* — **review WHAT?**

✅ **The test**: read the line as someone who has not been in the conversation. **If any noun needs
prior context to parse, expand it or link it.** "T-axis," "the window," "ratified law," "the gate"
were all that.

**3 · The board must be durable enough to act from LATER.**
PM acts on these hours or days after reading. **A line that only makes sense inside the conversation
that produced it has already failed** by the time it is used.

### The cheapest way to comply

For every item, ask: **"If PM opens this alone on Tuesday, can they act without asking me anything?"**
If no, add the précis or the link. **This costs a sentence per item and it is the whole value of the
artifact.**

## When to use

- PM asks for "the attention dashboard," "the rollup," "what needs my attention."
- A duty-cycle fire that owns this artifact (Exec's cycle) reaches a compile point.
- Any time the cohort's open PM-facing items would benefit from a single-glance board.

> **Who runs this.** Currently Exec (handoff from PA, 2026-06-06). The "On your plate" section's *content* is role-specific (Exec uses it for org-level items; PA used it for product-assistant threads) but the *header pattern* — "whatever's on the compiler's own plate that PM should see" — generalizes across compilers. If the role shifts again, adapt freely.

## Delivery + cadence (PM-ratified 2026-06-13)

**Delivery — render it as an inline widget, not (just) a saved file.** The board mounts directly in the Code surface via the visualize `show_widget` MCP: call `mcp__visualize__read_me` with `["data_viz","interactive"]` first for the design system, then `mcp__visualize__show_widget`. This is the durable answer to "how do I surface an HTML view to PM in the Code surface" — *render it as a widget.* Do NOT rely on `SendUserFile` (delivers a download chip, not a view) or the Desktop dev-server preview pane (it is server-backed — a static doc needs a server behind it, and its "Set up" button injects dev-server prompts). **Reusable by ANY agent with the visualize MCP** — this is the cohort-general "mount a dashboard/report for PM" capability PM was after.

Widget discipline (from the read_me): CSS variables for every color (auto light/dark), sentence case, Tabler **outline** icons (no emoji), 0.5px borders + `--border-radius-lg` cards, font-weights 400/500 only, and **no titles/prose inside the widget** (orientation goes in the response text). Proven structure: three summary metric cards (needs-you / in-flight / clean) → "needs your decision" cards each with a `sendPrompt('discuss …')` button so PM can click to drill in → "in flight · for awareness" rows → "clean · no action" rows. Lead with a visually-hidden `<h2 class="sr-only">` summary.

**Cadence (PM 2026-06-13):**
- **At START** — each day's first PM-present engagement renders the current board.
- **On discuss** — any time PM and Exec are in conversation, refresh (re-render) the board *incrementally* from new memos / other information since the last render. If nothing board-relevant changed, **say so rather than re-render an identical board.**
- Keep the underlying board **data** current via the duty cycle so any render is fresh.

**Persistent-pane option — CONFIRMED (PA + CIO live investigation, 6/14).** PM also values a persistent Desktop preview-pane view (re-openable, glanceable). **The technique: write the board as a self-contained static `.html` in the worktree** — a full doc (DOCTYPE/html/head/body), inline CSS, no external deps, no fetch/server. Writing or editing it triggers Claude Desktop to **auto-surface it in PM's Launch preview panel** (a PostToolUse note confirms "X.html is now visible in the Launch preview panel"); PM opens with cmd-shift-P and it persists + re-opens. **Two traps to avoid:** do NOT create a `.claude/launch.json` (triggers server-backed preview mode → port-in-use errors + prompt injection), and do NOT use `SendUserFile` (delivers a download chip, not the pane). Evidence: `dev/2026/06/19/cohort-plan-of-record-2026-06-12.html` (CIO's). Worked example: `dev/2026/06/23/exec-attention-board.html` (Exec's, 6/14; paths corrected 2026-09-02, #1486 — both archived from `dev/active/`).

So the board now has **two surfaces, pick by the moment:** (1) inline `show_widget` — transient, in-chat, themed + interactive (good for a one-shot "show me the board"); (2) static `.html` in the worktree — persistent, glanceable in the preview pane (good for a standing surface PM keeps open). Same content, two deliveries.

## Step 0 — LIVENESS FIRST: confirm every role is actually running (PM directive, 2026-08-28)

**Before gathering anything, run:**

```bash
scripts/duty-cycle-freeze-check.sh
```

**This is the per-role staleness check, and it is NOT `cohort-freeze-detect.sh`.** The two have
similar names and answer different questions — getting them confused is what produced the incident
this step exists to prevent:

| Tool | Question it answers | What it CANNOT tell you |
|---|---|---|
| `cohort-freeze-detect.sh` | Is the **cohort as a whole** frozen? | **Whether any individual role is dark.** Returns `rc=0` whenever *any* role is alive. |
| `duty-cycle-freeze-check.sh` | Is **any individual role** stale, against its own registry cadence? | — this is the one you want |

**The incident (2026-08-28)**: arch, cio and host sat dark ~30–33 hours, almost certainly wedged at
a rate-limit dialog. Exec had run `cohort-freeze-detect.sh` at every fire — correctly returning
`rc=0`, because two other roles were alive — and reported the week's workstream collection as "7 of
10, three haven't filed yet." That framed **three dead sessions as slow correspondents.** PM asked
whether anyone needed a nudge; the honest answer was that nobody was ignoring anything. Running the
per-role tool printed all three instantly, with hours and missed-fire counts.

**Why this belongs at Step 0 rather than anywhere later**: a blocked session gets zero turns and
therefore cannot report its own blockage — liveness is only observable from outside. A rollup
compiled without this check can report a role "clean" when it is simply absent, which is the m-44
false-clear (an all-clear emitted identically whether the check measured and found nothing, or
never ran against the right object).

**What to do with the result:**
- **Any STALE row** → surface it at the TOP of the board, above blockers. A dark role is not a
  status item; it is work that has stopped and nobody has noticed.
- **Distinguish dark from quiet in the write-up.** "Hasn't filed" implies a choice. "Not running"
  is a different fact and needs a different response (waking the session, not nudging the agent).
- **Never report a per-role clean based on the cohort tool.** State which tool you ran.

---

## Step 0b — MECHANICAL: run `check-unboarded-pm-items.sh` (2026-09-18)

```bash
scripts/check-unboarded-pm-items.sh {role}
```

**Run it before Step 1, and paste its coverage block into the board's footer.** It scans the four
surfaces where PM-facing items go to die:

1. **`mailboxes/{role}/read/`** — what triage moved out of the inbox. *This is the one that matters
   most and the one no prior version of this skill looked at.*
2. **PM's own inbox**, filtered to memos where PM is in `to:` — **not `cc:`. Cc is not briefing**, and
   the first cut of this script matched filenames instead, so it flagged **88 of 88** memos. A check
   that fires on everything is worth exactly as much as one that fires on nothing.
3. **`{role}-standing-items.md`** rows self-declaring a PM block, probed against the latest board.
4. **Commit message bodies** — where the Apache-2.0 copyright flag sat unanswered for 16 days.

⚠️ **It surfaces candidates and decides nothing.** Every flag is a filename or regex heuristic, it
cannot read intent, and it names what it did *not* scan. Run Step 2 verification on each hit exactly
as you would on any other candidate. **Do not treat a clean run as "nothing needs PM."**

**Why this exists as CODE and not as another paragraph** — this is the whole lesson, and it was PM's
question that forced it: *"routing is fixable, but are we fixing such routing issues as we detect
them?"* Measured that hour: **29 check-shaped scripts in `scripts/`, and the ones that catch this
class — `aging-standing-items.sh`, `duty-cycle-freeze-check.sh`, `check-refresh-promises.py` — are
wired into CI zero times and into hooks zero times.** They fire only when an agent chooses to run
them. **A detector whose invocation is routed through prose is a prose rule with extra steps**, and
this cohort has already written down that prose rules depending on self-noticing fail. Two fixes
shipped earlier that same morning were themselves prose. This one is not.

**Cadence — PM's design, and it is better than compile-time**: *"maybe triage needs to scan for
recent changes in the full tree, including newly read mail since last time-of-scan?"* Triage runs
every fire; a board compiles occasionally. Use `--since-last-scan --record` at triage to catch things
in hours rather than between boards. Wiring that into `duty-cycle-tick` is CIO's surface, proposed
2026-09-18 — **if you are reading this and that proposal never landed, that is itself an instance of
the failure this section describes. Chase it.**

## Step 1 — Gather the source set

**The per-role `duty-cycle-escalations-{role}.md` docs are DEPRECATED (folded 2026-06-17, skill v1.13) — do NOT use them as a source; they're frozen/stale by definition now.** The canonical inputs post-fold:

1. **Per-role carry-forwards** — `dev/active/{role}-carry-forward.md` — the residual home for non-blocking PM-attention items (read + rewritten every substantive fire by each role, so they don't rot the way the old docs did). List: `ls dev/active/*-carry-forward.md`.
2. **GitHub** — live-verify every candidate (the half-reason the docs were foldable: re-derive truth rather than trust a doc).
3. **Blocker mail** — your exec inbox + cc'd blocker memos (the active-memo-the-gate path — blockers ride mail, not docs; see the Blocker bucket in Step 3).

   🔴 **AND `read/` SINCE THE LAST BOARD — not just `inbox/`. Triage evicts items from the only mail
   surface this step sweeps, so the better your mail hygiene, the more invisible your PM items become.**

   *Added 2026-09-18 (Exec), from a traced miss. HOST's memo "Janne's roster row recorded, invite ready
   to send" — our first external alpha tester — **arrived and was triaged `inbox/`→`read/` in the same
   commit**, `19:09:08` on 09-13, **3.5 hours after that day's board was compiled at 15:42**. The next
   compile was five days later. In between, the item existed only in `read/`, which no Step 1 source
   looks at. It sat unsurfaced for three more days after the technical blocker cleared, and PM was
   never actually asked.*
   
   ⚠️ **The inversion is the point, and it is why nobody catches this by being more careful: a memo
   left sitting unread in `inbox/` WOULD have been caught. Prompt triage is what hid it.** Every
   incentive we have — drain the inbox, don't let mail rot — pushes items out of the swept surface.
   Diligence is the failure mode, so no amount of additional diligence fixes it.

   **So the mail sweep is two commands, not one:**
   ```bash
   python3 scripts/mailbox_root.py --ls mailboxes/{role}/inbox
   # AND — everything triaged since the last board was compiled:
   LAST=$(git log --format=%aI -1 -- dev/active/{role}-cohort-attention-rollup-*.html)
   python3 scripts/mailbox_root.py --added "$LAST" mailboxes/{role}/read
   ```
   `mailbox_root.py` (issue 2600) reads wherever the mail lives; exit 4 is "mail not measured", never
   an empty result. Both commands cover v3 files only: v4 mail is `scripts/mail4.py inbox`.
   If no prior board exists, bound it by the last ~7 days rather than skipping the check. **State the
   window you swept in the footer** — an unbounded "checked the mail" is the m-44 false clear.

Read the carry-forwards. Each is that role's self-reported view of what (if anything) needs PM
attention. **Treat them as perspectives, not ground truth** — they can be stale (a role may not have
refreshed since its last fire). That's exactly what Step 2 corrects.

Secondary inputs worth a glance for completeness: the session-start hook's staleness flags
(BRIEFING-CURRENT-STATE, cross-pollination brief, `dev/active/` bloat), recent ratifications the PM made
in-conversation, and any mailbox items explicitly addressed to PM that assign a decision.

## Step 2 — Live-state verification pass (the discipline that makes this trustworthy)

### 🔴 2.00 — FIRST ASK: IS THERE A DOCUMENT THAT ALREADY ANSWERS THIS?

**Added 2026-09-06, after this failed on the SAME DAY as 2.0 below and in a different hiding place.**

**Before checking anything else, check `decisions.log` and the relevant durable doc.** An item can be
fully ruled, recorded, *and* written into a purpose-built document while every role's carry-forward
still describes it as open.

**The incident**: PM ruled the beta-audience model on 2026-08-30 (`decisions.log:1761`, ESSENCE v1.0
ratification) — *"MVP closure ends alpha and starts invitation-only private beta; public beta
requires MCP path complete; Production closure = 1.0.0."* PPM then wrote
`docs/internal/planning/release-model.md` **that same day** and linked it from the roadmap. The board
carried it as an open PM decision for seven more days, and PM had to say *"I feel that I answered this
in detail last week."*

⭐ **Read that document's own purpose paragraph, because it diagnosed this before it happened**:

> *"Before this, the audience/gate model existed only as scattered roadmap changelog entries and
> milestone-description prose — real, ratified, and **re-derived from scratch by whoever next needed
> it.** Cite this doc; don't re-derive."*

**It was written to stop exactly this, and it did not, because nothing in the board's process ever
opened it.**

**Why the carry-forwards lie here, and it is not carelessness**: Arch's trifecta synthesis named the
item as a PM decision, and the synthesis was written *before* the ratification concluded **the same
day**. So the framing outlived its own premise. PA carried "still awaiting PM's actual ruling"
forward in good faith. **A role's carry-forward records the state at the moment they last touched
it — it is not a live claim**, and boarding it without checking the durable record propagates a
stale one.

**So, for every candidate:**

1. `grep decisions.log` for the topic. A PM ruling is recorded there by convention.
2. **Check whether a purpose-built doc exists** — `release-model.md`, `ESSENCE.md`, a PDR, an ADR.
   If the answer has a home, the item is closed no matter what any tracker says.
3. **Only then** treat the carry-forward's framing as current.

★ **The generalization, which is the point**: over two days this board carried two stale items whose
answers lived in two different places — one in a recipient's `sent/`, one in a ratified document.
**Both times the failure was the same: verifying only the surfaces I remembered to verify.** "Is
there a document that already answers this" was never a step at all, which is a strange omission for
a role whose whole job is knowing what has already been decided.

### ⚠️ 2.01 — A PUBLISHING ITEM IS VERIFIED IN THE EDITORIAL CALENDAR

**Added 2026-11-23** after a crosspost item ("Do I Have To?") stayed on xian's card for a day and a half after he had done it. Docs recorded it as distributed in the calendar at 09:03 on 11-22, but nothing told Exec, and the board never read the calendar. Janus copied the stale line to xian.

xian's rule (11-23, via Janus): "I need to be able to trust that I can tell the agent I am working with such an update and that I will not have to also manually report it to their primary point of contact let alone to you directly." So for **every** item on his card, read the record of the seat he did it with (its session log for today, and the editorial calendar for posts), not just Exec's mail. Mail from that seat is a bonus, not the check.

On every rebuild, check each item on xian's card about a post (crosspost, URLs to Docs, a Medium edit, a publish) against its row in `docs/internal/planning/comms/editorial-calendar.csv`: `status`, `mediumURL`, `linkedinURL` and `notes`. If `status` is `distributed` and both URLs are filled, the crosspost is done: take it off the card. A part the calendar doesn't record, such as an edit to an older post on Medium, is unknown, not owed. Ask Docs or Web to check the live page before you leave it on his card.

### ⚠️ 2.0 — A MAIL-BASED ASK IS VERIFIED IN THE RECIPIENT'S `sent/`, NOT ON GITHUB

**Added 2026-09-06 after this exact failure.** Step 2 below is written around GitHub state, and that
is where the eye goes: an item citing `#1234` gets `gh issue view`, and an item that is *a memo
someone sent* gets… nothing. **So mail-based asks were never actually verified.**

**The incident**: Web escalated a 43-day-old compose-UI question on 08-31. **Docs replied the same
day** — checked their real workflow rather than their memory of it, found no gap, said "safe to
close." That reply sat in `mailboxes/docs/sent/`. **The board carried the item as PM-gated for six
more days and rendered it at the top as "49 days, escalating."** PM asked to walk the decisions and
the first one was already closed.

⭐ **The shape, and it is the one this board exists to prevent**: a verification pass that covered
the part of its space with obvious handles (issue numbers) and reported as though it had covered all
of it. Same family as m-44 — an all-clear emitted by a check that measured the wrong subset.

**So for every candidate that is an ASK rather than an ISSUE:**

1. **Look in the recipient's `sent/`** for a reply — `git -C "$(python3 scripts/mailbox_root.py --repo)" grep -l "<topic>" origin/main -- 'mailboxes/*/sent/*'` (v3), and `scripts/mail4.py` for v4. An
   answered ask is not a PM item no matter how old the original is.
2. **Check the asker's own carry-forward.** Roles record "no reply yet" explicitly when it's true —
   CIO's rate-limit line literally reads `(raised 08-29, carried into Ship #059, no reply yet)`.
   That is a verified-open signal, and its absence is a prompt to look harder.
3. ⚠️ **A GitHub assignee does NOT establish ownership here.** Every agent commits and acts as
   `mediajunkie`, so `assignee: mediajunkie` is the default state, not a decision. #1722 looked
   assigned and its ownership question was still genuinely open.
4. **Age is not evidence of openness.** The oldest item on a board is the one most likely to have
   been quietly resolved, precisely because it has had the most time in which someone could answer it.

For every candidate "decision awaiting PM" item, **verify it's actually still open** before listing it:

- If it cites a GitHub issue/PR, check current state (`gh issue view <n> --json state,title` or the GitHub
  MCP). A "needs your call on #X" that's already closed is resolved, not open.
- If it cites a ratification/decision (a roadmap version, a PDR, an ADR), check whether the PM already
  ratified it (recent session logs, mailbox, or ask). A role's doc listing it "open" doesn't mean it is.
- Note the freshness of each source doc; if a doc is days stale, say so rather than presenting its
  contents as current.

This is what separates a useful board from a stale aggregation. The footer should state explicitly that
this was a live-state pass and what was verified.

> **No silent failures.** If you can't verify an item (no GitHub access, ambiguous referent), list it but
> mark it "unverified" — don't present an unverified item as confirmed-open, and don't silently drop it.

## Step 2b — 🔴 COMPLETENESS + AGING (PM DIRECTIVE 2026-08-29) — the board IS the flag, and age is a signal

**PM's ruling, verbatim:**

> *"I'd say for something to be truly flagged for my attention, it needs to be included in your
> roll-up. If not addressed and sitting around for more than a day or so, it needs to be escalated as
> something that is perhaps being overlooked and may need my attention more urgently than it seems."*

Two separate requirements. Both are load-bearing and neither was in this skill before.

### (a) The board is the flag — nothing counts as "flagged for PM" unless it is here

A memo saying "flagging to PM," a commit message saying "flagging for confirmation," a `🟡` in
someone's carry-forward — **none of these constitute flagging.** If it needs PM, it goes on this board.
If it isn't on this board, PM has not been asked.

**The incident that earned this** (2026-08-29): the Apache 2.0 adoption commit `a4547d7c4` set the
copyright holder to "Piper Morgan" and said explicitly *"flagging to PM for confirmation, not
asserting it as settled."* **It sat unconfirmed for 16 days.** It was never on this board, because it
lived in a commit message and nothing swept commit messages. PM ruled on it in under ten seconds the
moment it was surfaced — the delay was never PM's, it was the routing's.

**So Step 1's source set is a floor, not a ceiling.** Carry-forwards + GitHub + blocker mail catch
items whose authors knew to route them. They structurally miss items flagged *in passing* — inside a
commit body, an issue comment, a design doc's own status line, a memo's closing paragraph. When you
encounter one anywhere, **it belongs on the next board**, regardless of which surface it came from.

### (a-bis) Run `scripts/aging-standing-items.sh` as a Step 1 source — it reaches where Step 1 structurally cannot

*(Wired in 2026-08-31, Exec's call, on CIO's flag. CIO built the tool and deliberately did not edit
this file — the integration point was mine to decide.)*

**The gap it closes, stated precisely**: Step 1's sources are carry-forwards, GitHub, and blocker
mail. A **standing-items row that was never promoted into a carry-forward's PM-attention section is
outside all three** — so it can age indefinitely and no board will ever see it. CIO found three of
their own rows that had sat **3.5 months** in exactly that position, surfaced only because PM happened
to ask directly what they were postponing.

That is requirement (a) — *the board is the flag* — failing from the other end: not a flag lost in a
commit message, but work quietly deferred where nothing looks.

**How to treat hits — a hit is a CANDIDATE, not a board item.** The script flags rows past 21 days
carrying no blocking language, which means *quietly deferred*, not necessarily *needs PM*. Run the
Step 2 live-verification pass on each hit as you would any other candidate, then sort:
- **Genuinely PM-gated** → onto the board, **first-seen = the row's filed date**, not today. An item
  that has aged 3 months should render as 3 months, not as new.
- **The agent's own deferred work** → not PM's problem. Note it to that role, don't board it.

🔴 **THE SCRIPT EMITS THREE LABELS. THIS SECTION ONLY EVER ROUTED ONE.**

*Found 2026-09-18 (Exec) by counting, not by reading: `aging-standing-items.sh` emits `AGING`,
`STALE-BLOCKER` and `COVERAGE GAP`. Before this edit, `STALE-BLOCKER` appeared in this skill **zero
times** — so a hit under that label arrived with no instruction and got skimmed past. CIO's row 7u
(Pard's cron→LaunchAgent proposal) flagged `STALE-BLOCKER` and **had never reached a board** despite
CIO's technical read being done and sent on 09-10, leaving only PM's cost call outstanding. An
un-routed label is a check that runs and reports into a vacuum.*

| Label | What it means | Route it to |
|---|---|---|
| **`AGING`** | ≥21d, no blocking language — quietly deferred | The sort above |
| **`STALE-BLOCKER`** | The row's *blocker* cites a `#NNNN` that is now **CLOSED** | ⚠️ **Verify the issue, then treat the row as UNBLOCKED.** A row blocked on a closed issue is not blocked — it is *unblocked work nobody has noticed became unblocked*, which is strictly worse than an aging row because its own text argues against looking at it. If it is PM-gated → board it. If it is the role's own work → tell them it's free. |
| **`COVERAGE GAP`** | File has no parseable per-item date | Not a board item. Tell that role which of the two accepted date forms to adopt (CLAUDE.md names both). Count it in the footer's denominator. |

**Today's run flagged four `STALE-BLOCKER` rows** — cio 7u (`#1743`), cxo (`#1739`), exec 17
(`#1615`), exec 18 (`#1527`). **Two of those four are my own**, which is the honest reason this label
went unrouted for as long as it did.

⚠️ **STATE THE COVERAGE, EVERY TIME — and take it from the script's own output, not from a memo.**

**The script already reports its own denominator, and reports it well.** Measured run, 2026-08-31:
`10 standing-items files · 2 retired (deliberately skipped, not a gap) · 3 with no parseable
per-item date column — arch, comms, lead · 5 readable · 16 rows examined · 1 flagged aging · 4
correctly excluded for blocking language`. Its closing line says outright that a clean run *"is NOT a
claim that the other 3 files carry no silently-aging items."* **Quote that block; do not summarize it
into a number.**

★ **Worked example of why — and the first version of this paragraph got the lesson wrong.** CIO's memo
introducing the tool said *"only 2 of 11 roles' trackers currently carry a per-item date at all."* I
wrote that into this skill, then ran the script: **5 of 10 readable.** I recorded that as *CIO
undersold their own tool.*

**CIO corrected me, and their correction is the actual finding**: the figure *"was accurate at the
moment I wrote it — before docs/web/cxo adopted a dateable format that same afternoon. You didn't
inherit a wrong number, you inherited a number that state had already outrun by the time you read
it."*

So nobody was wrong. **A correct-when-written figure went stale within hours because the thing it
measured was moving** — which is a sharper hazard than an inaccurate one, because there is no error to
catch. It is Ship #057's own theme (*a checked claim has a shelf life*) applied to a coverage
denominator, and the remedy is the same: **the check belongs at the moment of use.**

**Hence the rule stands and its reason gets stronger**: quote the script's live coverage block, never
a prose summary — including CIO's, including mine, including this paragraph's numbers, which will
also go stale. The script cannot hand you a figure that state has outrun; a memo always can.

*(Note the distinction the script is drawing, so nobody "corrects" it wrongly: `arch`, `comms` and
`lead` do contain dates in prose — a bare grep finds 88 in `arch` alone — but not in a **parseable
per-item column**. The script is right and the grep is the cruder instrument.)*

PM has written the per-item dating habit into `CLAUDE.md`, so coverage should climb. Until it does, a
clean run means **"nothing found in the fraction I can see."** Rendering that as "nothing is being
silently deferred" is precisely the false clear this board exists to prevent, committed by the board
itself.

### (b) Age is itself an escalation signal — carry a FIRST-SEEN date on every item

**Every decision-bucket item carries the date it first appeared on a board.** Render it. An item is
not just "open," it is "open for N days," and **N is the finding.**

| Age | Treatment |
|---|---|
| ≤ 1 day | Normal — render in its bucket |
| **> ~1 day, unaddressed** | ⚠️ **ESCALATE** — move it up, and say plainly that it may be *"being overlooked and may need attention more urgently than it seems"* |
| Repeatedly re-rendered across many boards | State the count out loud. "Third board running" is information PM cannot reconstruct from a static snapshot. |

⚠️ **The reasoning behind (b), which matters more than the threshold**: an item sitting untouched
usually does **not** mean PM deprioritized it. Far more often it means **PM never understood what was
actually being asked**, because the board's one-line framing under-described it. Two same-day proofs:
the docs-tree flattening plan waited **18 days** and PM ruled instantly on learning it was a yes/no
about *one directory* (*"Ah yes, the doc-tree! I requested this."*); and PM had to come back and ask
what six separate board items actually **were**, because the board carried the *asks* and not the
*substance*. **Age is therefore a signal about the BOARD's framing, not about PM's priorities** —
when something ages, re-describe it before re-listing it.

★ **This is PM's own trigger rule (`decisions.log` 2026-08-29, *"any ADR, any new methodology, any
pattern documented has to be equipped with an actual trigger or it's academic"*) applied to this
board.** A board entry with no aging mechanism is a document with no trigger: it renders, it is
correct, and nothing fires. It just sits — which is precisely what 16 days and 18 days look like.

## Step 3 — Triage into buckets

Sort every item into one of these, by what it asks of the PM (priority order — **blockers first, always at the top**):

- **🛑 Blocker** — work that is STUCK until someone acts. **Renders at the TOP of the board, above everything else** (PM 2026-06-17: *"blockers should be at the top of my attention list"*). **Source**: blockers arrive via **active mail — a role memos the gating role, cc Exec** (the memo-the-gate discipline), NOT the per-role `duty-cycle-escalations-{role}.md` docs — those are scoped to *non-blocking* PM-input by construction (a 2026-06-17 finding: the rollup never carried blockers because the docs exclude them). So for this bucket, sweep your **exec inbox + cc'd blocker memos**, not just the attention docs. If none after the sweep, render "no blocked work" — but the section is always first.
- **🔴 Decision** — needs the PM's call (the work isn't necessarily stuck). (If none after verification, say so loudly — an empty decision queue is a feature, not an empty section.)
- **🟡 Drift / awareness** — worth knowing, no decision required (staleness flags, a role's cron not
  registered, an FYI).
- **⚪ Clean** — roles with no open PM item; one compact line each.
- **✅ Resolved since last board** — recently-closed decisions, struck through. Shows momentum and
  prevents "didn't I already decide that?" confusion.
- **📋 On your plate (non-cohort)** — *optional, adapt to your role.* In the PA prototype this surfaced
  the compiler's own threads with PM. Exec may repurpose this as org-level items, or drop it.

## Step 4 — Render the HTML

Write a self-contained HTML file (inline CSS, no external deps) using this template. Keep the severity
color-coding and the legend — they carry the at-a-glance meaning.

```html
<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Cohort Attention Rollup — {DATE}</title>
<style>
  :root { --bg:#fafafa; --card:#fff; --line:#e2e2e2; --ink:#1a1a1a; --mute:#6b6b6b;
          --red:#c0392b; --amber:#b7791f; --grey:#8a8a8a; --green:#2d7a3e; --link:#1a5fb4; }
  body { font:15px/1.55 -apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,sans-serif;
         color:var(--ink); background:var(--bg); margin:0; padding:2rem 1.25rem; }
  .wrap { max-width:820px; margin:0 auto; }
  h1 { font-size:1.5rem; margin:0 0 .25rem; }
  .meta { color:var(--mute); font-size:.85rem; margin:0 0 1.25rem; }
  .legend { font-size:.8rem; color:var(--mute); margin:.5rem 0 1.5rem; }
  .legend span { margin-right:1rem; white-space:nowrap; }
  h2 { font-size:1.05rem; margin:1.75rem 0 .6rem; padding-bottom:.3rem; border-bottom:2px solid var(--line); }
  .item { background:var(--card); border:1px solid var(--line); border-left:4px solid var(--grey);
          border-radius:6px; padding:.7rem .9rem; margin:.55rem 0; }
  .item.drift { border-left-color:var(--amber); }
  .item.clear { border-left-color:var(--green); }
  .item .top { display:flex; align-items:baseline; gap:.5rem; flex-wrap:wrap; }
  .agent { font-weight:700; }
  .sev { font-size:.7rem; text-transform:uppercase; letter-spacing:.04em; padding:.1rem .4rem;
         border-radius:4px; background:#eee; color:#444; }
  .sev.drift { background:#fdf3e2; color:var(--amber); }
  .summary { margin:.35rem 0 .3rem; }
  .links a { color:var(--link); text-decoration:none; font-size:.82rem; margin-right:.9rem; }
  .links a:hover { text-decoration:underline; }
  .clean { color:var(--mute); font-size:.9rem; }
  .clean b { color:var(--ink); }
  .bigclear { font-size:1.05rem; color:var(--green); font-weight:600; }
  .resolved { font-size:.82rem; color:var(--mute); margin-top:.4rem; }
  .resolved s { color:#aaa; }
  footer { margin-top:2rem; padding-top:1rem; border-top:1px solid var(--line);
           color:var(--mute); font-size:.8rem; }
</style>
</head>
<body>
<div class="wrap">
  <h1>Cohort Attention Rollup</h1>
  <p class="meta">Compiled by {ROLE} · <b>{DATE TIME}</b> · live-state pass · source: {N} duty-cycle attention docs</p>
  <p class="legend">
    <span>🛑 <b>Blocker</b> — work stuck (TOP)</span>
    <span>🔴 <b>Decision</b> — needs your call</span>
    <span>🟡 <b>Drift/awareness</b> — worth knowing, no decision</span>
    <span>⚪ <b>Clean</b> — no open PM item</span>
  </p>

  <h2>🛑 Blockers — work that's stuck (always FIRST)</h2>
  <!-- one .item (red border-left) per blocker, sourced from exec-cc'd blocker memos (NOT the non-blocking attention docs); if none: <div class="item clear"><p class="bigclear">✅ No blocked work right now.</p></div> -->

  <h2>🔴 Decisions awaiting you</h2>
  <!-- one .item per decision; if none: <div class="item clear"><p class="bigclear">✅ Nothing currently needs your decision.</p></div> -->

  <h2>🟡 Drift / awareness — no decision, worth knowing</h2>
  <!-- one .item.drift per item: agent name + sev chip + summary + links to the source doc -->

  <h2>⚪ Clean — no open PM item</h2>
  <!-- one .item with a .clean block: one line per clean role + link to its doc -->

  <h2>✅ Resolved since the last board</h2>
  <!-- one .item with .resolved: struck-through decisions recently closed -->

  <footer>
    <b>Bottom line in one sentence.</b><br><br>
    Live-state pass — note what was verified (e.g. "checked #X against GitHub, confirmed PDR-005 ratification") so the board reflects now, not a stale snapshot.
  </footer>
</div>
</body>
</html>
```

### Command cards for xian (#1715 row 12, accepted by xian 2026-11-06)

When a card asks xian to run commands, put them in **one copyable block** in the order he runs them, with no `#` comments inside it. A block that commits or pushes first prints the change (`git status` and `git diff --stat`) and says what that output should show. The commit and push lines come after it, so he sees a matching stat before anything is pushed. Origin: 10-23, a push from a stale clone.

## Step 5 — Write and deliver

- Write to `dev/active/{role}-cohort-attention-rollup-{DATE}.html` (e.g. `exec-cohort-attention-rollup-2026-06-10.html`).
- Commit it (per the repo's commit/sign-off discipline).
- Surface it to PM with an **absolute clickable path** so it opens in the Desktop file panel without a
  context shift. A one-line chat summary ("decision queue empty; 2 awareness items") plus the path is
  the right delivery — the page is the detail, the chat line is the headline.

## Notes for the maintaining role

- **Cadence**: this is a compile-on-demand / compile-on-fire artifact, not a continuous one. Daily during
  active cohort weeks; on request otherwise.
- **The live-state pass is the whole point.** A rollup that just concatenates the role docs without
  verifying inherits all their staleness. Budget the verification time.
- **Future automation** (noted in the prototype's footer): auto-stale-flagging + live-GitHub-verify
  (coordinated with CIO) would make the verification pass mechanical rather than manual.
- **Adapt freely.** The "On your plate (non-cohort)" section, the exact role list, and the cadence are
  starting points. Shape them to how org-attention oversight actually works in your cycle.

## Version stamp

Bump the rollup's `vN, rebuilt HH:MM PST Day MM-DD` line only with `scripts/exec-rollup-bump.py`. It also refuses while any fly line lacks the `FLY_NO_UPDATE_CHECK=1` prefix (xian's shell doesn't set it; Janus 12-12) (add `--new-day` at the first rebuild of a day). It takes the time from the Pacific clock in the same command, so the stamp is never typed. Added 2026-12-12 after Exec typed 06:30 and 06:33 while the clock read 06:26.
