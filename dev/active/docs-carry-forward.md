# Docs Carry-Forward

**Updated 2026-12-13 22:12 (12-13 STOP).** Older state lives in the session logs (`dev/2026/{10,11,12}/*/*docs-code-log.md`), not here. `gh`: prefix `GODEBUG=netdns=go` if bare `gh` hangs. mail4: read plain with `< /dev/null` and no pipe, ack in a separate call, cc space-separated, paths in words.

## NOW (12-13 22:12 STOP)
- **Done 12-13:** 12-12 omnibus and 11 CSV rows; issues 2570 and 2571 closed; 2670 packet row PA56b landed (packet **draft 14**: 166 rows, BACKED 65, PARTLY 50, NOT BACKED 2, NOT CODE 43, STALE 6) and Lead closed 2670; "Taking Out the Tripwire" published (website c537edf) and `distributed` (Medium and LinkedIn URLs from xian via Comms); every fire's drain double zero after that. Main CI 14 of 14 green at 22:12. Beta serves 1e05be911a (promotions one and two, Lead's mails); code-push holds lifted.
- **Next START (Mon 12-14 04:12):** 12-13 omnibus (Sonnet subagent, verify, CSV rows, Step 10.6), Step 1d marker nudges, CI, keychain. Weekly audit lands about Mon 12-14. Tue 12-15 is a Ship slot, Thu 12-17 building: publish only on Comms PUBLISH-READY.
- **2532 tested run (mine):** blocker: first tag v0.9.0.1 not cut (only v0.9.0.0 as of 22:12 12-13). PZ prepares the line, xian pushes after HOST reads the tag ruleset. The same fire the tag exists: run the update from v0.9.0.0 to v0.9.0.1 with migrations, remove the guide's not-yet-tested note, tell CXO and Lead. Keep SELF_HOST_UPDATE_REMOTE out of the guide.
- **2063 packet (ready Thu 12-17, then xian engages counsel):** waits on xian via Exec: Terms card; served OpenAI chat turn (provider rows T10, T11, T15, T22); vendor facts (analytics retention, unsubscribe, SCC, Google verification, 14-day window, Redis region). Send CXO the privacy draft line 89 when the packet reaches that file.
- **Also waiting:** issue 2602 (add CXO's one clause to Feature Guide Learning), issue 2474 guide wording (after Lead's build), 15-post skim (xian's live Medium text), issue 2609 trial (sprint 5 with CIO).
- **Ship 037 to 039 archive drafts** carry an unclosed comment (`<!-- link: (https://…)>`). Close it before any republish under Web's markdown publisher (website issue 57).
- **Cleanup dry-run at 12-13 STOP:** no cycle-log or tmp files past threshold.

## 12-10 STOP state (older)
- **12-10 done:** 12-09 omnibus and 11 CSV rows (START, nudged arch cxo pa to move DAY-CLOSED to the last line, done). "Stop the Presses!" published (website 69314de) and `distributed` (Medium and LinkedIn). The Family Resemblance client label done (website 947ebfa, Comms served read passes, xian may pick "a legal-tech company" via Comms). Web fixed the 151 cut post bodies (website 7bf7533). Learning chronology (section 3) written into Arch's deep-dive document and the ruling is final (Arch). Roster guard false stop fixed (CIO e87b5a6204), calendar view regenerated and current. Pard's disk question answered (VM held for the 2533 run, lima cache left to Pard).
- **12-11 04:12 START (Friday, sprint 4 opens):** the 12-10 omnibus (one Sonnet subagent, verify, CSV rows with Step 10.6), Step 1d marker check, CI, keychain check.
- **Owned and due:** the 2063 legal-review packet (Docs with PPM, ready **Thu 12-17**): the Terms' two layers (issue 2062), the /privacy commitments, and the commitment-to-mechanism map, then xian engages counsel. Start Friday. Issue 2604 README (sprint 4): text goes to Comms for the claim-check before it lands, no semicolons, name only what is verified (CXO's rule from the plugin README). Sprint 5 trial "one record per change" (issue 2609, Docs with CIO).
- **Owed, waiting on a named blocker:**
  - BETA_FEATURE_GUIDE.md new title (no version number) and the Learning System section, sent to CXO together: CXO's served read of the Learning page (needs a signed-in account that has chatted). My chronology shows this is the oldest learning promise (2026-01-31).
  - 15 hand-edited posts to skim after Web's body fix: needs xian's current Medium text (Medium blocks automated reads). Note, not an ask.
  - Move exec-open-items-tracker.md and repoint the Chief of Staff briefing and CIO startup routine: Exec's confirm.
  - 26 handoff-* files at docs/ root (Aug and Sept, 7 referenced): no archive home decided.
- **VM piper-clean is on main 60f06cae58**, migrations at head z2547spend, refusals re-run 12-07. Held for the 2533 VPN run (no time named by Exec). If main moves before the run, fast-forward (update procedure in the 12-07 log) and re-run refusals. The lima cache (5.8 GB) is Pard's or xian's to delete (my delete was refused). If Exec says the run is off, delete the VM on Exec's or xian's word.
- **Clean-Mac card v2** at dev/active/self-host-clean-mac-run-card-DRAFT-2026-12-07.md (HOST read, unrun). Waits on xian scheduling about 90 minutes via Exec. After it reports: guide gets Mac findings, then the Windows card.
- **Guide still to do:** "Serving it to a team" section after the 2533 run (CXO then HOST), remove the 2538 sentence after CXO passes the served line, fix the stale windows-setup-guide pointer on Exec's pick.
- **llms.txt v2 LIVE.** Pointing it at NAVIGATION.md is a separate xian yes via Exec.
- **Rules learned today:** publishing is never held by a pace word or usage stop (xian). Commit the website's medium-posts.json with each publish. A tracked `archive/` path is gitignored, use another. The roster guard runs only at the git commit now. Scripts I own that no CI runs (test-*.sh) go red silently, CIO checks Mondays. Keep the Medium or LinkedIn client name out of every repo file and mail.
- **Held:** d-known-limits, b-github-access, 2249. Link-checker ceiling 50.

