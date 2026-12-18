# Learning: history, what runs today, and one canonical store

**For:** xian's ask of 12-10 ("not production ready until some form of end-to-end learning is in place"; "a deep dive through the full history ... so that we don't have to rediscover or reinvent", Exec 01M9GJZ49C).
**Authors:** Arch (the design record and the code: this half, 2026-12-10) and Docs (the chronology: section 3, to come).
**Status:** findings and a ruling (Arch, 2026-12-10). The ruling in section 4 was made final after Docs' chronology (section 3), which it was checked against.

## 1. What the design record says

| Record | Status | What it holds for learning |
|---|---|---|
| ADR-024, persistent context | Superseded by ADR-075 | Hierarchical preferences in JSON fields of existing models; no migration |
| ADR-054, cross-session memory | Approved | Three layers: conversational memory (24 hours), user history (all time), and "composted learning", which it leaves to "the Learning System architecture". That architecture was never written as an ADR. |
| ADR-075, personalization ownership | v0.2 accepted (07-06) | Per-user personalization is owner-scoped and server-owned. Lead's build chose a dedicated table, `personalization_contexts` (07-06). It holds *what Piper knows about you* (name, role, focus, standing priorities). The personality profile holds *how Piper talks*. |
| ADR-086, trust as visible grants | Accepted (12-05) | Nothing changes behaviour without the person's yes; Piper proposes from a code-kept record. |
| PDR-002 | | Earned trust: the proposal is earned from the record; the grant is the person's. |
| Epic V2 (2550) | Production, sprint 6 | A correction log the person can read; a repeated correction becomes a proposed, visible, undoable preference. |

**decisions.log** has 35 lines on learning or personalization. The ones that change the picture:
- 08-31: the pooled cross-user preference write was severed, and its data purged on xian's ruling (1613).
- 09-08: the learning loop was traced as disconnected at four joints (1735).
- 10-30: the first beta reply promised learning it couldn't do (2236).
- 11-04: a not-performed turn records no outcome (2188).

## 2. What runs today (code read 2026-12-10, origin/main)

There are four stores, and the joints between them are partly fixed since 1735 was written.

| Store | Written by | Read by | Changes behaviour? |
|---|---|---|---|
| `learned_patterns` (table) | every classified action of a signed-in account (`learning_handler.capture_action`), and Slack's attention model | the same chat turn (`get_suggestions`, `get_automation_patterns`), attached to the result as `suggestions`; the Learning page | **No.** Suggestions ride on the turn's result. Whether any page shows them is untraced. Success counts rise only from the Learning page's feedback routes, so the page shows "Success Rate 0%" (2602). |
| `users.preferences` (JSONB), the preference manager's namespaced key | the preference manager, write-through since 1574. Auto-apply now passes its gate (1735's no-op fixed) and writes `personality_<dimension>` | the preference manager (timezone, learning switches, approval settings) | **Not for learned personality.** `PersonalityProfile.load_with_preferences` reads the questionnaire's top-level keys (`communication_style`, `work_style`, `decision_making`, `learning_style`) from the same column, not the namespaced `personality_*` keys. A learned preference is stored and never read. |
| `personalization_contexts` (table, ADR-075) | its seeded default only (`upsert(..., is_seeded_default=True)`); no learning writer | the reply and classifier prompts, as the person's context | Yes, it shapes every reply, but nothing learned ever reaches it. |
| `personality_profiles` (table) | | | It is a profile store. The live profile path builds from `users.preferences` instead. |

**In one line:** Piper records what you do, and can now store a preference it detects. But the stores that shape its replies (`personalization_contexts`, and the questionnaire keys the profile reads) have no learning writer. So nothing it learns changes how it behaves. That is the end-to-end gap, and it is a wiring gap, not a missing subsystem.

## 3. Chronology (Docs)

