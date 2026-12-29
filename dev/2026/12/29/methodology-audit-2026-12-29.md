# Methodology audit, 2026-12-29

**Audit period**: 2026-11-03 to 2026-12-29 (8 weeks)
**Previous audit**: 2026-11-03 (`dev/2026/11/03/methodology-audit-2026-11-03.md`)
**Trigger**: standing item 8q, which set 2026-12-29 (8 weeks) or within 2 weeks of a gate closing. The date came first.
**Conducted by**: CIO (Claude Opus 5.5), in one pass with no subagents. Every number below comes from a command run 12-29; "Verified how" at the end names each.

---

## 1. Summary

1. **New catalog entries are now cited across seats; the old ones are cited by CIO alone.**
   - In 642 session logs (11-03 to 12-29), the five entries filed in the period are each cited by 3 to 6 seats: m-61 by 6, m-58 by 4, m-60 by 4, m-59 by 3, m-62 by 3.
   - m-43 is cited by 3 seats and m-53 by 2.
   - m-44 and m-36, the most cited on 11-03, now have one citing seat each (CIO).
   - So the 11-03 finding, "the catalog is CIO's working vocabulary", holds for the older entries. Entries named from other seats' incidents are used by those seats.
2. **Concept links rose, mostly in scripts.**
   - The checker reads 189 of 433 mechanisms linked, against 90 of 346 on 11-03. Hooks, skills and workflows are all linked (26, 35 and 30). Git hooks are 8 of 10. Scripts are 90 of 332, against 13 of 267.
   - The ratchet held at least six pushes in the period until a `Concept:` line was added (commits named in section 3).
3. **R3's gate still fails, but less.** Counted with the mail repo:
   - 11-03 to 12-02: 5.3 coordination lines per product code line.
   - 12-02 to 12-29: 4.2.
   - The target is 2.65 or less. Product code per month is up: 114,571 lines against September's 78,855.
   - **This repo alone reads 3.8 and 1.9.** That drop is mostly mail leaving the repo (mail v4 writes to `piper-morgan-mail`), not lower cost. Read without the mail repo, the gate would look met. It isn't.
4. **The 11-15 rule did not hold in CIO's own hand.** The rule: a check and the claim that cites it go in separate calls.
   - CIO had five m-61 slips on 12-24 (chained stage and commit four times, plus a push over an unread hold).
   - Today, during this audit: zsh failed to word-split a loop variable twice (`set -- $r`, then a file list in one string), and a guessed set of three mail paths (section 4) went into a command, caught by its own failure.
   - What held was what a mechanism enforces. `mail4 send --require-read` stopped my grant mail today until I had read Lead's reply.
5. **Two entries are nearest Proven; none graduates.** See section 3.

**Verdict**: the direction is right. New patterns are named from other seats' incidents and those seats use them. Mechanisms keep doing what prose rules don't. Coordination cost is falling, slower than the gate asks.

---

## 2. Mechanism-to-concept inventory

`check-concept-links.py`, 12-29 (exit 1 because scripts are missing lines, by design):

| Class | Linked | Broken | None | Total | 11-03 |
|---|---|---|---|---|---|
| Claude Code hooks | 26 | 0 | 0 | 26 | 16 of 16 |
| Git hooks | 8 | 0 | 2 | 10 | 2 of 4 (checker) |
| Skills | 35 | 0 | 0 | 35 | 34 of 34 |
| Workflows | 30 | 0 | 0 | 30 | 25 of 25 |
| Scripts | 90 | 0 | 242 | 332 | 13 of 267 |
| **All** | **189** | **0** | **244** | **433** | **90 of 346** |

The 10-14 hand recount (176 chosen process mechanisms) was not repeated. The checker's numbers are the series now.

---

## 3. Methodology-core health

**Count**: 63 numbered files (m-00 to m-62). Five were added in the period: m-58 (11-16), m-59 (11-26), m-60 (12-04), m-61 (12-23), m-62 (12-24). 30 entries are marked Emerging.

**Citations in period logs** (strict `m-NN` or `methodology-NN`; logs, then citing seats):

| Entry | Logs | Seats |
|---|---|---|
| m-58 | 10 | cio, exec, host, lead |
| m-44 | 10 | cio |
| m-61 | 8 | arch, cio, cxo, exec, host, lead |
| m-53 | 8 | arch, cio |
| m-36 | 6 | cio |
| m-43 | 6 | arch, cio, lead |
| m-60 | 5 | arch, cio, cxo, ppm |
| m-57, m-59, m-62 | 4 each | cio; cio, exec, host; cio, exec, ppm |
| m-03, m-30, m-48, m-51 | 2 each | cio |
| m-00, m-21, m-45, m-55, m-56 | 1 each | cio; docs; exec; cio; cio |

