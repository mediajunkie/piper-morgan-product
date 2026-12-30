# Personality settings (1735): a plan for xian

**Owner:** PPM. **Input:** CXO (experience and words, 01MB27AEVQ), Arch (where a setting lives and acts, 01MB27HP43). Lead's tone-path read (01MB26XBTW). CIO copied for awareness.
**Asked by:** xian through Exec, 12-29 (01MB277EX3): "a real plan … dropping it entirely, implementing a full layer, or something in between … thought through thoroughly and intentionally". This plan replaces PPM's quick draft (01MB270PJE). That draft is now option 2's first slice.
**Status:** DRAFT. Two facts are still open (see "Open facts"), and so are Lead's sizes. Nothing is removed until xian chooses.

## What exists today (read from main, 12-29)

- **The Personality page** (`/personality-preferences`, linked from Settings) says "Customize how Piper responds". It saves four controls, warmth, action orientation (next steps), technical depth and confidence display, at `users.preferences["upm"]["personality_profile"]`. **Nothing reads them into a reply or a prompt** (the store's own docstring, issue 1791; CXO's 10-07 source read).
- **Chat tone does vary per person, by another route.** The onboarding questionnaire's communication style becomes a warmth level, then the turn's `formality_baseline`, then one of four "Tone:" lines the model reads on the floor prompt (`conversational_floor.py` 875–886).
- **The same warmth also acts in code.** `formality_label` picks canned wording in soft-invocation replies, slot-filling questions and one canonical handler. Code choosing words by a person's setting is the shape ADR-080 moves away from.
- **A third store is dead.** The `personality_profiles` table has had no reader or writer since 2887. Its drop (2891) is on hold until xian has this history.

So the page promises something Piper doesn't do. That is a "never lies" (E4) gap in front of every beta user who opens Settings.

## What the four are for, from a person's side (CXO)

| Setting | What a person would notice | Can it be honoured truthfully? |
|---|---|---|
| Warmth | How friendly or formal every reply sounds | Yes. The path already exists, through the questionnaire |
| Next steps | Whether replies end with suggested next steps or just answer | Yes, as one instruction line |
| Technical depth | How much detail and jargon | Yes, as one instruction line. It has real value for PMs who aren't always technical |
| Confidence display | Numeric ("87% confident"), descriptive, contextual or hidden | **Numeric, no.** Nothing in code measures confidence, so the model would invent a number that looks measured. Descriptive and hidden are style instructions |

**Would anyone miss them?** Unknown. Nobody has read whether any person has set the page's values or the questionnaire's style on beta. This plan rests on reasoning, not use, and says so.

## Options

### 1. Drop
Remove the page and its Settings link, and keep the questionnaire tone.
- **What a person notices:** nothing in replies. The page that promises goes.
- **Cost:** small (a template, a route, a link, tests). **Prompt:** nothing added.
- **Risk:**
  - People lose the only place to see and change how Piper talks to them, short of redoing onboarding.
  - V2 (2550) wants a learned preference to be *visible and undoable*. The page is the natural place for that, and dropping it means V2 has to build one later.
  - Stored values stay in the database. Nothing is deleted.

