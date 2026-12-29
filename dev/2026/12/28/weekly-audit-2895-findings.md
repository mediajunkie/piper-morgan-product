# Weekly docs audit 2895, findings

Walked 2026-12-28 in the 19:12 fire by Docs. Every figure below comes from a command run in that fire, named in the line.

## Findings that need an owner

1. **The beta guides are pinned to 0.9.0.0.** `docs/BETA_TESTING_GUIDE.md` says "Version: 0.9.0.0", and `docs/BETA_QUICKSTART.md` says "(0.9.0.0)" and links the 0.9.0.0 release notes. Latest is v0.9.0.1 (12-25). Their last commits are 11-15 and 11-17. Owner: PPM (it rewrote the quickstart 08-31).
2. **`docs/README.md` lists Notion and Slack as current capabilities.** The root README, rewritten 12-11 with a claim-check, names only GitHub and the calendar. `docs/BETA_KNOWN_ISSUES.md` says the Slack settings page and socket-mode path "are not beta features". I did not verify Notion's state in the product. Owner: CXO for the words, PPM for the facts.
3. **`roadmap.md` is 19 days old** (last commit 2026-12-09, `git log -1`). The audit threshold is 14 days. Report to PPM, who owns sprint content.
4. **`BRIEFING-CURRENT-STATE.md` "Position (Inchworm)" block** says "Milestone detail as of the 09-28 snapshot". Its last_verified is 2026-12-01. Owner: PPM or Lead.
5. **CITATIONS.md** was last reviewed 2026-11-02 (CIO). ADR-080 to ADR-086 landed after it, and none were checked for attribution. The file's own header says new architecture needs a research pass, not a mechanical one. Owner: CIO.
6. **ADR-067 and ADR-068 have no files.** `adrs/` runs 000 to 086 with 85 files, and only 067 and 068 are absent. `git log --all` over both name patterns returns nothing, so they were never committed. Three other docs cite them. Owner: Arch to say whether the numbers were skipped on purpose.
7. **Stamp clustering.** 12 docs carry `last_verified` 2026-10-31 and 6 carry 2026-11-02 (`grep | uniq -c` over briefing and agent-protocols). 22 stamps moved with no body change, 8 docs were edited after their stamp. Several are other seats' briefings, so they go to their owners and not to me.

## Counts

| Check | Result | Command |
|---|---|---|
| Doc staleness | 36 of 38 operating docs stale at start, 34 after I re-verified my two | `check-staleness.py` |
| Drift | 8 edited-unbumped, 22 bare-bump | `check-last-verified-drift.py` |
| Broken `.md` links in docs/ | 9 broken in the links of 2,689 files. 0 in ADRs, 0 in patterns, 0 in briefings. The 9 are in drafts, a retired doc, an old omnibus and a README for pending review | link scan over `docs/**/*.md` |
| ADR links | 0 broken | the audit's own one-liner |
| Methodology references | 63 files, all named in INDEX.md. 2 unresolved "link" literals in methodology-21, which is placeholder text | scan of methodology-core |
| Omnibus coverage | 12-21 to 12-27, 7 of 7 present, 11 logs each day. No gap above 2 days in 2026 (360 files) | `ls`, gap computation |
| Stranded session logs in dev/active | 0 | `ls dev/active/20*-log.md` |
| Backup files tracked | 0 | `git ls-files` grep |
| Patterns | 77 files (001 to 076 plus the 000 template), 77 numbers named in the README, README says 76 plus a template. All five category headings present | file list against README |
| Duplicate file names under docs/ | 4 real ones: universal-list-architecture-guide.md, troubleshooting.md, from-protocol-to-infrastructure.md (the last is a draft and its published copy), INDEX.md three times | `git ls-files` basename count |
| TODO or FIXME | 230 matching lines in services, web and cli. 29 files in services/intent_service hold most | `grep -r` |
| Open issues | 576. 2 have no milestone: this audit issue and the recurring role health check. 89 not updated since 2026-11-28 (8 Dot Releases, 15 Enterprise, 40 Fast Follow, 10 Icebox, 16 Ongoing) | `gh issue list` |
| Pattern files touched this week | 014, 046, 076 and the README | `git log --since` |
| Patterns and methodology captured in the week's logs | Pattern-076 (Emerging, filed 12-24), methodology-61 and 62 (Emerging), methodology-43 instances 8 to 12. All filed by CIO. Read from the 12-21 to 12-27 omnibus files and `git log -- methodology-core`, not from the 77 seat logs | grep over omnibus files |

## What I changed

- `BRIEFING-ESSENTIAL-DOCS.md`: audit filing time corrected from run history (08:15, 08:16, 14:57, 16:35 PST, cron 08:07 PST), and re-verified.
- `ROLE-PORTFOLIO-DOCS.md`: section 2 rewritten from measurements.
- `BRIEFING-CURRENT-STATE.md`: my "Engineering focus" line refreshed from the 12-27 omnibus. The size check passed (9,448 of 12,000 bytes).

## Not done

- The seven subagent audits were run by me as scripts, not by subagents. The checklist allows either. A script is a narrower read than a subagent's, so the stale-content audit is the doc-currency numbers above and nothing wider.
- I did not re-run product claims in either README.
- `config/PIPER.user.md` does not exist, so the sprint-goals box is N/A.
