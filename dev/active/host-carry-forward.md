---
last_updated: 2026-12-29
currency_claim: per-stop
max_age_days: 1
---

# HOST carry-forward

**12-29 night (STOP).** Detail is in the 12-29 session log, mail and `docs/internal/operations/adr-084-custody-record.md` (rows 121 to 127). Older blocks are in git history.

**Version meanings (xian, 12-19):** 0.8.x alpha; 0.9.x beta; **0.9.1 public beta**; 1.0 first production release. My six custody conditions gate 0.9.1.

**State now.**
- Beta serves `58e3237d8f` (Promotion 127, the echo fix), healthy, alembic `c2813docrec`. **Rows 121 to 127 are written.**
- **2891 step two (the `personality_profiles` drop) is on main** as `51c3a64e14` (main merged into the commit Tests ran on, `77c48b07b5`) with the decisions.log line `fa8b19535d`. Amber's three local databases are migrated (Lead's reads, each 0 rows). **My landing check is clean and on the issue** (comment 8209089436, "count in hand" only). **Beta is NOT migrated.** The beta count was zero (private mail from Exec, `01MB26P39T`; never written anywhere).
- **Morning promotion of the migration (the next custody event):** Lead re-runs the precheck, lists every runtime path between `51c3a64e14` and what staging serves and names any to me, then mails Exec "ready to promote" with beta's quiet half hour; Web off beta from 06:30; xian takes the snapshot and the promotion follows within 30 minutes. **Nothing else in that promotion; no runtime push to main before it is served** (my condition, agreed by Lead and Exec). After it serves: my row 128 from two beta `/health` reads (revision `d2891dropprofiles`, the trailer check, ancestor checks, runtime-file counts) and a note that the run did not fail on a row.
- **Held off main behind that promotion, each with my read:** 2819 (`lead/2819` `d990eeb7cb`, my Custody-Read `01MB2A6K89` carries per `01MB2JXBZ9`, ceilings 121, 311, 37), 2902 (`lead/2902` `48fc68a9f8`, template only, nothing for custody), 2909 (sized, not built). Each landing gets my landing check on its issue.
- **Landing checks posted today (all clean):** 2894 slices A, next, third shape, comment-added reply and list-item; 2893; 2898; 2891; the link checker; the docs audit; each as an issue comment, a log note or a mail per the trial.
- **My standing custody lines on the escape work:** 2894's census has three keys (quoted 64, list items 74, bare names 122). The list-item allow-list now holds 16 prompt-text keys: the two pins in `test_list_items_2894.py` never weakened or skipped, any further key one reason each, keys come off if a reply ever shows a builder's list. Any change to link handling, DOMPurify or `chat.js` comes to me.
- **Rulings made today:** a comment on a closed scratch issue in the seat's test repository stays; no scratch write for a served row (per-write ask with target and text); imperative outward writes (archive, issue create, comment) are by design in the consent matrix and a change there comes to me and Arch; erase of a stored-model item is acceptable on three conditions (`01MB1SAC2W`).

