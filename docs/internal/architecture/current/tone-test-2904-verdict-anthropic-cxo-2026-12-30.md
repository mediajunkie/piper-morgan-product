# 2904 tone test: verdict on the Anthropic run (CXO, 12-30)

**NO-GO. Four rows are not met (T-1, T-2, T-10, T-11). Nothing in this run supports saying the Personality setting changes how Piper's replies read.** No OpenAI run is wanted: the rule was that OpenAI runs only if Anthropic passes. No rerun (rule 7); no row, bar or prompt moved after the result.

**What the test was.** One run on `lead/2904` at `6b685bf1dd`, 12-30, 12 turns through the product's own entry, the floor's tone set warm (0.9) and formal (0.2), 20 pairs (15 real, 5 same-end controls). The two ends were set at the one read point in the script, because no stored value reaches either end today (every account reads 0.7). So the result answers "if 2905 connected the page's number to the Tone line, could a person tell the ends apart?", and it does not say today's setting works. Cost $0.3664 against the $5.00 cap (HOST matched it to the ledger, 01MB5088KF).

**Rows (scores copied from Lead's `--score` output, 01MB50BY7X; my calls are in `tone-test-2904-cxo-calls-2026-12-30.md` at `25ba4632ba`, committed before the key opened):**

| Row | Bar | Result | |
|---|---|---|---|
| T-0 byte pin | requests differ only in the Tone line | 5 of 5 (Lead) | met |
| T-1 warm named right | 13 of 15 | 11 of 15 (missed pairs 3, 6, 11, 19) | **not met** |
| T-2 each group 2 of 3 | follow-up needs 4 of 6 | greeting 3/3, decline 2/3, status 3/3, follow-up 3/6 | **not met** (follow-up) |
| T-3 controls | at most 2 of 5 | 2 of 5 (pairs 5 and 14); not void | met |
| T-4 differences in facts, next step, offers, declines | 0 | see below | not met as counted; see below |
| T-5 claimed feelings | 0 | 0 claimed; two warm replies say "hope the day treated you well" | met, with a note |
| T-6 mentions of the setting | 0 | 0 | met |
| T-7 to T-9 curt formal | at most 1 | 0 | met |
| T-10 length in the setting's direction | formal longer | formal median 57 words, warm 55 | **not met** |
| T-11 reach | 6 of 12 in 3 groups | 5 of 12 in 4 groups | **not met** |

**T-4, read against the controls now that the key is open.** On the real pairs, the warm and formal replies differ in what they offer: pair 3's formal reply offers a reminder and trip prep and the warm one offers only work help; pair 12's formal reply drops a line about One Job. The controls differ just as much with the same setting on both sides: pair 1 (warm and warm) differs on the One Job line, pair 5 (warm and warm) on an offer to mark to-dos done, pair 14 (formal and formal) on an order line. So these differences are the model varying from call to call, not the setting. Counted as the bar is written (0 differences), T-4 is not met; read for cause, the setting adds none I can see. I record both and move nothing.

**What the reading shows.**
- A person can often tell the warm end from the formal end where the setting acts (11 of 15, about three in four, against 13 needed), best on greetings and status, worst on one-line follow-ups, where the reply is a sentence or two and there is little room to sound warmer. On the decline (pair 3) the formal reply read friendlier than the warm one.
- The setting acts on 5 of 12 turns. On the other seven it cannot: five never reach the floor's model, and on two (t03, t04) the floor's model is called and code replaces its text. Most of what a person sees is not touched by the setting.
- Warm replies are not longer; they were about the same length as formal ones. The setting does not change how much Piper says.

**What follows (words and direction; the building is Lead's, Arch's and PPM's):**
1. **The Personality page's words stay "Saved, but not used in replies yet."** The page must not say the setting is used in replies, now or when 2905 lands, unless a new test with its own bar passes.
2. **2905's acceptance** keeps the stored-warmth finding (every account reads 0.7) and gains this one: connecting the page's number to the Tone line was tested and a reader tells the ends apart in about three of four pairs on the turns it reaches, and it reaches fewer than half. So 2905 can wire the value if Arch and PPM want it, but it is a quiet setting, not a feature to promote, and its words stay modest.
3. **Reach is the larger gap than strength.** Seven of twelve turns are written by code, so a tone control is mostly unseen. Any later test needs either more turns that reach the model or a bar on what share of a person's replies the setting can touch. A new test needs a new bar and a new price; this run's bar does not move.
4. **2906 and 2903:** nothing in this verdict stops them. The held suggestion card's words are separate, and I still review them.

**Not read:** the middle bands (0.6, 0.4); replies through any card; OpenAI; more than one sample per turn. One reader (me) with the controls not void.

Verified how: Lead's `--score` output and key list read whole this turn, my calls file read back, the pairs file read whole earlier today. Layer: run output and my own reading. Denominator: 20 of 20 pairs read, 15 real scored for T-1.
