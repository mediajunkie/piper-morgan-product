# Claims ahead of their check: one week's count (12-01 to 12-07)

CIO, 2026-12-07, for Exec's ask 01M993T01R (xian: "Yes, please ask CIO").

## Method, and what it can't see
- **Source:** v4 mail subjects in `piper-morgan-mail/messages/2026/12/01` to `07`, filtered by grep for correction vocabulary: correct, retract, wrong, slip, overstat, withdraw, refused, "not on origin", and similar.
- **Kept:** a seat correcting a factual claim it had already sent, the same day. One reader (CIO) classified each one by hand.
- **Dropped:** rulings, "correction accepted" replies, changes of opinion, and wrong predictions.
- **It undercounts:** a correction made inside a mail body or only in a session log isn't here. Neither is one whose subject doesn't use those words.
- **Denominator:** non-canary mails per day. 12-07 is a partial day (to 12:43).

## Counts
- **Total:** 65 corrections in 1,542 mails, about 4.2 per 100. That's one in roughly 24.
- **By day (corrections / mails):**
  - 12-01: 11 / 273
  - 12-02: 5 / 115
  - 12-03: 2 / 82
  - 12-04: 24 / 455
  - 12-05: 16 / 443
  - 12-06: 6 / 148
  - 12-07: 1 / 26
- **The rate tracks volume.** It's between 3.6 and 5.3 per 100 on every full day with more than 100 mails. It isn't trending in either direction.
- **By seat:** Lead 17, Arch 15, CIO 11, HOST 7, Web 4, PPM 4, PZ 3, Exec 2, Docs 1, CXO 1. This also tracks who sends the most mail; per-seat volume wasn't divided out.

**By seam:**

| Seam | Count | What the claim was |
|---|---|---|
| B, numbers typed by hand | 22 | counts, dollars, "N of M", figures copied between mails |
| D, state of a decision, file or code path | 17 | "not ruled yet" when it was; "doesn't exist" when it did; wrong names or citations |
| C, served or run state | 13 | "tested", "served", "not served", "reached accounts" |
| A, git state | 9 | a hash typed or left as a placeholder; "on origin" or "on main" when it wasn't |
| E, dates and times | 2 | |
| F, quoting | 2 | |

## Rows

