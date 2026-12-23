---
type: briefing
title: PROJECT.md - Piper Morgan Development
valid_from: "2025-09-25"
last_updated: "2026-11-02"
last_verified: "2026-11-02"
verified_scope: "2026-11-02 (Docs): every path and command in the doc checked against the tree (services dirs, config, roadmap dir, docker-compose db settings, ADR-035, methodology-00), Team & Accounts against ROSTER.md and CLAUDE.md role table, branch discipline against git. Fixed the production branch, the web/app.py line count and the orchestration row. Vision and Learning Philosophy prose is values, not checkable."
---

# PROJECT.md - Piper Morgan Development

## Team & Accounts

**The entire Piper Morgan agent team works from PM's `xian@pipermorgan.ai` Claude account** — the
11 standing duty-cycle roles, plus their subagents (e.g. `prog`) and any Cowork sessions. The 11
roles, per `docs/briefing/ROSTER.md` (canonical, Docs-owned): **4 staff/contributor roles** (Lead
Developer, Piper Alpha, Documentation Management, Web) + **7 leadership roles** — Chief Architect,
Chief Experience Officer, Principal Product Manager, Chief Innovation Officer, Head of Sapient
Trust, Communications Director, and the **Chief of Staff** (Exec), who sits alongside PM
supervising the rest of leadership rather than outside the leadership tier — = 11. All run on
Amber (Claude Code, persistent tmux, Model A stable worktrees) except where a role's own briefing
states otherwise.

