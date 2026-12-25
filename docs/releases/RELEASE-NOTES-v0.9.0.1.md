# Release Notes — v0.9.0.1 (self-host)

**DRAFT — words not yet read by CXO.**

**Cut**: 2026-12-24 from `main` at `b569c9a78af483dc078b54af160127f4a180cbd7` · **Type**: the first
self-host subdot release (#2532) · **Hosting**: this is the sha beta served and Arch validated
before the tag went on it; a self-hosted copy reaches it through the new update channel below,
not by pulling `main`.

## Summary

This is the first release on the new self-host channel (#2532). Until now, a self-hosted copy's
"Update later" step was `git pull` on `main`: whatever had landed that hour, including work
nobody had promoted anywhere. From this release on, a self-hosted copy moves forward one numbered
tag at a time, each cut only from a sha the hosted beta has already served and Arch has validated —
the same bar beta itself is held to.

Since the last tag, `v0.9.0.0` (cut 2026-10-31), `main` has taken roughly 1,586 commits under
`services/`, `web/`, `scripts/`, `alembic/` and `tests/`, and closed roughly 384 issues. That is
too much ground to retrace item by item in one release note, and most of it is beta-facing work
already covered as it shipped. **This note is scoped to what matters for a self-hoster deciding
whether, and how, to update**: the release channel itself, the database migrations this release
carries, one account change that affects anyone who installed before 2026-12-05, and what is and
is not yet tested about moving between releases at all.

## What's New for self-hosters

- **The release channel itself (#2532).** A self-hosted copy now tracks numbered tags
  (`v0.9.0.1`, then `v0.9.0.2`, …), not `main`. The guide's "Update later" section runs
  `scripts/self_host_update.sh`, which finds the newest release, moves you forward to it only
  (never back), stops and shows a backup command if the release changes your database, and
  prints what it moved you from and to. `scripts/self_host_update.sh --check` shows what it would
  do without changing anything.
- **GitHub connects through an App now, not a shared OAuth App.** If you connected GitHub before
  this change landed, your stored connection still works, but the classic OAuth App path
  (`GITHUB_OAUTH_CLIENT_ID`, `GITHUB_OAUTH_CLIENT_SECRET`) is retired and those variables are no
  longer read — remove them from your `.env` if you have them. Going forward, paste a
  fine-grained personal access token in Settings (needs no setup), or register your own GitHub
  App and set `GITHUB_APP_CLIENT_ID`, `GITHUB_APP_CLIENT_SECRET` and `GITHUB_APP_SLUG` (#2342,
  #2457).
- **A to-do's due date no longer disappears when Piper has to ask which project.** Previously,
  answering that follow-up question could drop a due date you'd already given (#2820).
- **Unreachable document code removed** (second chunker, `upload_pdf`, unfiltered readers, two
  dead templates) — nothing a person sees should differ (#2815).

## A change that affects anyone who installed before 2026-12-05

**Model keys are not read from environment variables any more (#2519).** Piper Morgan has no
model key of its own; each account brings its own, stored encrypted in the database. If your
install ever relied on a server-side `ANTHROPIC_API_KEY` or `OPENAI_API_KEY` in `.env` to answer
chat turns, that stopped working when this landed, and this release carries it into the self-host
channel for the first time. **What to do:** add your key to your own account —
`python main.py keys add <provider>` at a terminal, or in a running copy, Settings → LLM API Keys.
(`keys list` and `keys validate` were removed in the same change; your keys are shown and checked
in Settings.) This is not new in this release, but if you are updating from `v0.9.0.0` for the
first time, you are meeting it for the first time.

## Known limitations for this release

- **The update path itself is not yet tested end to end.** This is the first release the update
  script moves anyone to, and Docs has not yet run an update from one tagged release to the next
  on a real install. Treat `scripts/self_host_update.sh` as untested, and **back up your database
  before you run it.** The self-host guide carries the same warning and will drop it once a real
  run is recorded.
- The self-host guide's own install steps are checked through step 9 and the first chat turn on
  a clean Ubuntu 24.04 VM and, separately, on a running local Postgres; a Mac that has never run
  Piper, and Windows, are not yet covered (see
  [self-host-guide.md](../installation/self-host-guide.md)).
- Everything in beta's own known limitations applies here too: see
  [BETA_KNOWN_ISSUES.md](../BETA_KNOWN_ISSUES.md) and [known-limits.md](../known-limits.md).

## Version mechanics

- Version string `0.9.0.1`: the fourth digit ("subdot") is the self-host release counter under
  the `0.9.0` line (Arch's numbering, decisions.log 2026-12-12). The third digit is reserved for a
  meaningful epic completion, xian's call each time — not a bigger regular release.
- `VERSION` and `pyproject.toml` at `0.9.0.1` (`scripts/check-version-consistency.py`: OK). The
  bump itself (`0b08149b36`) is an ordinary `main` commit, string-only, no code change — it rode
  the next promotion and was validated like any other change before the tag went on it (Arch's
  ruling, `cut-release` skill v1.5, #2532).
- Cut commit: `b569c9a78af483dc078b54af160127f4a180cbd7` — the sha beta served and Arch validated
  (decisions.log, 2026-12-24 19:56). The tag never sits on an unserved commit.
- The push: `git push origin v0.9.0.1`, and nothing else — xian's own hand, per HOST's no-bypass
  ruling on the `v0.9 release tags` protection (no seat can move or delete a pushed `v0.9.*` tag).

## Upgrade

**Self-hosted:** from the `piper-morgan-product` folder, with Docker running:

```bash
scripts/self_host_update.sh
```

See "Known limitations" above — this is the first run this script has made on a real install, so
back up your database first. If your copy predates the script, the self-host guide's "Update
later" section has a one-time fallback to fetch it. New migrations in this release (9, chained
from `v0.9.0.0`'s `s2014items`): `t1680flags`, `u2342reason`, `v2327floored`, `w2474owner`,
`x2457extid`, `y2135grants`, `z2547spend`, `a2573people`, `b2651split`. `alembic upgrade head`
(which the update script runs for you) applies them in that order.

**Hosted:** nothing to do; the promotion carries it. `/health` on beta and the MCP app report
`version: 0.9.0.1` once each is deployed from a commit at or after the bump.

For anything not listed, use Send feedback in the app, or open an issue at
[github.com/mediajunkie/piper-morgan-product/issues](https://github.com/mediajunkie/piper-morgan-product/issues).
