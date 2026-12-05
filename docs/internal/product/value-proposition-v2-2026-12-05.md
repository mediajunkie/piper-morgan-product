# Piper's value proposition, v2: vision, what's true today, and the path

**Author:** PPM, 12-05. It replaces the one-line position in v1 (`value-proposition-read-2026-12-04.md`, which keeps xian's first response and the facts). **Inputs:** xian's response in conversation (12-05) and PZ's lens (01M93GKKB4, corrected by 01M93GM2QK). PZ's answer on xian's values is still to come and gets folded in when it arrives. Facts carry a source. Judgments are PPM's and say so.

## 1. The vision

**Piper Morgan is an assistant for people who own a product.** It does the routine work of keeping your picture of the product true, and it earns more responsibility as it learns how you work.

- **The job (from PZ's week, confirmed by xian):** "tell me what's actually true right now" (what's live versus merged, what moved, what's stuck) and "tell me before it bites" (risk at a handoff, a commitment aging past its date). The product-management part is knowing *which* truths matter.
- **The relationship:** intern, then assistant, then apprentice. The principal grants trust and responsibility. The assistant learns the principal's way of working and their values, and is given more to do. PZ is the existence proof: skunkworks projects, then the MCP feature itself (xian, 12-05).
- **Who it's for:** people doing product work, not everyone. It's also for people who can't, or shouldn't have to, build for themselves the structure xian built to make PZ effective (xian, 12-05).
- **How it sits in your world:** it presents your work the way you like to see it (a one-at-a-time stack, a kanban, a briefing) over the sources that hold it (GitHub, your tracker, your documents, things kept locally), federated rather than copied. The OneJob paradigm is one such view, not a separate product (xian, 12-05). The same principle is the bridge into the document-model discussion.

## 2. What's true of the MVP today (served on beta, or recorded otherwise)

| Vision element | Today | Source |
|---|---|---|
| "What's true right now" | **Partly.** A standup with what you did, what's next and what's in the way, plus meetings when Calendar is connected. GitHub reads in your own words (Path A, 11-27). Honest declines and a "couldn't read it" line instead of a silent gap. | v1 read; 2151; 2488 |
| "Before it bites" | **No.** Nothing ages commitments or flags a risk at a handoff for the user. Nothing wakes on its own: no turn starts unprompted. | 2236's record; 1032 unreachable |
| Does things for you | **Small, asked-first writes:** todos, a GitHub title or issue, a repo link. Each asks first or says plainly what it did. | 2506, 2513, 2467 |
| Learns how you work | **Only when told.** "Make X mean Y" is stored with an undo. The learning loop is disconnected at every joint. | 955; https://github.com/mediajunkie/piper-morgan-product/issues/1735 |
| Earns trust, takes more on | **Built, frozen.** Every account stays at Stage 1; proactive insights unlock at Stage 3, which no one reaches. | https://github.com/mediajunkie/piper-morgan-product/issues/2135 |
| Tells the truth about what it did | **Yes, by code.** Action reports come from the code that acted, never the model's narration. It survives a model change. | ADR-080; 2513 |
| Federates your sources | **Reads only** (GitHub, Calendar). No tracker, no presentation choice, no two-way sync. | — |

**PPM's verdict, which xian shares:** honest, but not yet minimally valuable as an *assistant*. The two missing joints, learning and trust, are what make it one.

**Against the baseline of a well-prompted consumer AI:** PZ says it plainly: "I am the well-prompted consumer AI." What made PZ useful was the structure around the model, not the model:
- a durable trail;
- standing items with triggers;
- hooks that refuse mistakes;
- a role card.

So Piper beats the baseline only where it supplies that structure without the person building it:
- state the person can see and correct;
- a cadence that wakes, rather than waits;
- honesty in code;
- trust as visible grants.

Today's standup, as served, is a briefing Claude can already approximate.

## 3. The path (PPM's proposal, for xian's word)

Ordered by what turns the MVP into an assistant. Each step is the smallest version that proves the joint.

1. **Trust as visible grants: the MVP of the trust gradient** (PZ's suggestion, xian agrees). In place of a hidden score, Piper shows what it's allowed to do, in a form the person can read and change. It *proposes* a promotion from its track record ("I've drafted your last ten standups and you used eight unchanged; want me to post them?"), and the person grants it. This unfreezes the substance of 2135 with a smaller build than its original design. Arch rules the mechanism, CXO words it.
2. **Learning, the first joint: from correction to preference.** When the person corrects Piper the same way twice, Piper proposes keeping it as a preference, which shows in "what Piper knows" and can be undone. That connects 1735 at one joint, with explicit consent, and no silent tuning.
3. **A standup that saves a check you'd otherwise do by hand** (PZ's habit test). Built from what works in Exec's rollup, which is xian's real standup today and "still not ideal":
   - it leads with what needs your decision;
   - it says live, not merged;
   - each item carries whose problem it is, whether it blocks, and whether it's new;
   - it says what it couldn't read;
   - it shows commitments aging past their date.

   It's invited on day one in onboarding, and offered daily after that, never pushed before a grant allows it.
4. **"Before it bites": one cadence.** Piper wakes once a day, only within what the person has granted, and only to say something that passes the standup's test. This is where step 1's grants pay off.
5. **Federation views,** after the document-model discussion. Tasks and documents are presented the person's way over their own sources. Filtering comes first (OneJob's GitHub lesson).

**What this changes in the plan:**
- Steps 1 to 3 become sprint 4's value work, ahead of todo polish. Todo fixes continue only where they teach a pattern steps 1 to 4 reuse (v1's stopping test, now with a concrete consumer).
- Arch, CXO and Lead sketch steps 1 and 2 before the sprint starts (12-11).
- The readiness bar for inviting the whole waitlist (xian, 12-05: "when we are ready") is proposed as steps 1 and 3 served, so a new person meets an assistant, not a tool.

