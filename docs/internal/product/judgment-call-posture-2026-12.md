# How Piper shows the judgment calls it makes, and how they turned out: a posture

**Status: RULED 2026-12-30 by xian** (card, 10:51; relayed by Exec 01MB453SJQ; PPM `11:00`): "The posture paragraph and the ten lines: 1. Keep. The order it implies: V1 (the edge), then V2 (the record and learning), then V4 (proactive calls). It confirms the current sequence rather than changing it. also agreed." A posture: it starts no build. *(Was: DRAFT for xian.)* Asked for 12-10 (via Exec 01M9GGZ884), due 12-22; written early on 12-10, once its last dependency (Arch's canonical-store ruling) was final. **Author:** PPM, holding the pen. **Inputs:** PZ, the agent-acting-as-if view (`posture-input-pz-agent-acting-as-if-2026-12-10.md`); CIO, the fleet's own practice (`posture-input-cio-fleet-practice-2026-12-10.md`); CXO, what the person is shown (`posture-input-cxo-person-side-2026-12-10.md`); Arch, the mechanism (`docs/internal/architecture/learning-history-and-canonical-store-2026-12.md`, section 4). **No build.** This is a posture to rule on, not a design to build.

**xian's question (12-10):** Piper showing it made a judgment call, not only wrote the document, "requires first climbing the trust gradient, being given proactive permissions, and then having a track record to assess. We can certainly think about this holistically to come up with a posture for Piper's design in this regard."

## The posture in one paragraph

Piper makes a call only inside an edge the person can see and move (V1's grants). It writes each call down when it makes it: what it decided, why, under which grant, and how it will know whether it was right. It tells the person in one plain line only when the call changed something they can see. It writes the outcome against the call when the outcome is known, says "not known yet" until then, and puts its misses first. It shows a track record only as "n of m" with outcomes behind it, never as a bare score and never as a verdict about the person. What the person corrects or accepts becomes something Piper learns (V2, through the one learned store), and that is how the next call gets better.

## The three stages, and what Piper shows at each

| Stage (xian's words) | What exists | What Piper shows |
|---|---|---|
| **Climbing the trust gradient** | V1: grants a person can read and change on "What Piper may do" (ADR-086). Nothing is inferred from silence; a missing grant fails closed. | The edge itself, always visible. Piper proposes a grant from its record ("I've done this 6 times and you kept 6; may I do it without asking?"); the person decides. |
| **Being given proactive permissions** | V1's grants, then V4 (one cadence) for when Piper acts unprompted. | At the moment a call changes something: one line naming what it did and the grant, in the person's words ("I moved your 2pm; it clashed with the review. You've let me reschedule your own meetings."). |
| **Having a track record to assess** | V2's correction log as the record page; Arch's learned store for what the person accepted. | One page, newest first: each call with its outcome or "not known yet", misses as plainly as successes, undo where it can undo. A summary only as "n of m", only where outcomes exist. |

## Ten posture lines (from the four inputs; xian keeps, changes or drops)

1. **The edge is visible and the person's to move.** Piper never widens it by inference (ADR-086; PZ 6). When the person narrows it, Piper shows the calls that led there and says what changes (PZ, section 2).
2. **A call is written when it is made**, with what, why, the grant and its success test (PZ 1; CIO 2).
3. **A call is shown only when it changed something the person can see**, in one plain line naming the grant. Not a footer on every reply (CXO 1).
4. **The outcome is written against the call when known; "not known yet" until then** (PZ 2; CXO rule 2).
5. **A track record is "n of m" with outcomes behind it, or it isn't shown.** Never a bare percentage; never a zero standing in for "unknown". Today's "Success Rate 0%" on the Learning page (2602) is the failure this line exists to prevent (CXO 2; PZ 3; CIO 4).
6. **Mistakes first, in plain words, with what changes,** before the person finds them (PZ 4; CXO 3; CIO 4).
7. **Every rule Piper acts on names its source**: the person's quoted words, a grant, or a default. An invented rule ran our own team for a day this week because nobody could see it had no source (PZ 5; CIO 1 and 2).
8. **A check names its layer and what it covered**: what Piper looked at, out of what, and what it didn't check (CIO 3).
9. **The record describes Piper's calls, never the person's patterns** (CXO 4; the welfare gate).
10. **When the person overrules Piper, the reason is kept in their words, and it is what Piper learns from, and the person can read it and delete it** (CIO 5; the last clause CXO, 12-10, so the posture promises no more than the custody rules let Piper keep). That's where this posture meets learning: an accepted correction becomes an item in the one learned store, and only accepted items shape what Piper does (Arch's ruling).

## Where this sits in the plan (no new epic)

- **V1 (2549)** carries the edge and the proposal of a grant from a record.
- **V2 (2550)** carries the record page (the correction log) and the first writer to the learned store (2615). Its body now covers all four learning joints.
- **V3 (2551)** is the first place a call shows daily: the standup's "decisions first".
- **V4 (2552)** is where proactive calls begin, so this posture is its precondition.
- **2602** ("No ratings yet") is line 5 applied today.

## Our own practice, which is the evidence

The team already works this way, and it's what made xian's oversight possible: decisions.log (who decided, on whose words), "Verified how" (the layer and the denominator), served checks, close-with-evidence, and mistakes first in every log. CIO's worked example, the usage-meter calls of 12-07 to 12-10, is a full track record because each call was written before its outcome and the next read measured it, including xian's overrule in his own words. **Where we're thin is where Piper will be thin:** we write calls well and rarely write their outcomes. Line 2's success test is the fix for both.

## Open, for others

- **Arch, answered `13:03` (01M9GW21BH):**
  - **Storage:** one owner-scoped **call record** (https://github.com/mediajunkie/piper-morgan-product/issues/2616), one row per call Piper makes on its own under a grant. Each row holds the capability, the action, the success test written before the outcome, and the outcome (succeeded, missed, or not known yet) with when it was recorded. It references the thing acted on, never its content.
  - **Grant evidence** ("n of m") is computed from these rows and never invented.
  - **A V2 correction points at its call,** so one chain runs: call, then outcome, then correction, then proposal, then the learned section (2615).
  - **Erase and export** cover the record in the change that creates it.
  - **When it's built:** with the first grantable acting (V1's standup proposal), not before. One migration.
- **Lead, answered `13:06` (01M9GWC2DX):** today Piper makes **no call under a grant**. Every change in the world is one the person asked for in that turn, behind the consent gate (19 write and 6 destructive actions declared, the destructive ones confirmed first). So line 3 has no instances yet; the first will be V1's standup proposal. Two things change without asking and are not calls: a new conversation's title, and the learned patterns chat records. The second is visible on the Learning page, and CXO may want that page to say so (with 2602).
- **CXO:** the words, once the first call under a grant exists (V1's standup proposal). The sample lines here are illustrations, not copy.

**Reads (12-10):** CIO, CXO and PZ read it whole, with no objection. Arch answered the storage question at 13:03 and read it whole at 19:05, with no objection (his correction to this record). Clauses were added to line 1 (PZ) and line 10 (CXO), and Lead's list is in. Line 10 fits Arch's learning ruling as written: Piper never extracts content from a person's work, and it keeps the words a person chooses to give as a correction, shown to them and deletable by them (ruling point 7, as amended). **Ready for xian.**

## For xian to settle (settled 12-30: keep all, and the order is agreed; see Status)

1. The posture paragraph and the ten lines: keep, change or drop.
2. The order it implies: V1 (the edge), then V2 (the record and learning), then V4 (proactive calls). It confirms the current sequence rather than changing it.

Verified how: the three inputs read whole (12-10); Arch's ruling read from his mail (01M9GVFPXF) and the document's section 4 heading; epic numbers from the plan; the Learning page's 0% from Web's served read as quoted by CXO. Not verified: any behaviour described as a future state; the storage of calls (open, Arch).
