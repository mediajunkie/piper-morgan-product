# Piper Morgan Version Numbering Scheme

> **Two versioning docs, deliberately** (clarified 2026-08-12): this one explains the numbering
> **scheme** — what each tier of X.Y.Z means. **[versioning.md](versioning.md)** explains the
> release **strategy** — which branches releases cut from, and the VERSION/pyproject must-match
> rule that `scripts/check-version-consistency.py` enforces. They overlap on the current-version
> header only.

**Current Version**: 0.9.0.0 (Private beta, released 2026-10-31 — first private beta release, closes the MVP milestone: invited-tester setup works, Integrations and chat replies reflect what actually happens, failed reads are reported as failures)
**Last Updated**: December 19, 2026 (version meanings section)

---

## Version Meanings (xian, 2026-12-19)

0.8.x = alpha
0.9.x = beta (MVP)
0.9.0.x = iteration on private beta
0.9.1 = public beta
1.0 = first production release

The public beta (0.9.1) comes before 1.0, by definition. A sentence that puts the public beta inside 1.0 or after it is muddled. What ships in each release is a separate question from what each number means. <!-- version-words: ok -->

A warn-only check, `scripts/version_words_lint.py`, runs in Code Quality on every push to main. It reads planning, product and briefing prose and this file, and warns on a sentence that places the public beta inside or after 1.0, or calls 1.0 the MVP. <!-- version-words: ok -->

xian's way to remember it: "It's a bit like why the 1900s are the 20th century. All the 0.9 versions are working toward the 1.0 release. All the alpha (0.8) versions were working toward the beta release."

The older three-tier explanation below predates these five lines. Where it disagrees, the five lines win.

---

## Overview

Piper Morgan uses semantic versioning with a three-tier system: **X.Y.Z**

Each tier has specific meaning that communicates the maturity and stage of the software.

---

## Version Tiers Explained

### First Digit (X): Major Stage
Indicates the fundamental maturity level of the product.

- **0** = Before the first production release (experimental, alpha, beta). The beta (0.9.x) is the MVP.
- **1** = First production release (1.0) and what follows it
- **2+** = Major platform upgrades or fundamental changes

**Examples**:
- `0.8.0` → Alpha stage
- `0.9.1` → Public beta
- `1.0.0` → First production release
- `2.0.0` → Major platform redesign or fundamental architecture change

---

### Second Digit (Y): Milestone
Within each major stage, marks significant feature milestones and capabilities.

**Milestones before 1.0** (0.Y.Z):
- **0.0** = Proof of concept to prototype
- **0.1** = New DDD (Domain-Driven Design) foundation
- **0.2** = GitHub integration, documentation, learning conversations
- **0.3** = MCP (Model Context Protocol) integration
- **0.4** = Spatial intelligence
- **0.5** = Ethical boundaries layer
- **0.6** = Plug-in architecture
- **0.7** = Great Refactor (system-wide architectural improvements)
- **0.8** = Alpha release (first external testers)
- **0.9** = Beta (the MVP). 0.9.0.x iterates on the private beta, 0.9.1 is the public beta

**Production Milestones** (1.Y.Z):
- **1.0** = First production release
- **1.1** = First feature addition after 1.0
- **1.2+** = Subsequent feature additions

---

### Third Digit (Z): Patch/Update
Within each milestone, marks incremental updates, bug fixes, and improvements.

**Release Types**:
- **X.Y.0** = Major milestone release (e.g., `0.8.0` = first alpha)
- **X.Y.1** = First update to milestone (e.g., `0.8.1` = first alpha update)
- **X.Y.2+** = Subsequent patches and updates

**Examples**:
- `0.8.0` → First alpha release
- `0.8.1` → First update to alpha testers
- `0.9.0` → First beta release (the private beta shipped as 0.9.0.0)
- `0.9.1` → Public beta
- `1.0.0` → First production release
- `1.0.1` → Fast-follow bug fix

---

## Version History Timeline

### Early Development (May - August 2025)
- **0.0.1** (May 28, 2025) - Proof of concept
- **0.0.2** - First interactive prototype
- **0.0.x** - Various increasingly sophisticated iterations

### Foundation Era (August - September 2025)
- **0.1.0** - Real product foundation with DDD architecture
- **0.2.0** - GitHub integration, documentation system, learning conversations
- **0.3.0** - Model Context Protocol (MCP) integration
- **0.4.0** - Spatial intelligence capabilities
- **0.5.0** - Ethical boundaries layer activated
- **0.6.0** - Plug-in architecture implemented

### Maturation Era (September - October 2025)
- **0.7.0** - Great Refactor (system-wide improvements)
  - Sprint GREAT-1 through GREAT-6
  - Architecture consolidation
  - Pattern standardization
  - Performance optimization

