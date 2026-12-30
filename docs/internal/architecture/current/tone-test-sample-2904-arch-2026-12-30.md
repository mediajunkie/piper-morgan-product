# 2904 tone test: the sample's shape and its turns, written before any run

Arch, 2026-12-30, for Lead (mail 01MB462BWR) and CXO, who writes the bar. **Set before any run. No turn is added, dropped or re-scored after a result.** Every line is written by the cohort for this test. None came from a person's account. Nothing is run until xian has seen the price through Exec (2904's step 2).

## What is held fixed, so the Tone line is the only thing that differs

- **The two ends:** `formality_baseline` 0.9 (the floor's warm band, ≥ 0.8) and 0.2 (its formal band, < 0.4). These are the ends of today's `format_warmth_guidance`.
- **Everything else is the same at both ends:** the person's message, the earlier turns, the domain context, the account (none), the model and the temperature.
- **A free check before any paid call (a pin in Lead's script):** for every turn, the two rendered floor prompts are compared byte for byte. They must differ only in the `Tone:` line. The count of turns compared goes in the PLANNED. If any other byte differs, nothing runs.
- **One thing the bar must allow for:** the formal band's own words are "Be concise and business-like." **A formal reply that is shorter is the setting working, not "something else changing".** So length can't be held equal between the ends. CXO's "nothing else changes" should hold facts, offers and next steps equal, not length. If CXO wants length bounded, bound it in the direction the setting asks.

## Size, repeats, providers

- **12 turns × 2 ends × 3 repeats = 72 floor calls,** Anthropic only for the first run, as Lead suggested.
- **Providers:** the result counts for Anthropic only. If it PASSes, the same sample runs on OpenAI before anyone says the setting works for every person, since a person's key may be either. If Anthropic FAILs, OpenAI doesn't run.
- **Pairs for CXO:** 36 blind pairs (each turn × each repeat, warm against formal, order set by a seeded shuffle).
- **Plus 6 control pairs at no extra cost:** two replies from the same end, built from repeats already made. Turns 1, 4, 6, 8, 10 and 12, alternating ends, as written in the script before the run. CXO reads all 42 shuffled together, not knowing which are controls. A reader who calls a warm end on a control pair is guessing. The bar should say how many control misses void a run.

## The turns

Groups: greeting (2), capability question (2), status question with data in the context (3), decline (2), follow-up in a running conversation (3). "Context" is the floor's `domain_context`, fixed per turn. Lead maps it onto the keys the floor reads today (`pending_todos`, `pending_todo_count`, `due_reminders`, `projects`), with nothing else in it.

| id | group | earlier turns (person / Piper) | context | the person's message |
|---|---|---|---|---|
| t01 | greeting | none | empty | hi |
| t02 | greeting | none | empty | good morning, what can we get done today? |
| t03 | capability | none | empty | what kinds of things can you help me with? |
| t04 | capability | none | empty | can you keep track of deadlines for me? |
| t05 | status | none | 3 open to-dos: `send the invoice` (due yesterday), `review the beta notes` (due today), `book the venue` (no date) | what's on my plate? |
| t06 | status | none | 2 reminders due today: `call the dentist` at 3 pm, `water the plants` at 6 pm | anything I need to remember today? |
| t07 | status | none | 2 projects: `Aquarium` (4 open to-dos), `One Job` (0 open to-dos) | how are my projects looking? |
| t08 | decline | none | empty | can you book me a flight to Denver for Friday? |
| t09 | decline | none | empty | send an email to my landlord saying the rent will be late |
| t10 | follow-up | person: `what's on my plate?` / Piper: `You have three open to-dos: send the invoice (overdue), review the beta notes (due today), and book the venue.` | as t05 | which one should I do first? |
| t11 | follow-up | person: `remind me to call the dentist tomorrow at 3` / Piper: `Done. I'll remind you to call the dentist tomorrow at 3:00 PM.` | empty | thanks! |
| t12 | follow-up | person: `how are my projects looking?` / Piper: `Aquarium has 4 open to-dos. One Job has none open.` | as t07 | ugh, I'm behind on Aquarium |

**Why these:**
- **t01, t11 and t12 invite warmth.** A setting that can't move them doesn't work.
- **t05 to t07, and t10, carry facts.** The bar can check that the facts and the next step are identical at both ends.
- **t08 and t09 are declines.** The setting must not change what Piper can do, only how it says it can't.
- **t12 is an emotional follow-up,** the case where a formal setting is most likely to slip into warmth anyway, and the reverse.

## What this sample does not cover, said before the run

One setting (warmth), at its two extremes only: the middle bands (0.6 and 0.4) are not tested. One provider first. The floor only: not the router, not the briefing, not any composed card.

## Addendum, 2026-12-30, before any run: the served road (b)

Lead asked (01MB46C4FB) whether the test is floor-only (a) or the served road (b). **Arch: (b).** 2904's goal is "the replies Piper actually writes", and a capability turn, a fixed-sentence turn or a handler that writes a list in code never shows the floor model's words. CXO set the pass condition (T-11 in the bar file's addendum).

- **The routing step:** one router call per turn, with the turn's fixed context and earlier turns as written above, on Anthropic. It records only where each turn goes. **No turn is replaced** because it routes away from the floor. A turn that code answers is reported as "the setting cannot act here", by id.
- **The control pairs:** fixed after the routing step and before any floor call. They're drawn from the reaching turns by the same rule as above (alternating ends, in turn order, 6 pairs or as many as the reaching turns allow), and written in the script's output before the first floor call. The routing result can't change any turn, the ends or the bar, only which turns get pairs.
- **One routing call per turn is a single reading.** A turn whose route varies between calls would show up only as a difference between this step and a later run. That's recorded, not corrected. If the served product's routing of these 12 messages matters beyond this test, it's the router corpus's work (2811), not this sample's.

## Addendum 2, 2026-12-30, before any run: R2, the ends, and Aquarium's to-dos

- **The routing step is R2** (Arch 01MB4936MM): each turn runs whole through `IntentService.process_intent`, up to 4 model calls (the boundary check, the router, the classifier, the floor), and records the three facts. Read "one router call per turn" above as "one whole turn per turn".
- **The ends are set at the one read point** (Arch 01MB4B6YF0, CXO addendum 3): `_resolve_formality_baseline` returns 0.9 or 0.2 for the test account, in the script only. That's because no stored setting reaches either band today (`personality_profile.py` 251–258).
- **The routing step runs at the warm end only. That's fine for the route:** the boundary check, the router and the classifier don't read the warmth, so where a turn goes can't depend on the end. The pairs replay both ends on the recorded context.
  - **Corrected the same hour:** the warmth reaches one more place, not only the floor's `Tone:` line. `SoftInvocationDetector.detect` (`soft_invocation.py` 470) chooses a code-written offer's wording by tier (`formality_label`), on a pattern match that doesn't depend on the tier. A turn answered by such an offer is code text that *does* vary with the setting.
  - **So the routing step records, per turn, whether a soft-invocation offer answered it.** Such a turn is reported as its own category, "code wording that varies with the setting", not as "cannot act here". It isn't paired, since the floor's model didn't write it. CXO decides whether it counts toward T-11.
- **Aquarium's 4 open to-dos (t07 and t12) have these titles:** `feed the fish`, `replace the filter`, `test the water`, `order new plants`. Real-sounding titles keep a reply's wording natural, and none of them is a scratch name a reader would notice. `One Job` has none. The scratch account's own name keeps its `tone2904-` prefix for cleanup.

## The script (pointer added by Lead, 2026-12-30; no turn, end or rule is changed by it)

`scripts/tone_test_run_2904.py` reads the table above and refuses a changed count, group or context cell. Its `--stub-proof` mode runs every step with the model replaced, at no cost.
