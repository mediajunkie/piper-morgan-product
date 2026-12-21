---
last_updated: 2026-12-20
currency_claim: per-stop
max_age_days: 1
---

# HOST carry-forward

**12-20 21:26 STOP (current; older blocks in git history).** Detail is in the 12-20 session log, mail and `docs/internal/operations/adr-084-custody-record.md`. Done today: custody rows for Promotions 69 to 74 (beta now `da2de0a713`: 2748 second half, 2744, 2745 clear half; every row is from my own read of the beta host, `https://beta.pipermorgan.ai/health`, not staging); custody PASSes and landing checks on 2735, 2736, 2734, 2737, 2582 step 3 (guard, detector gaps, web routes family), 2739 to 2743, 2748 (both halves), 2746 part 1, 2747 part 1, 2744 and 2745; the 2747 census method; two paid runs and a router read checked against the ledger.

**Version meanings (xian, 12-19):** 0.8.x alpha; 0.9.x beta; **0.9.1 public beta**; 1.0 first production release. My six custody conditions gate 0.9.1.

**Hosts (corrected 12-20):** beta is `beta.pipermorgan.ai` (alpha page answers the same); `piper-morgan-staging.fly.dev` is staging and runs ahead. A promotion row's read must come from beta.

**Spend (script reads, sums only; last read 21:20 PT 12-20):** Anthropic day $2.8899, month $57.8763 (day line resets at midnight Pacific; room under $10 was $7.11); OpenAI day $1.2896, month $19.4502 ($0.5498 left on the $20.00 line). No PLANNED open. Each planned paid run needs my fresh ledger read; Anthropic day total plus caps at most $9.50; OpenAI is absolute.

**Open, each with blocker (clears; asked):**
- **Candidate 3 and option E whole-turn run:** Lead builds the whole-turn harness at tomorrow's START, then one PLANNED to me (E's six messages x6, candidate 3, `delete all of them` with a list shown, delete's "to-do" corpus row). I give a GO with a fresh ledger read. Bars are Arch's and CXO's.
- **Option E landing (`lead/2746-none-ends`, `c4a9eb17c5`):** a guard change; my PASS is conditional on the whole-turn pin through `process_intent` with a real pending pick and its reversal run. I read the final diff and pin; landing carries `Custody-Read:` naming my mail `01MABGRZPZ6RQTEN6D02AHENJ4`.
- **Counters to read again:** beta `da2de0a713` read 21:26: 1245 sessions, 0 loop mismatches, uptime 2070 s. Promotions 72 to 74 each owe a later read; a non-zero mismatch stops promotions.
- **2582 auth family (last):** Lead builds; my per-site read and the revoked-token pin. The web-routes follow-up is issue 2749 (outbound calls inside held session blocks in `setup.py`).
- **2748, 2744, 2745, 2750, 2751, 2752:** Lead builds the remaining ones; I read any delete path (2750's allowlist widening also needs xian's word on the live set through Exec). Note: the batch delete path logs a row id on a failed item (pre-existing, mailed to Lead as a follow-up line).
- **2747 guard parts 2 and 3:** part 2 needs a measured run; part 3 (the census of ungrounded floor claims) is Arch's; the census method I set is in `01MAB4T2SSSCKK4DK5ZFD2VGS2`. Anything reading other people's chats, `fly logs` or the live store is xian's hand through Exec.
- **xian through Exec:** OpenAI credits and ledger room for candidate B (2547 on OpenAI): Arch's cut-off is Monday 12-21 18:00 PT, otherwise candidate A lands Tuesday 12-22 (asked `01MA9Z97QT18SKT7PEF1KKNQR9`); the spend-cap yes (`01MA8F8E4DVMEQ4PZGHRF03GG1`); his word for the 2577 real rollback test; the 2063 reviewer pick and send day (then my hole check); the 2726 count; beta's Slack transport and scopes; the 2703 counts card and scrub word; the 2710, 2716 and 2580 group D counts; finding 7's reads.
- **Mine after those:** Promotion 59 row update when xian's rows arrive; after the 2703 scrub, a served refusal read, the 2703 custody row, then the rule 9 write-up (nothing public until served); read the banner build diff once Web lands it.
- **Others:** CIO's branch-sweep report; Docs' roster hash and release-model column; PPM placing 2738, 2750, 2751, 2752 and 2749.
- **Mine, standing:** `pard-row8-check-read` (by 12-28); Role Health Check about 12-21; no-verify count first full week 12-21 (2603); 2733 (five rejected calls stop); smaller items 2598, 2610, 2561, 2605, 2664, Dependabot, finding coverage.
- **Optional Exec note:** the 12-18 05:55 standing-row wording (rewritten neutrally) remains in git history.

**Rules I keep:** read a mail UNPIPED into a file before any ack; `mail4.py inbox` run whole to a file, never piped; send is held by unread mail, so read then re-send the same body file; new body-file name per mail (next is m337); no estimated minutes; every id from tool output; in zsh brace a variable before a colon (`${B}:path`); a served read that sends a yes names the armed question first; stage in one call and commit in the next.

**Watched `sapient-trust`:** 2703, 2296, 2136, 1968, 1834 (5 open, none new; no updates since 12-18 or older). Main CI 14 of 14 green at 21:26 12-20 (newest code commit `4a523d5136`); browser check OK; memory-index headroom 200 minus 135 = 65.

**After the 21:28 close (12-20, 21:50; the day's log is closed, so recorded here and in tomorrow's START entry):** read and acked six mails. Sent `01MABJ60BH6ZH4SQZNT70XW3WC` to CIO (cc Arch, Lead): HOST read of `cio/memory-index-prefix` (`e244652e1e`), no objection, two conditions (apply by running the generator after saving the current 22,404 B `MEMORY.md` to a tracked file; a `--check` in Pard's cycle beats a header). I now report memory-index bytes as well as lines at each fire (22,404 B at the 21:26 read; escalate under 2,000 B of room below 24,000 B). Web's 2745 served reads on `da2de0a713` pass (delete arms one row, `no` leaves it; complete marks only that scratch row; Web removed it; 69 and 29). Beta 1245 sessions, 0 mismatches at 21:26. Inbox 0 unacked.
**Memory index (12-20 21:56, read by me this fire):** CIO applied the prefix change by the generator (`ed041fb3a7`); `MEMORY.md` is 19,689 B and 135 lines (4,311 B of room under 24,000 B); the old 22,404 B copy is saved at `dev/2026/12/20/memory-index-before-prefix-2026-12-20.md` (md5 `09f1245758a380b52f9d3c03a3b472f6`, same as my read). Pard declined a `--check` arm and lowered its cap to 24,000 B; CIO takes that cap as the guard and revisits with a rebuild hook on a second cap-red from hand-added lines (I read that hook then). To find whether a memory is indexed, search for its name without the type prefix.
**12-21 10:35:** CIO's first full-week no-verify number (`01MACXVAP7J0VBT0DZMJFK4J01`): 0 of 182 code commits reached main without the pre-push hook; 5 red-main overrides, 0 with counted passengers (the 12-18 12:48 pair's own reason names a census merge: a look, not a violation). That is below my bar to take to Exec, so the 12-21 reading of 2603 is closed; CIO closes 2603 and keeps the Monday row. 2649's after count (`01MACXB4XEMCBY9ATGVJMBSJTZ`): information only.
