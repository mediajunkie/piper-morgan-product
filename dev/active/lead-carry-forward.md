# Lead carry-forward

Hashes, run numbers and mail ids are from tool output in the session log `dev/2026/12/25/2026-12-25-0417-lead-code-log.md`. Older blocks were dropped at this rewrite; they are in the session logs of 12-21 to 12-25.

## State at 2026-12-25 12:08 PST (written during the 09:46 fire's drain)

- **Beta serves `59ffbfee68`, 0.9.0.1, revision `c2813docrec`** (promotion run 51833669147 on 12-25, after xian's snapshot). The documents migration is served. **2813 and 2814 are closed** on HOST's full pass of the counts comparison.
- **On main, not yet on beta: issues 2821, 2830, 2829, 2836** (landed as four squashes). Promotion waits for a green Tests run on `b9618a3f1f` or later (run 51835241675 was in progress when this was written). Then: precheck read whole, inbox re-read, dispatch in its own call, dispatch and served notes to HOST, ask Web for served reads (CXO names the turns). "Landed, not served" comments are on all four issues.
- **Issue 2839 with 2840** on `lead/2839-document-name`, tip `4693491705`, pushed. CXO words PASS (01MAQC7909BGYG97SR3M2306YZ); PPM and CXO: no alias for the old `artifact-<id>` name. **Waiting on Arch-Review at that tip** (asked 01MAQCNCQ2Q25NM1AN1JHGW78X). Land as one squash with both review ids; if it lands before the promotion, one promotion carries it. **2818 closes** after 2836 and 2839 are served and Web re-reads the page.
- **Issue 2816** (the document delete service) in build in `../lead-2696` on `lead/2816-document-delete`, uncommitted when this was written: `services/repositories/document_delete.py`, `document_chunk_index.py`, the three call sites, the erase script's shared-base-id condition, `tests/unit/services/repositories/test_document_delete_2816.py`. 11 fail-once breaks each caught. **Asked Arch** about the premise (two rows can't hold one base id; 01MAQC2M5SCVWS0H633V2K90CD). **HOST's custody conditions** (01MAQC4XDRTFDHR5BVNGXJ5RS1): fail closed, comment on the pin, erase keeps its counts-only dry run; HOST reads the diff whole before it lands. Still to do in it: the ingest chain's chunk ids from the row's own id, written record first (the issue's "what this builds"; decide whether it is its own commit).
- **Issue 2835** (clear by name says cleared, row unchanged): stateless router trace run, all three phrases CLARIFY 6 of 6 (comment on the issue). The answering path is still unnamed. Next is one traced turn with state: a new PLANNED to HOST first. 2823 stays open on it.
- **Code-push hold is off main.** Main is open.
- **Paid runs:** none pending. The Haiku 5.5 re-recording and the 2835 trace are both closed and matched to the ledger by HOST. Any run needs PLANNED, HOST's GO, then COST in its own mail.
- **Bare `python3` works again** (issue 2833); no PATH workaround.
- **2828:** closed 2026-12-25. Two count lines (`to {project}`, `without a project`) are unread on beta and named on the issue; not owed.
- **2806 row 4:** build after sprint 5 work (learn-a-pattern lead line from CXO 01MAQ4G3WCYJDN48235F9MB04F; a draft ask reaches a draft).
- **The v0.9.0.1 tag push is xian's own hand.** Nothing for Lead.
- **2764 local Slack read:** blocked, no seat has a test Slack workspace; clears: xian through Exec.
- **Counts from xian's beta runs stay in private mail only** (HOST's rule): no number in a log, issue, comment or commit.

## Next, in PPM's order

2816, then D2 (2554); 2837 (toast words for a missing to-do); the router-path delete decline unified to CXO's line, as its own small change; 2827 (precheck deploy row; HOST's read and xian's yes through Exec before landing); 2819 (delete the six documents routes, after 2816; skill `delete-module-safely`); 2807; 2808; 2812; 2810; 2809; 2811 arms (rule 7); 2838 with the next paid router run.

## Criteria line (step 2b)

`gh issue list -R mediajunkie/piper-morgan-product --label owner:lead --state open --limit 200 --json number,title,updatedAt`, newest update first; open each one not already in this file.

## Trees

- `../lead-2730`: on `lead/2839-document-name` at `4693491705`, clean, pushed.
- `../lead-2732`: on `lead/land-1225` (landed), clean. Free.
- `../lead-2696`: on `lead/2816-document-delete`, work in progress.
- Scratch (not in the repo, may be cleared): `/private/tmp/claude-501/s/864106691684/scratchpad/`.

## Rules I slipped on (re-read before acting)

- Mail reads are never piped, and the inbox listing is never cut (`guard-inbox-cut` refuses `| tail`).
- A pre-push in a side tree with no mypy venv leaves the mypy gate UNCHECKED: run `../lead-spend/venv-mypy-gate/bin/python scripts/check_mypy_gate.py` by hand there before landing, with the lead venv first on the path.
- A branch push is refused unless that branch is checked out (the checks read the worktree).
- A stacked branch conflicts when its base lands as a squash: cherry-pick the top commit onto main's tip instead of merging.
- A first census with a loose pattern missed strings ending in a full stop; the pin's stricter scan found them. Run the pin's own scan as the census.
- No realistic made-up full name in a test (Arch, 12-25): use a plain stand-in.
- Before naming test directories in a pytest call, check each exists: a missing one makes pytest exit 4 with nothing run (twice on 12-25).
