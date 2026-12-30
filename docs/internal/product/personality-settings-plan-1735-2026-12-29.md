# Personality settings (1735): a plan for xian

**Owner:** PPM.
**Input:**
- CXO, on the experience and the words (01MB27AEVQ) and the illustrations (01MB28V6JC);
- Arch, on where a setting lives and acts (01MB27HP43) and on export and erase (01MB28BCA6);
- Lead, on the tone path (01MB26XBTW) and the sizes (01MB289GR8);
- Exec, a review that corrected this plan's premise (01MB281PGC);
- CIO, copied for awareness.

**Asked by:** xian through Exec, 12-29 (01MB277EX3): "a real plan … dropping it entirely, implementing a full layer, or something in between … thought through thoroughly and intentionally". This plan replaces PPM's quick draft (01MB270PJE).
**Decision (12-29 18:36, xian on the card; Exec 01MB2CXHST): option 2, "Three real settings, tested first".** It approves no spending: no paid run until xian has seen Lead's price, through Exec. His note on confidence: *"perhaps we can do a separate exploratory project into how Piper might develop a bespoke notion of confidence with a measurable, trackable metric. We may decide it is not feasible or not useful but I'd like to still consider it, potentially for a dot release (if feasible and worth it)."* That is filed as 2907 (Dot Releases). The slices are filed:
- 2902: S0, the page copy;
- 2904: S1c, the bar first;
- 2905: S1a, the warmth store, with confidence display retired;
- 2906: S1b, the fold;
- 2903: S2.

Previous status: FINAL for xian's choice (revision 3, 12-29 evening). The beta use counts follow once 2891 is served, and they can only sharpen the "what would change my mind" section. Nothing is removed until xian chooses.

**What revision 2 changed:**
- Exec found that nobody on the web can choose a tone today.
- Arch named the store.
- Lead sized the slices.
- Option 3 is now the designed voice layer xian may have meant, not only "learning".

## What exists today (read from main, 12-29)

- **The Personality page** (`/personality-preferences`, linked from Settings) says "Customize how Piper responds". It saves four controls at `users.preferences["upm"]["personality_profile"]`: warmth (a number from 0 to 1), next steps (action orientation), technical depth and confidence display. **Nothing reads them into a reply or a prompt.** Both the store's docstring (issue 1791) and CXO's 10-07 source read say so.
- **Nobody on the web can choose a tone either** (Exec, 01MB281PGC). Here is how it works today:
  - The floor prompt carries one of four "Tone:" lines (`conversational_floor.py`, `format_warmth_guidance`).
  - That line comes from a `communication_style` word.
  - The questionnaire that asks for the word is a command-line script (`python main.py preferences`); no page, route or chat path offers it.
  - The only web writer of the word is `handlers/projects.py` (line 78). It writes "detailed" for anyone without a value when their onboarding projects are saved, and its own comment says the selection step was never added.
  - "Detailed" and no value both give the same line ("balanced, collegial").

  **So every beta user gets the same tone**, unless a row was set by hand.
- **Warmth also acts in code.** `formality_label` picks canned wording in two soft-invocation sites, three slot-filling messages and one canonical handler. Code choosing words by a person's setting is the shape ADR-080 moves away from. Today the label is the same for everyone, so nobody sees a difference.
- **A third store is dead.** The `personality_profiles` table has had no reader or writer since 2887. xian said yes to dropping it at 12-29 16:58 (Exec 01MB2775TM), after its history was traced.
- **Export and erase** (Arch, 01MB28BCA6):
  - Erase removes the whole account row, so both stores go.
  - Export includes the page's values (`upm` exports whole).
  - Export does not include the top-level `communication_style`; the export note says those keys "wait for a count of key names".

**In short:** the page promises a choice Piper doesn't honour, and there's no other way to choose a tone. That is a "never lies" (E4) gap in front of every beta user who opens Settings, and a missing feature behind it.

## What the four are for, from a person's side (CXO)