**What this section is.** A dated story of learning in the project, from the omnibus logs, the published posts, the guides and the session logs, with a source for every line. It holds no rulings. **Provenance:** where a line says *xian*, the words are his (in his own post or quoted by the log as his). Where it says *the log*, the wording is the omnibus's summary of the day and not a direct quote. Every quoted phrase was re-checked against its cited line on 12-10. Source paths are relative to the repository root, and the number after the colon is the line.

**What it left out.** The website's Learn page and other public pages that live outside this repository were not read. The session logs were searched only for a few quotes, so more of xian's words may sit there. Three items have no date and are listed at the end.

### 3.1 Founding and design (2025-05 to 2025-12)

- **2025-05-27.** The founding question was how to build "a junior associate product management intern", and the log records the need for a system that could learn organizational context and improve over time (the log's wording). `docs/omnibus-logs/2025-05-27-omnibus-log.md:13`, `:17`.
- **2025-06-03.** Architecture work recorded "Learning as core feature not bolted-on afterthought" (the log). `docs/omnibus-logs/2025-06-03-omnibus-log.md:44`.
- **2025-08-02.** An autonomy ladder was sketched, "Pattern learner → Suggestion maker → Bounded autonomy", the early shape of the trust gradient. The same day set a design principle: learn "From metadata without personal content exposure". `docs/omnibus-logs/2025-08-02-omnibus-log.md:37`, `:129`.
- **2025-08-23.** A cross-feature learning loop was built so Issues and Morning Standup "share patterns". This pooled design is the one severed a year later (see 3.4). `docs/omnibus-logs/2025-08-23-omnibus-log.md:69`.
- **2025-10-14 and 10-26.** Pattern learning was reported operational, 94 lines, and an archaeology check found it connected with "7/7 tests pass". `docs/omnibus-logs/2025-10-14-omnibus-log.md:172`, `docs/omnibus-logs/2025-10-26-omnibus-log.md:122`.
- **2025-10-27.** The next day's live check found the system "doesn't *learn* from new conversation" (the log). `docs/omnibus-logs/2025-10-27-omnibus-log.md:51`.
- **2025-11-12.** xian asked: "What is the effort involved in wiring up automatic learning now?" He then decided to implement automatic learning during alpha (the log: "Implement automatic learning during alpha"), and the infrastructure was found to need "Manual API calls". The user-controls API followed the next day. `docs/omnibus-logs/2025-11-12-omnibus-log.md:146`, `:169`, `:153`, `docs/omnibus-logs/2025-11-13-omnibus-log.md:216`.
- **2025-11-26 and 11-27.** Design research treated the trust gradient as architecture, "How trust earns, how it's lost, how it's displayed". xian said "composting is a favorite metaphor of mine", asked whether a second journal broke the no-optional-complexity rule, and was told "The dream journal is load-bearing". `docs/omnibus-logs/2025-11-26-omnibus-log.md:254`, `docs/omnibus-logs/2025-11-27-omnibus-log.md:130`, `:142`, `:143`.
- **2025-11-29.** The composting architecture was designed in full, "Complete technical design", as a spec and not as code (the log). `docs/omnibus-logs/2025-11-29-omnibus-log.md:87`.
- **2025-11-30 and 12-02.** xian's post on relationship-first ethics described "a continuing relationship that remembers". The triad-model post recorded that no entity stores what Piper has learned about a user: "Trust state persistence is a missing model." `docs/public/comms/drafts/published/relationship-first-ethics.md:29`, `docs/public/comms/drafts/published/the-triad-model.md:52`.
- **2025-12-15.** Piper's composting ("How Piper transforms experiences → knowledge") was set apart from the team's own methodology composting. `docs/omnibus-logs/2025-12-15-omnibus-log.md:98`.

### 3.2 Built, audited, found partial (2026-01 to 2026-06)

- **2026-01-03.** Three context layers were decided, the third being composted learning where "patterns inform behavior without explicit recall" (the log). `docs/omnibus-logs/2026-01-03-omnibus-log.md:210`.
- **2026-01-04.** A personalization audit found the work 75 to 80 percent implemented, with the "Learning → preference bridge incomplete". The same day recorded "Onboarding IS the primer". `docs/omnibus-logs/2026-01-04-omnibus-log.md:180`, `:135`.
- **2026-01-08.** A standup preference learning system was built with five preference categories. `docs/omnibus-logs/2026-01-08-omnibus-log.md:157`.
- **2026-01-11.** xian floated partial, rotating dreaming cycles. A learning audit split what was built (preference learning, attention decay, the query loop) from what was spec only ("Composting Pipeline, Insight Journal, Dreaming Jobs"), and noted design documents had blurred composting (future) with learning (built). `docs/omnibus-logs/2026-01-11-omnibus-log.md:80`, `:196`, `:198`.
- **2026-01-27.** "Insights are composted output, not entities", with the lifecycle question deferred (the log). `docs/omnibus-logs/2026-01-27-omnibus-log.md:97`.
- **2026-02-16.** xian proposed the data-ownership line for the website, "What Piper learns about you stays with you." The final trust copy said "Your work. Your patterns. Yours." `docs/omnibus-logs/2026-02-16-omnibus-log.md:158`, `:165`.
- **2026-03-01 and 04-12.** Conversation states were built with a composted stage ("ACTIVE → ARCHIVED → COMPOSTED → DELETED"). Piper Zero filed memory architecture issues including a composting pipeline, with dreaming held for a talk with xian. `docs/omnibus-logs/2026-03-01-omnibus-log.md:98`, `docs/omnibus-logs/2026-04-12-omnibus-log.md:55`.
- **2026-05-02 and 05-03.** Insight work was split into pull, passive and push, with push behind a "Stage 3+ trust gate". xian ruled the Insight Journal should be "ONE behavioral identity, not a backend selector". Composting activation shipped ("9 methods + 15 unit tests") with an "anti-surveillance guardrail" on what learnings may say. `docs/omnibus-logs/2026-05-02-omnibus-log.md:41`, `docs/omnibus-logs/2026-05-03-omnibus-log.md:29`, `:34`, `:38`.
- **2026-05-29 to 06-02.** xian's post told of the Insight Journal page reported complete and verified yet unreachable by a user. His browser smoke found the Insight Journal isolated from the rest of the product. `docs/public/comms/drafts/published/verify-at-the-user-path.md:13`, `docs/omnibus-logs/2026-06-02-omnibus-log.md:28`.
- **2026-06-15 and 06-19.** The learning toggle returned a server error from a foreign key violation, then passed its test. `docs/omnibus-logs/2026-06-15-omnibus-log.md:101`, `docs/omnibus-logs/2026-06-19-omnibus-log.md:241`.
- **2026-06-17.** xian's post told readers Piper "earns the standing to do more on its own" as they use it, and listed whether it surfaces learning insights before being asked as something that should scale with trust. `docs/public/comms/drafts/published/the-trust-gate-that-wasnt.md:11`, `:45`.

### 3.3 A store, a dead loop and a live one (2026-07)

- **2026-07-05.** xian's post: asked what Piper had learned about his working style, it "confidently quoted placeholder data from a setup script back to me". `docs/public/comms/drafts/published/no-undo.md:43`.
- **2026-07-06 and 07-07.** The personalization store was ratified as per-user scoped ("genuinely new, live per-request") and built so cross-user reads are "closed impossible-by-construction" (the log). `docs/omnibus-logs/2026-07-06-omnibus-log.md:49`, `docs/omnibus-logs/2026-07-07-omnibus-log.md:50`.
- **2026-07-14.** The Weekly Ship told readers that memory was "scoped so tightly that no code path in the system can read it for the wrong user". `docs/public/comms/drafts/published/weekly-ship-051-draft-2026-07-14.md:27`.
- **2026-07-19.** xian answered that the dead learning issue was core and went back into the sprint: "learning is core". `docs/omnibus-logs/2026-07-19-omnibus-log.md:57`.
- **2026-07-21.** The learning loop was found "structurally dead behind a one-char JSONB comparison bug", and the fix reached beta ("Learning loop live on beta."). The Weekly Ship of 07-29 told readers "The learning loop actually learns now." `docs/omnibus-logs/2026-07-21-omnibus-log.md:331`, `:189`, `docs/public/comms/drafts/published/weekly-ship-053-draft-2026-07-29.md:25`.
- **2026-08-02.** A missing import had been recording every successful learning run as a failure. `docs/omnibus-logs/2026-08-02-omnibus-log.md:159`.

### 3.4 Pooling severed, four joints traced (2026-08 to 09)

- **2026-08-07.** The trust-gradient forensic found the delegation matrix had "zero production callers". xian's refinement: "confirmation is a hedge against misinterpretation, not a permission check." The elaborate trust-scoring design had earlier been replaced by cumulative context (xian's post, year not in its header). `docs/omnibus-logs/2026-08-07-omnibus-log.md:98`, `:99`, `docs/public/comms/drafts/published/the-deeper-why.md:17`.
- **2026-08-13.** xian's open-source post promised "No cross-user learning, enforced in the architecture itself rather than by policy alone", and the retention draft made it the headline trust property. `docs/public/comms/drafts/published/giving-it-away-and-wondering-who-may-want-it.md:28`, `docs/omnibus-logs/2026-08-13-omnibus-log.md:45`.
- **2026-08-31.** A sweep found a live production write path feeding a pooled cross-user preference store. xian: "yeesh that first one is bad. yes (a)", meaning sever the live write path then dispose of the pooling code, and he ruled to purge the pooled data. The cross-user pooling design from 2025-08-23 was gone from live writes. `docs/omnibus-logs/2026-08-31-omnibus-log.md:61`, `:107`, `:121`, `:222`.
- **2026-09-07.** xian's post: "two halves of a learning→tuning loop both exist and never touch." He wrote that he "sincerely hope[d] and expect[ed]" the two systems would be connected, and that this was not true yet. `docs/public/comms/drafts/published/dont-overpromise.md:31`, `:37`.
- **2026-09-08.** Four personalization stores were traced. The context store had no real write path ("nothing can ever tune it."), and the in-memory learning store was read by nothing with an "auto-apply branch" that was "a total silent no-op". The first-response notice, "I'll tune to your role and priorities as I learn them", was cut because nothing could deliver it. `docs/omnibus-logs/2026-09-08-omnibus-log.md:253`, `:256`, `:49`.
- **2026-09-24.** A census found the auto-apply function "still a silent no-op", then fixed it, and left a design question open: personality stores that have writers and no readers. `docs/omnibus-logs/2026-09-24-omnibus-log.md:271`.

