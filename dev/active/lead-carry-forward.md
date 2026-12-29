# Lead carry-forward

Rewritten 21:47 PST 2026-12-28. The session log is the record: dev/2026/12/28/2026-12-28-0605-lead-code-log.md. Standing items: dev/active/lead-standing-items.md.

## Do first

1. **Promote** when the window is open (07:00 to 21:00 PT) and `scripts/promote_precheck.sh` reads READY: 2892 (4bca036404, a test only), 2894 step 1 (13bf727376, census only), 2896 (e868c34d21, the reader fixes) and 2894 slice A (a268a0d2f3). No migration in any of them. The Tests run on slice A's landing (52455607223 on 68d9314c18) was still in progress at the 21:46 fire; read it first. Re-read the inbox, dispatch in its own call, tell HOST at dispatch and when served.
2. **Then ask Web for the served rows**, in one sitting:
   - 2896: a helper-written list over 500 characters saved as a document; the Files preview shows each title as typed (CXO reads).
   - 2886's two unread rows: the numbered list over the cap, and the session-activity row. 2886 closes on those.
   - 2894 slice A, with the split CXO and Arch agreed (mail 01MB032ANSQ760A1ERX6YHXR5Q): expected fixed (the re-ask list with a `*` title and a link title; the single-title complete confirm; the completed, deleted-one and not-found lines) and expected NOT fixed yet (the declined confirm, the one-item delete confirm, project-name replies and other templates).
3. **Build 2894's next slice** (all ruled; the row in standing items lists each step): delete `todo_handlers._quote_list` as its own commit; stored summaries escaped whole at each echo with two pins; the 40 templates on a second list with an AST call-site test; a walk of `numbered_pick_lines` and `listed` call sites as the net for bare-title lists, and tell Arch which.
4. Close 2896 after its served row; then 2893 (GitHub and calendar titles) follows 2894.

## State

- Beta serves cc766eda66 (promotion 120: 2888, 2886, 2884 item 4).
- Closed today: 2875, 2881, 2879, 2849, 2852, 2850, 2858, 2885, 2880, 2882, 2889, 2887, 2888, 2884, 2892.
- Filed today: 2888, 2892, 2896 (Lead); 2891 (Arch); 2893, 2894 (PPM).
- **The escape rule, as ruled today:** a person's text is escaped where a reply is written (`markdown_literal`); every reader that does not render Markdown strips it with `plain_text`; a census of writers (`scripts/check_unescaped_quoted_values.py`, frozen at 165) and a census of readers (`tests/unit/services/intent_service/test_plain_readers_2896.py`). The section in `intent-routing-stack.md` says it.
- Habits changed today, after my own misses: the pre-landing run for a change to served words is the whole `tests` tree with the bar (rc 0) set before the run; a count goes in a mail only from the script that measures it; a timing claim is measured before it is written.
- 2872 stays open, tied to 2750. Step 2's spend is closed at 2.963049 of 8.00; no paid call is authorised. 2764 is blocked on xian through Exec.
- Pard's note: this seat compacts at 1M tokens (set in the worktree's local settings at xian's word).

## Side trees (all under ~/Development/piper-morgan-worktrees)

- lead-2696: on lead/land-2894-a, clean, landed.
- lead-2732: on lead/land-2896, clean, landed.
- lead-2730: on lead/land-2885, clean, landed.
- Local branch `lead/2894-widen` is superseded by what landed; nothing on it is needed.
- Scratchpad (may be cleared by a reboot): the rewriter `rewrite2894.py` and the census helpers under the session scratchpad's `m1228` folder. The rewriter is small and can be rewritten from the slice A commit message if lost.