| Setting | What a person would notice | Can it be honoured truthfully? |
|---|---|---|
| Warmth | How friendly or formal every reply sounds | Yes. A Tone line the model reads already exists |
| Next steps | Whether replies end with suggested next steps, or just answer | Yes, as one instruction line |
| Technical depth | How much detail and jargon | Yes, as one instruction line. It's useful for PMs who aren't always technical |
| Confidence display | Numeric ("87% confident"), descriptive, contextual or hidden | **Numeric, no.** Nothing in code measures confidence, so the model would invent a number that looks measured. Descriptive and hidden are style instructions |

**Would anyone miss them?** Unknown. The page's values have never done anything, so a saved value shows that someone looked, not that they felt a difference. The counts below show how many looked.

## Options

### 1. Drop
Remove the page and its Settings link. Stop the "detailed" default write, or leave it; it changes nothing a person sees.
- **What a person notices:** nothing in replies. The page that promises goes, and **there is no way to choose a tone at all**. Everyone keeps the one "balanced, collegial" line. A choice would have to be added somewhere else later if wanted.
- **Cost:** small (a template, a route, a link, tests). **Prompt:** nothing added.
- **Risk:**
  - Piper has no way for a person to say how they like to be spoken to.
  - V2 (2550) wants a learned preference to be visible and undoable, and would have to build that place itself.
  - Stored values stay in the database, and nothing is deleted.

### 2. In between: three real settings, one store (recommended)
Warmth, next steps and technical depth each act as one instruction line the model reads on the floor prompt. Confidence display is retired as a control; stored values are kept.
- **What a person notices:** for the first time, a tone they chose. They also get three differences they picked, in every reply.
- **Where it lives (Arch, 01MB28BCA6):**
  - One store, the page's own: `upm.personality_profile`. It is already exported and erased, and it is per person.
  - Warmth stays a number from 0 to 1, and the floor works out the four Tone tiers from it when it reads it.
  - The "detailed" default write stops and writes nothing. An unset value reads as today's default tier, so nobody's replies change until they choose.
  - If the command-line questionnaire stays, it writes the same `upm` value. There is no second key.
- **Where it acts:**
  - Only as lines the model reads on the floor prompt.
  - Never on the router or slot-extraction prompts, since what a person meant mustn't depend on how they like to be spoken to.
  - Never in pinned lines: confirms, declines and CXO's verbatim words stay exact.
  - `formality_label`'s code-side uses are folded into one neutral wording per message (CXO's words), so warmth acts in one visible way only.
- **Prompt:** at most three short sentences.
- **The bar, set before any run (Arch; Lead):**
  - The floor has no corpus screen, so this needs a paid harness: a fixed sample of floor turns, each run at both ends of a setting.
  - The replies must differ the way the setting says, and nothing else may change. CXO reads the verdict.
  - It needs a price, a budget and xian's word through Exec before the first run. No paid run is authorised today.
- **Risk:**
  - A line that fails the bar isn't shipped, and its control keeps saying "not used yet".
  - Lines can conflict with each other or with the Tone line, which needs one precedence pass.

### 3. Full layer: a designed voice
Exec's point: "a full layer" can mean more than learning. This version is a designed voice layer from stated settings, with no learning and no invented confidence:
- **What it holds:**
  - Warmth, next steps and technical depth (as in option 2).
  - Length: brief or thorough.
  - Format: prose or lists.
  - Confidence shown in words or not at all (descriptive or hidden, never a number).
  - Possibly a few named presets ("crisp", "collegial", "teaching") that set several at once.
  - The page shows a live sample reply for the current choice.
- **What a person notices:** a voice that is recognisably theirs, previewed before they save.
- **Prompt:** a short voice block, perhaps five to seven lines, on the floor prompt only, with the same rules as option 2.
- **Cost:** option 2's cost, plus a harness pass per added setting (each one a paid run and a CXO read), plus the preview (a model call on the page, so a cost per view) and preset design (CXO).
- **Risk:**
  - Each added line is one more thing that can pull against the others. The interaction grows faster than the count.
  - Settings a person can't tell apart are clutter, and the honesty bar says don't offer a control that doesn't visibly act.
  - The preview spends the person's key.
