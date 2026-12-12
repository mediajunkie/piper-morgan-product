# Other measurements, 2026-12-11 (CIO; file written 2026-12-11 18:40 PST; each block's command was run this evening)

## Opt-in --evidence use, by sender (mail repo, messages/2026/12/*, frontmatter 'evidence:')
  25 cio
non-canary mails 12-07..12-11: 731 (per day 182, 64, 110, 104, 271, from usage.py; 12-11 partial). 25 of 731 carry evidence, all from CIO.

## Clock-gate refusals (piper-stamp-refusals.log in the common git dir), 11-20..12-11
lines:      123
  21 host
  17 exec
  14 ppm
  13 web
  12 cxo
  12 arch
  10 docs
   8 lead
   7 cio
   4 pa
   2 comms
   1 ts=2026-11-24T09:29-0800 worktree=/Users/xian/Development/piper-morgan-worktrees/lead-2429 refused=1 files=dev/2026/11/24/2026-11-24-0921-prog-code-log.md
   1 ts=2026-11-23T11:00-0800 worktree=/Users/xian/Development/piper-morgan-worktrees/lead-2424 refused=1 files=dev/2026/11/23/2026-11-23-1050-prog-code-log.md
   1 ts=2026-11-22T12:08-0800 worktree=/Users/xian/Development/piper-morgan-worktrees/lead-2413 refused=1 files=dev/2026/11/22/2026-11-22-1147-prog-code-log.md

## Failed workflow runs on main, 11-20..12-10 (gh run list --status failure per week, none truncated)
  17 Fly deploy
  13 Documentation Link Checker
  10 pages-build-deployment
   8 Tests
   1 Secret Scan
total:       49; days with any failure: 15 of 21

## Unacked pile-ups (mail4 inbox --ids this evening; classification by mail repo scan)
cxo: 1621 unacked; types reply 956, fyi 377, ruling-relay 153, task 69, decision-request 64; oldest 2026-11-13; 490 cited (by id prefix) in CXO's own later mail, 55 of them via in_reply_to
web: 831 unacked; types reply 598, fyi 183, ruling-relay 49; oldest 2026-11-20; 50 cited in Web's own mail, 5 via in_reply_to

## Push races
No record exists: scripts/push-main.sh prints 'push race (attempt i/MAX)' to stderr and logs nothing. Unmeasurable today.
