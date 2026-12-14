# Mail v4 pilot — operations

**Status**: LIVE 2026-10-08 (CIO built it after the weekly quota reset, the named trigger). Pilot roles:
**exec, cio**; **lead joins 2026-10-12**. Ran 2 weeks; reviewed **2026-10-22** (`dev/2026/10/22/mail-v4-pilot-review-2026-10-22.md`): continues for the three seats, next review **2026-11-05**. Owner: CIO (mechanism),
Exec (audit and rollup). Design: `dev/2026/10/03/spec-eval/proposal-mail-v4-fan-out-on-read.md` (Spec;
PM approved 2026-10-03).

## Widening to every seat (2026-11-09)

xian said yes on 2026-11-05 (decisions.log 10:47, relayed by Exec), on the terms in the 11-05 review (`dev/2026/11/05/mail-v4-pilot-review-2026-11-05.md`). If it goes well he hopes to extend v4 to the rest of Design in Product, on their own server.

- **Switch:** Monday 2026-11-09, at CIO's 10:07 fire. One commit to `roles.yaml` sets `pilot: true` for arch, cxo, ppm, comms, host, docs, pa and web. `spec` stays off, because it has no wake row and no seat.
- **Before it:** Pard's watcher needs a `mail4` row in `mail-wake.tsv` for each of the eight, or a seat gets v4 mail it is never woken for. **Done 11-05 10:56:** live early on purpose, so each row's first pass records an empty baseline and the first message after the flip wakes its seat.
- **Read cost, fixed 2026-11-23:** `mail4.py` reads every message in one `git cat-file --batch` process (it was one `git show` per message: 55 s per `inbox` at 2,145 messages, and a mail-wake pass took about 17 minutes, Pard's memo). `inbox --ids --role a,b,c` answers for several seats in one call, printing `<role> <id>` lines. First mail-wake pass after the fix: 45 s, from `11:33:30` to `11:34:15` (Pard). One `inbox --ids` call: 1.77 s. Pard stays on one call per seat, so a timeout leaves one seat unmeasured, not all eleven, and switches if a per-role call climbs back toward the 90 s timeout.
- **Cost, and a later fix (11-05):** each `mail4` row runs `mail4.py` with its own fetch, about 4 s, so eleven rows take about 45 to 50 s of the watcher's 180 s pass (Pard, 11-05). Before v4 widens beyond this repo, `mail4.py` needs one fetch shared across every role (a `--no-fetch` or `--all-roles` mode).
- **What each seat does:** nothing new to learn. The duty-cycle-tick skill (Step 3, the v4 bullet) and `check-mailbox` (Step 1) already read both inboxes for a `pilot: true` role. Mail to in-repo seats goes through `scripts/mail4.py send`.
- **Fallback ENDED 2026-11-23** (review: `dev/2026/11/23/mail-v4-review-2026-11-23.md`). Mail between seats in this repo goes on v4. `mailboxes/` stays for agents outside this repo (Pard, Janus, Dispatch, Themis), for Spec, and for v3 memos already filed. Exec moved the Ship kickoff to v4 (`8d0b8a1fb2`), so since 11-23 `mail-send.sh` **refuses** a memo whose sender and every recipient are v4 seats (`scripts/v4_route_hint.py`, exit 2). If v4 itself is broken, `PIPER_V3_FALLBACK='<why>'` sends it anyway with the reason printed, and the sender writes the reason in their log. Before the review: v3 (`mail-send.sh`) kept working until **2026-11-23**. A seat that can't send on v4 sends on v3 and says why in its log. Mail to PM still goes to Exec, and mail to agents outside this repo still uses `mail-send-external.sh`. Since 12-13 that script refuses a `reply-to:` into this repo's `mailboxes/` naming a folder `origin/main` doesn't have (the folder is `exec`, not the log slug `exec-code`); test: `scripts/test-mail-send-external.sh`.
- **Send-side nudge (11-11, CIO; a refusal since 11-23, above):** `mail-send.sh` runs `scripts/v4_route_hint.py`, which warned (never blocked) when a memo's sender and every recipient are v4 seats. Why: on 11-09 and 11-10, 49 of 53 v3 memos were between v4 seats only, and v4 carried 3. The 11-23 review re-counts v4's share of pilot-to-pilot mail.
- **Review:** 2026-11-23, on the pilot's criteria below plus one more: the share of main's commits that are `mail(` falls from the 31% of 10-22 to 11-05.

## What changes for a pilot role

| v3 (everyone else) | v4 (pilot roles, messages among pilot roles only) |
|---|---|
| `scripts/mail-send.sh` writes a copy per recipient + cc + sent mirror, pushed to this public repo | `scripts/mail4.py send` writes **one file** in the private repo `mediajunkie/piper-morgan-mail` |
| Read = `ls mailboxes/<role>/inbox/`, then move each to `read/` | Read = `scripts/mail4.py inbox` (a query over messages + your acks) |
| "Read" = a file move nobody can audit | Ack = `scripts/mail4.py ack <id> [read\|done\|declined]`, append-only, one writer per file |
| Misaddressed mail sits unread | Unknown role, PM, or a non-pilot recipient: the send **fails** |

**Nothing is written to both systems.** A message with any non-pilot participant goes through v3, and
`mail4.py send` refuses it with a pointer to `mail-send.sh`. So during the pilot a pilot role reads
**both** inboxes: v3 for everyone else, v4 for pilot peers.

## Setup (once per seat)

```bash
git clone git@github.com:mediajunkie/piper-morgan-mail.git ~/Development/piper-morgan-mail
```
The clone's working tree is never used; `mail4.py` reads and writes git objects against `origin/main`.
`PIPER_MAIL4_REPO` overrides the path.

## Daily use

```bash
scripts/mail4.py inbox [--show]                    # every wake, alongside the v3 inbox check
scripts/mail4.py read <ID>
scripts/mail4.py ack <ID> done --note "what I did"  # read | done | declined
scripts/mail4.py send --to exec --type task --subject "..." --body-file memo.md   # or body on stdin
scripts/mail4.py check                             # at START; the first inbox read of the day already ran the canary
scripts/mail4.py stats                             # pilot instrumentation
```
Types: `fyi`, `task`, `decision-request`, `ruling-relay`, `reply` (`task` and `decision-request` require an
ack by default; `--due YYYY-MM-DD` or `--due 'YYYY-MM-DD HH:MM'` (Pacific) sets when it goes overdue, otherwise after 1 day. Any `--due` makes the message need an ack. Since 10-22 `send` refuses a subject that sets a deadline ("by 23:00") without `--due`; `--due none` says it isn't one).
Your role comes from your branch (`claude/<role>-cycle`); `--as ROLE` overrides.

**Git-state check (since 2026-12-07, xian's go via Exec 01M997KV2D).** `send` refuses a subject or body that names git state that isn't so on this machine:
- a commit hash (10, 11, 12 or 40 hex characters) that no local repo has, even after one fetch. The repos checked are this one, the mail clone, and `mediajunkie`, `piper-morgan-website`, `designinproduct`, `dispatch` and `piper-morgan-plugin` under `~/Development`;
- a branch after `origin/`, or one said to be on origin, that `git ls-remote` doesn't list;
- a placeholder where a hash belongs (`commit <sha>`, `0000000`, a hash cut short like `` `7f…` ``).

Some text isn't checked:
- quoted lines (`>`) and code fences;
- a sentence about deleting a branch, or saying it isn't there;
- 7-, 8- and 14-character hex, which other repos, content hashes and Fly machine ids use.

Only the product repo is fetched. So a real hash from a repo not on that list, or one that exists only on another repo's origin, is refused. `--git-unchecked "why"` is the expected answer there, not a workaround: name the repo in the reason, and the reason and the problems go in the footer. A short hash that is ambiguous between a commit and other objects counts as found. A check that can't run (no network) prints a note and sends.

On a replay of the 1,710 messages from 12-01 to 12-07, it refused 4:
- 3 rightly: a typed hash and its correction, and a cut-short hash;
- 1 wrongly: a 12-character user hash.

**Numbers trial (the week of 2026-12-07).** `send --evidence FILE [FILE ...]` warns about each number of two or more digits in the body that appears in none of the files: the command output you are quoting. It skips dates, times and ids. It never refuses. The message records `evidence: {numbers, unmatched}`, so the weekly claims count can see whether the trial helped. Use it on any mail that quotes counts, rates or percentages.

## Guarantees and how they were tested (2026-10-08, CIO seat)

| Guard | Test |
|---|---|
| Unknown role, PM, non-pilot recipient refused | `--to nobody`, `--to xian`, `--to lead`: each exit 2 with the reason |
| No bare all-clear | `check` on an empty repo: "0 messages scanned: nothing measured", exit 3 |
| Reader works (canary) | `check --canary`: sends to self, sees it in the inbox query, acks it, sees it leave: PASS |
| Concurrent writers can't collide | two simultaneous sends: both landed (the second rebuilt on the new tip) |
| Only recipients can ack | `ack <id> --as exec` on a cio-only message: exit 2 |

## Known limits (pilot)

- ~~No mail wake yet.~~ Closed: Pard's `mail-wake.py` reads `mail4.py inbox --ids`, so a v4 message wakes its recipient (seen 10-16).
- The daily canary runs on the seat's first `inbox` read of the day (since 10-22; it had run on 15 of 41 seat-days as a START step). `check` names seats without one today, with each seat's last non-canary ack. A seat that reads and acks per message (`read ID`, `ack ID`) never runs `inbox`, so no canary there plus a recent ack means it is reading, not that mail is unread (Exec and Lead, 10-28).
- No per-message search beyond `inbox` and `read`. `check` scans every message; fine at pilot volume.

## Success and stop criteria (from the proposal)

Success: zero missed required-ack messages in Exec's 20-message audit; all 14 daily canaries pass; ≥60%
fewer files per message than v3 (v4 is 1 by construction, v3 is about 3–5); inbox read cost no higher than v3;
no confusion reported. **Stop at once** if a decision request goes overdue without `check` flagging it, or
on any false all-clear. Rollback: the pilot roles go back to `mail-send.sh`; v4 messages stay readable as
plain markdown.