**The one-line "what Piper is for" for the cohort note:** a proposal, for xian's own words. **"Piper is an assistant for the work of owning a product: it keeps your picture of the product true, does the routine parts, and takes on more as it learns how you work. Today it's at the start of that path, and this beta is how we find out which parts you'd miss."**

## Open, and whose

- **PZ's read of xian's values (01M93HWHK5, folded in `08:55`):**
  1. the truth, the uncomfortable kind included;
  2. real over claimed (it counts when a person can use it);
  3. momentum without permission-seeking, inside clear lines;
  4. trust earned, written down, and narrowed without punishment;
  5. protecting people who aren't in the room;
  6. attention and money are scarce;
  7. structure over willpower, visible and portable;
  8. craft and credibility in anything that leaves the building;
  9. a calm pace, with no false urgency;
  10. the work is also research, done in the open.

  PZ asked xian: when 3 and 6 collide, is the rule "spend on what reaches users, save on process"? **xian, `09:02`: correct, and it's his own principle, not a Piper concept for all users.** **PZ's product point:** an apprentice learns values from the narrowings as much as the grants. So step 1's visible grants need their mirror, "what you corrected me on, and why", readable by the person. That makes step 2 a log of corrections, not only of preferences. **xian, `09:02`: "I love the correction log idea."**
- **Corrected `08:54` (xian):** not hosted-for-teams, which is an enterprise feature and too big. The goal is a **self-hosted beta** that can allow multiple logins at the host's discretion, and no more. The admin, invites and owner setup exist. The gap is how others reach the copy: https://github.com/mediajunkie/piper-morgan-product/issues/2533.
- Self-host releases: https://github.com/mediajunkie/piper-morgan-product/issues/2532 (filed 12-05).

Verified how: issue states by `gh` on 12-05 (1735, 2135 open; 1032 closed); PZ's mail read whole; xian's words from the conversation. The path, the ordering and the one-liner are PPM's judgment.


**For later (xian, `09:02`):** Pimento, xian's project outside Piper Morgan, guides people through product considerations. It may feed Piper's offerings eventually, perhaps as a skill. To be discussed; nothing is planned.