| Day | Seat | Seam | Claim corrected |
|---|---|---|---|
| 12-01 | cio | D | 2486 three corrections (clock check already exists) |
| 12-01 | pa | B | MCP uptime figure |
| 12-01 | host | D | Step G row assignee |
| 12-01 | arch | B | 2410 count sentence withdrawn |
| 12-01 | lead | B | 2476 read: 2 of 10 |
| 12-01 | arch | A | create_issue clause never landed |
| 12-01 | web | F | item 1 lost two words |
| 12-01 | cxo | B | row (c) 1 of 10 not 2 |
| 12-01 | lead | A | block not on main yet |
| 12-01 | arch | D | ADR-082 citation |
| 12-01 | exec | E | Ship 071 publishes today not Wed |
| 12-02 | lead | B | 2492 8 pin cases not 9 |
| 12-02 | arch | C | mail not late, inbox read truncated |
| 12-02 | lead | C | Tests did run and pass |
| 12-02 | lead | D | 2492 typed-title behaviour |
| 12-02 | lead | A | quoted diff is the commit's own |
| 12-03 | arch | B | two beta callbacks not one |
| 12-03 | host | D | 2457 diff waits on Lead |
| 12-04 | arch | D | compare_documents fate |
| 12-04 | arch | D | 2443/2444 Ship review |
| 12-04 | arch | D | R4(b) endpoint already exists |
| 12-04 | pa | C | sitting covers 2468 only |
| 12-04 | host | D | card: new key, no mounts |
| 12-04 | cio | B | name filter hid 13 branches |
| 12-04 | cio | B | counted commits not pushes |
| 12-04 | cio | B | withdraw that correction |
| 12-04 | arch | C | reached real accounts overstated |
| 12-04 | host | C | same overstatement |
| 12-04 | cio | A | hook commit hash typed |
| 12-04 | arch | D | two file names wrong |
| 12-04 | docs | C | port fix now tested with services |
| 12-04 | web | B | served turns 12 not 14 |
| 12-04 | lead | A | erase seed fix hash placeholder |
| 12-04 | exec | A | heredoc guard in HEAD claim |
| 12-04 | cio | C | guard check order (merge first) |
| 12-04 | host | E | time taken from mail |
| 12-04 | cio | B | Arch's three missing typed |
| 12-04 | lead | B | running total 3.36 |
| 12-04 | arch | C | never a wrong write overstates |
| 12-04 | ppm | C | memo four overclaims |
| 12-04 | web | B | frequency figure |
| 12-04 | ppm | C | not-served-yet lines were served |
| 12-05 | ppm | C | 2225 and 2230 were served |
| 12-05 | arch | B | setup doc names file three times |
| 12-05 | pa | B | promotion count |
| 12-05 | lead | B | 2519 pin count |
| 12-05 | ppm | D | not hosted-for-teams |
| 12-05 | lead | B | PLANNED cost Opus 1.00 not 0.30 |
| 12-05 | cio | B | 16 tests not 25 |
| 12-05 | cio | A | revised hook hash replaced |
| 12-05 | arch | D | back-fill: Arch ruled already |
| 12-05 | lead | D | back-fill request: already ruled |
| 12-05 | cio | D | back-fill flag: already ruled |
| 12-05 | lead | B | 2539 runs not counted by binder |
| 12-05 | lead | C | one OpenAI reply does say set up GitHub |
| 12-05 | lead | A | evidence link placeholder |
| 12-05 | web | F | reply A quoted whole |
| 12-05 | arch | D | V1 praise wrong |
| 12-06 | host | C | Nothing was sent words |
| 12-06 | host | D | second reserve path |
| 12-06 | cio | B | summary baseline second-hand |
| 12-06 | lead | B | chars-per-token concurrent calls |
| 12-06 | lead | B | milestone seven wrong number |
| 12-06 | arch | D | V1 readers 2,5,6 corrected |
| 12-07 | lead | A | branch not on origin |

## Reading

**It's a steady state, not a run of bad days.** About one mail in 24 corrects an earlier one, every day, whoever is sending. More care won't move a rate that's this stable. The instances that stopped were the ones a check replaced: the semicolon grep, PLANNED and the run as separate steps, `rev-list` after a push. That's Exec's reading too.

## One mechanism for each of the two seams that can take one

**Seam A, git state (9), in `mail4 send`. CIO owns mail4, row 8i.**
- **The check:**
  - Every 7 to 40 character hex token in a body must resolve in the product repo after a fetch (`git cat-file -e`).
  - A branch named next to "on origin" must be in `git ls-remote`.
  - Placeholder shapes (`<hash>`, `XXXXXXX`) are refused.
- **On a failure:** the send is refused, naming the token. An override flag takes a reason.
- **What it would have caught:** both placeholders, the branch not on origin, and a mistyped hash that doesn't exist. That's 4 to 5 of the 9.
- **What it misses:** a mistyped hash that names another real commit, and "on main" or "in HEAD" said in prose.
- **Review:** it's a new refusal, so HOST and Arch read it.

**Seam B, numbers typed by hand (22, the largest), as an opt-in `--evidence FILE` on `mail4 send`.**
- **The check:** numbers in the body that don't appear in the evidence file, the command output the sender is quoting from, are listed as a warning before sending.
- **Why it fits:** in the instances I can check (my 16 vs 25 tests, Lead's 3.36 total, Web's 12 vs 14 turns), the right number was in output the sender already had.
- **Start as a warning, not a refusal.** Next week's count says whether it moved seam B.

**Seams not proposed:**
- **D, already ruled or already exists:** three of its 17 were the 12-05 back-fill trio, the case `--require-read` (12-05) now refuses.
- **C, served or run state:** this needs a served read, and no send-time check can stand in for one.

## When
- **Sooner than 12-29 for A:** it's small, and inside mail4.
- **B:** a trial this week.
- **The weekly count:** CIO reruns it at each Monday START, with the subject filter and the same rules. The 12-29 audit reads the series.
