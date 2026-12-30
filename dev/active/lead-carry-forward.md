# Lead carry-forward

Rewritten 21:00 PST 2026-12-29. The session log is the record: dev/2026/12/29/2026-12-29-0646-lead-code-log.md. Standing items: dev/active/lead-standing-items.md (rows keyed 2891, 2819, 2902, 2894 are current as of this rewrite).

## Do first, in this order

1. **2809 (goal 1, first call): run 2 MISSED the bar on row 2-B (three commands read as answers, 6 of 6); NO-GO on Anthropic.** ACTUAL 01MB404BDG1GSDQAY8FEDJ6F8F. Run 3 (OpenAI) only on HOST's GO and CXO's word. No rerun and no prompt change. The lever is Arch's ruling. `lead/2809` at b4ddc2175e, tree lead-2732: keep that tree at that tip until run 3 is settled.
2. **2810 (goal 1, second call): built on `lead/2810` at ddc3348655 (tree lead-2730), not served.** Kickoff 01MB405HV42M6CWMGZDH8F59Z7. Next of mine: the run's script, then the PLANNED with a real price once the sample is committed and HOST has read custody. **On Mon 2027-01-04 say whether its run fits before 01-07.**
3. **2473**: answered (01MB3YKGT6ZG43PMP72700FQ8V, 01MB405T9C7NQV1J7GNTK9HB6T); waits on xian's two hosted reads through Exec. **Goal 3's phone defects, mine: 2922 (create-account step bar), 2920 (chat page), 2921 (Personality page).** Each needs a browser at phone width.
4. **2683's free trace**, then **2909 (b) with 2912 riding it** (`lead/2909b` at 657515eed7), then the two count lines (Arch 01MB3QK8PYM88PDEE0FRHNV7Y8, HOST 01MB3QXA49DNAGB0DRQ64Z1TB3), then 2914 (CXO's words are on the issue; confirm 12,000 characters and eight pieces in the code first; trace whether pasted text is kept).
5. Then 2904, 2905, 2906, 2903; sprint 6 candidates 2161, 2913, 2910, 2911.
6. **From 12-31, the first log entry of the day names each sprint goal with a step of mine and says whether it moved the day before** (my change after the mini-retro, 01MB3V4X1B55AQH2WVV56G2T2S).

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
