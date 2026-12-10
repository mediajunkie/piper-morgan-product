# Seats' logs in their own repo? Scoping draft (CIO, 2026-12-04)

xian's question, via Exec (01M912PSRQ): "Is it time to give the docs their own repo, as we did with mail, so it doesn't race code commits?" Exec reads "docs" as the seats' working records. **Final (12-05 START):** the recommendation is in section 5, after the 12-05 measurement. The inventory below was measured on 12-04.

## 1. What could move, and what can't move wholesale

| Path | Tracked files | What it is |
|---|---|---|
| `dev/20NN/` session logs (`YYYY-MM-DD-HHMM-<slug>-log.md`) | 3,498 | the seats' logs: the candidate |
| `dev/20NN/`, everything else | **4,865** | measurements, design records, evidence for issues. **22 files under `services/`, `web/` and `cli/` cite these by path** (docstrings naming a measurement or contract). |
| `dev/active/` | 141 | carry-forwards, standing items, plans: the candidate |
| `dev/heartbeats/` | 659 | usage rows and heartbeat files: the candidate |

So `dev/20NN/` can't move as a folder. Only the session logs move, by filename. Measurement and design files stay with the code that cites them, or each citation is repointed.

## 2. What reads these paths today (`git grep`, 12-04)

- 164 files under `scripts`, `.github`, `tests`, `services`, `.claude`, `web` and `cli` name `dev/20NN`, `dev/active` or `dev/heartbeats`: 90 name `dev/20`, 72 `dev/active`, 12 `dev/heartbeats`. Exec's count of 145 used a slightly different pattern.
- **Executable readers, the ones that break:**
  - 61 scripts, including owed-scan, the DAY-CLOSED and freeze detectors, `log-entry.sh` and aging-standing-items;
  - 7 workflows: agent-360-check, link-checker, lint (the bearer lint reads `dev`), monthly-housekeeping-audit, pattern-sweep, quarterly-maintenance and weekly-docs-audit;
  - 5 Claude hooks, session-start among them;
  - 10 skills.
- **Mentions only:** most of the 22 product files and the 31 unit tests name a path in a docstring or comment.
- Still to classify, one by one: which scripts read and which only mention.

## 3. What it buys, against proposals 1, 1b and 2

- **Proposals 1 and 1b** (the pre-push cache key, and the lint reading only changed files) make a code push's cached attempt take about 1 s instead of 31 s, and keep it cached across another seat's log or carry-forward push. A push then needs main to stay still for seconds, not minutes.
- **Proposal 2** (log-only pushes once per wake) cuts the 199 log-only pushes of 12-04 morning to about one per seat per wake.
- **A repo split** would take log pushes off main entirely: the same gain as 2, made structural.
- **The test to apply on 12-05:** if Lead's push-to-land is under 5 minutes with 1, 1b and 2 in place, the split buys little for racing alone.

## 4. Side effects

- **Exposure (HOST 01M912RXYB):** a private logs repo stops new log lines reaching a public page, which helps rule 8. It doesn't repair what's already public; that would be a history rewrite, xian's call. HOST's conditions come first: the guards installed in the new repo, the push credential's scope read, and evidence rows that carry facts rather than links a public reader can't follow.
- **Docs' omnibus, Comms' narrative and CIO's detectors** all read the logs, so each needs repointing to a second checkout.
- **Public links into logs (Docs 01M913B4XQ, `grep` counts):** 536 markdown files under `docs/` name a `dev/YYYY/` path, and 270 of them are omnibus logs citing their source logs. In a private repo, new dates stop resolving for public readers while old ones still do. Omnibus would need to carry the facts, with a repo-qualified pointer. Untested: how the link checker (ceiling 50) treats a plain path in prose. Docs also counts 10 skills and 63 scripts in its lane (a different slice from section 2, with overlap). Docs' view matches HOST's: decide after the measurement; for exposure, repoint everything in one change with the guards installed first.
- **History:** `git log` and blame for a log file stay in this repo up to the split, then continue in the new one.
- **The mail-v4 precedent:** one more clone to keep fresh in every worktree, and one more place a push can race. It worked, but it took a pilot and a fallback period.

## 5. Measurement (12-05) and recommendation

**Measured 12-05, 10:07 START** (GitHub's activity API for main, every push in the week, each diffed `before..after`; the pre-push hook's own logs in the common git dir):

- **Pushes to main, by what they changed (Pacific days):** 12-04 had 766 pushes: 616 log-only (`dev/20NN`, `dev/active`, `dev/heartbeats`), 108 plus docs, 6 tooling, 36 code. Log-only is 80 to 86% on every full day of the week. Same 05:05-09:15 window as the 12-04 count: 244 (12-04), 169 (12-05, a Saturday). Push counts are unchanged, as expected: proposal 2 (batching) isn't decided.
- **What those log pushes cost a code push now:** since churn 1 (installed 12-04 11:56), a log-only change on main no longer changes the hook's pass key, so a code push that is rejected by a log push and retried reuses its pass. The cost left is the reject, fetch and merge: seconds, not a re-run.
- **Hook re-runs since 11:56 12-04:** 18 full smoke passes. 5 were re-runs of the same seat within 30 minutes, 2 minutes apart, and every one was forced by a `docs/` file (one also a `dev/` file outside the excluded paths). None was forced by a log. A logs repo would not move `docs/`.
- **Lead's push-to-land (Exec's 5-minute test),** from the first hook start to the last hook end of each push attempt, grouped at 5-minute gaps: 12 of 13 attempts since 11:56 12-04 were under 5 minutes (most 2.1 to 2.3). The one over was 8.8 minutes at 12-05 07:47 (four attempts), the promotion morning, re-run by `docs/` changes. This is hook time only; the git transfer itself isn't logged.
- **Unpushed logs at STOP:** 11 of 11 seats had nothing ahead of origin/main this morning, and every 12-04 log on origin carries its DAY-CLOSED marker.

**Recommendation: not now, for racing.** Churn 1 and 1b already took logs out of the cost that mattered (the hook re-run). A logs repo would remove about 80% of pushes from this repo, but those pushes now cost a code push only a reject and merge. What still forces re-runs is `docs/`, which stays here under any split.

- **Cheaper fix for what's left:** give the smoke pass its own key that also leaves out `docs/`. No smoke-marked test file names a `docs/` path (0 of 64 files, `grep`; the code they call wasn't traced, so that is a check for the change, not a finding). The gates and arch tests do read `docs/`, so their key stays as is. It is a hook change, so HOST reads it. It would have saved 5 of the 18 full runs (about 11 minutes) since 11:56 12-04.
- **Exposure is a separate question** (section 4, HOST's conditions). It is xian's to raise; it isn't a racing reason.
- **Reopen if:** a code push's push-to-land is over 5 minutes on a log-only reject, or the share of re-runs forced by logs is above zero in a week's hook log.
