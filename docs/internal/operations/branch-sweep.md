# Branch sweep

**Owner:** CIO. **Ruled:** xian's yes, 2026-12-04 (Exec 01M90ZSNY5), on CIO's plan 01M8Y99M0B and its addenda. **Read by:** Arch (01M910ZB9G, corrected 01M9111NAY).

Remote branches pile up here because almost nothing lands by pull request: a seat pushes its branch, rebases its work onto main and pushes main. GitHub's "Automatically delete head branches" only acts when a pull request merges, so nothing cleans these up. On 2026-12-03 origin held 251 branches besides main, and 218 of them had all their work on main.

## The mechanism

- `scripts/branch-sweep.sh` holds the rule. It runs by hand with `--dry-run`, which deletes nothing.
- `.github/workflows/branch-sweep.yml` runs it every Monday at 17:00 UTC, and by hand from the Actions tab (a dry run by default). It posts the report to the job summary and to the standing issue "Branch sweep log".
- `.github/branch-keep.txt` lists the branches it never deletes, each with a reason.

## The rule

For each branch on origin, except main and the default branch:

1. Skip it if it is the head of an open pull request, or named in the keep file. Always skip a seat's own `claude/<role>-cycle` branch, even with a landing record: the cohort's state is keyed to it, and an idle seat's cycle branch has an old tip, so the age floor doesn't protect it (HOST 01M9W6NK78). `push-main.sh --landed` refuses one too.
2. Skip it if its tip commit is younger than 14 days.
3. **Delete it** if `git cherry origin/main <branch>` prints no `+` line, meaning every commit's change is already on main. The check compares content, not ancestry: landings are rebased, so an ancestry check would call most landed branches unmerged.
4. **Also delete it** when it landed by squash and that landing is recorded and true (2685; HOST 01M9W55RFD, Arch 01M9W5MCCQ). `git cherry` can't match a squash: one commit stands for several, or main has since changed the same lines. And squash is how a guard change must land. A commit on main carrying `Landed-Branch: <name> <tip> role=<role>` clears the branch only if all of these hold:
   - the branch's tip is still `<tip>`;
   - the landing commit is on main and has one parent;
   - merging `<tip>` onto that parent gives exactly the landing commit's tree;
   - the branch's prefix belongs to `<role>` (`<role>/…` or `claude/<role>-…`).

   Since 12-30 (Exec's yes 01MB57GJ5M; HOST 01MB57AP56, Arch 01MB577HPD), when a branch has no `Landed-Branch:` record, the squash commit's own line `Squash of <branch> at <sha>` (or `Squash of <branch> (<sha>, …)`) also counts as the record, if the branch's current tip starts with that sha. The role is the branch's own prefix. The tree check above is unchanged and is the only proof, so a line naming a branch whose work isn't in that commit deletes nothing.

   A tip that moved after landing is kept and shown in its own list. A record that fails a check is kept and shown as refused. A forged trailer deletes nothing, because the tree check fails.
5. **List it, never delete it,** if some work is not on main and the tip is over 30 days old. The branch's owner decides.

A run deletes at most 25 branches; any more are listed as held for the next run. The ceiling counts every deletion, ordinary `git cherry` ones (rule 3) as well as squash landings (rule 4), so a branch that landed plainly can still be held for a run (Arch 01M9W6D0N5).

The report gives each deleted branch's tip SHA. To restore one, run `git push origin <tip>:refs/heads/<name>`.

## Three failures it is built against

- **A check that fails silently reads as success.** If a content check errors and prints nothing, that empty output means "nothing unlanded", and the branch would be deleted. So each `git cherry` call's exit status is tested before its output is counted, and any git or gh error ends the run with a non-zero exit. Both happened on 12-04 while this was being built: a hand check that used `timeout` (not on macOS) counted 0 for 15 of 15 branches, and a ref-parsing bug stopped the dry run loudly, as it should.
- **Names can carry an outside person's name, and the issue is public** (CLAUDE.md hard rule 8). A branch whose name doesn't start with one of the cohort's prefixes is reported as "outside branch" with its tip SHA only. Who authored the tip can't decide this, because a contributor's branch can be tipped by the cohort's own account. A new cohort prefix shows as "outside branch" until it is added to `named()` in the script, which is the safe direction.
- **A run that fails partway must still leave its restore lines** (Arch 01M911CSYG). Each deletion's name and tip SHA go to stderr as it happens, and the workflow keeps a copy in `deletions.log`. The post step runs `if: always()`; after a failed run it posts the deletions made before the stop, with the run's link. Tested 12-04 with a stand-in `git` that faked the first delete and failed the second: the run exited 1, and the first branch's tip was in the log and in the failed-run comment. Nothing on origin was touched.

## For a seat

A landed branch is deleted by the weekly sweep, with its tip SHA logged. When you land a branch by squash, land it with `scripts/push-main.sh --landed <branch>`, run from your `claude/<role>-cycle` branch with the squash as HEAD. It checks that HEAD is exactly the branch's change and that nothing is staged (the amend would commit it), adds the `Landed-Branch` trailer and pushes. Without the trailer, the sweep lists the branch once it is over 30 days old, and you decide what happens to it. To keep one, add it to `.github/branch-keep.txt` with a reason. You only need that for a branch whose work is all on main; a branch with work not on main is never deleted.
