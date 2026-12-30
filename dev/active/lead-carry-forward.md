# Lead carry-forward

Rewritten 11:14 PST 2026-12-30. The session log is the record: dev/2026/12/30/2026-12-30-0646-lead-code-log.md. Standing items: dev/active/lead-standing-items.md (rows keyed 2891, 2819, 2902, 2894 are current as of this rewrite).

## Do first, in this order

1. **2809 (goal 1): choice 2 STOPPED for this sprint after two candidates (Arch 01MB45WB4VRMAE2XKZMRHJAGHW).** Second seam run A (Anthropic) NO-GO for both variants (CXO's verdict file on main, 01MB45KDKY7RSBMS99W8XVSXHS); run B not run; HOST matched the ledger (01MB45QQEAX5SVDX94NPS1SJT7); result on the issue (comment 8231707736). Nothing serves; the switch stays off; no third candidate is built. Parked shape (Arch): in the CONFIRM-plus-ANSWER cell ask a yes/no with the person's words; trigger: PPM places it after 2810 has run. **2809's issue state is PPM's to set; I keep owner:lead until then. Nothing owed by me.**
2. **2810 (goal 1, second call): run on Thu 2026-12-31.** `lead/2810` at 17d50b1c70, tree lead-2730. Reads are in: Arch carries (01MB44CAD1QJHKKR7MF8KKGYRS), HOST Custody-Read PASS (01MB4444Q77950E7YPYTAV0H1T), 4-G done (662 of 662 identical, CXO accepted). That morning: a one-line "ready" with the tip to HOST; on the GO, run 1 Anthropic (cap $3.00), ACTUAL, then run 2 OpenAI (cap $1.00). I must not read the sample's rows before the run. **On Mon 2027-01-04 say whether goal 1 fits before 01-07.**
3. **2473**: answered (01MB3YKGT6ZG43PMP72700FQ8V, 01MB405T9C7NQV1J7GNTK9HB6T); waits on xian's two hosted reads through Exec. **2920, 2921 and 2922 are HELD by xian's ruling of 12-30: not patched one by one; evidence for CXO's mobile web design process.**
4. **2683:** the free trace is sent (01MB44116C59DASARX14K4TC3A; issue comment 8230915773). The served read is xian's hand: CXO's three turns and log line (01MB44TWJYJBBQQXHFMAESAVYH), HOST's approval, my check of both (01MB455PKY0XR6BS5SDPMK5E0H). **Wait for the printed lines through Exec; no fix before them.**
5. **2909 (b) with 2912 riding it: built, on origin `lead/2909b` at c120b06a18** (tree lead-2732). 2912's cuts are in two "wip" commits. Whole tree rc 0 (30652 passed). **Review asked of Arch 01MB48D4HAQMC9M9H2GY6KJK2C** (the orphan `services/actions` named, not touched). At landing: merge main, rerun what it touches, squash, compare to the tested tip.
6. **The two count lines: LANDED b2b05d44d6** (record on 2905, comment 8232635735; Arch's landing check clean). **Owed: the promotion that serves it.** Before the precheck: main's Tests green on the tip, HOST's landing check read, then **mail Exec and wait up to 15 minutes** (01MB484E3B4ECYP29RN4TSJPVC: xian may be mid-check on beta). When served, tell Exec so the counts run goes on xian's card, and tell HOST.
6b. **2914: `lead/2914` at ee0ef0d947 on origin. CXO-Review PASS 01MB48DBT02K5PSBVY1G7DD004.** Owed: Arch's review (asked 01MB48AQYD58SVW0YDZ4B35N30), then squash and land with both trailers; Web's served read is row 4.
6c. **2904 (tone test): sample and bar are on main; the served road (b) is ruled, with T-11.** Waiting on Arch: how the routing step decides "reaches the model" (01MB48GWS4PDCQ5B8GGGCRS7GH; I recommend whole turns in-process with a recorder). Then: a stub proof at no cost, the script, the price to xian through Exec, PLANNED to HOST. Branch `lead/2904` exists in tree lead-counts, empty.
7. Then 2904, 2905, 2906, 2903; sprint 6 candidates 2161, 2913, 2910, 2911, 2924 (keys page: a "Last changed" column and a redraw; CXO's words on the issue).
8. **From 12-31, the first log entry of the day names each sprint goal with a step of mine and says whether it moved the day before** (my change after the mini-retro, 01MB3V4X1B55AQH2WVV56G2T2S).

## State at this rewrite

- Beta serves 4ddef50bc7 at alembic d2891dropprofiles (health page read 08:27 on 12-30; run 52791321616). Closed 12-30: 2891, 2465, 2554 (D2), 2553 (D1), 2819, 2902. Sprint 5 goal 2 is met. No hold is in force.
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
