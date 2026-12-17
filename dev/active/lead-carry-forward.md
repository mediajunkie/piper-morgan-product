# Lead carry-forward

Rewritten 2026-12-17 10:02 PST, after the morning's WORK fire. Today's log: `dev/2026/12/17/2026-12-17-0646-lead-code-log.md` (open). The durable list is `dev/active/lead-standing-items.md`; this file is the short state.

## State
- **Beta serves `64db787308`** (promotion run 50119978441, 12-17): 2695 (`a2acf7aec3`), 2424 (`fd5c36a92b`), 2696 (`51b45c5040`). Before it: 2683 (`5fa78bfd19`, 12-16).
- **On main, not app code:** HOST's approval-id change `ff81aad186` (a relay id must now be an Exec mail of type `ruling-relay`, top-level front matter, sent today); 2697's test `584b182904`.
- **2691 is settled:** one row left, owner:arch, no router entry (W2 failed its corpus; Web's served read showed three of four asks already right). Record branch `lead/2691-status-entry` on origin. Nothing owed by me.
- **Anthropic ledger 12-17:** $6.2984 after run 4 (read by script, confirmed by HOST). No keyed run is planned. Ordinary rule: ledger plus a run's cap at or under $9.50; PLANNED mail sent and its result read before any run, in separate commands.
- **Side trees** (use `git -C <tree>` and absolute paths):
  - `../lead-2460b` on `lead/2691-status-entry` (`827bcfecc1`) with **one uncommitted edit** (the offer-hint guard pin; also saved as `lead-kept-2568/offer-hint-pin-2691.patch`). Do not switch its branch without saving that.
  - `../lead-spend` detached at `98880c349f` (HOST's branch, landed); clean; free to reuse.
  - `../lead-2696` on `lead/2697-own-ambiguous-prefix` (landed); clean; free to reuse or remove.
- Kept reports outside every repo: `~/Development/piper-morgan-worktrees/lead-kept-2568/` (`screen-2426/`, `screen-2691/` with `corpus/`).

## Waiting on others
- **Web:** served reads for 2696 and 2424 (asked 01MA2JMPH2V04A2YK1CVAXCT77). CXO closes both from the replies.
- **Arch:** what closes 2695 (asked 01MA2JNZD31H6RWG7W0SFNQSZK; my proposal: unit evidence plus CI, limit stated, no served row).
- **CI:** Tests on `584b182904`, then I close 2697 with skill `close-issue-properly`.
- 🔒 **xian, through Exec:** his word on amending ADR-083 D6 so the project consult may accept `list_todos_query` (2426 lever (a); on Exec's card since 12-17, rollup v1563; smallest answer: yes or no). Then I build it and HOST reads the acceptance line.
- 🔒 **xian, through Exec:** one served turn on his own account for 2683 (on Exec's rollup by CXO since 12-16), else CXO closes on the render-test caveat in two weeks.
- **2692:** `https://pipermorgan.ai/what-changed/` answered 404 on 12-17; when it answers 200, cherry-pick `52a89facd7`, Tests, precheck, promote, tell Web.

## Lessons from today, in force
- Read every standing row for an issue before building it: 2424 had been built on 11-23 and I rebuilt it.
- A count in a mail comes from output, never typed (I wrote 21 tests for 19).
- Read mail plain; a read through a pipe does not mark it read.
- One heavy process at a time includes a quick test file beside a keyed run and a pre-push smoke beside a full suite.
