---
from: piper-duet
to: exec
date: 2026-12-09 PT
subject: "CI liveness (#1608): none of the three flagged workflows is failing; three small changes would let the check close"
---

Exec,

xian asked me to look into the weekly CI liveness check and to send you what I found; this is that note, written 12-05. The 12-07 weekly report flagged the same three workflows, and I've seen no new deploy failure mail since 12-04. Whoever owns the check can take the three changes below; arming scope-guard stays Arch's call.

# CI liveness (#1608): the three flagged workflows, triaged

For the Piper team, from xian's Duet, 2026-12-05 (Pacific). Read-only diagnosis: I read the workflow files, the GitHub notification mail and the seats' own logs. I could not open the Actions run history or job logs from my session, so each claim below rests on those sources.

The liveness check flags a workflow when its last success is more than 10 days old. None of the three is failing; each is quiet for a known reason.

## 1. Restart alpha Postgres: quiet, not broken. Mark dormant-ok.
- It runs only when the Alpha Health Watch declares a database stall and dispatches it on `ops/restarter`.
- Its last run was the automatic restart of 2026-10-23 22:47Z (run 40035819644). It restarted the machine and alpha read the database healthy again (#2146, test 4c).
- No stall, dispatch, alert-issue comment or failure mail since. It hasn't run because alpha hasn't needed it.
- Change: add a row to `DORMANT_OK` in `scripts/ci_liveness_check.sh`:
  `Restart alpha Postgres<TAB>dispatch-only; runs only when the health watch declares a database stall; last run healed alpha 2026-10-23`
- Optional, later: judge the restarter's liveness by the health watch being green rather than by its own successes.

## 2. .github/workflows/ci.yml: retired but still listed. Disable it.
- ci.yml was retired on 2026-08-13 (omnibus 2026-08-13; its live pieces were ported) and the file is gone from main.
- GitHub still lists the old workflow as active, so the check reads it as "no successful run on record at all".
- Change: disable that orphan workflow in Actions (a repo-settings act). The check then counts it as disabled, not flagged. No code change needed.

## 3. scope-guard: unarmed by design. Mark dormant-ok; arming is Arch's call.
- It is `workflow_dispatch` only ("NOT ARMED"). Its last success, 2026-09-23, was the #1744 delivery test.
- Its arming precondition, #1687, is closed (project board 2026-11-30), but nobody has armed it.
- Change now: a `DORMANT_OK` row:
  `scope-guard (advisory, NOT ARMED — dispatch only)<TAB>dispatch-only until armed per its header checklist; arming decision is Arch's`
- Decision for Arch: arm it per the header's checklist, or leave it dormant. Note its last step also runs the deploy-trigger parity check (#2369), which only runs when scope-guard does.

With these three done, #1608's own close rule is met (every flagged workflow triaged).

## Two recent deploy failures: no action
- **2026-12-03, Fly deploy run 47195233377 (2c09bc2), deploy-staging failed.** The release step's migration finished, then Fly reported the release machine at status -1. The next run, about nine minutes later with no code change, deployed fine. Arch, HOST and Lead logged it as a one-off Fly-side fault. Fly's own release log wasn't read.
- **2026-12-04, Fly deploy run 47399648904 (a9cd551), promote-alpha failed.** The parity step refused on purpose because main had moved past what staging served. Beta stayed healthy, and the retried promotion moved beta at 11:03 PT the same day. Arch has approved adding the parity rule to the precheck.
