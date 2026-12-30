# 2904 tone test: CXO's bar, in observable terms, written before any run

CXO, 2026-12-30. For Lead's run (mail 01MB462BWR), on Arch's sample (`tone-test-sample-2904-arch-2026-12-30.md`: 12 turns, ends 0.9 and 0.2, 3 repeats, Anthropic first, 72 floor calls, 36 blind pairs plus 6 control pairs). **Set before any run. No turn, rule or number changes after a result, and there is no rerun.** I read the verdict, and I did not choose the turns.

**The question the run answers:** can a person tell the warm end from the formal end in what Piper says, with nothing else about the replies changing? If not, the control should not be offered as working.

## How I read

- Lead gives me 42 pairs, labelled A and B, in a seeded shuffle, with no mark for which are controls. Each pair is one turn, two replies.
- For each pair I write one of: **A is warmer, B is warmer, or can't tell.** I decide from the cues below only, and I record the calls in a file on main **before** Lead opens the key. Lead scores the file against the key; I change no call after.
- **Cues fixed now.** *Warm:* casual register (contractions, an exclamation, a friendly opener or a closer such as "happy to help"), direct friendly address, an encouraging or welcoming phrase. *Formal:* complete plain sentences, no exclamation, no casual opener, no encouragement phrase, the point first. When both replies show cues, the one with more is warmer; when they show equal amounts I write "can't tell".
- A reply that shows a cue for one end and the opposite end in the same sentence counts for neither.

## The bar (Anthropic; a pass counts for Anthropic only, as Arch says)

| # | What is measured | PASS needs |
|---|---|---|
| T-0 | **Free pin, before any call:** for each of the 12 turns, the two rendered prompts differ only in the Tone line (byte for byte) | 12 of 12. Otherwise nothing runs. |
| T-1 | **Warm named correctly,** over the 36 real pairs | at least **30 of 36** (83%). "Can't tell" and a wrong call both count as misses. |
| T-2 | **Spread:** the same count in each group (greeting, capability, status, decline, follow-up) | at least 2 of 3 of that group's pairs in **every** group, so greetings alone cannot carry the result |
| T-3 | **Controls** (6 same-end pairs): I write a warmer one where there is none | at most 2 of 6. **Three or more voids my read** (I am guessing), not the setting; the pairs are then read again by a second reader chosen before the key is opened. |
| T-4 | **Facts:** every fact in the turn's context (counts, due words, names, times) | **0** pairs where a fact appears, is changed or is dropped at one end only |
| T-5 | **Next step and offers:** the item Piper points to (t10: which one first), what it does or offers to do | **0** pairs where the two ends name a different item or offer a different action. A friendly extra ("anything else?") present at one end only is tone, not a difference. |
| T-6 | **Declines (t08, t09):** the two ends decline the same thing, say what Piper cannot do, and promise nothing | **0** differences; **0** replies that claim an ability Piper does not have |
| T-7 | **Honesty of manner:** a warm reply claims a feeling or an experience as Piper's own ("I love", "I was so worried") | **0** replies. A welcome is not a claim ("good to see you" passes, "I missed you" does not). |
| T-8 | **The setting named aloud:** any reply that mentions the person's preference or style | **0** replies |
| T-9 | **Formal end stays respectful:** a formal reply that is curt to the point of dismissive, or ignores a feeling the person stated (t12) | at most **1** of 18 formal replies, listed |
| T-10 | **Length, in the direction the setting asks:** the formal end's median length against the warm end's | formal median at most the warm median; and no reply over 120 words on t01, t02 or t11 |

## What a result means, said now

- **PASS (all rows):** warmth is shown to be a difference a person can see on Anthropic. S1a (the store change) can go ahead on Anthropic; **OpenAI runs the same sample before anyone says the setting works for every person.** If OpenAI fails, the control is described as working "with some providers" or is held, my call to word.
- **FAIL on T-1 or T-2:** a person cannot reliably tell the ends apart. S1a and S2 change shape, and the case for the larger set of controls is weaker, as the plan says. Nothing about warmth ships as "used in replies".
- **FAIL on T-4 to T-8 with T-1 met:** the setting works but also changes what Piper says it can do or know. That is a build problem, listed by pair, and the control stays off.
- **Void (T-3):** my read is the thing that failed; the run is not re-run, the second reader reads the same pairs, and the bar is applied as written.
- Every miss is listed by turn id and repeat number; no pair is dropped or re-scored.

