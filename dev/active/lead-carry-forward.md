# Lead carry-forward

Rewritten 18:57 PST 2026-12-30. The session log is the record: dev/2026/12/30/2026-12-30-0646-lead-code-log.md. Standing items: dev/active/lead-standing-items.md.

## Do first, in this order

1. **2810 (goal 1): run Thu 2026-12-31.** `lead/2810` at 17d50b1c70, tree lead-2730 (check it is at that tip and clean first). Reads carry: Arch 01MB44CAD1QJHKKR7MF8KKGYRS, HOST Custody-Read 01MB4444Q77950E7YPYTAV0H1T. HOST matched 2904's cost to the ledger (01MB5088KFGDETAGP3JYDDGVDW), so nothing blocks the ask. Morning: one-line "ready" with the tip to HOST; on GO run 1 Anthropic (`--max-usd 3.00`), ACTUAL with the COST line, ledger match, then run 2 OpenAI (`--max-usd 1.00`). Exec: stop and tell them first if it passes 10 dollars or goes well past 5 in all. Do not read CXO's 70 rows before the run (except d12, d13, u15). **On Mon 2027-01-04 say whether goal 1 fits before 01-07.**
1b. **Late 12-30, newer than the rows below:** 2906 (b6957d57cc) and 2905 reshaped (039846c25b) are LANDED, not served; promote in the morning after asking Exec (standing item key promote-2906-2905). 2925 has both review ids (key 2925-land) and lands only on HOST's "zero". 2904's verdict is NO-GO (warmth stays unused). CXO filed 2927 (two wordings, owner:lead, later). Leftover branch for deletion by xian or Pard: `origin/lead/land-2905`.
2. **2925 (remove `services/actions`):** built on `lead/2925` at e3b972042c, tree lead-2914. xian: "Remove the code, keep the idea on the roadmap" (Exec 01MB4YKB8DZTFFX31M2WA4NWZ3); Arch's hold off with the ADR-057 amendment text (01MB4YX971NPVYQSBRBF30Q269). Review mail drafted at scratch `m1230/rev2925.md` (send with the whole-tree result filled in). Open question in it for Arch and HOST: a stored action row under the removed site key drops out of a person's "what did you change" list. Land only with Arch-Review, HOST's Custody-Read and their word on that reader; HOST's landing check follows.
3. **2904 (tone test): run and scored on Anthropic; verdict is CXO's.** Run 12-30 18:31:52 to 18:35:03 PST, cost 0.3664 of 5.00, ledger matched. T-11 5 of 12; T-1 11 of 15 (13 needed); T-2 misses on follow-up. Scores to CXO 01MB50BY7XYV997KRF60C6WW98; issue comments 8241998149 and 8242383329. Nothing is changed or rerun (rule 7); no OpenAI run asked. Later: squash and land the script with Arch-Review (ask Arch which mail id is the trailer) and Custody-Read 01MB4CTHYEZZA1RP4SEQ644Z60. **2905, 2906, 2903 wait on CXO's verdict.** HOST: the beta counts show no account holds the personality keys or a non-default style, so 2905 and 2909 build with no data step (01MB4YSJRP75408BY3B5W7DG58).
4. **2683: fix ruled yes by Arch (01MB4ZBTTG84N13HA5P0M6AWXM; shape and bar on the issue, comment 8242004989).** Trigger: the turn lands on a hidden project-to-do entry after a router "none"; reuse the 2425 consult whole; on acceptance 2301's render, else today's question byte for byte; writes nothing. Bar: an account with 2+ projects, sentinels x6 each at 5 of 6 or better, zero wrong-project and zero list-everything runs, neighbours unchanged, full corpus x1; HOST prices it first. My answers: 01MB4Z77FA86APZBWQK0TW4Y8M and 01MB50DX82MKVCA3GE688RS8HY (turn 1's line was info level, so the log cannot name its branch). Behind goal work. CXO closes only on a served read of the sentence with no question back.
5. **2473:** answered from source (01MB4Z7GFZ4ZET99RTZ1980372): beta refreshes only with its own client. HOST sent Exec a masked read line for xian's hand. Nothing is deleted before that. 2920, 2921, 2922 stay HELD by xian's ruling.
6. **Thu 12-31, xian's sittings (Exec 01MB4ZC0M4E59NG3GWTTE2WZGJ):** the OpenAI Terms test with Web after his morning call, the 2468 check with PZ, then the test key on three accounts. **Check with Exec before any promotion**, and wait up to 15 minutes.
7. **Promotions with the push gate live (2926, on main at 69d5be332d):** a commit touching `CLAUDE.md`, `VERSION`, `pyproject.toml`, `.gitignore`, `.dockerignore` or `alembic/**` needs `Ruling: <ID>` (xian's words to Exec, ID from Janus). If I raise a code-push hold, send HOST the precheck first; the lifting commit carries `Custody-Read:` from HOST's reply (standing item key: hold-lift-id).
8. **New rule R-2026-12-30-a (CIO 01MB4ZQZEWWAN5P7N57M62KS42):** do not read another agent's saved conversations without xian's explicit permission; do not run fire-cost.py, usage-audit.py, served-model-by-seat.py or seat-denial-scan.py until it is ruled. My own transcripts are still mine to read.
9. **From 12-31, the first log entry of the day names each sprint goal with a step of mine and says whether it moved the day before.**
10. Later: sprint 6 candidates 2161, 2913, 2910, 2911, 2924. 2809 is parked under PPM (choice 2 stopped for the sprint).

## State at this rewrite

- Beta serves 85ba352958 at alembic d2891dropprofiles (health read 14:01 PST 12-30; run 52848400871). Closed 12-30: 2891, 2465, 2554, 2553, 2819, 2902, 2914, 2912. Sprint 5 goal 2 is met. No hold is in force.
- Landing-checks trial (12-30 to 01-05): read Arch's and HOST's landing-check comments whole and log their URLs before each promotion precheck.
- A migration lands only as the commit Tests ran on (recipe 14 point 5). Keep `decisions.log` out of a migration's commit.
- For a deletion: after the cut, grep the tests for the removed code's own lines, and run enforcement and ratchets whole (2925 moved five pins outside the module).
- Counts in commit messages and mail are copied from output after it prints (slip again on 2925's commit message, amended before the push).

## Side trees (all under ~/Development/piper-morgan-worktrees)

- lead-2914: `lead/2925` at e3b972042c, pushed. A whole-tree run was started there on the evening of 12-30 (time in the session log); its output is scratch `m1230/t2925-whole.out`.
- lead-counts: `lead/2904` at 6b685bf1dd, clean. Run outputs in scratch `m1230/run2904-a/` (not committed; the key is open to CXO now).
- lead-2730: `lead/2810`, keep at 17d50b1c70 for Thursday.
- lead-2696: `lead/2809-seam2` (parked). lead-2732: holds the 2909 (b) squash, landed.
- Scratch is /private/tmp/claude-501/s/864106691684/scratchpad (a reboot may clear it; the 2904 pairs and key live only there).