*Added 2026-09-22 at PM's direct request — verified against `ROSTER.md` and recent duty-cycle
activity, not assumed. Sibling-project agents (Design in Product, Klatch, and other xian-adjacent
projects) run from a separate `xian@designinproduct.com` account and are out of scope for this
doc. **One exception: Dispatch-PM runs on `xian@pipermorgan.ai`** (Janus, 2026-10-08, checked against the
registry; Pard and Cairn are on designinproduct.com, per xian's correction the same morning). The canonical cross-project agent registry is `docs/agents/registry.md` in the
`mediajunkie/designinproduct` repo (PM-ruled 2026-09-21 as authoritative over Dispatch-DinP's
infrastructure-only registry) — checked against directly by Janus 2026-09-22, not assumed still
accurate. the cross-project brief at https://designinproduct.com/internal/briefs/latest/ remains the place for narrative/methodology
context, not roster facts.*

## Repository Information

**CRITICAL**: Always use the correct repository URL:
- **GitHub Repository**: `https://github.com/mediajunkie/piper-morgan-product`
- **Local Directory Name**: `piper-morgan` (legacy naming, but repo is `piper-morgan-product`)
- **NEVER use**: `Codewarrior1988/piper-morgan` (this is a hallucinated URL that has infected docs)
- **Local path alias**: on xian's machine `~/cool` is a symlink to `~/Development` — the *same* directory (shared `.git`). PM uses `~/cool` (shorter to type). So `/Users/xian/cool/piper-morgan/...` and `/Users/xian/Development/piper-morgan/...` are identical; a tool resolving one form when you launched from the other is NOT a discrepancy — don't flag or "fix" it.

**Branch Discipline**:
- **`main`**: Active development. Agents work here or on feature branches/worktrees (`claude/*`).
- **Releases**: tagged on `main` (the tag is the release, for example `v0.9.0.0`). The `production` branch no longer exists (gone since 2026-09-29), so do not cite it. Deploys come from `origin/main`.
- Upgrade instructions in release notes should reference the release tag.

## Vision

Piper Morgan is an intelligent PM assistant that transforms how product managers work with AI agents. By combining spatial intelligence, domain-driven design, and systematic orchestration, Piper becomes a true thought partner who learns and adapts to each PM's unique style and needs.

We're building this with a revolutionary approach: one human PM collaborating with AI agents as the entire development team. This isn't just about building a product - it's about discovering new methods for human-AI excellence.

## Current State

> **📊 For current sprint/epic position and version, always see `docs/briefing/BRIEFING-CURRENT-STATE.md`**
>
> This document describes the project's stable context (vision, architecture, methodology).
> Current state changes frequently - check BRIEFING-CURRENT-STATE.md for the latest.

We follow the Inchworm Protocol: complete each piece 100% before moving forward. No exceptions. The 75% Pattern (components abandoned before completion) is our primary anti-pattern to prevent.

## Technical Foundation

**Core Stack**:

- Python 3.11+ with AsyncIO
- FastAPI for web framework
- PostgreSQL with AsyncSession (role: `piper`, db: `piper_morgan`, port: 5433 — defined in `docker-compose.yml`)
- Domain-Driven Design architecture

**Key Patterns**:

- Everything through services (no direct DB access)
- Plugin architecture for integrations
- Spatial intelligence (8-dimensional context)
- Intent classification as universal entry
- MCP protocol for agent communication

**File Structure Reality**:

```
main.py             # Primary backend application entry point
web/app.py          # FastAPI web framework (505 lines as of 2026-11-02; refactor trigger at 1000)
services/           # All business logic here
cli/commands/       # Direct command implementations
config/             # PIPER.md and user config
```

## Development Methodology

**Inchworm Protocol** (ADR-035): Sequential completion. Each epic 100% done before next begins.

**Excellence Flywheel** (v2.0): see `docs/internal/development/methodology-core/methodology-00-EXCELLENCE-FLYWHEEL.md` for the canonical three-layer reformulation (Concept / Practice / Mnemonic). The Practice layer's five practices: (1) Verify Before Building, (2) Test What Matters Not What's Easy, (3) Coordinate Through Structure, (4) Track to Completion with Evidence, (5) Audit the Composition. The canonical doc is the source of truth.

**Evidence-Based Progress**: No "done" without proof. Terminal output, test results, working demos.

## Core Systems

> **Note**: For current operational status, see `docs/briefing/BRIEFING-CURRENT-STATE.md`

| System | Location | Purpose |
|--------|----------|---------|
| Intent Classification | `services/intent_service/` | Universal entry point for all requests |
| Integrations | `services/integrations/` | Slack, GitHub, Notion, Calendar, MCP, Spatial |
| Workflow dispatch | `services/intent_service/workflow_entries.py` | Registered workflow entries that handlers dispatch through (`services/orchestration/` was deleted) |
| Learning | `services/learning/` | Preference and pattern learning |
| Knowledge | `services/knowledge/` | RAG system with embeddings |

## Learning Philosophy

Every problem discovered is a gift - we found it now rather than later. We value:

- Diligence over speed
- Completion over features
- Evidence over assumptions
- Learning from every attempt

When something doesn't work as expected, that's exciting - we've learned something new about our system.

## Resources and Navigation

**Navigating Documentation**:
For complete documentation structure, see: **docs/NAVIGATION.md**

**Key Documents**:

- `docs/briefing/BRIEFING-CURRENT-STATE.md` - Current sprint/version/position (check this first!)
- `docs/internal/architecture/adrs/` - Architectural Decision Records
- `docs/internal/architecture/patterns/` - Pattern Catalog
- `docs/internal/planning/roadmap/` - Current roadmap

**Finding Things**:

```bash
# Find implementation
grep -r "ClassName" . --include="*.py"

# Find patterns
cat docs/internal/architecture/patterns/ | grep -A 10 "Pattern Name"

# Check what exists
ls -la services/
ls -la web/
```

## Standards to Maintain

1. **Domain Separation**: Business logic never in controllers
2. **Config Separation**: User config never in system code
3. **Spatial Intelligence**: All plugins must implement
4. **Complete Work**: No TODOs without issue numbers
5. **Evidence Required**: No claims without proof

## Success Indicators

You're succeeding when:

- Your code completes something unfinished
- Your tests lock in that completion
- You find a problem others missed
- You resist adding a workaround
- You take time to do it right

## Remember

"We do these things not because they are easy, but because we thought they would be easy!" 😉

The path is clearer today than it has ever been. We have strong aversion to leaving things unfinished. Every session moves us closer to excellence.

---

_Welcome to the Piper Morgan project. Your contribution matters._

**Document Maintenance**: This document describes stable project context. For current state (version, sprint position, active issues), always check `docs/briefing/BRIEFING-CURRENT-STATE.md`.

*Last Updated: 2026-11-02 (re-verified by Docs, see verified_scope). Earlier: 2026-09-22 (added Team & Accounts section at PM's request; web/app.py line count
refreshed 933 → 319 on 2026-05-12; otherwise stable since Mar 14, 2026; for live state see
BRIEFING-CURRENT-STATE.md)*