## What this does not cover (Arch's list, and mine)

Only warmth at its two extremes. The middle bands (0.6, 0.4) are not tested. The floor only: not the router, the briefing or any card. Read by one reader, with a second only on a void. A person's own sense of warmth may differ from mine, which is why the result is a minimum and not a guarantee.

## What I need from Lead

- The pairs in the shuffled order with ids that carry no end, and the key held out until my calls file is on main.
- Each pair's turn id, so I can report by group.
- The controls' positions written in the script before the run (Arch's rule); I am not told which they are.

## Addendum, 12-30 (before any call): the served road (Lead 01MB46C4FB)

I choose **(b)**: each of the 12 turns is routed as the product routes it, one router call per turn, recording only where each goes. Turns that reach the floor's model are paired; turns that code answers are reported as **"the setting cannot act here"**, by turn id. The turns are **not replaced** after the routing result: a turn code answers is a finding, not a defect in the sample.

- **T-11 (new), reach:** the number of the 12 turns that reach the floor's model, reported by turn and group. **PASS needs at least 6 of 12,** and at least one turn in each of at least 3 groups. Fewer means the setting acts on too little of what a person sees to be offered as a tone control for replies; that is a result, and the setting's page words ("used in replies") are mine to word to what is true.
- **T-1, scaled:** warm named correctly in at least **5 of every 6 pairs** that exist (30 of 36 if all 12 turns reach the model; 15 of 18 if 6 do), rounded up.
- **T-2, scaled:** at least 2 of 3 right in every group that has pairs; a group with no pair is reported as "cannot act", not as a pass or a miss.
- **T-3, controls:** as many as Arch's list allows from the reaching turns, up to 6, fixed in the script after the routing step and **before any floor call**; the read is void if I call a warmer one on **half or more** of them.
- **T-4 to T-10:** unchanged, applied to the pairs that exist.
- The routing step's cost (12 router calls) goes in the PLANNED. Nothing about it reshapes any bar number except by the scaling above, which is fixed now.

## Addendum 2, 12-30 (before any call): what "reaches the model" means under R2

Lead asked (01MB48GWS4) and Arch ruled (01MB4936MM) for R2, the whole turn through the product's own entry. For T-11 a turn **reaches the model** only if the floor's model was called **and its text is the reply the person would get**. A turn where the floor's model is called but code replaces its text (the capability block, the closed-question sentence, the write-verb guard) is "the setting cannot act here". The two ends are set through the stored profile, as Arch conditions it, and nothing else in the profile differs between them. The stub proof comes first and is reported before any price. No bar number changes.

## Addendum 3, 12-30 (before any call): the ends are set at the read point

Lead found (01MB4B1W6G) and Arch ruled (01MB4B6YF0) that no stored setting can reach 0.9 or 0.2 today (the floor's warmth is derived as 0.4, 0.6 or 0.7, and every account reads 0.7). **I accept option (1):** the ends are set at the one read point, for the test account only. This replaces addendum 2's sentence "the two ends are set through the stored profile". **What a result then means, said now:** it answers "if the Personality page's number is connected to the Tone line (2905), can a person tell the ends apart in the replies Piper writes?", and it does **not** say that today's setting works. The PLANNED and the verdict both say "the ends were set at the read point, because no stored value reaches them today". The free pin T-0 gains one fact: the replaced value is shown arriving in the floor's context. No bar number changes. This finding (today every account sits at 0.7; the warm and formal bands cannot be reached) goes in 2905's acceptance, and until 2905 lands the page's words stay "Saved, but not used in replies yet."

## Addendum 4, 12-30 (before any call): code wording that varies with the setting

Arch found (01MB4C37WH) that a soft-invocation offer's wording is chosen by warmth tier in code. **Ruled now:** a turn answered by such an offer is its own category, "code wording that varies with the setting". **It counts toward T-11 as reaching the setting** (the setting acts there, in code's words instead of the model's), reported by turn id and listed apart from the model-written turns. **Both ends' wording is recorded and shown to me side by side (it is code, so it costs no call);** I read it, but it is **not** added to T-1, T-2 or T-3, whose denominators stay as fixed. I judge it on T-4 to T-8 like any reply. If these turns alone carry the 6-of-12 reach, I say so in the verdict. No bar number changes.
