# Staggered Audit Calendar 2026

**Proposed**: January 3, 2026
**Purpose**: Prevent "audit week" clustering by offsetting recurring reviews
**Owner**: Chief of Staff (tracking), respective owners (execution)

---

## Audit Types & Cadences

| Audit Type | Cadence | Duration | Owner | Methodology |
|------------|---------|----------|-------|-------------|
| Pattern Sweep | 6 weeks | ~1 day | Lead Dev + specialized agents | `dev/active/pattern-sweep-2.0-framework.md` |
| Methodology Audit | Trigger-based (within 2 weeks of a milestone gate closing, not a two-week sprint end; 8-week max interval) | ~2 hours | CIO | `methodology-audit-policy-updates-2026-03-16.md` |
| Documentation Audit (quality/accuracy) | **Weekly** | ~1 hour | Docs | `.github/workflows/weekly-docs-audit.yml` |
| Documentation Audit (housekeeping/infra) | **Monthly** (1st Mon) | ~1 hour | Docs | `.github/workflows/monthly-housekeeping-audit.yml` |
| Workstream Review | Weekly | ~1 hour | CoS + PM | N/A (informal) |
| Quarterly Maintenance Sweep | **Quarterly** (Jan, Apr, Jul, Oct 1) | ~2 hours | Docs | `.github/workflows/quarterly-maintenance.yml` (issue checklist, see "Quarterly sweep scope" below) |
| Role Health Check | 4 weeks | ~30 min | HOST | `docs/internal/operations/role-health-check-methodology.md` |
| Skill-Candidates Review | **Monthly (1st Tue)** | ~20 min | PM + Exec (CIO/HOST triage input) | `docs/internal/operations/skill-candidates-review.md` |

### Quarterly sweep scope

