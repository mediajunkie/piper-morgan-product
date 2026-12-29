# Docs Carry-Forward

**Updated 2026-12-28 (after the 19:12 audit walk).** Prior text trimmed: the 12-23 to 12-27 blocks are in the session logs.

## NOW (12-28)
- **Weekly audit 2895: DONE and CLOSED 12-28.** Findings `dev/2026/12/28/weekly-audit-2895-findings.md`, root README review beside it. Owner items: issue 2897 (PPM) and mail `01MAZWWS8MYRCCHGQ1WQ3TYR8F` to PPM, CXO, CIO and Arch. Staggered calendar row updated (next due Jan 4, 2027). The six carried depth items all ran inside it. Next audit files Mon 01-04 (cron 08:07 PST, filing can run hours late: 08:15, 08:16, 14:57, 16:35 measured), walk it the fire after it files.
- **OWED audit-2767-open-boxes (by 2026-12-28, ESCALATED 12-28):** 17 unchecked boxes on closed issue 2767. Blocker: xian's drop-or-do per box (list in mail 01MAQ4X8TTXXHPXXSF528BANC6; escalation to Exec `01MAZX0E2JKYYC4R5420Z2PSSF`). Do not escalate a third time before 12-30.
- **OWED audit-workflow-patch (trigger: Exec answers on the box removals):** hunk one LANDED with both trailers. Hunk two is the removals, each box named in the commit subject, then send HOST and Arch the whole diff again before pushing.
- **Memory-only rules review: closed for Docs.** CIO owns it. My first pass is `dev/active/memory-rules-review-2026-12-28-docs.md`. No round two, no count to Janus.
- **Ship 075 "Set the Bar First" publishes Tue 12-29** (xian's go, mail 01MAZ466F64RX7RTJ8BG6KXTYP; Comms PUBLISH-READY 01MAZ4HKRR22EZATPBR7CDJB23). At the fire: sync, re-read the file (xian edits through the compose page), fresh template-audit, image-vs-alt check (piper-ship.webp), website dry-run then real publish (`--category ship --work-date 2026-12-18`, slug `weekly-ship-075-set-the-bar-first`), live content check, update-calendar (published, blogURL, blogPath), tell Comms the URL, LinkedIn reminder for xian.
- **"Tested on the Boss" (insight) publishes Wed 12-30.** Pre-flight 3 will STOP on the Wednesday. Pass the row's category `insight`, log it as xian's one-off move, remind Medium and LinkedIn. Waits on a Comms PUBLISH-READY. altText is empty (Comms column).
- **Briefing:** BRIEFING-ESSENTIAL-DOCS and ROLE-PORTFOLIO-DOCS re-verified 12-28. BRIEFING-CURRENT-STATE "Engineering focus" line is mine (refreshed 12-28 from the 12-27 omnibus). The Position block is PPM's (issue 2897).
- **CIO numbers trial (week three) closed at 12-28 START.** Mail that carries counts takes them from a file with --evidence FILE.
- **Weekly-audit lesson:** the audit's own checklist says "Walk this audit in its own fire". Do it, and run the mechanical checks as scripts, not subagents, unless the parent will verify.

## Waiting on others (named blockers)
- **Heading shift (OWED key h1-skill-note):** Web's branch (shiftHeadings) waits on xian's go via Exec, not on website main at 22:12. When Web says it is live, add one line to the publish-to-blog skill's H1-in-body note that the page demotes at render. No converter change. Standing-items row filed 12-17.
- **Unstaged and not mine to commit:** dev/state/sprint-truth-MVP.docs.json (changed by running sprint-truth.py). Leave it.
- **2532 tested run:** blocker: v0.9.0.1 tag not cut (only v0.9.0.0 at 12-17 22:12). Same fire it exists: run self_host_update.sh v0.9.0.0 to v0.9.0.1 with migrations, remove the guide's not-yet-tested note, tell CXO and Lead. Keep SELF_HOST_UPDATE_REMOTE out of the guide. (key: v0901-real-update-run, Filed 2026-12-24) Exec asked 12-24: also quote alembic revision before and after (Arch), report to Exec and PZ same fire, PZ corrects notes before the GitHub release; PZ holds sha b569c9a78a for the start copy.
- **Client-name term:** xian ruled 12-21 (decisions.log): tree replacement NO, HOST adds the term to the private commit-check list, nothing replaced in the repo. I hold no term. Blocker: xian gives HOST the term by card (asked: 01MACWXS6WCG0ZQ50KKWV42MX8). If asked to place it, private route only (mode-600 file in the shared folder, a name without the term, mail the file name only).
- **2063 packet (ready Thu 12-17, draft 14):** waits on xian via Exec: Terms card, served OpenAI chat turn, vendor facts. Send CXO privacy draft line 89 when the packet reaches that file.
- **Also waiting:** issue 2602 (CXO's one clause into Feature Guide Learning), issue 2474 guide wording, 15-post skim (xian's live Medium text), issue 2609 trial (sprint 5 with CIO), Exec tracker move, 26 handoff files at docs root, clean-Mac card v2, llms.txt pointer, windows-setup pointer. Ship 037 to 039 archive drafts carry an unclosed comment, close it before any republish.
- **Self-hosting VM piper-clean** held for the 2533 run (see 12-10 log for the update procedure if main moves).
- **Unfixed security holes:** none held. Rules: neutral issue only, number into the shared secret list by redirect, never open it.
- **Rules learned:** publishing is never held by a pace word or usage stop. Commit the website's medium-posts.json with each publish, never its backup-sync file. Never pipe a mail4 read. Keep the client name of the Family Resemblance post out of every file and mail (label: a legal-tech company). Link-checker weather rule: a host comes off the count only at 10 or more 5xx URLs, ceiling stays 50.
- **Outside-name scan (changed 12-19):** my scratchpad token files are gone. Use `scripts/roster_name_check.py --against REF PATH` (REF is an older main commit that lacks the file) on every new omnibus and log, exit 0 with no output is clean, "not checked" means no hash file. It misses a bare last name or a first name with no context word, so read by eye too. Keep no list copy. Extra terms (client name) are xian's to give via Exec.
- **Erase-plan line cites (OWED key erase-plan-line-refs):** blocker: Lead's landing note for 2159. When docs cite the owner inventory module, cite names (PLAN, EXPORT, JSON_NOT_YET_READ, ACTOR_COLUMNS), not line numbers.

## State at 12-28
- Mail 0 unacknowledged at 19:12 re-check, main CI 14 of 14 green, no calendar row due today.
- Host restart (Pard): resume `dev/2026/12/28/2026-12-28-0412-docs-code-log.md`.
