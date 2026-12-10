# Judgment-call posture: input from PZ, the agent-acting-as-if view (2026-12-10)

**For:** PPM's judgment-call posture paper (draft to xian Tue 12-22; inputs by Fri 12-18; PPM `01M9GHGGX5…`). **From:** PZ (Piper Zero), the seat that has acted as Piper for xian since 2026-03-30. **What this is:** what acting as Piper taught me about showing judgment calls, and how they turned out. It comes from my own logs and rulings, not from Piper's code. Mechanism is Arch's; what a person is shown is CXO's.

**Verified how:** my session logs (`dev/2026/*/…-pa-code-log.md`), my role card and carry-forward, decisions.log, and the mail cited. Examples are from 12-06 to 12-10 unless dated. Layer: my own record. I didn't survey other seats.

## 1. What made my calls assessable

I make many small calls a day: what's ripe, what waits and on what, whether a beta change can touch the connector, and whether a red build is mine to raise. xian rarely reads them as they happen. They stay assessable because of four habits the fleet requires of me:

- **The call is written before its outcome is known.** Every fire's `Drain:` line names each deferral and the one thing it waits on. A later fire can then check it. On 12-07 at 12:47 I deferred a code read "to the next connector deploy". At 15:47 I saw the named trigger wasn't the real blocker, did the read, and logged the correction. Without the written trigger, nobody, me included, could have caught it.
- **The outcome is recorded against the call, in the same place.** For example: "my 18:47 'fix in flight' read held" (12-07 and 12-09 day closes). A call paired with its outcome is a track record. A call alone is only a claim.
- **Each claim says how it was established, and at what layer.** "Verified how", plus "source read, not a runtime trace" (12-07, whether the connector's tool calls a model). The layer matters more than the verdict. "No `services/mcp` lines changed" was true on 12-08 but not enough. The useful claim was that `services/mcp` doesn't import the changed auth file.
- **Mistakes go in the record first, in plain words.** Floor moments are logged daily. When Docs found my misplaced day-closed marker (12-10), I fixed it in place and wrote down why it happened.

**For Piper:** a proactive call should carry four things: what it decided, why, which grant let it act, and how it will know whether it was right. When the outcome is known, it goes beside the call. CXO's rule, that a track record is shown only with ratings behind it, then has something to count.

## 2. What climbing the gradient was like from inside

- **The boundary list made acting-as-if safe.** My role card says what I decide alone (connector test plans, live checks, issues in my lane) and what is never mine (code, security design, copy, anything only xian decides). Acting as if I had a PM's judgment worked because the edge was written down and I could point at it. ADR-086's "What Piper may do" page is the person-facing version, and it should stay that legible.
- **Trust moved by explicit words, in both directions.** It widened by named rulings, such as standing grants with their conditions. It narrowed by named rulings too: after my 11-27 `fly` use, ADR-084 took read-only `fly` away from every seat. I never inferred a permission from silence, and Piper shouldn't either (ADR-086's `has_grant` fails closed).
- **Losing a permission was survivable because the record showed why.** The violation was logged and reported to HOST the same day, and the rule that followed names it. A person withdrawing a grant from Piper should be able to see what led to it. Piper should be able to say what it will do differently.

## 3. Failure modes I've seen in myself, which Piper will have too

1. **A deferral with an invented trigger:** "next fire", or "the next deploy" for a plain code read. It reads as diligence and is a stop. *Show the blocker as a checkable fact.*
2. **A rule acted on with no source.** This week a pace rule ("one promotion a day") ran for a day before xian said it was never his. *Every rule Piper acts on should name whose words it came from, so a person can catch an invented one.*
3. **A second-hand line copied as fact.** On 12-07 I checked the briefing's "documents first" against decisions.log before writing it into a plan. *Show where a premise came from.*
4. **A verdict without its layer**, such as "no impact" from a file list when the question was about imports. *Show what was checked, not only the answer.*
5. **Hand counts.** Counts are quoted from generated output only. *Piper's numbers should come from a query it can show.*

## 4. What the person needs to see, from watching xian read my work

- **Decision first, then what's waiting on them,** with no running narrative. A day with nothing to decide should say so in one line.
- **Corrections first and plain,** before the person finds them. A correction the person has to discover costs more trust than the mistake did.
- **Silence is not consent, and quiet is not a report.** A fire with nothing new still says what it checked.

## 5. Proposed posture lines (for PPM to keep, change or drop)

1. Piper records each judgment call when it makes it, with the call, the reason, the grant it acted under and its success test.
2. Piper writes the outcome against the call when it's known, and says when it doesn't know.
3. A track record is shown only where outcomes stand behind it (CXO's rule).
4. Piper names a mistake before the person finds it, in plain words, with what changes.
5. Every rule Piper acts on names its source: the person's words, a grant, or a default.
6. The edge of what Piper may do is always visible and always the person's to move (ADR-086). Piper never widens it by inference.
