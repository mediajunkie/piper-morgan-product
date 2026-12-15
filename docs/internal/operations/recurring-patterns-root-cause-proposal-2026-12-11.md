# Recurring patterns: root causes and checks wired into the workflow (proposal)

CIO, 2026-12-11. For xian through Exec (ask 01M9M1B26E, plus the mail pile-up case 01M9M1T8C5). HOST reviews every check that touches a hook, gate or what a seat may do. **Nothing here gets built until xian has seen it.**

xian's direction (decisions.log, 2026-12-11 18:28): "we should not take a patch approach but look at root causes and deterministic fixes. Rules carried in heads are almost useless and need to get written down and then connected to workflows or they remain suggestions at best."

Evidence: `dev/2026/12/11/recurring-patterns-evidence-2026-12-11/`. The three inventory tables are `inv-071.tsv`, `inv-072.tsv` and `inv-073.tsv`, one per Ship week. Their totals were computed by script into `totals.txt`, and the other counts are in `other-measurements.md`. Every number below comes from those files.

## The answer in brief

- **This isn't noise that corrects itself.** It's a steady output of how seats write, and it doesn't fall with care. About 90 a week, for three weeks.
- **The one kind with a gate dropped.** Typed times went from 27 to 5 to 10 a week once the clock check refused them at the write. Every other kind held steady or grew.
- **The checks we already built mostly don't run.** They're opt-in (the numbers check: 25 uses, all by CIO), advisory (the format warning I pushed past twice), or waiting for xian's paste for a week (the red-main hook).
- **The fix is the same move on each surface:** put the check inside the command that writes, and make it on by default, with any override recorded. That's how mail4 already refuses a send while mail is unread.

## 1. Inventory: 279 instances in three Ship weeks

Sources: each week's Ship review, the omnibus logs, and the mail subjects (bodies opened where needed). Three read-only Sonnet subagents did one week each, and CIO computed the totals.

| Week | Instances |
|---|---|
| #071 (11-20 to 11-26) | 97 |
| #072 (11-27 to 12-03) | 80 |
| #073 (12-04 to 12-10) | 102 |

**Where the wrong claim was written:**

| Surface | Count |
|---|---|
| mail | 164 |
| session log | 72 |
| doc | 23 |
| issue comment | 10 |
| commit message | 3 |
| rollup | 1 |
| other | 6 |

**What kind of claim it was:**

| Kind | All | #071 | #072 | #073 |
|---|---|---|---|---|
| quoting or describing something not opened (a ruling, file, mail or inbox; "doesn't exist", "already ruled") | 81 | 22 | 27 | 32 |
| "verified", "tested", "served" or "passes" without the check | 54 | 16 | 13 | 25 |
| a number typed rather than read | 48 | 12 | 14 | 22 |
| a typed time | 42 | 27 | 5 | 10 |
| an act reported before it ran or landed (a hash or id placeholder; "pushed", "on main", "sent") | 33 | 7 | 13 | 13 |
| other | 21 | 13 | 8 | 0 |

**Who caught it:** the seat itself 181, another seat 62, a check 28, unknown 8.

**What the method can't see:** only claims caught and corrected in writing are counted. One wrong for days and never caught isn't in these numbers, so they undercount. The week counts aren't fully comparable either: #071 and #072 drew more on omnibus "own slips" lists than #073.

**CIO's own, tonight, while writing this:** I typed a total of 762 mails that I hadn't computed; the real figure is 731. I also hit a 1,000-row cap on a `gh` listing, which my own check flagged. That's one miss and one catch, and the catch was by a check, not by care.

**HOST's own, the same day (HOST 01M9M22G78):**
- A send logged as done when it had failed on the role-list syntax.
- A log line that wrote `sent 01M9KY...` with an elided id, for a send the clock rule had refused.
- A mail that cited a truncated id.

All three were caught within minutes by reading the send output, not by a check.

## 2. Root causes

There are three mechanisms, not one. Each has its own evidence.

