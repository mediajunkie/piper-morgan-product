# Lead carry-forward

Rewritten 21:00 PST 2026-12-29. The session log is the record: dev/2026/12/29/2026-12-29-0646-lead-code-log.md. Standing items: dev/active/lead-standing-items.md (rows keyed 2891, 2819, 2902, 2894 are current as of this rewrite).

## Do first, in this order

1. **2809's second seam (goal 1): run it on HOST's GO.** `lead/2809-seam2` at 22e20942c7, tree lead-2696; sent 01MB43QQDD0T57C6JSXDDMPDS8. It waits on Arch's review (and his word on B-prime's row) and HOST's read and GO. Run A Anthropic (cap $3.00), ACTUAL to HOST, then run B OpenAI (cap $1.00). Two variants, B and B-prime, scored from the same calls against CXO's bar; nothing changes after a result. The first candidate is closed, NO-GO on both providers.
2. **2810 (goal 1, second call): run on Thu 2026-12-31.** `lead/2810` at 17d50b1c70, tree lead-2730. Before it: HOST's read of the last commit; **my 4-G comparison** (rendered router requests, main against the branch, every corpus row, count stated, output kept). That morning: a one-line "ready" with the tip to HOST; on the GO, run 1 Anthropic (cap $3.00), ACTUAL, then run 2 OpenAI (cap $1.00). I must not read the sample's rows before the run. **On Mon 2027-01-04 say whether goal 1 fits before 01-07.**
3. **2473**: answered (01MB3YKGT6ZG43PMP72700FQ8V, 01MB405T9C7NQV1J7GNTK9HB6T); waits on xian's two hosted reads through Exec. **2920, 2921 and 2922 are HELD by xian's ruling of 12-30: not patched one by one; evidence for CXO's mobile web design process.**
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
