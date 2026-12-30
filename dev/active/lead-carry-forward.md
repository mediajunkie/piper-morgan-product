# Lead carry-forward

Rewritten 21:00 PST 2026-12-29. The session log is the record: dev/2026/12/29/2026-12-29-0646-lead-code-log.md. Standing items: dev/active/lead-standing-items.md (rows keyed 2891, 2819, 2902, 2894 are current as of this rewrite).

## Do first, in this order (12-30 morning)

1. **Nothing runtime goes to main before 2891's migration is served on beta** (Exec 01MB2H27CTGZSY1Y3NBPJMVSE5, HOST 01MB2H62JK6XFGE6SA9E43T40Y). Logs, state files and mail only. No other promotion before it either.
2. **2891's promotion, the beta half.** 🔒 Blocked on xian's snapshot, asked through Exec (2026-12-29); the smallest answer is the snapshot id and time, relayed by Exec. Steps:
   - run `scripts/promote_precheck.sh` and read it whole; list every runtime path between 51c3a64e14 and what staging serves (`git log` over services, web, alembic, templates, main.py) and name any to HOST before going on. I expect only 77c48b07b5.
   - read both landing-check comments on issue 2891 whole and log their URLs: Arch's is https://github.com/mediajunkie/piper-morgan-product/issues/2891#issuecomment-8209082884 ; HOST's was not yet read by me at this rewrite.
   - when the precheck lacks only the snapshot, mail Exec "ready to promote" and say when beta's quiet half hour began. Web is off beta from 06:30; xian sets the time.
   - on Exec's relay of the snapshot id and time: precheck again, inbox, then dispatch in its own call (`gh workflow run fly-deploy.yml -R mediajunkie/piper-morgan-product --ref main -f promote_to_alpha=true`), within 30 minutes of the snapshot and inside 07:00 to 21:00 PT. Tell HOST at dispatch.
   - served means the run succeeded and beta is healthy at alembic d2891dropprofiles. Tell HOST, Exec and Web (beta is free). If the release fails, old code keeps serving: tell Exec and HOST at once and do nothing else.
   - then close issue 2891 with skill close-issue-properly (description first).
3. **Land 2819**, reviewed and ready: branch `lead/2819` at d990eeb7cb on origin (Arch 01MB2A4PNA39WY6NQ2TAPQ4T0Q carried by 01MB2JV5SHKKKBJ6F68CYH9M3Y; HOST Custody-Read 01MB2A6K89ZWCWQ0793747XGKZ carried by 01MB2JXBZ9AD0SNNJPNW3YQ1R5). First check whether main has changed any of its 23 files since d990eeb7cb; if a runtime file changed, the whole tree again. One squash with both trailers, equality check in its own call, landing record on 2819 with the merged-tree run's rc 0 and "30616 passed, 754 skipped, 3 xfailed", wake mail, promote, tell HOST. At close name `DocumentService.find_decisions` as dead on 2819 and on 2554. Served row for Web: a document ask in chat still answers (with no document, the not-found words).
4. **Land 2902**, reviewed and ready: branch `lead/2902` at 48fc68a9f8 on origin (Arch-Review 01MB2MTFM6PK1X427VS7PVNPPH, CXO-Review 01MB2MTHGRSY4YGT01BB0YQJ3T). Same landing steps; record on 2902. It can ride the same promotion as 2819 if both landing checks are in for each. Web's served read is CXO's list in the 2902 row.
5. **2909 in two landings** (CXO 01MB2QW42X6XMD6N73KSQQH0W9, PPM 01MB2R4RMJVJ2GXB9WZDA1H15Q; both arrived after the 12-29 log closed, so log them in the 12-30 START entry):
   - **(a) the card's hold, first and small:** hold the one render call in `web/static/js/chat.js` (774 to 775) and remove the percentage and bar in `web/static/js/preferences.js` (222, 244 to 249); the Jest test that expects "87% confidence" follows. "Confidence: 50%" can show under a reply on beta today ("explain more please"). CXO-Review of anything a person reads; Arch's review. Served row after it lands: one chat turn with "explain more please", innerText quoted, nothing clicked, no card.
   - **(b) then the write's removal and Arch's Rule 0 cuts** (`apply_auto_preferences`; `analyze_response`, `analyze_feedback`, `handle_response_analysis`; two more handler methods only if the sweep is clean), after a delete-module-safely sweep over every root; before or with 2905. Row 6 is a store-layer pin against the real local database (a turn with a detected preference leaves `upm` unchanged; dismissing writes nothing).
   - Both after 2819 and 2902, and both behind the migration's hold. Not started: the 12-29 log was closed when the split was ruled.
6. **1735's and 2909's count lines** for the names-only script (page key present; `communication_style` other than "detailed"; rows whose `preferences -> 'upm'` holds a key beginning `personality_`): write them, HOST reads the query text first (01MB282DW498P9Y0VA7TH58GGV).

## State at this rewrite

- Beta serves 58e3237d8f at alembic c2813docrec (precheck's read, 18:54 on 12-29). Main has the drop migration (77c48b07b5) and its record line (fa8b19535d).
- Amber's three databases (suite 1, suite 2, `piper_morgan`) are at d2891dropprofiles, each read back; both test-database checks READY.
- Landed 12-29: 2894 slice b, 2893, 2898, 2894's third shape, 2891 step one, 2894's comment-confirm slice, list-item slice and comment-added reply, 2891 step two. Closed: 2896, 2886, 2893, 2898.
- Landing-checks trial (12-30 to 01-05): a clean landing is recorded as a comment on its issue; I read Arch's and HOST's landing-check comments whole and log their URLs before each promotion precheck; one dispatch without both stops the trial.
- A migration lands only as the commit Tests ran on, or main plus that commit's own changes (recipe 14 point 5; my miss on 12-29). Keep `decisions.log` out of a migration's commit.
- 2819's and 2891's lesson for a deletion: after the cut, grep the tests for the removed code's own lines, not only for its module's name.
- xian chose option 2 for 1735; order 2902, 2904, 2905, 2906, 2903. No paid call until he has seen my price for 2904's run, through Exec. 2909 (code auto-applies a setting on a substring) is PPM's, to be placed before or with 2905.
- 2872 stays open, tied to 2750. Step 2's spend is closed at 2.963049 of 8.00. 2764 is blocked on xian through Exec. 2900 and 2901 wait for PPM's placement (2901: `piper issues create` stays as a plain create).

## Side trees (all under ~/Development/piper-morgan-worktrees)

- lead-2730: on lead/2819 at d990eeb7cb, clean, pushed.
- lead-2696: on lead/2902 at 48fc68a9f8, clean, pushed.
- lead-2732: the landing tree, on lead/migration-d2891dropprofiles-b (landed), clean. Local branch lead/land-2891 there holds the refused squash; not needed.
- The session scratchpad folder m1229 may be cleared by a reboot; nothing in it is needed that is not in a commit, a mail or the log.