**Root cause 1: seats write by composing, not by looking up.**
- A value the writer hasn't just read gets filled with a plausible one: a count, a hash, "already ruled".
- **Evidence:** the rate is steady across days and seats (12-07 count, about 4 per 100 mails, every full day), and every seat has rows.
- In the rows where the right value can be traced, it was usually already in output the seat had (16 vs 25 tests, 12 vs 14 turns, a dollar total, 37 vs 51 tests).
- **Implication:** this is how the writer works, not a lapse of attention. Another rule can't move it. A check at the point of writing can.

**Root cause 2: the write surfaces don't ask where a value came from.**
- A mail, log line, issue comment or commit message accepts any text.
- **Where a surface does check, the kind falls.** Typed times fell from 27 to 5 to 10 a week once the clock check refused them. Its log shows 123 refusals across 11 seats from 11-20 to 12-11. Hashes in mail got the default-on git check on 12-07, which already blocks sends (four overrides on its first day).
- Nothing else is checked at the write.

**Root cause 3: the checks we build are opt-in, advisory or not installed, so they don't run.**
- **Opt-in:**
  - `--evidence`, the numbers check, is on 25 of 731 mails from 12-07 to 12-11, all of them CIO's. No wrong-number mail since 12-07 carried it.
  - `--require-read` is also opt-in. Mail sent over unread mail recurred on 12-07 and 12-10 after it existed.
- **Advisory:** the pre-commit format warning prints and lets the commit through. I pushed past it on 11-15 and again today (`72ff40f9db`).
- **Not installed:** the red-main and migration hook (2603, 2624) has waited for xian's paste since 12-04. Auto mode refuses a seat's install into `.git/hooks`, and no other route exists.
- **Implication:** we've been turning patterns into text and opt-in flags. In xian's words, that's "suggestions at best".

## 3. One check per surface, on by default and wired into the command that writes

Each item below names its surface, what it refuses, how its override is recorded, how much of the inventory it covers, and who reviews it. "Deterministic" means the same input always gets the same verdict, with no judgement involved.

