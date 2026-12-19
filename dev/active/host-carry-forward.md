---
last_updated: 2026-12-18
currency_claim: per-stop
max_age_days: 1
---

# HOST carry-forward

**12-18 21:26 STOP (current; older blocks in git history).** Done today (detail in the 12-18 session log, mail and `docs/internal/operations/adr-084-custody-record.md`): custody rows Promotion 56 to 60 (beta `25ae018d59`, `0c2bbc1d40`, `5a16637c70` and earlier); custody PASSes on 2703, 2426, 2159 steps 3 and the kept-keys lists, 2707, 2710 (patch and served-read plan), 2712, the key-audit narrowing, the red-main override measurement (landed `49b6821029`), the pre-push custody check (landed `ece15a5939`), and 2580 step 3 groups A and F, B, settings and parsers, C and the C follow-on (ceiling commits each checked by me as one line going down: chat module 16585 to 13785, five landings). 2717's fall-through read (built `1abc51b5fa`, not yet landed or served).

**Spend (script reads, sums only; last read 18:26 PT):** Anthropic day $4.8072, month $47.2745; OpenAI day $0.8032, month $15.8924. No PLANNED open. Ordinary rule: Anthropic day total plus a run's caps at most $9.50; OpenAI $4.00 day and $20.00 month absolute; over $10.00 on Anthropic needs an Exec relay mail from today.

**Open, each with blocker (clears; asked):**
- xian through Exec, counts card (private files, unrun): 2703 `project_integrations` counts; the `todo_items`, `conversation_turns`, `insights`, sharing, standup `turns`, feedback, connector, list, personalization, `users.preferences`, `conversation_links`, knowledge and `upm` lines (`01MA50Z739KB1ZEE5X9CKSDKXS`, `01MA54ETT1BQ9FGWJR02TBAABN`, `01MA56M1C42MB5Y3VFKB4WQ6BN`, `01MA582FTG3MN5CBVHD2ZR799G`, `01MA59EXN95VKPKMRAZEN60ZEC`, `01MA5A7X0Y56K7ZXQJ73XZWPNJ`, `01MA5BJFDT8KDGD42XE3CQ8P7N`); 2710 group count (`01MA5AVV9D6XG4Z9S2QKR2H3EH`) and served-read statements (`01MA5KXHYKBZ1Y1D1A7GBGYH5R`); 2716 count (`01MA5NM4FE0HJCJCV394FBFGWG`); the 2580 group D count (Exec `01MA677QAZVY507RGPKEENZ7QD`, "maybe this weekend"). Exec has the "card not complete" note (`01MA58SYWBMWE6CND6BG9DP5CQ`).
- xian through Exec: his word on the 2703 stored-rows scrub (after his counts); answers on the two team-adoption evaluators (`01MA2YR2TMQX6PKG6K6AQQEYA5`, name-free; private list in designinproduct `docs/mail/`).
- Mine after xian's rows: update the Promotion 59 row with the 2710 served outcome, then tell Lead the issue can be written up (rule 9: nothing public until served); after the 2703 scrub, ask for a served refusal read, write the 2703 custody row (backup window up to about five days), then the rule 9 write-up.
- Lead: the group D delete proposals (four families, each to me as a delete path; the named item: each handler's `try` goes with its dead code); the standup draft-composition read before the standup delivery; the 2716 clearing statement only if my count is above 0; any PLANNED spend (my fresh ledger read first).
- Mine when built: Promotion 61 row (2580 moves and 2717, next promotion in tomorrow's window per Lead and Arch; Arch validates when it serves).
- CIO: first branch-sweep report; two small `issue-say-unserved` fixes; the inert branch `lead/2424-list-reads-project`. PPM: place 2716. Spec's v3 pile (3 files) stays until a Spec seat exists.
- 2698 (floor fix): candidate 3 ruled land-with-the-residual-stated by Arch at 05:25 on 12-18 (`decisions.log`); issue still open as of this STOP (read by `gh issue view`); not mine beyond the 12-18 custody PASS already sent.
- Mine, standing: `pard-row8-check-read` (Pard's request or 12-28 at the latest; my view: a guard path alone needs a resolving `Custody-Read:` from host, a HOST-authored change needs `Arch-Review:` plus `Custody-Author: host`); Role Health Check about 12-21; the no-verify count's first full week on 12-21 (2603, now with override units: units above 1 means look, not violation); smaller: 2598 text mentions, 2610 items 2 to 5, 2561 S1, 2605 every-way-in list, 2664 custody read, Dependabot daily line, finding coverage's scheduled run, the 2658 precheck and promotion-mail quoting change, Arch's V4 point on any new delivery channel.
- Exec note not yet sent: an earlier standing-row wording about 2703 (about 05:55, a vague hint) is still in git history; rule 9 slip, already rewritten neutrally.
- Older xian items, not re-verified tonight: 1.0 scope line, client-name term, beta counts run, `v0.9 release tags` ruleset, 2577 changes, JWT first-six check, OpenAI invite and key paste for Web, Comms' tester counts, public-history rewrite yes/no, 2439 disclosure paragraph, 2611 Web allow line, flipping by name any new status op (2694).

**Rules I keep:** read a mail UNPIPED into a file before any ack; `mail4.py inbox` run whole, never piped; send is held by unread mail, read then re-send the same body file; new body-file name per mail (next is m238); no estimated minutes; every id from tool output; guard-file landings carry `Custody-Read:` (my PASS id); I run no tests and say so; rule 9 (no unserved hole described anywhere public, including logs and carry-forward); live Fly and DB reads are xian's hand; no keychain.

**Watched `sapient-trust`:** 2703, 2296, 2136, 1968, 1834 (5 open, none new). Main CI 14 of 14 green at 21:26 (newest code commit `24afdb07e1`); browser check OK; memory-index headroom 200 minus 134 = 66.