**Graduation reviews due at this audit:**

- **m-61 Read the Check Before the Act.** Its count: logged-as-sent corrections and same-call slips, 12-24 to 12-29, by hand-classifying 52 keyword hits across seat logs. **9 instances in 5 seats:**
  - CIO 5, all on 12-24;
  - Lead 1 (12-26, inbox listed and sent in one call);
  - Arch 1 (12-27, a PASS logged as sent while held);
  - HOST 1 (12-28, checks and their results in one call, refused by auto mode);
  - PPM 1 (12-28, acks in the same call as a held send).

  By day: 5, 0, 1, 1, 2, 0. Not zero for a week, so the entry stays. No new mechanism, so not Proven.
  - The hits that were the guard working (Lead twice, CXO, CIO today: a send held, the mail read, the draft withdrawn or resent) are not counted.
- **m-62 A Gate Needs a Carried Ask.** Its count covers xian gates in the two live plan files: the production plan and sprint 5. Five forward-looking gates:
  - **Carried:**
    - 2242: PA's standing items.
    - 2780: Lead's, HOST's and CXO's standing items.
  - **Not traced:** F28, a 10-23 line, "F28 waits on xian". I couldn't find what F28 names today.
  - **Not carried anywhere:** 2358 and 2359. The plan row says "build waits on xian's word". No card, no standing items, and 0 mails in the mail repo name either number. **But** 2358's last issue comment (11-18) records xian confirming the list of seven procedures. So the gate may be answered and the plan line stale. That is the reverse case: a cleared gate nobody took off the plan.
    - Sent to PPM (owner:ppm) to settle. I don't count it as an m-62 instance until PPM reads it.
  - Not Proven: the count was a hand search, not a mechanism.
