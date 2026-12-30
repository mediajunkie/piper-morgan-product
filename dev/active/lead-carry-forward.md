# Lead carry-forward

Rewritten 11:14 PST 2026-12-30. The session log is the record: dev/2026/12/30/2026-12-30-0646-lead-code-log.md. Standing items: dev/active/lead-standing-items.md (rows keyed 2891, 2819, 2902, 2894 are current as of this rewrite).

## Do first, in this order

1. **2809 (goal 1): choice 2 STOPPED for this sprint after two candidates (Arch 01MB45WB4VRMAE2XKZMRHJAGHW).** Second seam run A (Anthropic) NO-GO for both variants (CXO's verdict file on main, 01MB45KDKY7RSBMS99W8XVSXHS); run B not run; HOST matched the ledger (01MB45QQEAX5SVDX94NPS1SJT7); result on the issue (comment 8231707736). Nothing serves; the switch stays off; no third candidate is built. Parked shape (Arch): in the CONFIRM-plus-ANSWER cell ask a yes/no with the person's words; trigger: PPM places it after 2810 has run. **2809's issue state is PPM's to set; I keep owner:lead until then. Nothing owed by me.**
2. **2810 (goal 1, second call): run on Thu 2026-12-31.** `lead/2810` at 17d50b1c70, tree lead-2730. Reads are in: Arch carries (01MB44CAD1QJHKKR7MF8KKGYRS), HOST Custody-Read PASS (01MB4444Q77950E7YPYTAV0H1T), 4-G done (662 of 662 identical, CXO accepted). That morning: a one-line "ready" with the tip to HOST; on the GO, run 1 Anthropic (cap $3.00), ACTUAL, then run 2 OpenAI (cap $1.00). I must not read the sample's rows before the run. **On Mon 2027-01-04 say whether goal 1 fits before 01-07.**
3. **2473**: answered (01MB3YKGT6ZG43PMP72700FQ8V, 01MB405T9C7NQV1J7GNTK9HB6T); waits on xian's two hosted reads through Exec. **2920, 2921 and 2922 are HELD by xian's ruling of 12-30: not patched one by one; evidence for CXO's mobile web design process.**
4. **2683:** the free trace is sent (01MB44116C59DASARX14K4TC3A; issue comment 8230915773). The served read is xian's hand: CXO's three turns and log line (01MB44TWJYJBBQQXHFMAESAVYH), HOST's approval, my check of both (01MB455PKY0XR6BS5SDPMK5E0H). **Wait for the printed lines through Exec; no fix before them.**
5. **2909 (b) with 2912 riding it: built, on origin `lead/2909b` at c120b06a18** (tree lead-2732). 2912's cuts are in two "wip" commits. **Owed before review mail:** the whole tree on the tip, the two enforcement suites whole, the delete-module sweep written up (each of the 17 removed functions, the two routes, the 58 CSS rules), a note to Arch that `services/actions` (the action registry) now has no caller and is NOT ruled, then Arch's review (and CXO for nothing new: no new words). Squash at landing.
6. **The two count lines: BUILT, local branch `lead/count-lines-1735` at f1ff517ec5 (tree lead-counts), not pushed.** Text as Arch (01MB3QK8PYM88PDEE0FRHNV7Y8) and HOST (01MB3QXA49DNAGB0DRQ64Z1TB3) passed; trailers are in the commit; the file's run reads 47 passed; a mutant fails. **Owed before landing:** `tests/unit/scripts`, `test_account_spend_split_2651.py` and both enforcement suites on the tip (held while the whole tree runs), then land (HOST: after the migration is served, which it was on 12-30) and tell HOST and Exec it is on main so Exec can ask xian for the run.
6b. **2914: BUILT, local branch `lead/2914` at 1c09ce76d1 (tree lead-2914), not pushed.** Row 1's trace is on the issue (comment 8231739506): pasted chat text is kept only as that chat's turn. CXO's words in both empty states from one template variable, the reading note under the header's upload button, a render test with the two code limits pinned (12 passed with the old empty-state file; a mutant fails). One changed assertion (2818's "upload documents" pin). **Owed:** templates and enforcement neighbours, the frontend unit suite, push, then CXO-Review (words; confirm the note's place: under the page header's button, not in the dialog) and Arch's review; note for CXO that `docs/internal/design/specs/empty-state-voice-guide-v1.md` still shows the old line.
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