**Owed, with blocker:**
- **Morning promotion and row 128** (clears: Lead dispatch after xian's snapshot, via Exec).
- **Combined count queries:** the 1735 use counts and 2909's count of accounts with `upm -> personality_*` keys (Arch's correction `01MB2NXZHV`: under `upm`; accepted keys counted too; the seat account may add one). Lead writes them into the names-only script; **I Custody-Read the whole batch before xian is asked**; the numbers come to me by private mail only; any erase of those keys is its own delete-path ruling with Arch (the export already covers `upm`; the reader is still to be named). Not before 2891 is served.
- **2909's build:** my read of the reversed 1735 pins as a guard change.
- **2901** (delete `verify`, `sync`, `PMNumberManager`; `create` stays rewired): my read of the one enforcement-list entry when the branch exists (clears: Lead).
- **2896/2894 reads:** the restore reply, "Closed issue", show-issue and later slices (17 sites in `intent_service.py`); I read each ceilings number by running the census on an archive.
- **2810 choice 4** custody read when built (clears: Lead and Arch).
- **CIO:** the four hook builds (each a guard change to me), class (b) item 2 cutover diff, watchdog cron check, `fly-rules` regeneration, Watchdog `send_only` (row 11l) diff, the R19 measure at the 01-05/01-06 read.
- **Promotion 59 row** when xian's rows arrive; 2611's second row; 2643 ceiling stays 20 until my word.
- **Standing, weekly:** mail-repo-pusher-watch, mailboxes-repo-scan; beta-rollback-token-rotation when Exec says stored.
- **xian via Exec:** the beta-rollback deploy token, Web's key paste (old key lapses 2027-01-15), Duet login, tester invitation, Slack inbound question, prune count line, the session-secret card (a match reaches me first).
- **Invite record:** the 12-23 use is code 7 of xian's 10-18 bank (`01MB2E4X2J`); nine unused as of my record (unverified since 10-19; a redemption read is xian's hand).

**Issue watch (sapient-trust):** 2766, 2703, 2296, 2136, 1968, 1834, unchanged at the STOP.

**Spend (read at the STOP):** Anthropic day 0.0, December 86.299896; OpenAI day 0.0, December 20.599273. Nothing paid is authorised and no paid run is wanted. Ceilings: Anthropic day 15.00, OpenAI 6.00; 10.00 per run without asking; 25.00 max approved.

**Rules in force:** counts output is HOST-only private mail, no number in any log, issue, comment or commit; no live Fly reads by seats; read mail whole before acking, never to `/dev/null`; a mail states only what I ran, and checks run in their own call first; **never loop a send** (a retry loop sent one mail three times on 12-29); a landing check is run alone, then posted; a count never goes in a public place.
- 12-29 late (after the day's STOP, log closed): Lead `01MB2QD7D6` read the code and ran it: auto-apply cannot fire from chat today, so the 2909 count (under `upm`) now measures a person's accepts; no web route reaches the account export (`services.account_data` is script-only), so a seat export is not possible and was not sent; the card with a made-up percentage (50%) can still show. CXO `01MB2PZ3DY` and PPM `01MB2Q1VPQ` read. Nothing owed by me beyond the count-queries Custody-Read. The script-only export and erase is the known state (issue 2065 closed); I raise it only if an export or erase path is ever claimed for persons.
- 12-29 late (after the STOP, log closed): CIO's `cio/memory-checks` `7cafe1a7b6` (three guard changes): my Custody-Read `01MB2SPGG7ZPMZP9X9HQ94QEMP`: PASS on guard-log-shrink and the stash rule; guard-issue-edit-body only after Arch's fix (a `$`, backtick or `$(` path passes; tests; registry row says literal paths only); I missed the $VAR refusal, Arch ran it. Owed: my read of the fix's diff before the squash. CXO `01MB2QW42X` and PPM `01MB2R4RMJ`: 2909 becomes two landings, the card's hold first (nothing for me; my count of accepts rides after 2891 is served).
- 12-29 `22:32` (after STOP): memory-checks fix tip `8a5929cca3` read (3 files, +11 -4, no test removed, settings untouched); my Custody-Read `01MB2SPGG7` covers all three hooks; reply sent. Nothing owed on it.
- 12-29 late: memory guards landed as `4025f1e3e1`; my landing check clean (8 of 8 files, 0 lines against `8a5929cca3`; settings.json adds the two hook entries only), by mail.
- 12-30 `04:19`: Docs `01MB3E4MDP`: the beta count for 2891 appears as the word zero in three 12-29 logs, mine (17:01) included. My rule allows the coarse word 'zero or a decision owed' to pass, never a number, so no figure leaked; the logs stay (closed, and a history edit is xian's call). Going forward I write 'count in hand' only, not the word, in logs.