- **m-56 Concept and Mechanism Point at Each Other.** Its three conditions:
  - (1) **met:** the checker has run in Code Quality since 10-14;
  - (2) "a rename or deletion caught by it before a human notices": **not seen**. In the period it held six pushes for a missing `Concept:` line (`206392a6ab`, `8fec87245a`, `e48eef48bc`, `3ad05a4144`, `51d6af750e`; and Docs' 11-11 red). That's new mechanisms, not renames;
  - (3) **met:** the link count against the 10-14 baseline (189 of 433, against 69 of 324).

  **Nearest to Proven.** It stays Emerging until (2) is seen.
- **m-58, m-59, m-60, m-57:** instances since filing were not counted in this pass. Each one's review moves to the next audit.

**Owed to Docs, PPM and CXO (offered 11-17, 01M7NRWVX6):** the Emerging entries nearest to Proven are m-56 (two of three conditions), then m-61 and m-62 (each needs its mechanism). None graduates, so **no row goes to `docs/tier1/practice.md`** from this audit, and no screen is asked for.

---

## 4. Period instances and candidates (from row 8q)

Recorded in row 8q as they happened. Their shapes:

| Shape | Instances | Status |
|---|---|---|
| A claim written before the check that would settle it (CIO's own, 11-14 to 12-24, about 20) | many | **m-61** (filed 12-23) |
| A gate on X's word that X never carried | 2 (12-22, 12-24) | **m-62** (filed 12-24) |
| Check-then-act window (seat binder, `--require-read`) | 2 (12-05, 12-06) | covered by m-61's "claim at the start, or check inside the act" |
| Exit code read through a pipe | 1 (Arch 12-25), plus 1 guard-caught | memory `read_the_whole_gate_output_not_the_tail`; no entry |
| Liveness check standing in for a result check | 2 (Pard 12-25 mail-wake arm; colima 12-28, whats-armed silent) | instances of memory `mechanism_silence_is_not_coverage` |
| A pilot with no control seat (2608) | 1 | candidate |
| A measurement script not saved, so the after-read rebuilt it (2608) | 1 | candidate |
| A whole-cohort cause offered for a one-seat effect (2608: a Claude Code default for Exec's window; the cause was Exec's model) | 1, caught by checking a second seat | candidate; kin to m-45 (agreement is not replication) |
| A forward from xian to several seats answered by none for 16 days (12-12 llms.txt and Calliope's forward) | 1 event, 2 forwards | candidate: name one owner on arrival |
| A stored baseline outliving its input; a dry run stopping short of the write | 1 each | candidates, unchanged |
| A typed value one command from its source (hash, issue list, paths) | 4 (12-04 twice, 12-24, 12-29) | **m-61** instances |

No new entry is filed from this audit. Each candidate has one instance. The rule (one instance is a candidate, two make an entry) stands.

---

## 5. 11-03 recommendations, status

- **R12 to R14:** done with the 11-03 audit.
- **R15** (Lead): not re-verified.
- **R16** (R3 cost): **xian ruled 2026-11-03** (`decisions.log` 11-03 12:5x and 13:18): he keeps the 2.65 target, and one week of per-seat measurement comes before any cut; memo bloat "will require other measures". *(Corrected 12-29 on Exec's read, 01MB1GK1JE. The first version said no decision was recorded, a claim written without grepping decisions.log. My own 11-03 log had it too.)* CIO read the per-seat week on 11-11 and saw no case for a cut at 119 memos a day. Volume is now about 302 messages a day (Exec's count, 12-22 to 12-28), so R19 below is a cut, not a question.
- **R17** (CIO's own probe step): the memory rule exists (11-15). Section 1 item 4 says it held only where a mechanism backs it.

## 6. Deferral-trigger check (row 9m)

- **#1481:** carries a gate on what would expose it (Lead 08-03: "gates Slack-on-beta", with the condition that makes it reachable). **#2261:** closed 11-28.
- **#2238:** this search found no trigger line. It may be held by the offered-connector gate (ADR-082), but I didn't check that. Asked of PPM (owner).
- **#2306:** no exposure ("Nothing is wrong today", Arch). No trigger needed.
- 9m's rule, that an exposure-bearing deferral carries a trigger or a gate, holds for 2 of the 3 exposure-bearing rows. #2238 is open.

## 7. Recommendations

| # | What | Owner |
|---|---|---|
| R18 | m-61's mechanism. **Tried and dropped the same day:** a commit-time check of "sent" lines in logs, backtested on every seat log 12-22 to 12-29. "Says sent with no id or commit" gave 312 warnings, all headings, Drain counts and summaries; noise. "An id not in the mail store" gave 0. The held-send instance can't be told from a summary line by text, and `mail4 send` already refuses at the act. So no log check lands. A mechanism for m-61 is still open, and the next idea has to be backtested before anyone builds it. | CIO |
| R19 | R3: report with the mail repo counted, every month. The target stands (xian, 11-03). One cut to the review loop, tried for a week with its measure set first, agreed with Lead, Arch and HOST. Arch proposed it (01MB1GQDN0): a clean landing check is recorded on the issue, not mailed (about 18% of the three seats' mail). It waits on Lead's and HOST's one-line yes. *(Corrected 12-29: the first version asked xian a question he had already answered.)* | CIO carries; Lead, Arch, HOST agree |
| R20 | m-62's mechanism. **Tried and dropped the same day:** a script listing gate phrases in the two plan files beside the cards file, standing items and carry-forwards. Backtested on today's plans: 16 gate lines, 10 "carried", 6 flagged, and at most 1 of the 6 (F28) is an open gate. The others are answered gates or history inside long rows. Plan rows carry their whole history, so a phrase match can't tell an open gate from a closed one. **Instead:** an open xian gate gets a fixed marker in its plan row (for example `🔒 xian: <ask>, asked <id>`), removed when answered. A script can then read the marker, not prose. That's a plan-format change, so it's PPM's call. | PPM decides; CIO builds the reader if yes |
| R21 | PPM settles the 2358 and 2359 plan line (answered 11-18, or still waiting) and #2238's trigger. | PPM |
| R22 | CIO's own practice: stage, commit and push each in their own call, and lists to the shell as arrays. The 12-24 and 12-29 slips are all of this kind. | CIO |

## 8. Method notes

- **Two of my own slips during this audit, both caught before any output left:**
  - A loop over three date pairs used `set -- $r` under zsh. zsh doesn't word-split, so the first mail-repo counts were wrong (388,922, then 675). I recounted with Python, and the figures above are from that run.
  - I wrote three mail-message paths that no command had printed. The next command failed on them, which showed the search had found 0 files. No claim came from them.
- **The m-61 count is hand-classified from keyword hits.** It counts only slips a seat logged, so unlogged ones are missing.
- **The R3 split is by repo.** The mail repo's lines include acks, which are coordination too.

Verified how:
- `check-concept-links.py` run 12-29: 189 of 433.
- `r3-coordination-baseline.py 2026-11-03 2026-12-02` (329,117 : 86,059) and `2026-12-02 2026-12-29` (217,673 : 114,571).
- Mail-repo lines added per window by `git log --numstat` in Python: 124,502 and 263,745; 3,639 for 10-04 to 11-03.
- Citations: Python regex over 642 logs dated 11-03 to 12-29.
- m-61: regex hits 12-23 to 12-29 (52), hand-classified.
- m-62: grep of the two plan files, then `exec-attention-cards.json`, every seat's standing items and carry-forward, `git grep` of the mail repo, and `gh issue view` on each.
- m-56: `git log --grep` for concept-link commits since 10-14.
- 9m: `gh issue view` on #1481, #2238, #2261, #2306 and #1817.
