# Lead carry-forward

Rewritten 21:00 PST 2026-12-29. The session log is the record: dev/2026/12/29/2026-12-29-0646-lead-code-log.md. Standing items: dev/active/lead-standing-items.md (rows keyed 2891, 2819, 2902, 2894 are current as of this rewrite).

## Do first, in this order (rewritten 2026-12-30 in the morning; time corrected at 07:36 PST: I had typed a time, not read it)

1. **Promote 2819, 2902 and 2909 (a)**, all on main since this morning (884fb00f34, 42a539d95d, 99a4d2c05d). Gate: main's Tests green on the tip; Arch's and HOST's landing-check comments on each of the three issues read whole and their URLs logged (trial rule); `scripts/promote_precheck.sh` READY read whole; inbox; dispatch in its own call; tell HOST. No migration in it. Then Web's rows: 2819 (a document ask in chat still answers), 2902 (CXO's list, in the 2902 standing row), 2909 row 7 ("explain more please", nothing clicked, no card). None writes outside Piper.
2. **Goal work first (xian 12-30, PPM's order 01MB3TGT18NMDVEEV19NS683ZW): 2809, then 2810.** Not started. Read the seams doc, write the PLANNED, ask HOST for the custody read and CXO for the bar, price the paid steps for xian through Exec. Standing row key 2809-2810.
3. **2683's free trace** (standing row key 2683-miss). No model call without a price.
4. **2909 (b) with 2912 riding it:** `lead/2909b` on origin at 657515eed7, tests and gates green; owes the 2912 cuts (Arch's Rule 0, standing row key 2912), then the whole tree with the bar set first, Arch's review and HOST's read.
5. **Count lines** for `scripts/beta_counts_names_only.py`: two lines, passed by Arch (01MB3QK8PYM88PDEE0FRHNV7Y8) and HOST (01MB3QXA49DNAGB0DRQ64Z1TB3, the Custody-Read id); the fourth line is dropped. Local test database only.
6. Then 2904, 2905, 2906, 2903; sprint 6 candidates 2161, 2913, 2910, 2911 as planned.

## State at this rewrite

- Beta serves 51c3a64e14 at alembic d2891dropprofiles (health page read 07:09 on 12-30; run 52776811472). 2891 is closed. The hold on runtime changes to main ended with that.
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