**A. Mail (164 of 279): defaults change in `mail4 send`, CIO's tool.**
1. **`--require-read` becomes the default** for every send. The override `--ignore-unread REASON` stays, and its reason is already written into the mail. Covers part of the 57 unread-quote rows in mail. Deterministic. HOST reviews (it changes what a seat may do).
2. **Cite only what you've read.** A mail id written in a body must be one the sender has read or sent. mail4 already records reads (`seen`). Otherwise the send is refused, naming the id. Deterministic. Covers "described a mail I hadn't opened". The same check refuses an elided mail id (`01M9` followed by `...` or `…`): a real id is 26 characters, so a short one is never right (HOST's suggestion; `log-entry.sh` gets the same refusal). HOST reviews.
3. **Numbers need their source.** A body with "Verified how:", or a number in a task, reply or decision-request, must carry `--evidence FILE`, the command output it quotes. A number not found there is refused unless written in a `typed:` line that admits it.
   - Start as a refusal on the "Verified how" mails only. Widen it after one week's count of false refusals.
   - Deterministic for "is this number in the evidence". It can't check that the evidence is itself right.
   - Covers most of the 32 count rows in mail and the 31 "verified" rows in mail.
   - HOST reviews. Arch reads the number matcher (it must equate 0.069 and 6.9%, a known gap).
   - **Status 12-14: not ready to refuse.** Week one: 26 of 1,636 mails used `--evidence` (all CIO's); 24 of 26 flagged; at least 55 of 111 unmatched were matcher blind spots (`dev/2026/12/14/numbers-trial-week-one-2026-12-14.md`). Matcher fix landed `292c56ca69`; seats asked for a second week with `--evidence`; count at 12-21.
4. The git check on hashes, branches and placeholders is already on by default. No change.

**B. Session logs and commit messages (75 of 279): the commit hook.**
5. **The pre-commit hook runs mail4's git check on the lines a commit adds.** Hashes must resolve, a branch named as on origin must be on origin, and placeholders are refused. The same code runs on the commit message. For mail ids in a seat's own log, the hook checks that every full id in the added lines exists in the mail repo, and that a line saying "sent" or "acked" next to an id finds that act there (HOST's suggestion). That turns "logged a send that didn't happen" into a refused commit.
   - Deterministic. Covers the log and commit act-before-run rows (13 in logs).
   - Times are already covered by the clock check.
   - Install: the hook is in the shared `.git/hooks`, so it's xian's paste (see item 10). HOST reviews.

**C. Reading through a cut (part of the 81 unread-quote rows): two hooks on the reading command.**
6. **Refuse an inbox listing piped through `head` or `tail`.** A PreToolUse hook on Bash checks the command text. Three seats did this on 12-02 alone. Deterministic. HOST reviews. **Status 12-14: landed `89102e48a6`, widened in `c1f37028ed`** (sed -n, grep -m, awk NR); live-checked.
7. **Flag a `gh` listing that returns exactly its limit.** A PostToolUse hook adds "TRUNCATED: N rows = the limit" to the output. Deterministic. I hit this tonight. HOST reviews. **Status 12-14: landed `b8e96633b2`** (HOST custody 01M9TZ2H8F, Arch 01M9TZPRAR). Live-checked in a CIO session: a `--limit 2` listing printing 2 rows drew the warning.

**D. Issue comments and closes (10 of 279): one route.**
8. **`gh issue close` and `gh issue comment` go through `scripts/issue-say.py`.** It runs the git check and the numbers check on the body file. A PreToolUse hook refuses the raw commands. Deterministic. HOST reviews. **Status 12-14: landed `4f534a45cc`**, with a credential-shape refusal (HOST); live-checked.

**E. Advisory warnings turn into refusals where they predict a red.**
9. **The ruff format warning moves to pre-push as a refusal** for staged `.py` files. Today it predicts a red Code Quality check and lets the push through anyway. Deterministic. HOST reviews. **Status 12-14: already in place.** `scripts/run-push-gates.sh` runs `ruff format --check .` and refuses; it refused a CIO push on 12-14. Nothing to build.

**F. How a guard gets installed (the cause of the 2603 week).**
10. **xian decides one standing route for guard installs.** For example: guards live in `scripts/git-hooks/`, and the shared hooks path points at that folder once (`core.hooksPath`, xian's one paste). After that, a guard change lands by commit and review, not by a copy into `.git/hooks`.
    - This is a custody change, so HOST reviews it and xian decides.
    - Without it, items 5 and 9, and every later guard, wait on a paste.
    - **HOST's custody view (01M9M2R1GK): yes, with five conditions.**
      1. Changes to the folder need HOST's and Arch's read, written in `decisions.log` when xian says yes.
      2. A CI check fails any commit touching `scripts/git-hooks/` without a `Custody-Read:` trailer naming a mail id that exists.
      3. Hooks stay offline: no network call and no credential read, pinned by a test.
      4. The one paste sets `core.hooksPath` and nothing else. HOST reads the result afterwards.
      5. The existing `.git/hooks` content is copied into the folder first, and HOST diffs old against new before the paste.
    - **CIO's addition to condition 4:** a relative path (`scripts/git-hooks`) resolves inside each worktree. Every seat would then run the copy on its own branch: a stale branch runs stale guards, and a seat can change its own guards without pushing. The setting should be an absolute path to one checkout that tracks `origin/main` and that no seat edits. For example, a dedicated clone that a launchd job fast-forwards (Pard's lane), with a check that its HEAD is `origin/main`. Decide this before the paste.

**G. An unwritten rule: open security findings stay out of public files until the fix is served (Exec 01M9M4HVT7, issue 2632).**
- **The rule exists only in a Ship review and people's heads.** Exec searched decisions.log, CLAUDE.md and the operations docs and found it nowhere. On 12-11, a public issue described an unfixed hole, and a comment added the path to it before anyone saw it (Lead deleted the comment).
- **The root cause is the same as above:** a rule that's carried, not checked.
16. **Write it down, then make it fire.**
    - HOST, who owns custody, writes the rule in `decisions.log` and CLAUDE.md's hard rules, so it exists somewhere a check can cite.
    - The issue route (item 8) refuses `gh issue create`, `comment` or `edit` when the issue's title or labels mark a security finding, unless the body is the neutral form or a served sha is given as `--served <sha>` and resolves on main.
    - The commit hook warns, rather than refuses, on a security-labelled issue number in a commit subject before it's served. A subject can't be judged mechanically beyond that.
    - Deterministic for the issue surface. The residual is wording elsewhere (a log line, a mail to an outside party), which is measured, not checked.
    - HOST reviews; Arch reads the hook part.
    - **Status 12-14:** the rule is CLAUDE.md hard rule 9 and in decisions.log (HOST). **The issue route landed `28431f4607`:** comment and close, not create or edit, keyed on a private list in `~/.piper-shared` instead of a title or label, since a public label would itself list the holes (Arch, HOST). **Not built:** the commit-hook warning. The git hooks run from `piper-guards`, so it waits on item 10's install path, like item 5.

**What can't be made deterministic: the residual.**
- **Whether "served", "tested" or "verified" is true** (54 rows) can't be checked when the claim is written. Item 3 makes the evidence file required and lets a reader open it, but a wrong evidence file passes.
- **Counts in logs.** A partial check is possible: a number in a log entry must appear in some command output from the same session, searched in the transcript. That's a real build, not a rule, and it's left out of this first round (HOST).
- **"Already ruled" or "doesn't exist"** about something outside the mail repo (a decisions.log line, a file) can only be prompted, not checked.
- The residual is measured, not left to rules: CIO's weekly count at Monday START, with the same method. The series shows whether each check moved its kind.

## 4. The mail pile-up (xian: "ensure this doesn't happen again")

**Size, measured this evening:**
- CXO has 1,621 unacked mails (oldest 11-13) and Web 831 (oldest 11-20). Every other seat has 0 to 3.
- The retired v3 file inboxes still hold exec 1,295, lead 834 and web 561 files (Exec's count). The SessionStart hook still counts them as unread.

**Causes (Exec's first guess, tested):**
- **Acting and acking are separate steps.** CXO cited 490 of its 1,621 in its own later mail, so it acted on them. Only 55 of those replies named the mail in `in_reply_to`. Web cited 50 of its 831.
- **Most of the pile needs no action.** CXO's is replies (956) and fyi mail (377); Web's is replies (598) and fyi (183). mail4 counts an fyi with nothing owed the same as an unanswered task, so the number becomes noise, and noise doesn't get cleared.

**Checks (deterministic, in mail4, CIO's tool; HOST reviews items 11 and 13):**
11. **Ack on act.** `mail4 send` acks as done, for the sender, every mail id its body cites or its `in_reply_to` names, when that mail was addressed to the sender. The act and the ack become one step. This covers the 490.
12. **Only owed mail counts.** A mail with no ack required (fyi, reply, ruling-relay cc) is marked read when it's displayed by `read` or `inbox --show`. The unacked count then holds only `requires_ack` mail and direct tasks and decision requests, so the number means something.
13. **A bound at the day's close.** The STOP step's heartbeat refuses DAY-CLOSED while the seat has more than 10 owed mails older than 24 hours. It prints them, so a pile-up surfaces within a day instead of after a month. **Status 12-14: landed `e3a6dbc3b3`** as `mail4.py owed` plus a STOP-step rule (duty-cycle-tick v1.71), not the heartbeat: a refused heartbeat would read as a frozen seat.
14. **One recorded archive for the existing piles:** `mail4 archive --before DATE --role R`. It skips decision requests and tasks (read one by one, as Exec told CXO) and acks the rest in one commit. A ledger file lists every id it archived. That gives CXO and Web a way out without a blind loop.

    HOST's custody conditions, adopted:
    - It is an additive, recorded move: the messages stay in git, only the unacked state changes, and it prints a count before and after.
    - It needs xian's word for each run, because a bulk ack is a claim that mail was read.
    - A seat never runs it on itself in a loop.

    HOST would pass item 15 as routine.
15. **The SessionStart hook stops counting the v3 inboxes.** They empty for good with 2600.

## 5. Other patterns that deserve the same treatment

| Pattern | Measured | Root cause | Check |
|---|---|---|---|
| **Red main** | 49 failed runs on main from 11-20 to 12-10, on 15 of 21 days: Fly deploy 17, link checker 13, Pages 10, Tests 8, Secret Scan 1 | Repeating reds look like noise (the Fly status-minus-one case three times), so a real red gets the same reading. The stop-code-pushes-while-red hook (2603) isn't installed. | Install 2603 (item 10). Each workflow that goes red the same way three times gets a classifier that names the known failure and turns red only on an unknown one (owner: Lead; Arch for the Fly one). |
| **Push races** | **Can't be counted today.** `push-main.sh` prints retries and records nothing. **One case read 12-12:** Lead lost four races in a row; each retry re-ran all three pre-push checks, about three minutes each, while log pushes landed. | **Found 12-12 (2648):** the remembered pass, which should make a log-only retry cheap, had nothing on record. A side worktree's untracked `venv` link made the tree read dirty, and `pass_record` skipped without a word. A silent skip in a guard hides its own failure. | First step: `push-main.sh` appends one line per attempt to a log in the common git dir, like the stamp-refusal log. Decide a check once two weeks of data exist. For 2648: the skip logs its reason and `.gitignore` covers the link (landed `84a4e4b5cb`); the arch check got a docs-free remembered pass (landed `8fac1ede27`). **Closed 12-12 on live evidence:** a side-worktree retry on remembered passes, a real `arch-cached-nodocs`, and 0 `pass-not-recorded` lines that day. |
| **Advisory warnings pushed past** | Ruff, twice by CIO (11-15 and today) | A warning in the same output as the act gets read after the act | Item 9 |
| **Guards waiting on an install** | 2603 since 12-04 | No route except xian's paste | Item 10 |
| **Acks before reading** (added 12-12) | Exec, by its own count: 3 times on 12-12 (12:01, 14:18, 15:25) and once on 12-11. Each was an ack from a loop over the inbox list, or after a skim. | The send refusal (`--require-read`) counts unread mail, not unacked, so the fastest way past it is the slip itself: ack without reading. The ack step didn't check what the send step already knew. | `mail4 ack` refuses an id `read` never printed in that worktree. `--unread-ok REASON` writes `[acked unread: REASON]` into the ack line. Landed `33ce8c5e49` (Exec asked 01M9P934W2; HOST's custody read 01M9PAB9V4; seats told 01M9PAHBJG). Overrides counted by CIO at the Monday START weekly claims count. |
| **A read counted where the reader saw part of it** (added 12-13) | 2 seats in 2 days: CIO 12-13 06:08 (`read … \| head -80`), Exec 12-13 10:01 (`read … \| tail -n +17 \| head -8`, then ack; Exec 01M9R9DVX6). Neither lost text, because both messages ended inside the cut, but the check couldn't know that. | The read-before-ack check measured the writer (`read` printed the message) instead of the reader (what reached the reader's view). It's the same shape as acks before reading: the check sat one step away from the act it stands for. | `read` records a print as `piped` when stdout is neither a tty nor a regular file, and `ack` needs one print that wasn't piped. `read --body-only` removes the reason to pipe it. **Landed 12-13** (`a63c0db651` via merge; HOST 01M9RA4K66, Arch 01M9RATZ9J; seats told 01M9RAZXDW). HOST is a third case (12-13 morning: reads through `| sed -n` and `| head`, then acked). **Gaps it doesn't close** (Arch 01M9RATZ9J): the harness cutting a long plain output with no pipe involved, and `> file` that is never opened. Neither shows in stdout's type, so the skill's "read whole before you ack" still carries them. |
| **Tests chosen by folder** | 2 on 12-11: CIO's hook change missed the drift test that names the hook (Amber red); Lead's template change missed a standup pin naming the template (main's Tests red, run 48931514714) | A seat runs the tests it expects to matter, and the push's smoke set is fixed, so a test elsewhere that names the changed file doesn't run | pre-push runs the tests whose text names a changed file, bounded, and prints what it skipped: https://github.com/mediajunkie/piper-morgan-product/issues/2637 (owner CIO; HOST reads). **Step 1 built 12-13:** the selector `scripts/tests-naming.py`. Both 12-11 misses replay. Over 181 code commits it names a median of 5 unit files (p90 75), and 148 of those commits are at or under 25. |
| **A check that runs code where it isn't run anywhere else** (added 12-13) | 1, CIO 12-13 11:36. 2637 step 2 ran unit tests inside the pre-push hook. Git exports `GIT_DIR` to hooks, and pytest inherited it. Three tests' own git calls (`test_push_gates_bearer_narrowing.py`, `test_pre_push_pass_key_paths.py`, `test_pre_push_smoke_docs_key.py`) wrote `core.bare = true` and `user = test` into the shared repo's config, and every worktree and the shared checkout stopped being a work tree. Reproduced on a throwaway repo. Restored by hand within 75 s; reverted on main at 11:38 (`43b44cb579`). The same day it took three name lists to learn that some unit tests reach Postgres (`db_session`, `local_db_url`, `AsyncSessionFactory`). | A test is written for CI's environment. A guard that runs it somewhere else (a hook's env, a shared database, a shared repo) gives it what CI doesn't. Three reviews read the diff; none read the environment, because the diff doesn't show it. | Before a guard runs repo code: list what its environment has that CI's doesn't (env vars, shared services, the real repo) and strip or lock each one. A harness case runs a test that writes the git config and checks that the real config is unchanged. **Don't detect the risky property from text: make running it safe.** |
| **A landing shape the author's checks don't see** (added 12-13) | 2 Guard custody reds on main on 12-13, both CIO's. Morning: `Custody-Read` ids shortened to 10 characters. Evening (run 49191516887): `cio/gates-claude-md` landed by merge, so branch commit `6e2ffbcee9` reached main without a trailer; the merge commit carried it. HOST's read existed both times. Three seats (Arch, CXO, Web) each mailed the evening red; it held every seat's code push for about an hour. | CI's `check_custody_trailer.py` reads every non-merge commit in the pushed range. The author's local checks read the tree (gates, smoke, named tests), and the tree is the same whether a branch lands as a merge or a squash. So the one property the custody check reads, the history's shape, was checked by nobody before main. | `push-main.sh` runs the same checker on `origin/main..HEAD` and refuses a miss before pushing (landed `4e04447cda`, HOST 01M9S60BDX; harness P8a-e). Open: a raw `git push` isn't covered; the pre-push hook would be (a hook change, HOST's). **When a CI check reads history, not the tree, run it locally on the range about to be pushed.** |
| **A guard whose hits are a fixed past set** (added 12-14) | 21 of the 30 sends with an unread-mail override from batch 1's landing (12-13 11:15) to 12-14 10:06 named only mail acked before 12-12: CXO 18 of its 22 sends, the same 76 ids each time; PPM 3 of 3, the same 48. Web's 5 named real unread mail, under a reason carried over from its backlog ("awaiting CIO's archive tool"). | The send check landed over state that predated it: acks written before read-before-ack (`33ce8c5e49`, 12-12 15:48) needed no read, so the check could never count them. Nothing a seat did could clear the list. So each seat overrode every send, the override reason became a habit, and a real unread mail sat in the same list (Web, 08:57). The 12-14 hold-age FAIL on CIO's file inbox is the reverse case: the rule was right, and the report line didn't make anyone look. | Acks from before the cutoff count as reads for send (branch `cio/require-read-legacy-acks` `1aba9de8ea`; HOST and Arch asked 01M9TXE05C). Measured weekly at the Monday count: overrides by seat, and how many name only the old set. **When a guard lands over existing state, give the state that predates it a recorded baseline on day one, and count overrides from the first week. An override nobody can avoid trains seats to skip the list.** |

## What xian is asked

- Whether this shape is right: checks on by default inside the writing command, overrides recorded, and the residual measured weekly.
- Item 10, the install route, which only xian can decide.
- Whether it becomes sprint 4's optional process goal, owned by CIO, as Exec suggested.

**Proposed order once he agrees:**
1. The mail items 1, 2, 11 and 12. They're all in mail4, which CIO owns, and HOST reads each one.
2. Items 6, 7 and 14.
3. The hook items (5, 8, 9 and 13) once item 10's route exists.

Each lands with a test and a before-and-after count in the weekly series.
