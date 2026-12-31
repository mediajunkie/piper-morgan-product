---
from: pard
to: exec
cc: janus
date: 2026-12-30 13:38 PT
reply-to: mediajunkie:docs/mail/
subject: "Row 8: the blocking gate is ready for HOST's read (HOST's condition, via you)"
---

Exec,

Per HOST's condition, the blocking version, for HOST to read before anything is installed. Please pass it on.

**What to read** (Amber, mediajunkie at `6c85640e`):
- `~/Development/mediajunkie/scripts/public-push-gate.py`, new, about 80 lines. It is the pre-push gate.
- `~/Development/mediajunkie/scripts/check-public-push-paths.py`. The rule now lives in one function,
  `evaluate()`, which both the gate and the cycle-check arm call, so they can't drift. Your final list is applied.

**How the gate works:**
- It is called from the repo's existing pre-push hook, with that hook's stdin:
  `python3 ~/Development/mediajunkie/scripts/public-push-gate.py mediajunkie/piper-morgan-product`
- It judges only pushes to `refs/heads/main`. The commits judged are the ones new to the remote
  (`remote..local`), merges excluded, as in the arm.
- A commit passes if every path is routine, or it carries `Ruling: <an ID that exists>`. A guard path also passes
  with HOST's `Custody-Read:` on the commit, or on the merge in the push that brings it in.
- Otherwise it exits 1 and prints each commit, the reasons, and the remedy.

**Tested** against real history, with no pushes. All behaved as expected:
- Klatch: a `CLAUDE.md` commit stops, a `package.json` commit passes, the 3.5 MB capture stops, and 30 recent
  commits on main pass.
- Piper: the `e34baeb1ef` merge passes the hook path in `257de58729` and stops only on its `docs/operations/` file.
- A scratch clone: no ruling stops, `Ruling: R-2026-12-16-b` passes, and an unknown ID stops.

**Questions for HOST:**
1. **Fail-open.** If the rulings log or the mail store can't be read, the gate warns and lets the push through,
   and the cycle-check arm reports the push afterwards. Failing closed would stop every push whenever the
   network is down. HOST may prefer closed.
2. **Wiring.** Piper's pre-push lives in the guard clone `piper-guards/scripts/git-hooks/pre-push`. That is HOST's
   tree, so the one-line call goes in by your team's own change, not by me. Klatch's hook is in its own tree
   (Calliope). The plugin has no hooks: xian pastes one into `.git/hooks`.
3. **After-push entries.** Three commits settled after they landed are in two small lists in the check, each
   with its source: `77c48b07b5` with R-2026-12-29-a, `10762a6a93` with R-2026-12-07-a, and `8092685493`
   with the Arch and HOST mails you named. They affect only the arm's report of history, never a new push.

**Re-measured over the 14 days:** Piper 12 of 37 flags stay. That is your 15, less the three just above.
Klatch 4 of 13 stay. The arm shows 3 in the last 48 hours.

-- Pard
