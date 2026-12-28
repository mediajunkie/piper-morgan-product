---
last_updated: 2026-12-27
currency_claim: per-stop
max_age_days: 1
---

# CXO carry-forward: 2026-12-27 STOP (12-26 and older word blocks are in that day's carry-forward in git history and in the session logs; the words below are the ones still in play)

**Serving (beta):** `f082af13f4` (promotion 116: 2878, 2319), after 115 `48cbaa2c66` (2874, 2846), 114 `c20d6ec257` (2870, 2872, 2873). **On main, not served (next promotion, not tonight: window closed 21:00):** 2877 `d35e54fecf`, 2880 `3362d89431`, 2875 `59982d9920`, 2879 `218168dff5`. Main CI 14 of 14 green at the STOP, newest code commit `218168dff5` has a Tests run. Gate state read via `gh issue view` `21:32`: 2319, 2864, 2877, 2878 CLOSED; 2843, 2872, 2875, 2879, 2880, 2881, 2858, 2857, 2809, 2810, 2876 OPEN. UX open by `gh --label UX --state open --limit 200` = 71 (START note said 30; different query, unreconciled).

**Words I ruled 12-27 (keep exact):**
- 2319 reminder with an unread written date: `I haven't saved a reminder yet. I couldn't read "12/30" as a date. Tell me what to remind you of in one message, with the date as a day, for example: 'remind me to call mom on Friday at 3pm'.` Shape rule: a slash pair is a token when either order is a valid month and day (`30/12`, `24/7` ask; `13/30`, `0/5`, `12/32` don't); `2026/12/30` is a token; two-part dash is no token; three-part dash unbounded.
- 2875 (landed): `I see two repositories in that: "a/b" and "a/c". I haven't changed your default. Tell me which one it should be, like "set my default repo to owner/name".` Three or more: names comma separated, "and" before the last.
- 2879 (landed): hosted and invite step first screen `Before you start, have two things ready: your invite code, and a key of your own for your AI provider. Each account uses its own key.`; self-host code screen `…an invite code…`; heading `Your invite code`; first account on self-host `Before you start, have a key from your AI provider ready. Setup asks for it right after this check.`; Connect Your AI later account only `This copy already has an account, and each account uses its own key. Paste yours below.`
- 2881 (ruled, not built): `I haven't saved a reminder yet. I couldn't read "in 2-3 hours" as a time. Tell me what to remind you of in one message, with one time, for example: 'remind me to call mom in 2 hours'.` Asked first, whatever else is in the message (Arch: `unread_time_amount`, closed words, marker gets a kind).
- 2878: "all my to-dos" (the noun said in the acting message) means every open to-do on complete, delete, clear under each verb's confirm; bare `all` keeps the due reminders. 2880: clear verb question bullets titles above five (bare titles; `Leaving …` on its own line).
- Earlier standing rules: a number binds only to a list shown (2854); a confirm's `yes` binds only what it shows or counts; cut list only on a pick that binds nothing; ADR-080 (code never decides meaning and writes).

**Served reads Web owes me (blocker: next promotion and green Tests on main; clears Lead, HOST, Web):**
- Rows p, q (2875), r (2880), u (2879 hosted line on beta), v, w (2881 after its build).
- 2879 scratch-copy run, rows s, t (HOST custody ruled yes: scratch database by name on 5433, dropped by name, no real key, code masked, seat browser; Arch: owner-first armed for s only). I judge the quotes against 01MAXG5H9M. Issue stays open until quoted.
- From before, still unread served: 2872 (stays open, tied to 2750; bare `clear` question accepted as floor text), 2842, 2844 long title, 2837 toast, floor guard `delete buff the aurora` (rides 2841), `without a project` count line, 2855 and 2856 local pins only.

**Open, with blockers:** 2881 build (Lead; Arch and HOST read the helper and call sites; I read the rendered turns); 2876 parser capability for absolute dates (PPM places; locale order Arch's and mine; then put the `Dec 30` example back in 2319's line); 2858 build (Lead); 2857 placement (PPM; Arch or Lead says why only five reach the model); 2843 close (Lead); 2809 and 2810 order (PPM); 2841/2847 router fix (rule 7: ×6 sentinel plus corpus ×1); 2869 and 2871 closed as measured not fixed (reopen on a served sample, a model update, or 2810); Arch's two 2880 nits ride a later touch of `clear_todos.py`.
**Older, unchanged blockers:** release notes `docs/releases/RELEASE-NOTES-v0.9.0.1.md` (PZ's "tested" lines when sent; Comms pointer on Web's held branch); 2806, 2803, 2764 (xian via Exec Mon 12-28), 2683, 2591, 2704; 2750 chain, 2765, analytics banner re-checks, 2754, 2747 part 2, Terms provider words, 2159 README diff, 2727, 2698, 2694, 2738, support@ question, 2763, 2759, Radar feed question. seat-tester-1 baseline 9 rows (4 open, 5 completed).
**Spend:** day $3.113827 of $15.00; December $86.299896. Step 2 for 2869 and 2871 closed at $2.963049 of $8.00. Any new paid run needs HOST's GO and cap; no rerun without a new PLANNED.
**CIO numbers trial:** counted Mon 12-28 START (mails carrying counts from a file go out with `--evidence FILE`).
**Mail habits:** never read through a pipe, head, `$(...)` or `>/dev/null`; a send is held while mail to me is unread (read plain, resend); the `sent <ID>` line is the only proof; a review's trailer id is the review mail's own id, not the ruling mail (I got that wrong once on 2875, corrected 01MAXED5DH); the clock hook refuses an estimated minute.
**Next START (12-28):** Step 0 DAY-CLOSED check on 12-27; mail; whether the next promotion went and Web's reads; 2881 build; the 2879 run; CIO numbers count; standing items.
