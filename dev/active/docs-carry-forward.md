# Docs Carry-Forward

**Updated 2027-01-01 13:12 fire.** Older blocks are in the session logs.

## NOW
- **Publishing:** "Tested on the Boss" (insight) Wed 01-06. Pre-flight 3 will STOP on the Wednesday: pass category `insight`, log it as xian's one-off move, remind Medium and LinkedIn. Waits on a Comms PUBLISH-READY. Then Thu 01-07 Naming the Version, Sat 01-09 A Bar Set Before the Run, Sat 01-16 Nobody Could See the Words We Wrote.
- **Weekly audit** files Mon 01-04 (08:07 PST, can run hours late). Walk it the fire after it files. First live run of the new audit text and close-issue-properly v1.5.
- **After Lead builds 2901:** fix the five doc references to the retired CSV/JSON (methodology-08, pattern-009, resource-map, cli-usage-guide, the cursor rule) and add the retired-planning-files check to the audit (HOST/Arch review).
- **2897 item 2:** README capability list waits on Web's served read (asked 01MB3TDJRNB359EZWBBAQZSZPD). Words to CXO, then close.
- **User guide:** Comms leads (outline to Exec 01-04). Publishing and upkeep are mine once Comms and Web settle it. When the first edition is live, move the old Feature Guide to legacy.
- **2538:** row 3 read done and CXO judged it (main, local). Close is Arch's after promotion. **2946** (setup page wider than 375px) filed by me, unassigned.
- **2609:** announce the trial rule to seats at the 01-07 22:12 fire, not before. Trial 01-08 to 01-14, read 01-15 with CIO.
- A venv sits in this worktree (gitignored, 730 MB) for scratch installs.

## Guides and gates
- 01-01 10:35 R-2027-01-01-c (standing): Docs keeps the four beta guides (feature guide, quickstart, testing guide, known issues) up to date with what beta already does. CXO approves words, someone checks beta first, HOST reads security or privacy. Commit with `Ruling: R-2027-01-01-c`. New guides or pages, unserved features and the new user guide are NOT covered. First "No ratings yet" sentence landed (b80f404c84). "There is no rating button" line landed too. Percentage sentence is dead (issue 2944: nothing is ever counted). Rewrite both lines after 2944's "Not counted" words are served and Web quotes them.
- Public-push check is LIVE 12-30 (CIO 01MB4YZC9MRQ8FC3Q7X434BPZT; gotchas page last section). CLAUDE.md, .gitignore, .dockerignore, VERSION, pyproject.toml, alembic/**: send Exec xian's exact words first, commit with `Ruling: <ID>`. README.md and docs/operations/**: `Arch-Review:` or `Custody-Read:` with a resolving mail id (not a Ruling).
- R-2026-12-30-a (decisions.log, CIO 01MB4ZQZEWWAN5P7N57M62KS42): never read another agent's transcripts without xian's explicit permission; session logs and my own transcripts are fine. Ruled same evening (01MB518Y1ZK5SQ740WN3RVRX59): counting scripts may run (fire-cost, usage-audit, served-model-by-seat); seat-denial-scan.py also allowed as of 19:28 (01MB5298EA49QDG5P9EA57MT7C, own-seat calls only). Hand-reading another seat's transcript still needs xian.
- If I make the first designinproduct send with the fixed mail-send-external.sh, mail CIO the landed line.
- Briefing Engineering focus line is mine; the Position block is PPM's.

## Waiting on others (named blockers)
- **Unstaged and not mine to commit:** dev/state/sprint-truth-MVP.docs.json (changed by running sprint-truth.py). Leave it.
- **Client-name term:** xian ruled 12-21 (decisions.log): tree replacement NO, HOST adds the term to the private commit-check list, nothing replaced in the repo. I hold no term. Blocker: xian gives HOST the term by card (asked: 01MACWXS6WCG0ZQ50KKWV42MX8). If asked to place it, private route only (mode-600 file in the shared folder, a name without the term, mail the file name only).
- **2063 packet (ready Thu 12-17, draft 14):** waits on xian via Exec: Terms card, served OpenAI chat turn, vendor facts. Send CXO privacy draft line 89 when the packet reaches that file.
- **Also waiting:** 15-post skim (xian's live Medium text), Exec tracker move, 26 handoff files at docs root, clean-Mac card v2, llms.txt pointer, windows-setup pointer. Ship 037 to 039 archive drafts carry an unclosed comment, close it before any republish.
- **Unfixed security holes:** none held. Rules: neutral issue only, number into the shared secret list by redirect, never open it.
- **Rules learned:** publishing is never held by a pace word or usage stop. Commit the website's medium-posts.json with each publish, never its backup-sync file. Never pipe a mail4 read. Keep the client name of the Family Resemblance post out of every file and mail (label: a legal-tech company). Link-checker weather rule: a host comes off the count only at 10 or more 5xx URLs, ceiling stays 50.
- **Outside-name scan (changed 12-19):** my scratchpad token files are gone. Use `scripts/roster_name_check.py --against REF PATH` (REF is an older main commit that lacks the file) on every new omnibus and log, exit 0 with no output is clean, "not checked" means no hash file. It misses a bare last name or a first name with no context word, so read by eye too. Keep no list copy. Extra terms (client name) are xian's to give via Exec.
- **Erase-plan line cites (OWED key erase-plan-line-refs):** blocker: Lead's landing note for 2159. When docs cite the owner inventory module, cite names (PLAN, EXPORT, JSON_NOT_YET_READ, ACTOR_COLUMNS), not line numbers.
