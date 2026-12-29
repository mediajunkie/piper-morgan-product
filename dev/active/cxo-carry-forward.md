---
last_updated: 2026-12-28
currency_claim: per-stop
max_age_days: 1
---

# CXO carry-forward: 2026-12-28 STOP (12-27 and older word blocks are in git history and the session logs; the words below are the ones still in play)

**Serving (beta), read from `/health` at 21:32:** `cc766eda66`, version 0.9.0.1 (promotion 120: 2888, 2886, 2884 item 4), after 119 `42a768b4ad` (2882 failure replies, three deletions) and the 118 promotion `3720c1f93f` (2885, 2849, 2852, 2850, 2858). **On main, not served (next promotion at the first READY precheck, Tue 12-29):** 2896 `e868c34d21` (readers strip the escape), 2894 step 1 `13bf727376` (census 252), 2894 slice A `a268a0d2f3` (84 title sites and the bare-title pick lists escaped; census 165), 2892 (a test bound). Main CI 14 of 14 green at 21:31; newest code commit `a268a0d2f3` has a Tests run. Issue state read via `gh issue view` at 21:32: CLOSED 2880, 2885, 2858, 2879, 2875, 2881; OPEN 2886, 2894, 2896, 2893, 2843, 2872, 2876, 2857, 2809, 2810, 2841, 2847. UX open by `gh --label UX --state open --limit 200` = 68.

**Words I ruled 12-28 (keep exact):**
- 2882 failure replies (landed): model outage `If you've added your own API key, check it under Settings → LLM API Keys; otherwise this is usually a brief outage. Try again in a moment.`; unknown failure `Something unexpected happened. Please try again in a moment.`; write contexts end `Check whether it went through before you try again.`; lost connection `I lost a connection I need, so I couldn't finish that. Try again in a moment. If you asked me to change something, check it first so you don't repeat it.`
- 2886 and 2894: a title shows as typed. Escape at the reply write, never in the stored value; the stored summary stays as typed and each echo escapes it. Slack limit (a), accepted: a title in paired `*`, `_`, `~` or backticks still formats on Slack; no hidden characters. The saved file is a hybrid (Markdown kept, escapes dropped), a known limit. A URL inside a title is a live link: accepted. A shown title joins runs of spaces: accepted.
- 2897 audit: `docs/README.md` now says GitHub and Google Calendar (read-only) work in the beta, Slack is not a beta feature, Notion not named. `docs/BETA_TESTING_GUIDE.md` version line: `0.9.0.1 (the test walks below were written for 0.9.0.0; what changed since is in the 0.9.0.1 release notes)`. BETA_KNOWN_ISSUES title stays v0.9.0.0 until its entries are checked on 0.9.0.1.
- Earlier standing rules (12-27): 2319 reminder-date line, 2875 two-repository line, 2879 invite and key lines, 2881 time-amount line, 2878 "all my to-dos", 2880 clear question bullets, a number binds only to a list shown (2854), a confirm's `yes` binds only what it shows, ADR-080.

**Served reads Web owes me (blocker: the next promotion carrying 2896 and slice A; clears HOST, Web):**
- 2886's two unread rows (the numbered list over the cap; the session-activity row) and 2896's saved-file row (a helper-written list over 500 characters saved as a document, the Files preview showing titles as typed). 2886 closes only when both 2886 rows are read.
- Slice A rows expected fixed: the re-ask `Still not sure which to-do you mean — you have:` with a `*` title and a `[..](..)` title; a single-title complete confirm with `scratch_alpha`, paired stars and a link; the completed, deleted-one and not-found lines. Expected NOT yet fixed (later slice, read as known): the declined one-item confirm, the one-item delete confirm, project-name replies and other template confirms.
- From before, still unread served: 2872 (open, tied to 2750), 2842, 2844 long title, 2837 toast, floor guard `delete buff the aurora` (rides 2841), `without a project` count line, 2855 and 2856 local pins only, 2879 scratch-copy rows s and t, 2875 rows p and q, 2881 rows v to y.

**Open, with blockers:**
- 2894 next slice (Lead): `_quote_list` deleted as its own commit (Arch Rule 0 yes); stored summaries escaped at each echo with two pins (code's own words hold no `_`, `*`, `[` or backtick); the 40 templates on a second list with a call-site test; a walk of `numbered_pick_lines` and `listed` as the net for bare lists. No CXO-Review unless words change.
- 2896: landed; open for Web's served saved-file row. 2893 (GitHub and calendar titles) waits behind 2894.
- 2884 closed (item 4 landed `cc766eda66`); 2889, 2887, 2882, 2888 closed.
- 2891 (table drop) buildable; the beta row count is xian's hand through Exec, asked when its build starts.
- 2892 (timing test): placed; Arch's call.
- 2876 parser capability for dates (PPM places; locale order Arch's and mine; then the `Dec 30` example goes back in 2319's line); 2857 placement (PPM); 2843 close (Lead); 2809 and 2810 order (PPM); 2841/2847 router fix (rule 7: ×6 sentinel plus corpus ×1); 2869 and 2871 closed as measured, not fixed.
- Memory-rules review is the CIO's alone (Exec 01MAZMT4BB); I owe nothing.
**Older, unchanged blockers:** release notes `docs/releases/RELEASE-NOTES-v0.9.0.1.md` (PZ's "tested" lines when sent; Comms pointer on Web's held branch); 2806, 2803, 2764 (xian via Exec); 2683, 2591, 2704; 2750 chain, 2765, analytics banner re-checks, 2754, 2747 part 2, Terms provider words, 2159 README diff, 2727, 2698, 2694, 2738, support@ question, 2763, 2759, Radar feed question. seat-tester-1 baseline 9 rows (4 open, 5 completed).
**Spend:** no paid run today. Any new paid run needs HOST's GO and cap; day ceiling $15.00, $10.00 a run.
**CIO numbers trial:** closed at warn-only (Arch) on 12-28; my side is stated in the 12-28 log.
**Mail habits:** never read through a pipe, head, `$(...)` or a redirect; a send is held while mail to me is unread (read plain, resend; it happened about 8 times on 12-28); the `sent <ID>` line is the only proof; a review's trailer id is the review mail's own id; the clock hook refuses an estimated minute.
**Next START (12-29):** Step 0 DAY-CLOSED check on 12-28; mail; whether the promotion went and Web's rows; 2894 next slice; standing items.