`.github/workflows/quarterly-maintenance.yml` opens a "Quarterly Maintenance Sweep" issue on the first day of January, April, July and October (pattern from #449, the Q3 2026 close ran in #1909). The sweep covers four things, and the issue's checklist is the working list:

1. **Documentation cleanup**: triage `dev/active/`, scan the `docs/` root for misplaced files, check NAVIGATION links, confirm the briefing is fresh.
2. **Archive review**: move deprecated folders to `archive/`, update README stubs, look for orphan directories.
3. **Code hygiene**: directories missing `__init__.py`, TODOs without an issue number, hard-coded test data.
4. **Agent infrastructure**: undelivered mail, each role archiving its own `mailboxes/{role}/read/` with `scripts/archive-mailbox-read.py`, outdated skills, hooks still working, editorial calendar column count.

A fifth item, beads health, was dropped on 2026-10-14 because beads is not installed on Amber. Docs owns the sweep. The workflow file carries a `Concept:` line pointing here.

**Cadence split ratified 2026-07-04** (HOST + CIO input, PM-authorized): weekly = quality/accuracy (briefing freshness, link integrity, README reviews, sprint alignment); monthly = housekeeping/infra (agent infra, dev/active cleanup, metrics, workflow improvement). HOST runs a separate 4-weekly welfare-lens pass on agent infrastructure.

**Skill-Candidates Review slotted 2026-07-09** (CIO, confirming HOST's proposal): every other row in this table is Monday-anchored (Doc Audit weekly + monthly, Role Health, Pattern Sweep all fire on Mondays per their GH workflow crons below) — 1st Tuesday is a genuinely clean offset, not just adjacent-day cosmetics. One real wrinkle: 1st-Tuesday usually falls the same week as Doc Audit's 1st-Monday housekeeping pass, which is within the "≤2 heavy audits/week" limit but worth naming — if a third heavy audit (Methodology, trigger-based) ever lands the same week, that's the one combination to watch.

---

## 2026 Calendar (Staggered)

### Q1 2026

| Week | Mon | Pattern Sweep | Methodology | Doc Audit | Role Health |
|------|-----|---------------|-------------|-----------|-------------|
| 1 | Jan 6 | | | ✓ | |
| 2 | Jan 13 | | | ✓ | |
| 3 | Jan 20 | | | ✓ | ✓ |
| 4 | Jan 27 | | | ✓ | |
| 5 | Feb 3 | ✓ | | ✓ | |
| 6 | Feb 10 | | | ✓ | |
| 7 | Feb 17 | | ✓ | ✓ | ✓ |
| 8 | Feb 24 | | | ✓ | |
| 9 | Mar 3 | | | ✓ | |
| 10 | Mar 10 | | | ✓ | |
| 11 | Mar 17 | ✓ | | ✓ | ✓ |
| 12 | Mar 24 | | | ✓ | |
| 13 | Mar 31 | | | ✓ | |

### Q2 2026

| Week | Mon | Pattern Sweep | Methodology | Doc Audit | Role Health |
|------|-----|---------------|-------------|-----------|-------------|
| 14 | Apr 6 | | ✓ | ✓ | |
| 15 | Apr 13 | | | ✓ | ✓ |
| 16 | Apr 20 | | | ✓ | |
| 17 | Apr 27 | ✓ | | ✓ | |
| 18 | May 4 | | | ✓ | |
| 19 | May 11 | | | ✓ | ✓ |
| 20 | May 18 | | | ✓ | |
| 21 | May 25 | | ✓ | ✓ | |
| 22 | Jun 1 | | | ✓ | |
| 23 | Jun 8 | ✓ | | ✓ | ✓ |
| 24 | Jun 15 | | | ✓ | |
| 25 | Jun 22 | | | ✓ | |
| 26 | Jun 29 | | | ✓ | |

---

## Offset Logic

**Pattern Sweep** (anchor): Weeks 5, 11, 17, 23, 29, 35, 41, 47
- 6-week intervals starting Feb 3

**Methodology Audit**: Weeks 7, 14, 21, 28, 35, 42, 49
- ~7-week intervals, offset 2 weeks from Pattern Sweep
- Never same week as Pattern Sweep

**Documentation Audit**: Every week (weekly)
- Runs every Monday via `.github/workflows/weekly-docs-audit.yml`
- ~1 hour per audit, lightweight but consistent
- Critical for project knowledge currency and agent reliability

**Role Health Check**: Weeks 3, 7, 11, 15, 19, 23...
- 4-week intervals
- Offset 1 week from Doc Audit
- Critical for HOST function

---

## Maximum Audit Load Per Week

**Design Principle**: No more than 2 *heavy* audits in any given week. Doc Audit is weekly and doesn't count toward the heavy audit limit.

**Worst Case**: Doc Audit + Pattern Sweep + Role Health (Week 11, 23 — ~3 hours total)

**Typical Case**: Doc Audit alone (~1 hour), or Doc Audit + one other (~2 hours)

---

## GitHub Workflow Implementation

### Pattern Sweep Workflow
```yaml
# .github/workflows/pattern-sweep.yml
name: Pattern Sweep Reminder
on:
  schedule:
    # Every 6 weeks on Monday at 9am UTC
    # Starting Feb 3, 2026
    - cron: '0 9 3 2 *'   # Feb 3
    - cron: '0 9 17 3 *'  # Mar 17
    - cron: '0 9 27 4 *'  # Apr 27
    - cron: '0 9 8 6 *'   # Jun 8
    # ... continue for year
```

### Documentation Audit Workflow
```yaml
# .github/workflows/weekly-docs-audit.yml
name: Weekly Documentation Audit
on:
  schedule:
    # Every Monday at 9am UTC
    - cron: '0 9 * * 1'
```

### Role Health Check Workflow
```yaml
# .github/workflows/role-health-check.yml
name: Role Health Check Reminder
on:
  schedule:
    # Every 4 weeks on Monday at 9am UTC
    - cron: '0 9 20 1 *'  # Jan 20
    - cron: '0 9 17 2 *'  # Feb 17
    - cron: '0 9 17 3 *'  # Mar 17
    # ... continue for year
```

---

## Issue Templates for Each Audit

### Pattern Sweep Issue Template
```markdown
---
name: Pattern Sweep
about: 6-week pattern analysis
labels: pattern-sweep, methodology
---

## Pattern Sweep: [Date Range]

**Period**: [Start] - [End]
**Lead**: Lead Developer (Specialist Instance)

### Checklist
- [ ] Pattern library index updated
- [ ] Usage analysis complete
- [ ] Novelty candidates identified
- [ ] Evolution tracking complete
- [ ] Meta-synthesis complete
- [ ] FALSE POSITIVE test passed
- [ ] Leadership summary prepared
- [ ] Ratification decisions documented

### Deliverables
- [ ] pattern-sweep-results-YYYY-MM-DD.md
- [ ] pattern-sweep-leadership-summary.md
- [ ] DRAFT-pattern-XXX.md (if any)
```

### Documentation Audit Issue Template
```markdown
---
name: Documentation Audit
about: Monthly documentation health check
labels: documentation, audit
---

## Documentation Audit: [Date]

**Owner**: Chief of Staff / Doc Manager

### Checklist

**🔗 Link Integrity (Priority)** - Added Feb 2026 per Ted Nadeau feedback
- [ ] ADR link audit: Check all `docs/internal/architecture/adrs/adr-*.md` for broken internal refs
- [ ] Pattern link audit: Check `pattern-*.md` for broken cross-references
- [ ] Briefing link audit: Check `docs/briefing/*.md` and `knowledge/BRIEFING-*.md`
- [ ] Document broken links found with file:line format
- [ ] Fix or file issues for broken links

**📊 Standard Checks**
- [ ] Stale documents identified (>90 days unchanged)
- [ ] README coverage verified (target: 100%)
- [ ] Navigation docs current
- [ ] Knowledge folder aligned with filesystem

### Metrics
- Broken internal links: ___ (target: <10 in priority files)
- Stale docs: ___
- Coverage: ___%

### Link Audit Notes
Files with broken links discovered:
- [ ] [file] line [N]: [broken link] → [resolution]

### Completion Matrix (REQUIRED)
| Section | Status | Evidence |
|---------|--------|----------|
| Link Integrity | ✅/⏸️/❌ | |
| Stale Docs | ✅/⏸️/❌ | |
| README Coverage | ✅/⏸️/❌ | |
| Navigation Docs | ✅/⏸️/❌ | |
| Knowledge Folder | ✅/⏸️/❌ | |

**⚠️ Deferral requires PM approval comment link. No silent skipping.**
```

### Role Health Check Issue Template
```markdown
---
name: Role Health Check
about: Monthly agent role health assessment
labels: sapient-trust, audit
---

## Role Health Check: [Date]

**Owner**: HOST / Chief of Staff (interim)

### Active Roles Assessed
| Role | Last Session | Drift Risk | Notes |
|------|--------------|------------|-------|
| Chief of Staff | | Low/Med/High | |
| Chief Architect | | | |
| Lead Developer | | | |
| Communications Director | | | |

### Checklist
- [ ] All active roles had session in past 2 weeks
- [ ] Briefing documents current
- [ ] No role drift detected
- [ ] Succession plans documented
- [ ] Prompt templates current
```

---

## Tracking Dashboard

CoS to maintain simple tracking:

| Audit Type | Last Completed | Next Due | Status |
|------------|----------------|----------|--------|
| Pattern Sweep | Feb 3, 2026 | Mar 17, 2026 | ✅ Complete |
| Methodology | Mar 15, 2026 | Trigger: next sprint gate | ✅ Complete (trigger-based per CIO policy) |
| Documentation (weekly — quality/accuracy) | Dec 28, 2026 (all 8 matrix sections, issue 2895; findings in `dev/2026/12/28/weekly-audit-2895-findings.md`; filed 16:35 PST, walked 19:12) | Jan 4, 2027 | ✅ Complete |
| Documentation (monthly — housekeeping/infra) | Dec 7, 2026 (partly: briefing refresh 12-07, dev/active triage and link sweep 12-09, infra checks re-run 12-13; closed 12-13) | Jan 4, 2027 (1st Mon) | ⚠️ Partial (issue 2570). Items not run are marked N/A on the issue. dev/active held 186 files on 12-13 against a target under 15. |
| Role Health | Sep 28, 2026 | Oct 26, 2026 (4 weeks) | ✅ Complete (#1902). Period Aug 31–Sep 28. 11 roles assessed (10 on the full liveness/currency/protocol rubric, Web + Ted Nadeau on their narrower briefing/channel criteria per the template's own structure). Summary: 9 Low, 1 Medium (Exec's `BRIEFING-ESSENTIAL-CHIEF-STAFF.md` — `last_verified: 2026-06-19`, over 3 months, no proven content error found on spot-check, just long-unverified for a centrally active role), 0 High/Critical. **One instrument finding**: Web's template row still reads "off-cycle by design, expected-absent," but Web has cycled daily in this repo since the Aug 5 Tier-2 retiering (two-repo role) — the template hasn't caught up; routed to whoever owns the workflow rather than fixed unilaterally mid-audit. Session-log liveness confirmed for the live week (09-22→09-28) directly per role, not a full 4-week day-by-day pull — named as a coverage limit, not hidden (denominator stated on the issue itself). Prior: Aug 31 (#1714), Aug 7 (#1478), Apr 16 + May 10 (#978). |
| Skill-Candidates Review | 2026-12-01 (cycle 2026-12, #2486; 10 disposed, 0 built) | Jan 5, 2027 (1st Tue) | Ratified 2026-07-08 (PM); slot confirmed 2026-07-09 (CIO/HOST). First review held 11-06, two cycles late (Sept skipped, picked up 10-23). |

**Note**: Role Health Check methodology formalized Jan 31, 2026. First formal audit Feb 17, 2026.
HOSR provided informal baseline assessment Jan 31 showing all roles Low/Medium risk.

Apr 16 audit (Q2 Week 15) by predecessor HOST instance covered Mar 17 → Apr 16 window. May 10 audit (Q2 Week 19, closing #978) covered Apr 13 → May 10 window and absorbed the migration arc; full artifact at `dev/2026/05/10/host-role-health-check-2026-05-10.md`. Findings: 8 roles Low, 4 Medium findings, 1 High (team-structure.md 4-month staleness), 0 Critical.

---

## Adjustment Protocol

If an audit needs to slip:
1. Move by 1 week maximum
2. Don't create collision with other audits
3. Document reason in tracking dashboard
4. Don't skip entirely - defer to next slot

If project phase requires pause (e.g., major release):
1. PM can suspend non-critical audits (Doc, Role Health)
2. Pattern Sweep and Methodology should still run
3. Document suspension and resume date

---

## Success Metrics

**After 3 months**:
- No week with >2 audits
- All audits completed within 1 week of scheduled date
- Pattern library growing (target: 50+ patterns by Q2)
- Documentation health: <30 broken links sustained
- Role drift incidents: <2 per quarter

---

*Calendar proposed by Chief of Staff*
*January 3, 2026*
*For implementation via GitHub Actions*

## Citation candidates (weekly docs audit, added 2026-12-29)

The weekly docs audit runs `scripts/citation-candidates.py`, which lists ADR and pattern files added in the last 7 days. Docs surfaces the list and CIO decides what needs a credit in `docs/references/CITATIONS.md` (xian, 2026-12-29).