- **Learning on top** (Piper proposing a change from behaviour) is possible later, only as a proposal the person accepts, through V2's learned section (2615, Arch's 12-10 ruling). It is not part of this option.
- **Why it isn't recommended now:** nothing shows yet that people can tell even three settings apart in replies. Option 2's harness is what would show that, and it is also the gate for option 3. If warmth, next steps and depth each pass clearly, option 3 is a natural next step. If they don't, a larger layer would add settings nobody can feel.

## Illustrations

**Every sample below was written by CXO as an illustration. None was run, and none is Piper's output** (01MB28V6JC). They show the kind of difference a setting should make, written true to life rather than exaggerated. Whether the real model produces these differences, and no others, is what S1c's harness decides.

The question is the same for all six: *"How should I prioritise these three features?"*

| Setting | One end | Other end |
|---|---|---|
| Warmth | **0 (formal):** "Rank them by impact on your goal, then by effort. Send me the goal and the three features and I will score each." | **1 (warm):** "Happy to help you sort these out! A good way is to ask which one moves your goal the most, and which is cheapest to build. If you tell me the goal and the three features, we can score them together." |
| Next steps | **High:** "Rank them by impact on your goal, then by effort. Next steps: 1. Tell me the goal. 2. Send me the three features and I will score each on impact and effort. 3. Take the top one and write its first task." | **Low:** "Rank them by impact on your goal, then by effort." |
| Technical depth | **Detailed:** "Score each feature on reach, impact, confidence and effort (the RICE method): reach times impact times confidence, divided by effort. Use the same scale for all three, write down what each number rests on, and re-score if the goal changes. A simple impact and effort grid is the lighter alternative when you have no reach data." | **Simplified:** "Pick the one that helps you most for the least work." |

**What the six show (CXO):**
- Warmth changes the voice and nothing else, and a person would notice it in one reply.
- Next steps changes the ending, and is noticed at once.
- Technical depth changes how much is said and which terms appear. It is noticed at once, and is the one most likely to be wrong in practice: too much, or too little, for the person.

**Option 3's presets (CXO's view):**
- "Crisp" would read like warmth 0, next steps low and depth simplified.
- "Teaching" would read like warmth 1, next steps high and depth detailed.
- So a preset is a shortcut on top of option 2's settings, not a new kind of setting.

## Fit

- **ADR-080:** options 2 and 3 fit if a setting is only an instruction the model reads and code only carries it. The Tone line is the pattern. `formality_label`'s code-side use is the part that doesn't fit, and option 2 folds it.
- **Learning (2550, 2615):** stated and learned stay apart, per Arch's 12-10 ruling. Options 2 and 3 build the stated half that V2's accepted proposals would later write to; option 1 removes it.
- **The tone that works today:** it works only as one line, the same for everyone. Options 2 and 3 make it a choice; option 1 leaves it as the one fixed line.
- **2891 (the dead table):** under every option the table isn't needed. Its purpose, a tone per person, isn't met today by anything. Option 2 would meet it for the first time.

## In the meantime: an honest page (2902; CXO's words)

This is copy only, with no change in behaviour, and it's true whichever option xian picks:
- The opening line becomes: "These settings are saved to your account. Piper does not use them in its replies yet."
- Under each of the four descriptions: "Saved, but not used in replies yet."
- The warmth tooltip's three sample sentences come out until warmth is wired.

It is filed as 2902 and placed in the Honesty section. Lead sizes it at one small landing. It doesn't go ahead of sprint 5's goals. Exec will tell xian it's coming.

## Sizes (Lead, 01MB289GR8)

A unit is one reviewed landing with its whole-tree run and a promotion, about what one of today's 2894 slices cost. These are estimates from reading the code, not from a spike.

