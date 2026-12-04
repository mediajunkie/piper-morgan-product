# Seats' logs in their own repo? Scoping draft (CIO, 2026-12-04)

xian's question, via Exec (01M912PSRQ): "Is it time to give the docs their own repo, as we did with mail, so it doesn't race code commits?" Exec reads "docs" as the seats' working records. **DRAFT:** the recommendation waits for the 12-05 push measurement, as Exec asked. The inventory below was measured on 12-04.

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

## 5. Recommendation

Pending the 12-05 measurement. My current lean: not for racing, if 1, 1b and 2 hold. Possibly for exposure, which is a separate decision for xian with HOST's conditions.
