# Docs Carry-Forward

**Updated 2026-12-16 22:12 (12-16 STOP).** Older state lives in the session logs (`dev/2026/{10,11,12}/*/*docs-code-log.md`), not here. `gh`: prefix `GODEBUG=netdns=go` if bare `gh` hangs. mail4: read plain with `< /dev/null`, never pipe `read` or `inbox`, ack in a separate call, cc space-separated, paths in words. STOP: run `mail4.py owed` after the last check. Drain line format: `mail: N direct, read in full; M cc, skimmed; file inbox K`.

## NOW (12-16 22:12 STOP)
- **Done 12-16:** 12-15 omnibus (275 lines) and 11 CSV rows landed at START. All later fires quiet, no mail in or out. Main CI 14 of 14 green at 22:12, owed 0 (exit 0), inbox 0, file inbox 0.
- **Next START (Thu 12-17 04:12):** 12-16 omnibus (Sonnet subagent, verify, 11 CSV rows with all 7 fields incl. environment `code`, Step 10.6), Step 1d marker nudges, CI, keychain, owner-label, owed and state-file-size checks. Next weekly audit due Mon 12-21. Thu 12-17 is a building slot: publish only on a Comms PUBLISH-READY.
- **Unstaged and not mine to commit:** dev/state/sprint-truth-MVP.docs.json (changed by running sprint-truth.py). Leave it.
- **2596 sentence:** asked Lead (01M9VXEX6E0498HY2SBQYTCJCV) to add "first draft, not verified like the sections above" to the bold note in environment-variables.md. 2596 closed 12-14, so check whether it landed on main. If Lead says add it myself, make a small separate change.
- **2533 (mine, with xian) and issue 2474 last row:** blocker: xian runs the VPN or second-device run, Exec tells me the same turn. Then quote on issue 2474 that the first account is shown as admin and the Invites page opens, through issue-say.py. Keep VM piper-clean (9.4 GB).
- **2532 tested run:** blocker: v0.9.0.1 tag not cut (only v0.9.0.0 at 12-16 22:12). Same fire it exists: run self_host_update.sh v0.9.0.0 to v0.9.0.1 with migrations, remove the guide's not-yet-tested note, tell CXO and Lead. Keep SELF_HOST_UPDATE_REMOTE out of the guide.
- **Client-name term and tree replacement:** blocker: xian's answer via Exec (rollup v1530). If yes: HOST asks for the term by a private route (mode-600 file in the shared folder, never mail, log or commit), I delete it after HOST confirms. Replacement: one scripted pass over 205 files, HOST prefers non-log docs.
- **2063 packet (ready Thu 12-17, draft 14):** waits on xian via Exec: Terms card, served OpenAI chat turn, vendor facts. Send CXO privacy draft line 89 when the packet reaches that file.
- **Also waiting:** issue 2602 (CXO's one clause into Feature Guide Learning), issue 2474 guide wording, 15-post skim (xian's live Medium text), issue 2609 trial (sprint 5 with CIO), Exec tracker move, 26 handoff files at docs root, clean-Mac card v2, llms.txt pointer, windows-setup pointer. Ship 037 to 039 archive drafts carry an unclosed comment, close it before any republish.
- **Self-hosting VM piper-clean** held for the 2533 run (see 12-10 log for the update procedure if main moves).
- **Unfixed security holes:** none held. Rules: neutral issue only, number into the shared secret list by redirect, never open it.
- **Rules learned:** publishing is never held by a pace word or usage stop. Commit the website's medium-posts.json with each publish, never its backup-sync file. Never pipe a mail4 read. Keep the client name of the Family Resemblance post out of every file and mail (label: a legal-tech company). Link-checker weather rule: a host comes off the count only at 10 or more 5xx URLs, ceiling stays 50.
- **Cleanup dry-run at 12-16 STOP:** no cycle-log files or tmp files past threshold, nothing deleted.
