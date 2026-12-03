---
name: draft-blog-post
description: Build the scaffold for a narrative or insight post in the editorial calendar, a beat outline PM writes from ("AI prompts human"). Use when Comms prepares the next post for a slot, when PM hands off a slot, when starting from a source artifact (session logs, omnibus, Granola transcript), or when converting or refreshing an existing scaffold. Mandates a Phase 0 pipeline inventory, the calendar row at file creation, and a sourced, status-checked outline with reference notes at the end. Comms writes prose only when PM asks for a full draft. To review PM's finished prose, use review-pm-draft.
scope: role-specific
version: 2.0
created: 2026-05-15
updated: 2026-12-03
concept: "Concept: docs/internal/planning/comms/building-narrative-method.md (added 2026-10-14, sunset-or-renew inventory; CIO)"
---

# draft-blog-post

> **Comms builds scaffolds, PM writes prose** (PM 2026-10-07, "AI prompts human"). Since 2026-12-03 the scaffold is a **beat outline** (xian). Format, skeleton and worked example: `docs/internal/planning/comms/blog-post-template.md` § Scaffold mode. Reviewing PM's prose once it lands is `review-pm-draft`. Ships are Exec's (`draft-weekly-ship`).
>
> **Formatting rules have one home: `template-audit`** (PM 2026-10-12, CIO's R6 decision D-C). This skill cites check numbers ("template-audit #8") instead of restating rules. Where the two disagree, template-audit wins and this skill gets fixed.

v2.0 (2026-12-03, CIO consult 01M8YXYD1C): scaffold-only. The prose sweeps moved to `review-pm-draft`, the Ship variant notes were dropped (`draft-weekly-ship` already covers them), and the May prose examples were dropped (they're in git history).

## When to Use

- Preparing the scaffold for a calendar slot (usually after `continue-narrative` confirms a beat)
- PM hands off a slot ("prepare the next one")
- Building from a source artifact (session logs, omnibus, Granola transcript, talk notes)
- Converting an older scaffold to the current format, or refreshing one whose facts have moved

Not for: PM's prose (`review-pm-draft`), the Weekly Ship (`draft-weekly-ship`), workstream review memos, mail, or internal docs.

## Phase 0 — Pipeline inventory (precondition — MANDATORY)

Cheap (≈2 seconds); the first step before any drafting or planning. This is Layer C of the orphan-prevention framework: make consulting the pipeline state mandatory at the start of every drafting session, so planning can't anchor on "what new should we draft?" without first asking "what's already in flight?"

The fail-mode this prevents: the May 17–23 9-beat-slate planning that produced 4 orphans (BYOC, Briefing-to-Vision, From-Abstraction-to-Worked-Example, Meta-Observation-Pattern) because the hand-maintained open-topics tracker had gone stale and was never consulted. Layer C makes the consultation mechanical.

### Required: two scripts, every drafting session

**1. Drafts↔calendar reconciliation** (Layer D mechanism; Layer C invocation):

```bash
python3 scripts/reconcile-drafts-calendar.py
```

Exit 0 = clean. Any drift output = surface and address before drafting new pieces. The script detects three failure modes:

- **TRUE ORPHANS** — `docs/public/comms/drafts/*.md` files with no calendar row referencing them (the "lost draft")
- **MISSING DRAFTPATH** — active (drafted/queued) rows with empty `draftPath` column (file↔row link unrecorded; naive reconciliation false-flags + file rename silently breaks the link)
- **STALE DRAFTPATH** — active rows whose `draftPath` points to a file that no longer exists

⚠️ **A TRUE ORPHAN can be a fork of already-published content under a different title, not a genuinely lost draft — the byte-identical check catches a literal leftover copy but is blind to a retitled fork.** Real incident, 2026-09-06: "Patterns Naming Patterns" was the original May 23 draft, slotted for Jun 20. Before that date, someone copied it into a new file, retitled it "This One's Taken," and published *that* — but the commit message called it a "rename" while the original file was never deleted, just left with no calendar row. A later orphan-rescue (Jul 4) found the true orphan, confirmed it wasn't byte-identical to anything (correct — it wasn't, the fork had a different filename and separately edited prose), and rescheduled it. PM caught it mid-illustration, four months later, only because the story felt familiar. **Before scheduling a rescued orphan, check whether its `workDate`/`endWorkDate` overlaps an already-published piece's `workDate`/`endWorkDate`, and if so, read both — a shared date range on a genuine orphan is the signature of exactly this fork.** (The date-range check alone is noisy — narrative beats and insights routinely share a week with a Weekly Ship covering the same window, which is expected, not a duplicate. The signal is a *non-Ship* overlap on the same or near-identical date range, which is rare enough to warrant a direct read.)

**2. Drafted-and-awaiting view** (Layer B mechanism; Layer C invocation):

```bash
python3 scripts/comms-open-topics.py
```

Shows three calendar-derived sections:

- **DRAFTED** — `status=drafted` rows (drafts that exist but aren't yet on the calendar with a pubDate; awaiting PM voice-pass + scheduling)
- **OVERDUE** — `status=queued` rows with past pubDate and empty URL columns (publication slipped)
- **QUEUED upcoming next 14 days** — heads-up for voice-pass cadence + footer-tease relevance

### What to do with the output

- **Clean reconciliation (exit 0) + nothing surprising in open-topics**: proceed to Phase 1.
- **Drift in reconciliation**: address the drift before adding new drafts. True orphans need calendar rows (Layer A's prevention applies at the moment-of-creation; Layer D catches what slipped through). Missing/stale draftPath needs the calendar column populated or the file located.
- **Overdue items in open-topics**: surface to PM before drafting new pieces — overdue queued work may need attention before adding more queue depth.
- **Drafted-awaiting items**: notice whether any overlap with what you're about to draft. If a topic is already drafted, don't re-draft — pick it up or pair-up.

### Why this is Phase 0, not Phase 1

Phase 1 is *pre-draft orientation for a specific piece you're about to write*. Phase 0 is *pre-planning awareness of the pipeline as a whole*. The Phase 0 inventory grounds the Phase 1 work in current state — without it, you can plan against a stale mental model. The May 24 incident proved hand-maintained trackers go stale silently; scripted views can't.

---

## Phase 1 — Pre-draft orientation

Cheap; prevents drafting-the-wrong-slot rework AND prevents orphan drafts (drafts that exist on disk without a calendar row).

### Calendar-row check (MECHANICAL FIRST STEP — non-negotiable)

**Every draft must have a calendar row from the moment the draft file exists.** This is the prevention layer for orphan drafts — files that sit in `docs/public/comms/drafts/` without ever getting tracked in the calendar. See the May 24, 2026 incident: four orphan drafts (BYOC, Briefing to Vision, Meta-Observation, From Abstraction) sat untracked for 4–7 weeks because the calendar wasn't consulted at draft creation.

Before saving any new draft file:

1. **Open** `docs/internal/planning/comms/editorial-calendar.csv` and check whether a row already exists for this draft.
   - If yes: confirm slot details (pubDate, category, slug, draftPath). The row is already tracking your work; proceed to Required reading.
   - If no: you are drafting forward (pipeline-extension mode, exploratory drafting, etc.). Add the row now, before saving the draft file.

2. **Adding a `drafted` row** — fill these fields:
   - **title**: the working title (no number-led titles)
   - **theme**: `insight` / `building` / `ship`
   - **status**: `drafted` (NOT `queued` — that's for PM-scheduled work)
   - **workDate**: start of the source-work-period (when the work the piece describes happened, not the drafting date — per `feedback_calendar_workdate_is_source_work_period`)
   - **endWorkDate**: end of source-work-period if multi-day, blank otherwise
   - **draftPath**: `docs/public/comms/drafts/{slug}.md`
   - **notes**: 1-3 sentences naming the through-line + source + any flags
   - **Leave blank**: pubDate, all URL fields, blog paths, cartoon, chatDate, altText, caption (PM fills these at scheduling / publication)

3. **CSV gotchas to honor**:
   - Title with comma → wrap whole field in double quotes: `"Mechanical First, Then Read"`
   - Notes with commas → wrap notes field in double quotes (standard)
   - 18 columns total; 17 commas separating fields; empty fields at tail mean trailing `,,`

4. **Commit the calendar row + the draft file in the same commit.** Treats them as a single unit; the row exists from the moment the file does.

### Required reading

After the calendar-row check, before drafting body content:

1. **Voice & tone guide** — `docs/internal/planning/comms/xian-voice-tone-guide.md`
   - Read whenever drafting after a gap (>2 days)
   - Note any PROPOSED blocks pending PM voice-pass — apply those with awareness; PM may revise
   - Voice-passed (canonical) blocks apply unconditionally

2. **Blog style guide** — `docs/internal/planning/comms/blog-style-guide.md`
   - House terminology where the deliberate choice is NOT the conventional one (e.g. "Minimum
     Valuable Product," not "Viable") — check this **before** "fixing" any spelled-out acronym or
     term that looks like an error, at draft time and again at any later proofread pass
   - Created 2026-09-12 after a second incident of the same mistake, on two different roles, both
     from treating a documented deliberate choice as a typo without checking first
   - If a term isn't listed here or in the glossary and still looks wrong, flag it rather than
     silently "correcting" it — especially on anything PM has touched directly (admin-UI edits can
     land between a sync and a read)

3. **Editorial calendar** — `docs/internal/planning/comms/editorial-calendar.csv`
   - Confirm slot: which row are you filling? What's its pubDate, category, slug?
   - Pull what the previous published piece's footer is teasing — your opening should resonate with that tease; your own footer teases the next **non-Ship** item on the calendar (Ships sit outside the tease chain, template-audit #6)

4. **Open-topics tracker** — `dev/active/comms-open-topics.md`
   - Quick state-of-play on what's drafted, pending, flagged
   - Especially relevant when the slot ties to a topic with prior PM input
   - (Layer-B note: this tracker is being deprecated in favor of a calendar-derived query; until B lands, keep reading the hand-maintained file)

### Source check

If building from a source artifact (session log, omnibus, Granola transcript):
- Note the source file path(s) for citation when claims need verification
- Identify the dateline range that's substantively in scope (when the work happened, not when you're writing)

### Cadence check

- Ship Tuesday, narrative Thursday, insight Saturday (xian 11-17, from Ship #070 on 11-24). Check the calendar for exceptions.
- The footer tease target is the calendar's next **non-Ship** post: compute it with template-audit #6's snippet, don't eyeball it.

## Phase 2 — Build the outline

Start from the skeleton block in `blog-post-template.md` § Scaffold mode. The working area is the beats. Everything else goes under the break line.

### Beats

- One `# Beat N: <topic>` heading per beat, in story order for a narrative and argument order for an insight. Insights don't need chronology.
- Under each beat, bullets on what to cover: the facts, numbers, times and **verbatim** quotes PM needs. Write no sentences for PM, no citations and no notes to self. A bullet can be a fragment.
- An insight usually opens on the principle and closes on what it means for any team (the product-manager reach). A narrative opens on the scene.
- Mark optional material as optional in the bullet ("Optional: ...").
- Wording in bullets still follows the public-prose rules, because PM may lift a bullet as written: no semicolons (template-audit #8), no "load-bearing" (#9), no "cohort" (#10), agents never "people" (#11), no tics or "honest" (#12).

### Every fact sourced, every status current

- Every fact and quote gets a source line in **Sources by beat** below the break (log path + line, omnibus line, decisions.log line, commit, issue). Re-open each quote at its source, and record the count ("5 of 5 match").
- Anything that can move (issue state, served build, a hold or ruling) gets re-checked when the scaffold is built or refreshed, with the date read. Say "re-check the week you write" in the beat if it can move again.
- Superlatives ("first", "longest", "most") need a check. Name the check in the notes, or soften.
- If something can only come from PM, put it in the notes as a question, not as a bracket in the working area.

### Reference notes (below the break)

The sections are listed in the template: About this outline, Sources by beat, Already told elsewhere, Careful with these, Possible angles, Left out on purpose. Search the published posts for the same dates before writing "Already told elsewhere".

## Phase 3 — Before PM sees it

- **Tease target**: computed with template-audit #6's snippet. The title it names is a working title until PM locks it. Say which in the placeholder.
- **Opacity in the bullets**: role names, acronyms, issue numbers and in-jokes are fine in the reference notes. In the working area, gloss or translate anything a reader wouldn't parse, so PM doesn't carry it into prose (template-audit #14, #15).
- **Pattern, PDR and ADR names** checked against the source document, not paraphrased from an omnibus.
- **Placeholders**: only `[TEASE: ...]` and `[Reader question ...]` in the footer. template-audit #5 fails them at publish time, so PM fills them.
- **Commit** the scaffold with its calendar row (`status=drafted`, draftPath set) in one commit, and log it.

## Anti-patterns

| Don't | Why | Instead |
|---|---|---|
| Write paragraphs "to save PM time" | PM's outside feedback (10-05): posts had started to sound AI-written | Bullets of facts and quotes |
| Put citations or notes in the beats | Clutters PM's working area (xian 12-03) | Sources by beat, below the break |
| Carry a status forward without re-reading it | 12-12's scaffold said "held" a week after the change landed (found 12-03) | Re-check movable facts at build and at refresh |
| Save the file without a calendar row | Orphan drafts (May 24: 4 orphans, 4-7 weeks each) | Row and file in the same commit |
| Restate a formatting rule here | Copies drift | Cite the template-audit check number |

## Checklist (before telling PM it's ready)

- [ ] Phase 0 scripts run, drift addressed
- [ ] Calendar row exists (`drafted`, draftPath), committed with the file
- [ ] Skeleton shape: title, dateline, `# Beat N:` beats with bullets only, footer placeholders, the exact break line, reference notes
- [ ] Every fact has a source line, quotes re-opened with a count
- [ ] Movable facts re-checked, dated
- [ ] Tease target computed (template-audit #6)
- [ ] Bullet wording passes template-audit #8-#12

## Cross-references

- Format and skeleton: `docs/internal/planning/comms/blog-post-template.md` § Scaffold mode
- Upstream: `continue-narrative` (is there a beat?). Downstream: `review-pm-draft` (PM's prose), then `template-audit`, then `publish-to-blog` (Docs)
- Voice and tone: `docs/internal/planning/comms/xian-voice-tone-guide.md`. House terms: `docs/internal/planning/comms/blog-style-guide.md`
- Calendar: `docs/internal/planning/comms/editorial-calendar.csv`