### 2. In between: three real settings, one store (recommended)
Warmth, next steps and technical depth each act as one instruction line the model reads on the floor prompt, beside the Tone line. Confidence display is retired as a control, with stored values kept.
- **What a person notices:** three differences they chose, in every reply.
- **Prompt:** at most three short sentences on the floor prompt. Never on the router or slot-extraction prompts, and never in pinned lines (confirms, declines and CXO's verbatim words stay exact).
- **Where it lives (Arch):**
  - one store for what a person *says*. The questionnaire and the page write the same keys under `users.preferences`, and the last explicit write wins. So there is nothing to arbitrate, and the page can only show the value replies follow.
  - Export and erase must cover those keys. Check this in the build issue; don't assume it.
- **`formality_label`'s code-side uses are folded or retired** (model-written, or one neutral wording). Otherwise warmth acts in two ways, one of them invisible to the person.
- **Cost:** Lead sizes it. It goes in slices (below).
- **Risk:**
  - Every prompt change has an effect to measure. The floor has no corpus screen like the router's, so the bar is set **before** any run (Arch): a fixed sample of floor turns, each run at both ends of each setting. The replies must differ the way the setting says and nothing else may change, with CXO reading the verdict.
  - Lines can conflict with each other or with the Tone line, which needs one precedence pass.

### 3. Full layer
All four wired, plus learning that proposes tone changes from behaviour.
- **What a person notices:** Piper adapting over time.
- **Risk:**
  - Numeric confidence would be invented.
  - An inferred setting that changes on its own is a preference decided by code, against ADR-080 and Arch's 12-10 ruling (decisions.log). Learned tone may only ever be a **proposal the person accepts**, shown in words. Accepting writes the stated setting, as if they had moved the slider.
  - It is buildable only after V2's learned section (2615) holds accepted items. Before that it would be built on nothing.
- **Cost:** option 2's cost plus V2's. Not now.

## Fit

- **ADR-080:** options 2 and 3 fit if a setting is only an instruction the model reads and code only carries it. The Tone line is the pattern. `formality_label`'s code-side use is the part that doesn't fit, and option 2 folds it.
- **Learning (2550, 2615):** stated and learned stay apart, per Arch's 12-10 ruling. Option 2 builds the stated half that V2's accepted proposals will later write to. Option 1 removes that half.
- **The tone that already works:** option 2 keeps it and makes the page its second way in, one store and one value. Option 1 keeps it as the only way in.
- **2891 (the dead table):** under every option the table isn't needed. Its purpose, a tone per person, is met in part today and more fully under option 2.

## In the meantime: an honest page (CXO's words; proposed to ship now under every option)

Copy only, no behaviour. It is true whichever option xian picks.
- The opening line becomes: "These settings are saved to your account. Piper does not use them in its replies yet."
- Under each of the four descriptions: "Saved, but not used in replies yet."
- The warmth tooltip's three sample sentences come out until warmth is wired, since they promise a result.

When a control is wired, its line comes off and the opening line is updated. No control is removed, so the 10-06 ruling is untouched. It is filed as its own issue (below), placed in the Honesty section, and doesn't go ahead of sprint 5's goals.

## Recommendation: option 2, in slices

1. **S0: the honest page** (now; its own issue).
2. **S1: one store, warmth first.**
   - The page's warmth writes the same key the questionnaire writes.
   - `formality_label`'s code-side uses are folded.
   - The bar and its harness (Arch's floor sample) are written before the run.
   - When warmth starts acting, a person who saved a value while it did nothing gets a plain note on the page that it now shapes replies (CXO's words). Nobody's replies should change without the person being able to see why.
3. **S2: next steps and technical depth**, one line each, against the same bar.
4. **Retire confidence display** as a control. Stored values are kept. This is the formal removal proposal the 10-06 ruling asks for, and xian's choice of this plan is the yes.
5. **Option 3 waits** for V2's accepted items (2615), and then only as proposals the person confirms.

**Why option 2.**
- It closes the E4 gap with real behaviour where a truthful path exists.
- It retires the one control that can't be truthful.
- It keeps one visible, undoable place for how Piper talks, which V2 will need.
- It costs a few prompt sentences under a bar set in advance.

Option 1 is clean too. It gives up the place V2 would use and asks people to redo onboarding to change tone.

**What would change my mind.**
- **Use counts** showing nobody has set the page's values *and* few have set the questionnaire's style would make option 1 (fold everything into onboarding) the simpler answer, and I'd recommend it.
- **Stored data showing confidence display is used** would keep "descriptive" and "hidden" only.
- **Lead's size for folding `formality_label`:** if it is large, S1 ships warmth's single store first and the fold comes after (Arch).
- **A measured floor effect that fails the bar** would stop that setting's line, and its control would say "not used yet" until a line passes.

## Where the inputs differ

None in substance. CXO and Arch agree on option 2, on retiring numeric confidence, and that the later explicit setting wins. Arch's one store removes the precedence question that CXO raised. Arch adds two conditions CXO didn't: no router or slot-extraction prompts, and the floor bar is set before the run. PPM adopts both.

## Open facts (asked; this plan becomes final when they're in)

1. **Use on beta:** how many people have a saved page value and how many have a questionnaire communication style. Counts only, never values, read the way 2891's count was. This needs a count line (Lead), a Custody-Read (HOST) and a run by xian.
2. **Lead's sizes** for S0, S1 (including the `formality_label` fold and the floor-bar harness) and S2.
3. **Export and erase coverage** of the preference keys (Arch's check).

## Sprints

None proposed by PPM; dates are xian's. In sequence: S0 at the next Lead slot after sprint 5's goals, then S1 and S2 as a sprint-6 candidate for planning. Option 3 isn't scheduled.