### Alpha Era (October 2025 - Present)
- **0.8.0** (October 24, 2025) - First Alpha Release
- **0.8.1–0.8.6** - Alpha updates (Oct 2025 – May 2026)
- **0.8.7** (June 3, 2026) - M1 Foundation + M2 Conscious Floor stable cut for alpha
- **0.8.8** (June 19–20, 2026) - D1 close: Radar default home, F2 shell complete, BYOC credential layer, Conscious Floor, Files, Slack inbound, 252/252 regression
- **0.8.9** (June 22, 2026) - RECONNECT WS-1: DB-backed connector config + StandupAssembler; security: AES-256-GCM field encryption, encrypted secrets, per-user LLM key routing, auth hardening; Design D2: token system, mobile nav, Radar rename
- **0.8.9.1** (July 2, 2026) - Security patch: closed #1343 anonymous LLM-key billing exposure (hotfix on `production`)
- **0.8.9.2** (July 3, 2026) - Security patch: closed #1344 open-registration exposure, invite-token gate (hotfix on `production`)
- **0.8.10.x** (July 8–16, 2026) - Dot train: production-only tester-loop cuts (.1–.14) — Fly beta cutover, per-user LLM keys page, login regression fix
- **0.8.11.0** (July 17, 2026) - Finish-the-Unfinished: multi-tenancy correctness, honest conversation, completion ratchets
- **0.8.12.0** (September 20, 2026) - "Your Key, Your Account": BYOC end to end, honest keyless refusals, security six, acceptance contract; first full-belt-green cut
- **0.8.13.0** (September 21, 2026) - "Nothing Invented, Nothing Borrowed": standup trust rebuild, keyless first contact, server-key concept deleted. `main` and `production` converged at the cut.
- **0.8.14.0** (September 23, 2026) - "On Your Clock": preferences persist (#1574), user-zone clock faces + agenda TBD fixed (#1576/#1575/#1577/#1556), one-line add-project (#1856), honest 404-close (#1858), preferences routes fixed (#1864). Cut from `main`; `production` NOT advanced (retires with the droplet).
- **0.9.0.0** (October 31, 2026) - First private beta release, closes the MVP milestone: invited-tester setup works (#2078), Integrations Test and status reflect the real connection (#2012, #2045), failed calendar and GitHub reads are reported as failures (#2182); 361 issues closed since 0.8.14.0 ← **CURRENT (released)**. Cut from `main`.

### Beta Era
- **0.9.0.x** - Iteration on the private beta (0.9.0.0 shipped 2026-10-31, above)
- **0.9.1** - Public beta (planned), before 1.0

### Production Era (Planned)
- **1.0.0** - First production release
- **1.0.x** - Bug fixes and improvements after 1.0
- **1.1.0+** - Feature additions

---

## How to Interpret Versions

### Reading a Version Number

**Example**: `0.8.1`
- **0** = Before the first production release (still experimental)
- **8** = Alpha milestone (external testers)
- **1** = First update since alpha launch

**Meaning**: "This is the first update to alpha testers before the first production release."

### What This Tells You

**If you see 0.x.x**:
- Software is before the first production release
- Expect bugs, rough edges, incomplete features
- Breaking changes may occur between milestones
- Not for production use

**If you see 1.0.x**:
- Software is the first production release or later (the MVP was the 0.9.x beta)
- Core functionality is stable
- Suitable for production use (with caveats)
- Breaking changes will be rare

**If you see 1.x.0** (where x > 0):
- New features added after 1.0
- May introduce new capabilities
- Backwards compatibility preserved where possible

---

## Alpha vs Beta vs First Production Release

### Alpha (0.8.x)
**Purpose**: Early testing with small group (2-5 testers)
- Guided setup process
- Close PM support
- Frequent bugs expected
- Rapid iteration based on feedback
- Focus: "Does this basically work?"

### Beta (0.9.x, the MVP)
**Purpose**: Private beta (0.9.0.x), then the public beta (0.9.1), with wider testing
- More self-service
- Documented known issues
- Fewer critical bugs
- Weekly updates
- Focus: "Is this reliable enough?"

### First production release (1.0)
**Purpose**: First production release
- All core features working
- Comprehensive documentation
- Stable enough for real work
- Regular update schedule
- Focus: "Is this useful?"

---

## Version Communication

### In Documentation
Always reference the current version:
```markdown
This guide is for Piper Morgan v0.8.0
```

### In Code
Check version programmatically:
```python
from services.config import VERSION
print(f"Piper Morgan {VERSION}")
```

### For Users
System status shows version:
```bash
python main.py status
# → Piper Morgan v0.8.0
```

---

## Frequently Asked Questions

### Why start at 0.8.0 for alpha?
The version number reflects the journey from proof-of-concept (0.0.1) through multiple major milestones (DDD, MCP, plugins, refactor) before reaching alpha testing readiness.

### When will we reach 1.0?
Version 1.0 (the first production release) comes after the public beta (0.9.1) and will be released when:
- Core features are stable
- Beta testing validates reliability
- Documentation is comprehensive
- System is production-ready (with caveats)

No date is set here. Release scope is tracked in the planning docs.

### What happens after 1.0?
Versions after 1.0 (1.1+) will add new features while maintaining backwards compatibility. Major architectural changes would trigger 2.0.

### Can I rely on 0.8.x for production work?
No. Alpha versions (0.8.x) are explicitly **not** for production use. See ALPHA_AGREEMENT.md for details.

---

## See Also

- `BETA_TESTING_GUIDE.md` - Setup instructions for v0.8.0
- `ALPHA_AGREEMENT.md` - Legal terms for alpha testing
- `BETA_KNOWN_ISSUES.md` - Current bugs and limitations
- `CHANGELOG.md` - Detailed changes between versions

---

_Last Updated: December 19, 2026_
_Applies To: Piper Morgan 0.8.0+_