| Slice | What | Size |
|---|---|---|
| S0 | 2902, the honest page | 1 unit, small |
| S1a | One store for warmth (the page's `upm` number); stop the "detailed" default; the floor reads warmth from the page | 1 to 2 units |
| S1b | Fold `formality_label`'s code-side uses into one neutral wording each. CXO has ruled (01MB28V6JC): keep each message's existing "balanced" wording for everyone and delete the "warm" and "professional" variants; that is what everyone hears today | 1 unit, small to medium |
| S1c | The floor bar and its paid harness: bar written, then priced, then xian's word, then the run; CXO reads the verdict | 2 units, with the most unknowns |
| S2 | Next steps and technical depth, one line each, through the same harness | 2 units after S1c |
| Option 3's additions | Each further setting, presets, preview | Not sized; after S2 |

## Recommendation: option 2, bar first

1. **S0 now** (2902).
2. **S1c's bar written and priced next**, before any store change (Lead's order). If warmth's two ends don't differ in a way CXO can see, S1a and S2 change shape, and so does the case for option 3.
3. **With xian's word on the price:** S1c's first run on warmth (the Tone line already exists, so this measures today's mechanism), then S1a and S1b.
4. **S2:** next steps and technical depth, each shipped only if it passes.
5. **Retire confidence display** as a control, with stored values kept. This is the formal removal proposal the 10-06 ruling asks for, and xian's choice of this plan is the yes.
6. **Option 3 is reconsidered** after S2, on the harness results.

**Why option 2.**
- Today nobody can choose how Piper speaks to them, and the page says they can.
- Option 2 gives a real choice where a truthful path exists, retires the one control that can't be truthful, and keeps one visible, undoable place for how Piper talks, which V2 will need.
- Its bar is set before anything ships, so it can't add a control that doesn't visibly act.

**Why not option 1.** It's clean, but it settles on "no choice of tone" for everyone. Dropping is the right call only if people don't want the choice, and nothing shows that either way.

**Why not option 3 yet.** It depends on what option 2's harness would show first.

**What would change my mind.**
- **The harness shows warmth's ends aren't noticeably different:** then a tone choice isn't worth its prompt line, and I'd recommend option 1 with the page dropped.
- **The use counts show nobody opened the page and saved anything:** that weakens the case for the page, though not for a tone choice. I'd still run S1c before deciding.
- **Stored data shows confidence display is used:** keep "descriptive" and "hidden" only.
- **xian prefers simplicity over a choice:** option 1.

## Where the inputs differ

None in substance.
- **CXO and Arch** agree on option 2, on retiring numeric confidence, and on one store with the later explicit write winning.
- **Arch** corrected his own first read: the questionnaire isn't a store of what a person said on the web, so the one store is the page's.
- **Lead** puts the harness before the store change. PPM adopts that order.
- **CXO** adds one condition on S1c: the sample is fixed and the bar is written in observable terms before the run, because she reads the verdict and can't judge a run she helped choose after seeing it. She writes the bar when Lead asks. PPM adopts it.
- **Exec's** review changed this plan's premise. The changes are listed under Status above.

## Use counts (planned; HOST's route)

- **Counts only,** by 2891's route:
  - Lead writes `count(*)` lines in the names-only script.
  - HOST reads the query text first.
  - xian runs it through Exec.
  - The numbers go to HOST privately, and PPM hears coarse terms ("none", "a few", "many").
- **The questions:**
  - rows with the page's key present;
  - rows whose `communication_style` is anything other than "detailed" (so a value code wrote isn't read as a choice).
- **Timing:** after 2891 is served, never ahead of sprint 5's goals.

## Sprints

None proposed by PPM; dates are xian's.
- **In sequence:** S0 at the next Lead slot after sprint 5's goals; S1c's bar and price as a sprint-6 candidate; then S1a, S1b and S2 as the runs allow.
- **Option 3:** not scheduled.