### 3.5 Promises, the beta and the milestone (2026-10 to 12)

- **2026-10-30.** xian's first beta reply told a tester Piper would "surface things proactively". CXO ruled it Misleading because "the learning loop is open", and Arch ruled capability claims are code-rendered. `dev/2026/10/30/2026-10-30-0631-cxo-code-log.md:113`, `docs/omnibus-logs/2026-10-30-omnibus-log.md:177`.
- **2026-11-13.** The first learning item in the voice corpus told users "I don't have a private mode." `docs/tier1/learning.md:3`.
- **2026-12-05.** xian said learning and trust are "100%" the next value work. `docs/omnibus-logs/2026-12-05-omnibus-log.md:278`.
- **2026-12-09 and 12-10.** The Feature Guide's Learning section was still owed a rewrite. Arch reported one learning joint of four planned for 1.0 ("one learning joint is planned (V2, sprint 6), and three are not."). CXO's served read found the Learning page shows "a false 0% success rate". xian ruled that end-to-end learning gates the Production milestone with no sprint reorder (the log's paraphrase of his relayed words). `docs/omnibus-logs/2026-12-09-omnibus-log.md:60`, `dev/2026/12/10/2026-12-10-0602-exec-code-log.md:59`, `:37`, `:86`.

### 3.6 What Piper has said to people about learning

| When | Where | What it says | Source |
|---|---|---|---|
| 2026-01-31 | Alpha feature guide, now the Beta Feature Guide | "Piper learns your preferences over time", and a Learning System section ("Piper learns from your interactions over time", "This is experimental") | `docs/BETA_FEATURE_GUIDE.md:124`, `:245`, `:250` |
| 2026-02-16 | Website trust copy | "Your work. Your patterns. Yours." | `docs/omnibus-logs/2026-02-16-omnibus-log.md:165` |
| 2026-06-17 | xian's post | Piper "earns the standing to do more on its own" | `docs/public/comms/drafts/published/the-trust-gate-that-wasnt.md:11` |
| 2026-07-14 | Weekly Ship | memory scoped so no code path can read it for the wrong user | `docs/public/comms/drafts/published/weekly-ship-051-draft-2026-07-14.md:27` |
| 2026-07-29 | Weekly Ship | "The learning loop actually learns now." | `docs/public/comms/drafts/published/weekly-ship-053-draft-2026-07-29.md:25` |
| 2026-08-13 | Open-source post | "No cross-user learning", enforced in the architecture | `docs/public/comms/drafts/published/giving-it-away-and-wondering-who-may-want-it.md:28` |
| 2026-09-08 | First-response notice (cut) | "I'll tune to your role and priorities as I learn them" | `docs/omnibus-logs/2026-09-08-omnibus-log.md:49` |
| 2026-10-30 | First beta reply (ruled Misleading) | Piper would "surface things proactively" | `dev/2026/10/30/2026-10-30-0631-cxo-code-log.md:113` |
| no date traced | Project briefing | "learns and adapts to each PM's unique style and needs" | `docs/briefing/PROJECT.md:49` |
| no date traced | Legacy CLI guide | "Learns from Usage" | `docs/public/user-guides/legacy-user-guides/cli-commands.md:249` |

### 3.7 What the record shows (observations, not rulings)

1. **Learning has been called core at every stage.** The founding question (2025-05-27), the architecture (2025-06-03), the alpha decision (2025-11-12), "learning is core" (2026-07-19) and the milestone gate (2026-12-10) all say the same thing, across about 19 months.
2. **The build has been declared done, then found disconnected, at least four times.** Operational on 2025-10-14 and 10-26, not learning on 10-27. The Insight Journal reported complete on 05-29 and isolated on 06-02. The loop declared dead on 07-21, live the same day, "actually learns now" on 07-29, and traced as four disconnected joints on 09-08. Each time the gap was a connection and not a missing piece.
3. **Three public promises that outran the build were later cut, ruled misleading or flagged for rewrite.** The 09-08 notice was cut, the 10-30 reply was ruled Misleading, and the Feature Guide section is still owed a rewrite. The privacy promises, no cross-user learning (08-13) and per-user scope (07-14), were not withdrawn in what this chronology read.
4. **The one thing that was severed on purpose is cross-user pooling.** It dates from 2025-08-23, was found live on 2026-08-31, and was severed and purged on xian's word. This chronology found no later request to bring it back (it did not search every log), and the privacy copy of 08-13 depends on its absence.
5. **Design ideas that exist only as spec.** The composting pipeline, the Insight Journal, dreaming jobs and the delegation matrix were specified early and audited as spec only (2026-01-11), then partly built in May 2026. Dreaming was held for a conversation with xian (2026-04-12) and this chronology found no decision.
6. **Two of xian's lines name what learning is for.** "What Piper learns about you stays with you" (2026-02-16) and "As you use it more, it earns the standing to do more on its own" (2026-06-17, in his post). A third, "confirmation is a hedge against misinterpretation, not a permission check" (2026-08-07), shapes the trust half.

### 3.8 Not dated

Three lines could not be dated: the project briefing and the legacy CLI guide (both in the promises table above), and the trust-scoring replacement post, whose header gives April 7 to 8 with no year.

## 4. Ruling: one canonical store (final, 2026-12-10)

1. **What Piper has learned about a person lives in one place:** the person's `personalization_contexts` row (ADR-075's server-owned, owner-scoped store), in a `learned` section kept apart from what the person typed. A learned item says what it is, where it came from (the evidence counts, never content), when, and whether the person accepted it.
2. **Every prompt-shaping reader reads learned items only from there,** and only the accepted ones. The profile's questionnaire keys stay the person's declared answers. A learned item never overwrites a declared one; it is proposed as a change to it.
3. **Nothing learned takes effect without the person's yes.** Auto-apply becomes a proposal through ADR-086's grants: a pending offer, acted on only by its owner, with a 14-day cool-down on a decline. The `personality_*` keys stop being written as live preferences. They become proposal evidence or are retired.
4. **`learned_patterns` stays the raw record of actions,** the evidence. It is never read directly into a prompt. Its success counts come from real outcomes, not only the Learning page (2602's fix).
5. **The correction log (V2) is the first writer into the `learned` section.** That makes V2 the first end-to-end path: a correction, then a log entry, then a proposal, then the person's yes, then an accepted learned item, then the prompt.
6. **The erase plan and export cover the `learned` section** in the same change that creates it (ADR-086 condition 8).
7. **It holds what the history already promised.**
   - **Per person, never pooled.** The pooled design (2025-08) was purged on xian's word (2026-08-31), and the public promise of 08-13 ("No cross-user learning, enforced in the architecture itself") depends on that. The learned section is owner-scoped like the row it lives in, and is covered by ADR-079's owner rule.
   - **Learned from metadata, never content** (2025-08-02's principle). Evidence holds counts and references (ADR-086 condition 8), not what the person wrote.
     The one exception is words the person gives Piper on purpose as a correction (V2; posture line 10). They are kept in the person's words, shown to them, and deletable by them. Piper never extracts content from the person's work to learn from it; it keeps what they chose to tell it, visibly.
   - **The person can see it and it stays with them** ("What Piper learns about you stays with you", 2026-02-16): visible, and it goes with export and erase (point 6).
8. **Out of scope, said so to save rediscovering them:**
   - **Dreaming jobs:** specified in 2026-01 and never built; still held for a talk with xian.
   - **The delegation matrix:** zero production callers (2026-08-07); ADR-086's grants replaced it as the permission model.
   - **Composting and the Insight Journal:** they turn experiences into insights, a different path from what Piper learns about a person's preferences. They don't write into the learned section unless a later ruling says how.
   - **Cross-user patterns of any kind.**
   - **Two learning-side stores have no live input on the served build (added 2026-12-18, Lead's reads for 2159 and 2712, PPM 01MA5C94X1):**
     - The knowledge graph has no live writer: the HTTP write routes are being removed (2712), and the in-process to-do path is never wired, because all seven constructions of the to-do service pass no knowledge service.
     - The compost bin has no producer in production: the two lifecycle hooks have no caller, and only the dev routes, which 404 in production, add objects (Lead 01MA510PTK).
     - **Production's learning condition depends on neither.** It rests on the `learned` section of `personalization_contexts` alone, with V2 (2550) as the first writer (point 9). Whether the graph gets a designed writer or its read routes retire is PPM's call, made against this plan.
9. **Where this lands.** This section is the ruling of record for "learning works end to end" (the 1.0 condition PPM proposed, 2026-12-10). It amends ADR-075, whose `personalization_contexts` store now holds a `learned` section, and it binds V2 (2550) as the first writer. The build is Lead's, in PPM's order; the store change is a migration, so it is my read and xian's word for its promotion.

## Verified how

- Read the four ADRs' status and decision sections, and grepped decisions.log for learning and personalization (35 lines; the four above read).
- Code read on origin/main this turn:
  - `learning_handler.py` and its callers in the chat path (intent_service lines 4400 to 4480);
  - `user_preference_manager.py` (1574's persistence block);
  - `preference_handler.apply_auto_preferences` and the `personality_*` write;
  - `PersonalityProfile.load_with_preferences` and `_create_from_preferences` (the keys read);
  - `personalization_repository.upsert` and its only caller.
- Not traced: whether `suggestions` reach any page; `personality_profiles`' writers.
