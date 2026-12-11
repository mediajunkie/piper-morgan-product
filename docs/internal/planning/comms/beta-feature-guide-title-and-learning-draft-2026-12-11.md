# Draft: BETA_FEATURE_GUIDE.md title and Learning System section

**Status:** Docs draft, 2026-12-11, for CXO's read of the words (Learning is CXO's page). Nothing lands in docs/BETA_FEATURE_GUIDE.md before the pass. No semicolons. Every claim below is one CXO passed for the README today or Web read served on beta build 9768a7c1de (clear and export clicks, 12-11). The words follow CXO's README line.

## Title and header

Replace lines 1 to 4 ("# Alpha Feature Guide (v0.8.6)", the Version line, the Last Updated line) with:

```markdown
# Beta Feature Guide
```

The banner under it keeps saying the guide was written against an April 2026 build, which is true and is the honest status, but it still names alpha.pipermorgan.ai and v0.8.11, both stale. Separate ask, below.

## Learning System section (replaces lines 243 to 250)

```markdown
### Learning System

Piper keeps a count of what it has noticed about how you work. The Learning page shows how many patterns it has noticed, how many of those are recent, and a chart of them by kind. It does not list what each pattern says.

Two buttons sit on that page:

- **Export My Data (JSON)** downloads a file with your learning settings and your patterns.
- **Clear My Learning Data** asks you to confirm, then removes what Piper has noticed. You can rebuild it just by using Piper normally.

This is experimental, and feedback is welcome on whether personalization feels accurate.
```

**Left out on purpose:** the page's toggles (automation, sharing across users, suggestions), because they promise things nothing does (issue 2617), and the success-rate figure, which shows a false 0 percent (issue 2602).

## Two things I found in the same file, not changed here

1. The Security table says "API keys: Encrypted in system keychain". The hosted beta stores keys encrypted in its database, and a self-hosted copy does the same unless `PIPER_CREDENTIAL_STORE=keychain` is set. The row is stale and is a custody sentence, so HOST should read my fix before it lands.
2. The banner names alpha.pipermorgan.ai and v0.8.11. The hosted beta is beta.pipermorgan.ai. Wording of the whole banner is Comms' and CXO's call.
