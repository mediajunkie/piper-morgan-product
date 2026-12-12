# Production as epics: a proposal for xian's planning session (12-05)

**Author:** PPM, 12-05. **Status: PROPOSAL** for step 4 of xian's process ("we plan together"). Nothing is created on GitHub until he ratifies.
**His goal:** what Production needs, an updated roadmap, and an updated Production plan, expressed as epics.
**Inputs (step 3, the team's gap):**
- Arch's candidate epics: `docs/internal/architecture/current/document-epics-candidates-2026-12-05.md`.
- CXO's person-side table: `docs/internal/design/mux/document-epics-person-side-cxo-2026-12-05.md`.
- PZ's first-use ranking: mail 01M93N4Z59.
- The value-proposition v2.
- Lead's feasibility read (01M93NAXD4), folded in below.

## The epics

Four families. Each epic lists the open issues it gathers (already in Production) and its size class (Arch's estimates).

### Value: Piper becomes an assistant (value-proposition v2's path)
| Epic | What it delivers | Gathers | Size |
|---|---|---|---|
| **V1. Trust as visible grants** | What Piper may do, readable and changeable by the person. Piper proposes a promotion from its track record, and the person grants it. | 2135 | M, needs Arch's mechanism |
| **V2. Learning from correction** | A correction log the person can read ("what you corrected me on, and why"). A correction repeated becomes a proposed preference, shown and undoable. | 1735 | M |
| **V3. A standup that saves a check** | Leads with decisions; says live, not merged; each item marked whose problem, blocking or not, new or not; says what it couldn't read; shows commitments aging. Invited on day one. | 1591 and the standup family | M |
| **V4. One cadence** | Piper wakes once a day, only within what the person has granted. | 1032 (built, unreachable) | S, after V1 |

### Documents (xian's 12-05 answers)
| Epic | What it delivers | Gathers | Size |
|---|---|---|---|
| **D1. One document record** | One record whatever the source; the dead code goes. | (new) | M |
| **D2. Erase follows the document** | Erase never takes another owner's chunks, and derived data goes with its document. **Gates D3.** | 2465, with 2158 | S to M |
| **D3. Uploads indexed by default, locally** | Local embeddings for every readable type. The reply says it indexed (xian's 1.0 goal). | 2226, 2244 | **L, the long pole** |
| **D4. Associations, not buckets** | Documents with projects and chats, many to many. A chat reaches a document inherently, through an association, or because the person added it. Documents first (Gall's law); Arch's option A behind one service, with `created_by` and `ratified` on every link. | (new) | M |
| **D5. Search covers every document Piper holds** | Notion is one source. The reply says what it searched and what it didn't (CXO). The words-first step can start now. | (new); today's line from 2517 | M |
| **D6. What Piper kept is visible and removable** | Per document. | (new) | S to M |
| **D7. Long files read in pieces** | "yes and yes" (xian). | 2534 | M, on D3's chunker |
| **D8. Viewer and lifecycle** | Later. | 712, 713 | M |

### Projects (P1 https://github.com/mediajunkie/piper-morgan-product/issues/2628, P2 https://github.com/mediajunkie/piper-morgan-product/issues/2629, P3 https://github.com/mediajunkie/piper-morgan-product/issues/2630; filed 12-11, no longer provisional: xian dropped the sketch, Exec 01M9M0W3XF)
| Epic | What it delivers | Size |
|---|---|---|
| **P1. Products and projects, many to many** | Neither derives from the other. | M |
| **P2. Piper proposes, the person ratifies** | The same `ratified` mechanism as D4. | L |
| **P3. Simple lists exposed** | Lists are already a primitive. | S to M |

### Mobile and tablet (added 12-09 `17:26`, xian via Exec 01M9ERDKYQ)

| Epic | What it delivers | Gathers | Size |
|---|---|---|---|
| **M1. Mobile and tablet** (https://github.com/mediajunkie/piper-morgan-product/issues/2591) | The app usable on a phone and a tablet: CXO's bar, a surface inventory at those widths, a render test that holds it, xian's served read on his phone and iPad. | 2590, 1907, 1564, 2278 | M to L, unsized (Arch sizes after CXO's bar) |

Proposed placement (xian decides): 2590 in sprint 4 as a served defect; the bar and the inventory in sprint 5 beside V3's design; the builds in sprint 6.

### The self-hosted beta (sprint 4 goal 1)
| Epic | What it delivers | Gathers | Size |
|---|---|---|---|
| **S1. A self-hosted beta for a small group** | Owner setup; others reach the copy over the owner's private network with HTTPS (Tailscale Serve, to be tested); releases to follow; the guide. | 2533, 2532, 2474, 2351 | M, mostly in flight |

**Outside the epics, and staying:** the cohort's served defects (placed as they come, within a working day), the OpenAI parity work (2149, 2507 to 2510), and 2158 (account deletion; D2 shares its first step).

## A sequence for the sprints (PPM's proposal; the sprints' dates are fixed by xian's cadence rule)

The constraint is one builder (Lead, with coding agents) plus Arch's reads. So each sprint gets at most one L and two Ms of new build, beside the cohort's defects.

- **Sprint 4 (12-11 to 12-24):**
  - S1 to served;
  - D2 (it gates D3);
  - D1;
  - D5's words-first step (small);
  - **V1's design and first build** (it's xian's "100%" value work);
  - V3's design, with CXO;
  - Lead's D3 feasibility read and Arch's V1 mechanism ruling inside the sprint;
  - export (2159), as already in the draft, competes for the same builder. PPM's recommendation: hold it to steps 1 and 2 (the inventory move shared with D2) so V1 gets the build days.
- **Sprint 5:** D3 (the L), D4 (option A), V3's build.
- **Sprint 6:** D5's real search, D7 on D3's chunker, D6, V2, V4.
- **After the sketch:** P1 to P3, sequenced when the projects vision is on record. *Updated 12-11:* xian says there is no projects sketch (the document sketch was meant, and is moot; Exec 01M9M0W3XF). P1 to P3 no longer wait on one; PPM sequences them when a sprint has room.
- **Later:** D8.

**The readiness bar for inviting the whole waitlist** (proposed in v2): V1 and V3 served. In this sequence that lands in sprint 5 or 6, not sprint 4.

## Lead's feasibility read (01M93NAXD4, folded in `09:52`): it changes sprint 4

- **All of it is buildable.** D3 is three pieces, each judged served on its own:
  - **D3a**, the local embedding function and a new collection: about 3 Lead-days, no new behaviour for a person;
  - **D3b**, an upload is ingested: about 3 days, a state the person sees, and CXO's words;
  - **D3c**, every readable type: about a day per type.
- **Do D1's and D2's schema with D3a's re-embed as one pass:** one migration and one index rebuild instead of three. About **two weeks of Lead's time**, which is roughly all of sprint 4's build.
- **D4 (option A) is cheap and independent.** A coding agent can do it with a tight brief beside that pass.
- **Two prerequisites aren't code, and both are xian's hand:**
  1. a current memory reading from the beta machine (the last is 11-03, about 475 MB free of 1 GB);
  2. 2244's served row, "an ingest survives a deploy", by the operator CLI on the host. D3 on beta shouldn't start until it's served. *Updated `10:13` (Lead 01M93PJGB7):* that row **can't run before D3a**. The operator ingest embeds through a key-bound function, and since 1812 and 2519 there's no key behind it. Lead proposes it becomes D3a's own first check. So **xian has one prerequisite, the memory read** (bar: `MemAvailable` 300 MB or more), plus an optional `ls` before and after a deploy, which Exec puts on his card.
- Unmeasured until built: embed time on Fly's shared CPU (3 to 6 s for 10 pages, estimated), and int8 retrieval quality.

**So sprint 4 holds one of two builds for Lead, not both. This is xian's choice:**
- **(a) The documents pass first:** D1, D2 and D3a as one pass, with D4 by a coding agent alongside. V1's mechanism is ruled by Arch inside the sprint, and V1's build moves to sprint 5.
- **(b) V1 first** (the value work he called "100%"): V1's build, with D2 alone (small, and it gates D3) and D4 by a coding agent. The documents pass moves to sprint 5.

**PPM's recommendation: (b).** The value-proposition read concluded that learning and trust are what make Piper an assistant, and the waitlist bar waits on V1. The documents pass is sound, but nobody is waiting on it, because uploads already work, read and summarize. Either way, xian's two hand-steps (the memory read, 2244's CLI check) can happen in sprint 4 so D3 isn't blocked when it comes.

## HOST's custody lines (01M93NKYJ1, folded in `10:00`)

- **D4: an association never confers access.** It says where a document is relevant. Reading it still checks that the reader owns it, or that the owner gave it to them. This is a rule and a pin.
- **D3: "index by default" waits on D3a.** Until local embeddings ship, indexing by default would send every uploaded document's chunks to OpenAI on the account's key. So the default turns on with D3a, and the words say "indexed on this server" only once that's true. This ties D3b's default to D3a's landing, in either sprint option.
- **D2 and D6: every new store** (chunks, the new collection, the association rows) **is named in `erase_user.py`'s plan in the same change that creates it.**
- 2534 adds volume, not a new recipient. HOST reads Lead's cost line.

**Arch (01M93NDZQ3):** Lead's one-pass plan (D1, D2 and D3a) is accepted, and V1's mechanism ruling can come inside sprint 4. 2135 is now owner:arch and framed as V1.

## 2534 pricing (Lead 01M93NSKY3, `10:01`)

An over-cap file costs about 37 cents and takes 42 to 58 s on Anthropic, because **summaries run on Opus by default**. On OpenAI it's 8 cents and 6 s. The preferred lever (CXO and PPM) is a smaller model for the map calls plus an output limit, re-priced before any build. **If the Opus summarize default was chosen rather than accidental, changing it is xian's call** (it's what a person's key is spent on). **Traced (`10:13`): an accident.** Arch ruled seven task names onto the default tier, with an unknown name falling back to default rather than the top model (2536, placed in D, owner:lead; CXO reads a before and after first). 2534's map calls go on the light tier with a 300-token cap, and are re-priced after 2536 lands. Not xian's call: no model was ever chosen. Arch also proposes an Anthropic day ceiling at parity with OpenAI's, which is a guard change: HOST rules it, and xian is told.

**D3's say-so (CXO):** only after D3a: "Piper has read this file on this server so chat can find things in it. Nothing was sent anywhere else." Before D3a, there's no default indexing and no line.

## The roadmap update

The Production milestone is 1.0. This proposal makes its spine:
1. the cohort supported;
2. the self-hosted beta;
3. Piper as an assistant (V1 to V4);
4. documents done right (D1 to D7);
5. projects, after the sketch.

PPM rewrites the roadmap page to this spine once xian ratifies. No date is proposed here: dates and slips are xian's.

## For xian to settle in the session

1. Is the epic set right? Anything missing or out of place?
2. The sequence, above all whether V1 goes ahead of D3 in sprint 4.
3. Export (2159) held to steps 1 and 2 in sprint 4: yes or no.
4. When he narrates the sketch (it unlocks P1 to P3).

**Conflict to note:** CXO's table recommends D3 start on "ask me" once per account. xian's 12-05 ruling is that **1.0 indexes by default and says so**, with asking as a possible Dot Release feature (2535). PPM has told CXO that his ruling governs.

Verified how: Arch's epics file read (sections D1 to P3 and the order); CXO's and PZ's mails read whole; issue numbers from those sources and today's filings. The size classes are Arch's. The sequence and the capacity rule are PPM's judgment.


## xian's ruling, 12-05 `16:48`

- **The epic set looks good.** P1 to P3 stay provisional until his sketch.
- **Sprint 4: (b), V1 first.** The documents pass (D1, D2 schema, D3a) moves to sprint 5. D2's erase fix can go in sprint 4 if there's room. D4 goes to a coding agent alongside.
- **Associations confer no permission** "at least for now". A future enterprise or teams feature might add richer permissions, not today. (HOST's custody line, now xian's.)
- **New, placed in D:**
  - https://github.com/mediajunkie/piper-morgan-product/issues/2547 (a per-account spend cap that tells the person when it's reached);
  - https://github.com/mediajunkie/piper-morgan-product/issues/2548 (Piper steers model choice per task, including subagents under BYOC).
- **A research question for CIO, with Pard:** how close local models, or a much cheaper hosted service, are to reading and indexing documents well. It feeds D3 and 2548.

**Created on GitHub by PPM `16:51`:** V1 https://github.com/mediajunkie/piper-morgan-product/issues/2549, V2 2550, V3 2551, V4 2552, D1 2553, D2 2554, D3 2555, D4 2556, D5 2557, D6 2558, D7 2559, D8 2560, S1 2561. Label `epic`, Production milestone, board Todo, plan rows in T, Doc and Dist. P1 to P3 wait on the sketch.
