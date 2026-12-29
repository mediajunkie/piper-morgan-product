# Root README.md review, weekly audit 2895

Reviewed 2026-12-28 by Docs, in the weekly audit. `README.md` was last changed 2026-12-25. It carries 65 lines.

## Checks

| Check | Result | How established |
|---|---|---|
| Outdated "NEW:" claims | None | `grep -n "NEW:" README.md` returned 0 lines |
| External links current | Pass | `pmorgan.tech` and `pipermorgan.ai` both answered 200 on 12-28. pmorgan.tech's homepage names the Beta Quick Start, Testing Guide, Known Issues and v0.9.0.1 release notes, and `/BETA_QUICKSTART` answers 200 while a made-up path answers 404, so the site does separate real pages from missing ones |
| Local link targets exist | Pass | Loop over every relative link in README.md and docs/README.md. The one miss was a `mailto:` address, which is not a file. Every other target resolved |
| Code examples accurate | N/A | The README has no code blocks. Setup lives in CONTRIBUTING.md |
| Setup instructions match the current process | Pass | It points to CONTRIBUTING.md and the self-host guide, and names no PIPER.user.md step. config/PIPER.user.md is absent here (database config) |
| Brief and evergreen | Pass with one note | The "What works today" and "What isn't there yet" lists are dated claims, not evergreen. They were rewritten 12-11 and 12-25 with Comms' claim-check and CXO's read, so they are not mine to edit |
| Test content or markdown artifacts | None found | Read in full |

## Not verified

The feature claims in "What works today" were not re-run against the product in this audit. I read them and checked that each cites nothing that has moved. The 12-25 commit changed the conversation-delete line after a claim-check, so the owner chain is working.

## Pointer

Findings that belong to other seats are in `dev/2026/12/28/weekly-audit-2895-findings.md`.
