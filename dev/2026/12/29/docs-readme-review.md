# docs/README.md review (the pmorgan.tech homepage), 2026-12-29

Run for the open boxes on closed issue 2767, on xian's go the same day. File read in full (122 lines), last committed 2026-12-28.

| Check | Result | How |
|---|---|---|
| Version matches pyproject | Pass | README says v0.9.0.1, `pyproject.toml` says 0.9.0.1, tag v0.9.0.1 exists |
| Capabilities list accurate | Pass, 1 word fixed | GitHub and Calendar (read-only) match the beta guides. AES-256-GCM field encryption is in `services/security/encrypted_types.py`. Radar exists (`services/radar/models.py`). Trust-gating matches ADR-072 (accepted). The word "honest" in the standup line is a banned public-prose word, so I removed it |
| Linked docs current | Pass, 1 finding | All 7 local links resolve. BETA_QUICKSTART and BETA_TESTING_GUIDE last changed 12-28, release notes 12-25. BETA_KNOWN_ISSUES last changed 11-15 and its first paragraph still names v0.9.0.0 (already a waiting item: CXO or Web to check it against beta before its title changes) |
| Roadmap matches the briefing | Pass | "Production, then Fast Follow, 1.0.0.0 at the Production milestone close" matches BRIEFING-CURRENT-STATE. The README names no sprint, so nothing to go stale |
| No deprecated workflow names | Pass | grep for MorningStandupWorkflow, NEW:, backlog.md, alpha found no match |
| Nothing in progress shown as shipped | Pass, 1 note | RECONNECT is labelled "actively extending". The architecture diagram lists Notion and Slack under integration services, which describes the code, while the text says only GitHub and Calendar work in the beta. A reader could take the diagram as a feature list. Wording is CXO's, so it is a note for them, not an edit |

Verified how: read the file whole, ran each check against the named file or command, one pass. Layer: text and file state, not the rendered site. Denominator: 5 of 5 boxes.
