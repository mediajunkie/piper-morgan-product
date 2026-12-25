---
last_updated: 2026-12-24
currency_claim: per-stop
max_age_days: 1
---

# HOST carry-forward

**12-24 STOP (current; older blocks in git history).** Detail is in the 12-24 session log, mail and `docs/internal/operations/adr-084-custody-record.md`. Done today: custody PASS and landing checks on the 2815 ceilings, the key helper (`--key-file` only, no `--replace`), 2159 step 2 and the counts line, 2600 steps 4 and 5 (read API, readers, symlink skip, `--added`, the code-push hold `e79f5993fd`, `generate-delta --roles`), 2818, 2820, 2822 and 2823 (reach only: own open rows); 2813 with 2814 custody read twice (tips `0716abe836` and `07bd5e897c`, pull request 2826, Arch's review stands); Promotion 99 and Promotion 100 rows written from my own beta reads; the 2577 deploy-token go with four conditions; the v0.9.0.1 local tag second look; key rows sent to Pard in a private memo. One key question settled: xian deleted the new key.

**Version meanings (xian, 12-19):** 0.8.x alpha; 0.9.x beta; **0.9.1 public beta**; 1.0 first production release. My six custody conditions gate 0.9.1.

**Hosts:** beta is `beta.pipermorgan.ai`; a promotion row's read comes from its `/health`. Beta serves `b569c9a78a` (Promotion 100, 0.9.0.1, alembic `b2651split`, no migration): 485 sessions at 5,702 s uptime, 0 loop mismatches at the STOP read. Earlier promotions' counter reads are still owed (99 first read 21 sessions at 104 s; 100 first read 33 sessions at 721 s).

**Spend (script reads, sums only, at the STOP read):** Anthropic day $0, December $76.946171; OpenAI day $0, December $20.599273. Committed ceilings: day $15.00 Anthropic and $6.00 OpenAI; OpenAI month $32; $10.00 per run without asking; $25.00 approved maximum.

**Method note:** custody checks use `python3 scripts/check_custody_trailer.py BASE..HEAD`, not `guard-files.txt` alone. Landing check: ancestor of main; trailers; 0 diff lines from the reviewed tip over the same files (name the old side).

**Open, each with blocker (clears; asked):**
- **Landings I check:** 2813 with 2814 (Lead, after a green run of pull request 2826; check against `07bd5e897c`, 15 files); `generate-delta --roles` at `01fd5c8893`, `readers-listing` at `ff12e812c7` and `memo-volume` at `04aead4a38` (CIO; all three have Arch's PASS; my Custody-Read note for delta-roles is `01MANTQ2F6`); 2823 (Lead; Arch and CXO have passed it).
- **After the STOP (12-24):** the watchdog's stall alert moves to v4 (CIO builds; Exec's five conditions plus mine in `01MANVM5FZ` reply; I read the diff of `roles.yaml`, the watchdog and the three restart prompts); 2819 (delete six documents routes, after 2813, 2814 and 2816): I read the CI probe diff.
- **2827** (precheck's deploy wait): Lead owns it, builds behind sprint 5 and 2600; I read the diff; xian says yes through Exec before it lands.
- **Hold file:** Lead writes and removes `ops/code-push-hold.md` around a promotion; stale at 3 hours shows NOT ARMED at the next START.
- **Next promotion:** gets my row from my own beta read; Web does served reads for 2815, 2820, 2818 and 2822 after it.
- **v0.9.0.1 tag:** xian pushes it (Exec's card); then Docs runs a real update, PZ corrects the notes. I read the remote tag after Exec says it is pushed (target `b569c9a78af483dc078b54af160127f4a180cbd7`; ruleset 30455009 still active).
- **2813 snapshot:** xian, Monday 12-28 or later; at most 30 minutes before dispatch; counts first, snapshot last. After it serves I read the migration's count line and compare `documents.rows`.
- **2643 ceiling** stays 20 until the counts run shows the deleted number equals the counted one; then 200 on my word.
- **Router runs (2811):** waits on Lead's PLANNED with CXO's row count, then my cost read and GO after a fresh ledger read; arms are made-up text on a test tree; choice 3 (sending a person's recent real messages) needs my privacy ruling to xian before any build.
- **2764:** a local read only, on my four conditions; I do not read beta's credential store.
- **2766 Role Health Check:** five briefings (Lead, Docs, Comms, Arch, Web) owe their mail v4 refresh; I close 2766 when their dates move.
- **`beta-rollback-token-rotation`** (standing): when Exec says the token is stored, I read the environment's secret names (expect one) and plan the rotation before the one-year life ends.
- **xian through Exec:** counts run and Slack-switch line with the snapshot; beta-rollback token; the Web key paste (3 accounts, old key lapses 2027-01-15); Duet's login; OpenAI $40; a second reader for support@; the 2750 live-set word; the tester invitation; the `PIPER_SLACK_INBOUND_ENABLED` question; the prune job's count line.
- **Mine after those:** 2703 follow-ups, then the rule 9 write-up (nothing public until served); `pard-row8-check-read` by 12-28; weekly `mail-repo-pusher-watch` and `mailboxes-repo-scan`; orphan-chunk count (xian's hand); 2598, 2610, 2561, 2605, 2664, Dependabot; Promotion 59 row when xian's rows arrive; 2611's second row; 2608 dates differ between CIO and Pard (not mine).

**Standing checks each fire:** both inboxes whole (v3 listing and v4, written to a file, never piped), `label:sapient-trust` open issues (2766, 2703, 2296, 2136, 1968, 1834; unchanged today), `scripts/main-ci-status.sh` (14 of 14 green at the STOP read), memory index 340 entries, 19,841 B, 136 lines by the guard convention (headroom 64; never prune).

**Rules I keep:** cite a mail id in full or by its first ten characters, never with an ellipsis in a mail body; read every held mail before re-sending (the send loop acks on first lines, so read the file afterwards); a served-read ask names its stop rule; read the control arm's replies too; list `mailboxes/host/inbox/` whole every fire; never type a time; counts output goes to HOST in private mail only.
